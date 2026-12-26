"""Palace sector in the common Nevsky coordinate frame."""

from math import dist, sin, cos, pi
from palace_data import load, survey, drawing
from modules import Wall, Batch, PLASTER, STONE, GLASS, SLATE, ROAD, RIVER
from plan_geometry import edges, inside
from palace_forms import house, arch, column, solid, rod
from east_landmarks import axis, turned
from instances import repeat_mesh


def parcels(d):
    moika = next(o for o in load("modern.geojson")["features"] if o["id"] == "moika")["geometry"][
        "coordinates"
    ][0]
    _, south = drawing(moika[0])
    east, north = drawing(moika[19])
    bank = d["Neva"]
    c = d["Canal"][0]
    i = bank.index(c[2])
    j = bank.index(c[0])
    bank = bank[:i] + c[2:] + [c[0]] + bank[j + 1 :]
    return bank + [
        (405, -680),
        (east, north),
        (-52, north),
        (-52, south),
        (-5, south),
        (-12, 430),
        (-600, 430),
        (-607, 207),
    ]


def rail(w, high=False):
    L = w.length
    height = 2.4 if high else 1.07
    w.block(0, L, -0.18, 0.18, -0.07, 0.27, STONE, True)
    w.block(0, L, -0.17, 0.17, 0.27, height, STONE, True, False)
    w.block(0, L, -0.087, 0.087, height - 0.1, height, SLATE)
    n = max(1, int(L / (0.39 if high else 0.73)))
    for i in range(n):
        x = i * L / n
        w.block(x - 0.034, x + 0.034, -0.04, 0.04, 0.27, height, SLATE)
        if i % 10 == 0:
            w.block(x - 0.128, x + 0.128, -0.18, 0.18, 0, height + 0.19)


def quay(d, slab, palace_bridge=False):
    b = Batch()
    r = parcels(d)
    slab(b, [r[::-1]], -0.48, 0, ROAD, True)
    bank = d["Neva"]
    slab(b, [bank + [(-64, -984), (-704, -743), (-819, -60)]], -3.81, -3.69, RIVER, False)
    c = d["Canal"][0]
    slab(b, [c], -3.81, -3.69, RIVER, False)
    for index, (a, p) in enumerate(zip(bank, bank[1:])):
        if 108.2 <= a[0] < 115.41:
            continue
        w = Wall(b, a, p)
        if palace_bridge and 41 <= index < 53:
            # Only the parapet across the 1916 bridge mouth is open.
            w.block(-0.02,w.length+0.02,-0.26,0.23,-4,0,PLASTER,True)
            continue
        w.block(-0.02, w.length + 0.02, -0.26, 0.23, -4, 1.04, PLASTER, True)
        w.block(0, w.length, -0.33, 0.3, 1.02, 1.16)
    for start, end, cut in [(c[2], c[7], (160, 184)), (c[0], c[8], (156, 180))]:
        w = Wall(b, start, end)
        w.block(0, w.length, -0.11, 0.12, -4, 0.04, PLASTER, True)
        for l, h in [(15, cut[0]), (cut[1], w.length)]:
            rail(Wall(b, w.at(l, 0, 0)[:2], w.at(h, 0, 0)[:2]))
    for key, pairs in [("Bridge", [(3, 6), (2, 9)]), ("First", [(1, 8), (3, 6)])]:
        ring = d[key][0]
        slab(b, [ring], -0.56, 0.094, STONE, True)
        for a, p in pairs:
            w = Wall(b, ring[a], ring[p])
            rail(w)
            for i in range(20):

                def z(t):
                    return -0.65 - 3 * (2 * t - 1) ** 2

                t = i / 20
                v = (i + 1) / 20
                w.block(t * w.length, v * w.length, -0.4, 0.4, min(z(t), z(v)), 0.09)
    # Elevated Hermitage gallery spanning the canal.
    g = d["Passage"][0]
    slab(b, [g], 9.2, 17.4, PLASTER, False)
    for a, p in [(0, 4), (5, 10)]:
        w = Wall(b, g[a], g[p])
        for i in range(7):
            x = (i + 0.5) * w.length / 7
            w.panel(x - 0.82, x + 0.82, 10.33, 15.2, 0.26, GLASS)
            w.block(x - 0.93, x + 0.93, 0.2, 0.39, 10.08, 10.34)
        w.block(0, w.length, -0.3, 0.68, 16.91, 17.45)
        for i in range(32):
            t = (i + 0.5) / 32
            w.block(
                i * w.length / 32, (i + 1) * w.length / 32, -0.4, 0.49, 9.17 - 7 * (t * 2 - 1) ** 2, 9.23
            )
    slab(b, d["Square"], -0.12, 0.025, PLASTER, False)
    return b


def centre(r):
    return tuple(sum(s) / len(s) for s in zip(*r))


def planting(d, slab, *, separate_fence=False):
    b = Batch()
    for key in ["Garden", "Fence"]:
        slab(b, d[key], -0.18, 0.06, SLATE, False)
    for i, (a, p) in enumerate(edges(d["Fence"][0])):
        if not separate_fence and dist(a, p) > 0.72 and i not in (2, 3, 14, 52, 54, 67):
            rail(Wall(b, a, p), True)
    paths = []
    for k, line in d.items():
        if not k.startswith("Path"):
            continue
        for a, p in zip(line, line[1:]):
            if dist(a, p) < 0.15:
                continue
            w = Wall(b, a, p)
            z = 0.085 + 0.00024 * (len(paths) % 121)
            w.plane(
                [
                    (-0.32, -1.62, z),
                    (w.length + 0.32, -1.62, z),
                    (w.length + 0.32, 1.62, z),
                    (-0.32, 1.62, z),
                ],
                PLASTER,
            )
            paths.append(w)
    for k in ["Fountain", "Pool"]:
        q = d[k][0]
        x, y = centre(q)
        w = axis(b, x, y)
        r = sum(dist((x, y), p) for p in q) / len(q)
        w.ring(0, 0, 0, 0.54, r, r, STONE, 48)
        w.ring(0, 0, 0.54, 0.59, r - 0.32, r - 0.32, RIVER, 48)
        turned(w, 0, 0, [(0.58, 2.1), (1.2, 1.8), (1.51, 0.7), (2.1, 0.42), (2.34, 1.33)], STONE)
        for j in range(20):
            a = 2 * pi * j / 20
            f = Wall(b, (x, y), (x + cos(a), y + sin(a)))
            f.block(r - 0.35, r + 0.07, -0.16 * r, 0.16 * r, 0, 0.76, STONE, True)
    # Local positions only. Never plant on paths, the fountain or the view axis.
    instances = []
    for j in range(46):
        for i in range(51):
            x = -572 + i * 11.37 + 1.53 * sin(j * 77 + i * 31)
            y = -94 + j * 11.37 + 1.22 * sin(i * 26 + j * 41)
            if not inside((x, y), d["Garden"][0]):
                continue
            if (
                abs(y - 28) < 10
                or (x > -177 and abs((y - 82) - 0.83 * (x + 139)) < 9)
                or dist((x, y), centre(d["Fountain"][0])) < 19
            ):
                continue
            if any(
                -3.9 < w.c * (x - w.x) + w.s * (y - w.y) < w.length + 3.9
                and abs(-w.s * (x - w.x) + w.c * (y - w.y)) < 4
                for w in paths
            ):
                continue
            instances.append((x, y, 0, (i * 133 + j * 15) % 360, 0.76 + 0.18 * sin(14 * i + j)))
    tree = Batch()
    w = axis(tree, 0, 0)
    w.ring(0, 0, 0, 5.7, 0.32, 0.2, SLATE, 9)
    w.block(-0.29, 0.29, -0.29, 0.29, 0, 5.25, SLATE, True, False)
    solid(w, 0, 0, 8.8, 4.2, 3.8, 5.56, PLASTER, 9)
    for s in (-1, 1):
        rod(w, (0, 0, 3.4), (s * 2, 0.68, 6.6), 0.17)
        solid(w, s * 2, 0.68, 7.36, 2.66, 2.62, 3.57, PLASTER, 7)
    return b, tree, instances


def generate(export, roof, slab, xyz):
    d = survey()
    out = {}
    for k, c in load("palace.json").items():
        model = arch(d) if k == "PArch" else column(d) if k == "PAlexander" else house(k, c, d[k], slab)
        out[k] = export(k, model, d[k][0][0])
    out["PQuay"] = export("PQuay", quay(d, slab), (0, -202))
    garden, tree, positions = planting(d, slab)
    out["PGarden"] = export("PGarden", garden, (-244, 75))
    out["PTrees"] = repeat_mesh(export, xyz, "PTrees", tree, positions)
    return out
