"""Street life. Share loaded winter rigs and their gait curves, never duplicate skeletal assets."""

import re

sys.path.insert(0, str(repo / "Scripts/PalaceArt/Gates"))
from clearances import footprint
from collections import defaultdict, Counter

grid = defaultdict(list)
routes = read(repo / "Scripts/PalaceArt/Gates/circuits.json")


def cell(z):
    return math.floor(z.real / 300), math.floor(z.imag / 300)


def reserve(z, half=0, local=1):
    a, b = cell(z)
    r = 2 if half else 1
    for i in range(-r, r + 1):
        for j in range(-r, r + 1):
            grid[a + i, b + j].append((z, half, local))


for name, path in routes.items():
    half = 253 if name in ("Victoria", "Dray") else 190
    for index, (pos, local) in enumerate(footprint(path, half)):
        if index % 3 == 0:
            reserve(pos, half, local)
for n, a in actors.items():
    if n.startswith("IFStreet_P"):
        for p in a.get_editor_property("pavement"):
            reserve(complex(p.x, p.y))
nw = read(src / "survey.json")
doors = [complex(*d["ue_cm"][:2]) for d in nw["entries"].values()]
front = {
    f["address"]: tuple(
        complex((x + 71.31259813) * 100, (y - 188.65448139) * 100)
        for x, y in [f["start"], f["end"]]
    )
    for f in nw["fronts"]
    if not f["index"]
}
front.update(
    Hotel=(complex(-37130, -39295), complex(-43243, -39360)),
    Angle=(complex(-30173, -39170), complex(-36950, -39290)),
    Embassy=(complex(-47355, -48477), complex(-43670, -51316)),
    Lion=(complex(-16000, -41390), complex(-24620, -41370)),
)
# Address, existing casting number, start/end fraction, lateral distance cm, pace, stop, phase.
lanes = [
    ("05", 21, 0.08, 0.91, 158, 138, 3, 7),
    ("05", 16, 0.36, 0.78, 275, 107, 6, 2),
    ("04", 10, 0.49, 0.93, 169, 116, 7, 9),
    ("06", 15, 0.88, 0.12, 171, 143, 3, 12),
    ("06", 6, 0.21, 0.77, 293, 93, 7, 2),
    ("07-09", 11, 0.12, 0.87, 175, 101, 6, 17),
    ("04", 18, 0.06, 0.44, 178, 86, 8, 6),
    ("08", 9, 0.14, 0.83, 154, 112, 6, 9),
    ("10", 17, 0.83, 0.14, 203, 123, 5, 4),
    ("12", 22, 0.13, 0.86, 190, 126, 5, 7),
    ("11", 3, 0.13, 0.85, 163, 148, 4, 10),
    ("11", 19, 0.68, 0.32, 285, 88, 7, 8),
    ("13", 5, 0.83, 0.14, 181, 137, 3, 20),
    ("16", 14, 0.18, 0.88, 167, 119, 4, 9),
    ("15", 2, 0.08, 0.86, 183, 94, 5, 3),
    ("15", 7, 0.88, 0.48, 294, 131, 5, 12),
    ("18", 0, 0.14, 0.75, 155, 128, 3, 7),
    ("18", 1, 0.14, 0.75, 272, 129, 3, 7.2),
    ("Hotel", 17, 0.13, 0.89, 240, 110, 5, 13),
    ("Hotel", 16, 0.78, 0.28, 364, 130, 4, 3),
    ("Hotel", 5, 0.49, 0.12, 505, 148, 3, 2),
    ("Angle", 9, 0.84, 0.21, 219, 94, 7, 6),
    ("Angle", 21, 0.14, 0.95, 366, 132, 5, 2),
    ("Embassy", 22, 0.14, 0.88, 388, 122, 5, 12),
    ("Embassy", 3, 0.79, 0.21, 518, 143, 3, 4),
    ("Lion", 11, 0.27, 0.68, 222, 101, 6, 3),
]
u.SystemLibrary.execute_console_command(world, "Editor.AsyncAssetCompilationFinishAll")
ignore = [
    a
    for a in allactors
    if isinstance(a, u.StreetPedestrian)
    or a.get_actor_label().startswith(("IFCarriage_", "NT17_"))
]


def sample(x, y):
    h = u.SystemLibrary.line_trace_single(
        world,
        V(x, y, 60),
        V(x, y, -45),
        u.TraceTypeQuery.ECC_VISIBILITY,
        False,
        ignore,
        u.DrawDebugTrace.NONE,
        False,
    )
    if not h:
        return
    raw = h.export_text()
    m = re.search(r"ImpactPoint=\(X=[^,]+,Y=[^,]+,Z=([-+.\d]+)", raw)
    return round(float(m[1]), 2) if m else 0


reasons = Counter()


def fail(why):
    reasons[why] += 1


def test(a, b):
    count = math.ceil(abs(b - a) / 36)
    points = []
    for i in range(count + 1):
        pos = a + (b - a) * i / count
        if any(abs(pos - d) < 117 for d in doors):
            return fail("door")
        for other, half, local in grid[cell(pos)]:
            if half:
                w = (pos - other) * local
                if (
                    math.hypot(max(0, abs(w.real) - half), max(0, abs(w.imag) - 81))
                    < 92
                ):
                    return fail("coach")
            elif abs(pos - other) < 101:
                return fail("lane")
        x, y = round(pos.real, 2), round(pos.imag, 2)
        z = sample(x, y)
        if z is None or not -8 < z < 30 or points and abs(points[-1][2] - z) > 8:
            return fail(("ground", z))
        center = V(x, y, z + 97)
        old = V(*points[-1][:2], points[-1][2] + 97) if points else center
        contact = u.SystemLibrary.capsule_trace_single(
            world,
            old,
            center,
            41,
            90,
            u.TraceTypeQuery.ECC_VISIBILITY,
            False,
            ignore,
            u.DrawDebugTrace.NONE,
            False,
        )
        if contact:
            return fail(str(contact.export_text()).split("PersistentLevel.")[-1][:48])
        points.append([x, y, z])
    return points


ready = {}


def plan_lane(i, lane):
    address, model, t0, t1, width, pace, pause, delay = lane
    reasons.clear()
    a, b = front[address]
    normal = (b - a) * 1j / abs(b - a)
    for shrink in [0, 0.14, 0.25]:
        for shift in [0, 32, -32, 61, -61, 115, -115, 158, -158]:
            if width + shift < 132 or address in nw["survey"] and width + shift > 356:
                continue
            base = a + normal * (width + shift)
            path = test(
                base + (b - a) * (t0 + (t1 - t0) * shrink),
                base + (b - a) * (t1 - (t1 - t0) * shrink),
            )
            if path:
                for x, y, z in path:
                    reserve(complex(x, y))
                ready[f"AV17_Citizen{i:02}"] = dict(
                    model=f"IFStreet_P{model:02}",
                    address=address,
                    points=path,
                    pace=pace,
                    dwell=pause,
                    start_seconds=delay,
                    look_yaw=90 if t0 < t1 else -90,
                )
                break
        else:
            continue
        break
    if f"AV17_Citizen{i:02}" not in ready:
        print("AV17: discarded", address, reasons.most_common(4))


# Reserve the established routes first and choose an unobstructed shopfront for the last walker.
for index, lane in enumerate(lanes):
    if index != 6:
        plan_lane(index, lane)
for candidate in (
    lanes[6],
    ("08", 18, 0.79, 0.16, 287, 86, 8, 6),
    ("10", 18, 0.14, 0.8, 324, 86, 8, 6),
    ("12", 18, 0.7, 0.2, 305, 86, 8, 6),
):
    plan_lane(6, candidate)
    if "AV17_Citizen06" in ready:
        break


# The bank-side outer lane failed the in-game pawn sweep. Prefer the storefront at No. 4.
# Keep the measured soles on the pavement and the capsule inside the 166 cm rig.
# Choose a clear point on this same path. Do not straighten or move the route.
def shop_approaches(row):
    points = row["points"]
    distance = 0.0
    options = []
    previous = points[0]
    for i, point in enumerate(points):
        distance += math.dist(previous, point)
        previous = point
        if not 3 <= i < len(points) - 3:
            continue
        x, y, z = point
        center = V(x, y, z + 82.5)
        score = 0
        for dx, dy in [(100, 0), (-100, 0), (0, 100), (0, -100)]:
            hit = u.SystemLibrary.capsule_trace_single_by_profile(
                world,
                V(x + dx, y + dy, z + 82.5),
                center,
                35.0,
                80.0,
                "Pawn",
                False,
                ignore,
                u.DrawDebugTrace.NONE,
                False,
            )
            if not hit:
                score += 1
        options.append((score, -abs(i - 26), distance / row["pace"]))
    free, _, phase = max(options)
    print("AV17: shop clear approaches", free, "phase", phase)
    assert free >= 2
    row["start_seconds"] = round(phase, 4)
    row["half_height"] = 82.5


shop_approaches(ready["AV17_Citizen06"])

dump("walks", ready)
print(
    "AV17: walks",
    len(ready),
    sum(len(q["points"]) for q in ready.values()),
    "skipped",
    [i for i in range(len(lanes)) if f"AV17_Citizen{i:02}" not in ready],
)
