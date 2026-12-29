"""Source motion for the regular run, formerly used for sprint. UE cm.
Use the sampled rig, twist axes, shoulder and wrist follow-through and grip.
The contact spline is prescribed in component space so displacement is measurable.
"""

import json
from math import cos, sin, tau, sqrt, radians
from pathlib import Path
from mathutils import Quaternion, Vector

folder = Path(__file__).resolve().parents[2] / "Saved/Architecture/Refresh"
Hz, period, speed = 60, 36, 675.0
sides = (("Left", 1), ("Right", -1))
source = json.loads((folder / "Fast.json").read_text())
assert source["path"].endswith("run_fast_3_inplace")
local, ref, raw = (source[x] for x in ("local", "ref", "frames"))
order = {}


def chain(parent, names):
    for name in names:
        order[name] = parent
        parent = name


chain(None, "Hips Spine Spine1 Spine2 Neck Head".split())
for side, _ in sides:
    chain("Spine2", [side + x for x in ("Shoulder", "Arm", "ForeArm", "Hand")])
    chain("Hips", [side + x for x in ("UpLeg", "Leg", "Foot", "ToeBase")])
    for finger in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
        chain(side + "Hand", [side + "Hand" + finger + str(i) for i in (1, 2, 3)])


def q(v):
    return Quaternion((v[6], *v[3:6])).normalized()


def vec(b):
    return 100 * Vector(local[b][:3])


def spin(axis, deg):
    return Quaternion(
        {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[axis], radians(deg)
    )


def rig(b):
    return q(ref[b])


def sample(i):
    # Cycle the supplied rotations and smooth the handoff over the last few keys.
    u = (3.5 + i * 22 / period) % 22
    j = int(u)
    out = {}
    for b in order:

        def key(k):
            if k in (0, 22):
                return q(raw[0][b]).slerp(q(raw[22][b]), 0.5)
            return q(raw[k][b])

        out[b] = key(j).slerp(key(j + 1), u - j)
    return out


# Each boot rolls from forefoot loading to push-off over six frame intervals.
# Remaining keys guide the tucked heel, knee drive and forward sweep.
flight = [
    (6, -34.75, 0, -40),
    (7, -43, 4.7, -52),
    (8, -51, 11, -63),
    (10, -62, 24, -79),
    (13, -65, 39, -92),
    (16, -54, 51, -91),
    (19, -38, 52, -76),
    (22, -21, 43, -56),
    (25, 1, 34, -37),
    (28, 26, 26, -18),
    (31, 48, 17, -4),
    (33, 52, 10, 2),
    (34, 49, 6, 2),
    (35, 42.5, 2.5, 0),
    (36, 32.75, 0, -3),
]


def arc(k):
    if k <= 6:
        return 32.75 - k * speed / Hz, 0, [-3, -1, 0, -4, -12, -25, -40][k]
    for j in range(len(flight) - 1):
        a, b = flight[j : j + 2]
        if k <= b[0]:
            l, r = flight[max(0, j - 1)], flight[min(len(flight) - 1, j + 2)]
            d = b[0] - a[0]
            t = (k - a[0]) / d
            return tuple(
                a[n]
                + (b[n] - a[n]) * t * t * (3 - 2 * t)
                + t
                * (1 - t)
                * d
                * (
                    (1 - t) * (b[n] - l[n]) / (b[0] - l[0])
                    - t * (r[n] - a[n]) / (r[0] - a[0])
                )
                for n in (1, 2, 3)
            )


def pose(i):
    original = sample(i)
    p = tau * (i - 3) / period
    # Double-frequency vertical centre of mass, single-frequency weight transfer.
    root = Vector(
        (1.7 * cos(p), 0.6 - 0.8 * sin(2 * p), 86 - 5.0 * cos(2 * p) + 0.23 * sin(p))
    )
    world = {}
    loc = {}

    def setbone(b, r):
        par = order[b]
        world[b] = r.normalized()
        loc[b] = loc[par] + world[par] @ vec(b) if par else root

    def point(b):
        par = order[b]
        return loc[par] + world[par] @ vec(b)

    def aim(b, end, v):
        f = original[b]
        return (f @ vec(end)).rotation_difference(v) @ f

    # Y forward, X left. Keep the eye line independent of shoulder rotation.
    for b, pitch, yaw, roll, follow in (
        ("Hips", -3.0, -7.0, -3.0, 0.13),
        ("Spine", -8, 1, 1, 0.12),
        ("Spine1", -10, 5, 2, 0.15),
        ("Spine2", -11, 10, 3.8, 0.21),
        ("Neck", -9, 3, 1.5, 0.12),
        ("Head", -3, 1, 0.9, 0.09),
    ):
        r = (
            spin("Z", yaw * sin(p - 0.51))
            @ spin("Y", roll * cos(p - 0.26))
            @ spin("X", pitch + 1.3 * sin(2 * p))
            @ rig(b)
        )
        setbone(b, r.slerp(original[b], follow))
    for side, sign in sides:
        k = (i + (0 if sign == 1 else period // 2)) % period
        thigh, knee, boot, toe = [side + x for x in ("UpLeg", "Leg", "Foot", "ToeBase")]
        y, z, pitch = arc(k)
        recovery = sin(max(0, k - 6) * tau / 60) ** 2
        foot = spin("Z", sign * (17 - 5 * recovery)) @ spin("X", pitch) @ rig(boot)
        goal = Vector((sign * (9.6 + 3.0 * recovery), y, z))
        ankle = goal - foot @ vec(toe)
        origin = point(thigh)
        v = ankle - origin
        d = v.length
        u = v.normalized()
        a, b = vec(knee).length, vec(boot).length
        assert d < a + b - 0.03, (i, k, "overreach", d, a + b)
        h = (a * a + d * d - b * b) / (2 * d)
        pole = Vector((sign * 0.115, 1, 0.06))
        mid = (
            origin + h * u + sqrt(a * a - h * h) * (pole - u * pole.dot(u)).normalized()
        )
        setbone(thigh, aim(thigh, knee, mid - origin))
        setbone(knee, aim(knee, boot, ankle - mid))
        setbone(boot, foot)
        setbone(
            toe,
            spin("Z", sign * 17)
            @ spin(
                "X",
                pitch + {4: 12, 5: 25, 6: 40, 7: 28, 8: 15, 9: 5}.get(k, 0)
                if k >= 4
                else 0,
            )
            @ rig(toe),
        )
        assert (loc[toe] - goal).length < 0.005
        shoulder, arm, elbow, hand = [
            side + x for x in ("Shoulder", "Arm", "ForeArm", "Hand")
        ]
        swing = sin(tau * (k - 4) / period)
        setbone(
            shoulder,
            (world["Spine2"] @ rig("Spine2").inverted() @ rig(shoulder)).slerp(
                original[shoulder], 0.59
            ),
        )
        # Fold the elbow on the forward drive. Recover wider outside the coat.
        aa = radians(-24 + 51 * swing)
        fa = radians(18 + 53 * sin(tau * (k - 5.2) / period))
        setbone(
            arm,
            aim(arm, elbow, Vector((sign * (0.26 - 0.08 * swing), sin(aa), -cos(aa)))),
        )
        setbone(
            elbow,
            aim(elbow, hand, Vector((-sign * (0.30 + 0.24 * swing), cos(fa), sin(fa)))),
        )
        setbone(hand, world[elbow] @ original[elbow].inverted() @ original[hand])
    frame = {}
    for b, par in order.items():
        if b not in world:
            setbone(b, world[par] @ original[par].inverted() @ original[b])
        r = world[par].inverted() @ world[b] if par else world[b]
        frame[b] = [
            *((local[b][:3]) if par else root),
            r.x,
            r.y,
            r.z,
            r.w,
            *local[b][7:10],
        ]
    return frame, loc


def bake():
    frames = [pose(i) for i in range(period)]
    frames.append(frames[0])
    tracks = {}
    for b in order:
        seq = []
        for f, _ in frames:
            v = f[b][:]
            if seq and q(seq[-1]).dot(q(v)) < 0:
                v[3:7] = [-x for x in v[3:7]]
            seq.append(v)
        tracks[b] = seq
    return tracks, frames


def short_stride():
    tracks, frames = bake()
    delta = max(
        (round(q(a).rotation_difference(q(b)).angle * 360 / tau, 2), name, i)
        for name, f in tracks.items()
        for i, (a, b) in enumerate(zip(f, f[1:]))
    )
    print("SPRINT_DELTA", delta)
    assert delta[0] < 21, delta
    for side, offset in (("Left", 0), ("Right", 18)):
        boot = [loc[side + "ToeBase"] for _, loc in frames[offset : offset + 7]]
        assert all(abs(p.z) < 0.01 for p in boot)
        assert all(abs(b.y - a.y + speed / Hz) < 0.01 for a, b in zip(boot, boot[1:]))
    return tracks
