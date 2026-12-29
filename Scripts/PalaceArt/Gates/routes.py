"""Loaded by scene.py with the relevant World Partition actors pinned."""

lanes = json.loads((src / "lanes.json").read_text())
assert len(lanes) == 24
doors = [
    v["ue_cm"][-1][:2]
    for k, v in d["seams"]["routes"].items()
    if k.startswith(("BankNevsky", "Society", "Guard"))
]
exec((src / "passage.py").read_text(), globals())
parcels = json.loads((repo / "Docs/Historical/FullCity/CI17.json").read_text())["parcels"]
# Several legacy collision meshes are hollow behind the wall plane.
# Don't accept a sweep inside a neighbouring building even when it hits pavement.
fronts = {
    key: rings
    for key, rings in parcels.items()
    if key not in ("Square", "Passage", "Pool")
    and any(-96 < a < 450 and -135 < b < 480 for a, b in rings[0])
}


def ring_contains(ring, x, y):
    return (
        sum(
            (b > y) != (d > y) and x < (c - a) * (y - b) / (d - b) + a
            for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1])
        )
        % 2
    )


masks = [
    (
        k,
        min(x for x, y in a[0]),
        max(x for x, y in a[0]),
        min(y for x, y in a[0]),
        max(y for x, y in a[0]),
        a,
    )
    for k, a in fronts.items()
]


def building(x, y):
    east = y / 100 + 188.65448
    north = x / 100 - 71.31259813
    for key, x0, x1, y0, y1, rings in masks:
        if (
            x0 < east < x1
            and y0 < north < y1
            and ring_contains(rings[0], east, north)
            and not any(ring_contains(r, east, north) for r in rings[1:])
        ):
            return key


visits = {}
path_report = {}
failed = {}


def try_lane(points, dx, dy):
    path = []
    for a, b in zip(points, points[1:] + points[-1:]):
        n = max(1, math.ceil(math.dist(a, b) / 38))
        for t in range(n if a != b else 1):
            x = round(a[0] + (b[0] - a[0]) * t / n + dx, 2)
            y = round(a[1] + (b[1] - a[1]) * t / n + dy, 2)
            cell = (int(x // 110), int(y // 110))
            if any(math.hypot(x - v[0], y - v[1]) < 93 for v in visits.get(cell, ())):
                return "other lane"
            if any(math.dist((x, y), door) < 102 for door in doors):
                return "door"
            if building(x, y):
                return "inside parcel"
            h = trace(x, y, 60, -45)
            if not h:
                return "unsupported"
            z, what = hit_info(h)
            if z > 35 or z < -16 or what.startswith(("IFStreet_", "NG17_")):
                return what
            if path and abs(path[-1][2] - z) > 9:
                return "kerb"
            center = [x, y, z + 97]
            prev = [*path[-1][:2], path[-1][2] + 97] if path else center
            collision = sweep(prev, center, 41)
            if collision:
                return "blocked " + hit_info(collision)[1]
            path.append([x, y, z])
    return path


def reserve(path):
    for x, y, z in path:
        for i in range(-1, 2):
            for j in range(-1, 2):
                visits.setdefault((int(x // 110) + i, int(y // 110) + j), []).append((x, y))


def plan(index):
    role, height, pace, dwell, start, yaw, base = lanes[index]
    # Choose the closest clear line, keep both endpoints on the same pavement.
    delta = [a - b for a, b in zip(base[-1], base[0])]
    angle = math.atan2(delta[1], delta[0])
    errors = {}
    for shrink in [0, 0.08, 0.19, 0.3]:
        points = [p[:] for p in base]
        if len(points) > 1:
            for j in (0, -1):
                for k in (0, 1):
                    points[j][k] += (1 if j == 0 else -1) * delta[k] * shrink
        for shift in (0, 35, -35, 70, -70, 108, -108, 152, -152, 204, -204, 274, -274):
            path = try_lane(points, -math.sin(angle) * shift, math.cos(angle) * shift)
            if isinstance(path, list):
                reserve(path)
                path_report[index] = dict(
                    role=role,
                    shift=shift,
                    trim=shrink,
                    points=path,
                    length=round(sum(math.dist(p, q) for p, q in zip(path, path[1:])), 1),
                )
                return
            errors[path] = errors.get(path, 0) + 1
        if len(base) == 1:
            break
    failed[index] = errors


for i in [20, 23, 0, 1, 2, 17, 9, 3, 11, 19, 4, 22, 12, 13, 6, 15, 16, 7, 10, 5, 21, 8, 14, 18]:
    plan(i)
# Additional surveyed sections on the same side of the road if the rounded kerb is too narrow.
for i, choices in {
    3: [[[3820, -12850], [3310, -10500]], [[12540, -15050], [15030, -14950]]],
    12: [[[5510, -17370], [6890, -17120]], [[8860, -16420], [11600, -15810]]],
    14: [[[3450, -18420], [3890, -20230]], [[5230, -16300], [4820, -14400]]],
    18: [
        [[5850, -16910], [7000, -16640]],
        [[8450, -16540], [11150, -15960]],
        [[3190, -16100], [2650, -13950]],
    ],
}.items():
    for alternative in choices:
        if i not in failed:
            break
        del failed[i]
        lanes[i][-1] = alternative
        plan(i)
dump("lanes", dict(ready=path_report, errors=failed))
print("GATES_LANES", len(path_report), failed)
if mode in ("crowd", "verifycrowd"):
    assert not failed, failed
    exec((src / "cast.py").read_text(), globals())
