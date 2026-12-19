"""Pairwise OSM outer footprints, ground seam and sector coverage."""

from itertools import combinations
from palace import parcels
from palace_data import load, survey, drawing
from plan_geometry import cross, inside, edges

if not __debug__:
    raise RuntimeError("Assertions required")
d = survey()
outlines = {k: d[k][0] for k in load("palace.json")}
old = {
    f["id"]: [drawing(x) for x in f["geometry"]["coordinates"][0][:-1]]
    for f in load("modern.geojson")["features"]
    if f["id"].startswith("NEV-")
    and f["geometry"]["type"] == "Polygon"
    and f["id"] not in ("NEV-14", "NEV-bridge")
}


def cuts(r, s):
    return [
        (a, c)
        for a, b in edges(r)
        for c, e in edges(s)
        if cross(a, b, c) * cross(a, b, e) < -1.0e-7 and cross(c, e, a) * cross(c, e, b) < -1.0e-7
    ]


def overlaps(r, s):
    return cuts(r, s) or [p for p in r if inside(p, s)] + [p for p in s if inside(p, r)]


pairs = list(combinations(outlines.items(), 2)) + [(a, b) for a in outlines.items() for b in old.items()]
bad = []
for (i, r), (j, s) in pairs:
    f = overlaps(r, s)
    if f:
        bad.append((i, j, len(f), f[0]))
print("Footprints", len(pairs), bad)
ground = parcels(d)
print("Ground", cuts(ground, ground)[:3])
assert not bad and not cuts(ground, ground)
# Check both ground constructors at the shared north and west edges.
from street import landscape
from plan import read_features

data = read_features(load("modern.geojson"))


def ring(k):
    return [drawing(p) for p in data[k]["geometry"]["coordinates"][0][:-1]]


collected = []


def record(batch, rings, bottom, top, material, collision):
    if collision and top == 0:
        collected.append(rings[0])


landscape(ring("moika"), ring("NEV-bridge"), record)
west = collected[0]
assert all(p in ground for p in (west[0], west[1], west[-1]))
assert not cuts(west, ground)
assert not any(inside(p, ground) for p in west)
outside = [
    (k, p) for k, r in outlines.items() for p in r if not inside(p, ground) and not inside(p, west)
]
assert not outside, outside[:3]
assert len(outlines) == 17 and len(old) == 15
assert len(d["PWinter"]) == 7
print("OK shared ground edges, coverage and winter courtyards")
