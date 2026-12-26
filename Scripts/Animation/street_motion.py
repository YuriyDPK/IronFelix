"""Offline retarget from sampled UE component poses, using Blender mathutils in cm."""

from mathutils import Quaternion, Vector
from pathlib import Path
import math, json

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
    same = name == "Fast"
    # Use the gloved skeleton's relaxed grip, leaving terminal markers in bind pose.
    grip = target["frames"][0]
    for b, src in mapping.items():
        parent = parents[b]
        if same:
            r = rot(p[b])
        elif not src:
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
    h = pos(p["Hips"]) if same else pos(p["pelvis"]) - pos(p["root"])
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
        lift = min(p[b][2] for b in (("LeftToeBase", "RightToeBase") if same else ("ball_l", "ball_r")))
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
    if name == "Jump":
        for i in range(1, 6):
            frames[-i] = mix(frames[-i], landing, (6 - i) / 6)
    return frames


def align_contact(frame, side, dy, dz):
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
    target = ankle + Vector((0, dy, dz))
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


def correct_stride(walk, sprint):
    # 30 Hz source keys. Clear the opposite boot at mid-swing and match 22.5 cm
    # per sprint frame during contact. Changes taper to zero away from the contact.
    for side, phase, shift in (("Left", 23, 0), ("Right", 9, 8)):
        for i in range(-4, 5):
            align_contact(walk[phase + i], side, 0, 9.5 * math.cos(i * math.pi / 10) ** 2)
        offsets = (
            [9, 11, 5, -3.5, -7, -4, -1, 0, 0, 0, 0, 0, 0, 0, 1.5, 5]
            if not shift
            else [2, -2, -10, -18, -14, -5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1]
        )
        for i, offset in enumerate(offsets):
            lift = [4, 0, 0, 0, 4.4, 2, 0, 0, 0, 0, 0, 0, 0, 0, 1, 3][i]
            align_contact(sprint[(i + shift) % 16], side, offset, lift)
    sprint[-1] = sprint[0].copy()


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


land = build("Land", loop=False)
landing = land[0]
sets = dict(
    Idle=build("Idle"),
    Walk=build("Walk", 18, 40.5, 29),
    Run=build("Run", 16.5, 34.2, 21),
    Sprint=build("Fast", 3, 25, 16),
    Jump=build("Jump", 2, 26, 30, False),
    Fall=build("Fall"),
    Land=land,
)
correct_stride(sets["Walk"], sets["Sprint"])
for k, frames in sets.items():
    h = [f["position"] for f in frames]
    print(
        k,
        len(h),
        *[tuple(round(x, 1) for x in (min(v[i] for v in h), max(v[i] for v in h))) for i in range(3)]
    )
    assert all(46 < v.z < 106 and abs(v.y) < 28 and abs(v.x) < 25 for v in h)
(folder / "Motion.json").write_text(json.dumps({k: tracks(f) for k, f in sets.items()}, allow_nan=False))
