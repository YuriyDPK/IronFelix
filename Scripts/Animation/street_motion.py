"""Offline retarget from sampled UE component poses, using Blender mathutils in cm."""

from mathutils import Quaternion, Vector
from pathlib import Path
import math, json, runpy, sys

folder = Path(__file__).resolve().parents[2] / "Saved/Architecture/Refresh"


def read(name):
    return json.loads((folder / (name + ".json")).read_text())


def pos(v):
    return Vector(v[:3])


def rot(v):
    return Quaternion((v[6], *v[3:6])).normalized()


target = read("Target")
ref, local = target["ref"], target["local"]
mapping = {}
parents = {}
links = {}


def chain(parent, bones, sources, align=False):
    for i, (bone, source) in enumerate(zip(bones, sources)):
        mapping[bone] = source
        parents[bone] = parent
        if align and i + 1 < len(bones):
            links[bone] = bones[i + 1]
        parent = bone


chain(
    None,
    ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head"],
    ["pelvis", "spine_02", "spine_03", "spine_05", "neck_01", "head"],
)
for side, s in (("Left", "_l"), ("Right", "_r")):
    chain(
        "Spine2",
        [side + i for i in ("Shoulder", "Arm", "ForeArm", "Hand")],
        [i + s for i in ("clavicle", "upperarm", "lowerarm", "hand")],
        True,
    )
    chain(
        "Hips",
        [side + i for i in ("UpLeg", "Leg", "Foot", "ToeBase")],
        [i + s for i in ("thigh", "calf", "foot", "ball")],
        True,
    )
    for finger in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
        chain(side + "Hand", [side + "Hand" + finger + str(i) for i in (1, 2, 3)], [None] * 3)


def transfer(name, d, p):
    world = {}
    out = {}
    # Use the gloved skeleton's relaxed grip, leaving terminal markers in bind pose.
    grip = target["frames"][0]
    for b, src in mapping.items():
        parent = parents[b]
        if not src:
            r = world[parent] @ rot(grip[parent]).inverted() @ rot(grip[b])
        else:
            r = rot(p[src]) @ rot(d["ref"][src]).inverted() @ rot(ref[b])
            if b in links:
                end = links[b]
                a = r @ (rot(ref[b]).inverted() @ (pos(ref[end]) - pos(ref[b])))
                v = pos(p[mapping[end]]) - pos(p[src])
                r = a.rotation_difference(v) @ r
        world[b] = r.normalized()
        out[b] = world[parent].inverted() @ world[b] if parent else world[b]
    h = pos(p["pelvis"]) - pos(p["root"])
    heights = []
    for side in ("Left", "Right"):
        v = Vector()
        for part in ("UpLeg", "Leg", "Foot", "ToeBase"):
            b = side + part
            v += world[parents[b]] @ (100 * pos(local[b]))
        heights.append(v.z)
    z = 87.0
    if name not in ("Jump", "Fall"):
        # In flight allow both feet to leave the surface, even in a looping stride.
        lift = min(p[b][2] for b in ("ball_l", "ball_r"))
        z = -min(heights) + min(15.0, max(0.0, lift - 0.4))
    out["position"] = Vector((h.x, h.y, z))
    return out


def mix(a, b, x):
    return {k: (q.lerp(b[k], x) if k == "position" else q.slerp(b[k], x)) for k, q in a.items()}


def build(name, start=0, end=None, count=None, loop=True):
    d = read(name)
    f = [transfer(name, d, p) for p in d["frames"]]
    n = len(f) - 1
    if loop:
        for i in range(4):
            w = 0.5 * (1 - i / 4) ** 2
            a, b = f[i], f[n - i]
            f[i], f[n - i] = mix(a, b, w), mix(b, a, w)

    def at(t):
        t = t % n if loop else min(n - 0.00001, t)
        return mix(f[int(t)], f[int(t) + 1], t % 1)

    count = count or n
    frames = [at(start + ((end or n) - start) * i / count) for i in range(count + 1)]
    if loop:
        for i in range(3):
            a, b = frames[i], frames[count - i]
            # Close the seam without cancelling support motion in the neighbouring keys.
            w = [0.5, 0.10, 0.025][i]
            frames[i], frames[count - i] = mix(a, b, w), mix(b, a, w)
        frames[-1] = frames[0].copy()
    return frames


def align_contact(frame, side, dy, dz, dx=0):
    # Analytic two-link solve. Keep limb lengths, foot pitch and the original knee pole.
    bones = [side + k for k in ("UpLeg", "Leg", "Foot", "ToeBase")]
    v = frame["position"].copy()
    q = frame["Hips"]
    pts = []
    rots = []
    for b in bones:
        v = v + q @ (100 * pos(local[b]))
        q = q @ frame[b]
        pts.append(v)
        rots.append(q)
    hip, knee, ankle, toe = pts
    target = ankle + Vector((dx, dy, dz))
    u = (target - hip).normalized()
    a, b = (knee - hip).length, (ankle - knee).length
    d = min((target - hip).length, a + b - 0.005)
    along = (a * a - b * b + d * d) / (2 * d)
    delta = knee - hip
    pole = (delta - u * delta.dot(u)).normalized()
    mid = hip + along * u + math.sqrt(max(0, a * a - along * along)) * pole
    end = hip + d * u
    thigh = (knee - hip).rotation_difference(mid - hip) @ rots[0]
    calf = (ankle - knee).rotation_difference(end - mid) @ rots[1]
    frame[bones[0]] = frame["Hips"].inverted() @ thigh
    frame[bones[1]] = thigh.inverted() @ calf
    frame[bones[2]] = calf.inverted() @ rots[2]


def correct_walk(walk):
    for side, phase in (("Left", 23), ("Right", 9)):
        for i in range(-4, 5):
            align_contact(walk[phase + i], side, 0, 9.5 * math.cos(i * math.pi / 10) ** 2)


def tracks(frames):
    data = {}
    for b in mapping:
        vv = []
        last = None
        for f in frames:
            r = f[b].normalized()
            if last and last.dot(r) < 0:
                r.negate()
            last = r
            v = f["position"] if b == "Hips" else pos(local[b])
            vv.append([*v, r.x, r.y, r.z, r.w, *local[b][7:10]])
        data[b] = vv
    return data


def toe(frame, side):
    p = frame["position"].copy()
    q = frame["Hips"]
    for suffix in ("UpLeg", "Leg", "Foot", "ToeBase"):
        bone = side + suffix
        p += q @ (100 * pos(local[bone]))
        q = q @ frame[bone]
    return p


def fit_stride(source, count, speed, stance, landing_y, *, phase_advance=0.0):
    """Keep the original upper body and leg recovery, correct contact at 60 Hz."""
    frames = []
    for i in range(count):
        x = i * (len(source) - 1) / count
        # Match the driving leg to the faster ground velocity by advancing
        # through loaded poses, and give the trailing leg time to recover.
        x += phase_advance * (1 + math.sin((i - stance / 2) * math.tau / (count / 2)))
        x %= len(source) - 1
        frames.append(mix(source[int(x)], source[int(x) + 1], x % 1))
    for side, offset in (("Left", 0), ("Right", count // 2)):
        lateral = toe(frames[offset + stance // 2], side).x
        for i in range(-4, stance + 5):
            f = frames[(offset + i) % count]
            old = toe(f, side)
            # Ease into and out of stance. Keep the toe moving at the inverse
            # capsule speed in the plant, never scale the skeleton or root.
            outside = max(0, -i, i - stance)
            w = 0.5 + 0.5 * math.cos(outside * math.pi / 5)
            x = old.x + w * (lateral - old.x)
            y = old.y + w * (landing_y - i * speed / 60 - old.y)
            # At full speed the recovering boot needs more clearance on
            # approach. Keep the push-off and planted poses unchanged.
            clearance = min(9.0, outside * 4.1) if i < 0 and phase_advance else min(6.0, outside * 2.8)
            z = max(old.z, clearance) if outside else 0
            align_contact(f, side, y - old.y, z - old.z, x - old.x)
            if not outside:
                error = (toe(f, side) - Vector((x, y, z))).length
                assert error < 0.02, (speed, side, i, error)
        # Smooth only recovery keys. A nearly straight leg can produce a
        # discontinuity in knee angular velocity at the end of the IK solve.
        for suffix in ("UpLeg", "Leg", "Foot"):
            bone = side + suffix
            for _ in range(2):
                samples = [f[bone] for f in frames]
                for i in range(stance + 1, count):
                    j = (i + offset) % count
                    mid = samples[j-1].slerp(samples[(j+1) % count], 0.5)
                    frames[j][bone] = samples[j].slerp(mid, 0.55)
        assert min(toe(f, side).z for f in frames) > -0.02
    frames.append(frames[0])
    delta = max(
        math.degrees(2 * math.acos(min(1.0, abs(a[bone].dot(b[bone])))))
        for a, b in zip(frames, frames[1:])
        for bone in mapping
    )
    assert delta < 21, (speed, delta)
    print("PACE_MAX_ANGLE", speed, round(delta, 2))
    return frames


def running_pair():
    # Always derive from the two immutable takes, never from a previous swap.
    clip = runpy.run_path(str(Path(__file__).with_name("sprint.py")))["short_stride"]()
    short = [dict({b: rot(v[i]) for b, v in clip.items()}, position=pos(hips))
             for i, hips in enumerate(clip["Hips"])]
    long = build("Run", 16.5, 34.2, 21)
    return dict(Run=fit_stride(short, 42, 440, 8, 28.5),
                Sprint=fit_stride(long, 36, 675, 6, 24.0, phase_advance=0.63))


def main():
    pair = running_pair()
    (folder / "Paces.json").write_text(json.dumps({k: tracks(f) for k, f in pair.items()}, allow_nan=False))
    if "--paces-only" in sys.argv:
        print("PACES_OK", {k: len(v) for k, v in pair.items()})
        return
    sets = dict(
        Idle=build("Idle"),
        Walk=build("Walk", 18, 40.5, 29),
        **pair,
        Jump=build("Jump", 2, 26, 30, False),
        Fall=build("Fall"),
        Land=build("Land", loop=False),
    )
    jump = sets["Jump"]
    for i in range(1, 6):
        jump[-i] = mix(jump[-i], sets["Land"][0], (6 - i) / 6)
    correct_walk(sets["Walk"])
    for k, frames in sets.items():
        h = [f["position"] for f in frames]
        print(
            k,
            len(h),
            *[tuple(round(x, 1) for x in (min(v[i] for v in h), max(v[i] for v in h))) for i in range(3)]
        )
        assert all(46 < v.z < 106 and abs(v.y) < 28 and abs(v.x) < 25 for v in h)
    (folder / "Motion.json").write_text(json.dumps({k: tracks(f) for k, f in sets.items()}, allow_nan=False))


if __name__ == "__main__":
    main()
