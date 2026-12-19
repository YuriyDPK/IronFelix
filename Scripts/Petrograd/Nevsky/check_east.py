"""Audit the fronts after chord substitutions, the two sectors' seam and the instanced solids."""

import math
from itertools import combinations
from east_data import load, survey
from check_geometry import cross, inside, edges
from architecture import structure
from plan import drawing, read_features
from east_landmarks import cathedral, market

from east_street import terrain
from street import landscape
from modules import Wall, Batch

if not __debug__:
    raise RuntimeError("Enable assertions to validate the sector.")

data = survey()
cfg = load("east.json")
outlines = {}


def check(k, c):
    def remember(b, r, h, rise, m):
        outlines[k] = r[0]

    if c["type"] in ("perin", "arcade", "cathedral"):
        outlines[k] = data[k][0]
    else:
        structure(k, c, data[k], remember)


for k, c in cfg.items():
    check(k, c)
assert len(outlines) == 32
# The modern portico alone understates the reconstructed market footprint.
wall = Wall(Batch(), *data["Portico"][0][1:3])
outlines["ERows"] = [
    wall.at(x, y, 0)[:2] for x, y in [(0, -53), (wall.length, -53), (wall.length, 21), (0, 21)]
]
for (i, r), (j, s) in combinations(outlines.items(), 2):
    intersections = [
        (a, b, c, d)
        for a, b in edges(r)
        for c, d in edges(s)
        if cross(a, b, c) * cross(a, b, d) < -1.0e-7 and cross(c, d, a) * cross(c, d, b) < -1.0e-7
    ]
    inner = [p for p in r if inside(p, s)] + [p for p in s if inside(p, r)]
    assert not intersections and not inner, (i, j, intersections, inner)
for k, r in outlines.items():
    crossing = [
        1
        for a, b in edges(r)
        for c, d in edges(r)
        if cross(a, b, c) * cross(a, b, d) < -1.0e-7 and cross(c, d, a) * cross(c, d, b) < -1.0e-7
    ]
    assert not crossing, k
for k, fun, n in [("Kazan", cathedral, 96), ("Gallery", market, 177)]:
    _, _, inst = fun(data, lambda *a: None)
    print(k, len(inst), "min spacing", min(math.dist(p[:2], q[:2]) for p, q in combinations(inst, 2)))
    assert len(inst) == n
print("addresses", len(cfg))
# The existing substrate ends at east u=470. Sidewalks begin only across the river.
old = read_features(load("modern.geojson"))
west = [drawing(p) for p in old["moika"]["geometry"]["coordinates"][0]][1:19]
# Exercise both actual substrate constructors and compare seam heights and extents.
surfaces = []


def collect(batch, rings, bottom, top, material, collision):
    if collision and top == 0:
        surfaces.append((rings[0], bottom, top))


def old_ring(name):
    return [drawing(p) for p in old[name]["geometry"]["coordinates"][0][:-1]]


landscape(old_ring("moika"), old_ring("NEV-bridge"), collect)
terrain(data, collect)
assert len(surfaces) == 4
(_, before, low, _) = surfaces
assert before[1:] == low[1:]
a, b = before[0], low[0]
assert max(x for x, y in a) == 470 == min(x for x, y in b)
assert b[0][1] < a[-1][1] < a[0][1] < b[-1][1]
assert max(x for x, y in west) < min(x for k, v in outlines.items() for x, y in v)
for key in ("E17", "E19", "E25", "E30"):
    assert cfg[key]["passage"] and len(data[key]) > 1
print("OK 496 outline pairs, four passage profiles, abutting shores")
