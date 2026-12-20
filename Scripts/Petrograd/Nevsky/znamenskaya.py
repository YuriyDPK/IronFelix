"""One WP asset per parcel. Individual public facades and the square share survey coordinates."""

from collections import defaultdict
from math import cos, sin, pi, dist
from hashlib import sha256
from inspect import getsource
from modules import Wall, Batch, PLASTER, STONE, GLASS, SLATE, ROAD
from north_surfaces import PAVING
from north_plan import point, strip, drawing_rings, tiles, TILE
from north import portico
from continuous import build_lot, raised
from continuous_landmarks import horse, statue
from isaac_landmarks import dome, cross, order
from palace_forms import rod, solid
from znamenskaya_plan import LOTS, MONUMENT, CHURCH, LAND, SQUARE, RAIL_LOOP, ROADS, rings, gates, blocked


def clock(w, x, z):
    # Recessed circular dial with raised hour strokes and hands.
    for r, d, m in [(1.99, 0.074, STONE), (1.78, 0.09, SLATE), (1.63, 0.105, PLASTER)]:
        w.plane([(x + r * cos(j * pi / 24), d, z + r * sin(j * pi / 24)) for j in reversed(range(48))], m)
    for i in range(12):

        def at(r):
            return (x + r * sin(i * pi / 6), 0.15, z + r * cos(i * pi / 6))

        rod(w, at(1.23), at(1.55), 0.059, SLATE)
    rod(w, (x, 0.18, z), (x - 0.78, 0.18, z + 0.54), 0.091, GLASS)
    rod(w, (x, 0.21, z), (x + 1.12, 0.21, z + 0.68), 0.065, GLASS)


def tower(w, x, h):
    y = -5.3
    for z, b, t, r, m in [
        (h - 0.5, -0.4, 2.1, 5.34, PLASTER),
        (h, 2.1, 8.35, 4.87, STONE),
        (h, 8.35, 15.2, 4.19, PLASTER),
        (h, 15.2, 15.95, 4.92, STONE),
    ]:
        w.block(x - r, x + r, y - r, y + r, z + b, z + t, m)
    for b, r in [(1.8, 5.74), (7.98, 5.32), (8.44, 5.18), (14.6, 4.76), (15.78, 5.04)]:
        w.block(x - r, x + r, y - r, y + r, h + b, h + b + 0.35, STONE)
    for j in range(4):

        def p(u, v):
            return w.at(
                x + u * cos(j * pi / 2) - v * sin(j * pi / 2),
                y + v * cos(j * pi / 2) + u * sin(j * pi / 2),
                0,
            )[:2]

        side = Wall(w.b, p(-4.19, 4.19), p(4.19, 4.19))
        clock(side, 4.19, h + 11.59)
        for k in (-1, 1):
            for d in (2.92, 3.83):
                side.column(4.19 + k * d, h + 8.77, h + 14.64, 0.225, 0.21)
        for i in (-1, 0, 1):
            c = 4.19 + i * 2.39
            side.panel(c - 0.69, c + 0.69, h + 3, h + 7, 0.704, GLASS)
            side.block(c - 0.06, c + 0.06, 0.69, 0.8, h + 3, h + 7)
            side.pediment(c, h + 7, 1.9, 0.45, 0.86)
    for r, a, b in [(4.87, 16.06, 17.92), (1.1, 17.92, 18.55), (0.39, 18.55, 24.5)]:
        w.ring(x, y, h + a, h + b, r, r * 0.18, SLATE, 16)
    solid(w, x, y, h + 24.5, 0.28, 0.28, 0.33)


def station(w, i, h):
    mid = w.length / 2
    if i == 18:
        tower(w, mid, h)
        for z, dh, r in [(0.29, 6.83, 0.41), (7.74, 6.42, 0.34)]:
            for j in range(-6, 7):
                x = mid + j * 4.29
                order(w, x, 1.01, z, dh, r)
                if j % 3 == 0:
                    order(w, x + 1.21, 1.01, z, dh, r)
            w.block(mid - 27, mid + 28, -0.04, 1.83, z + dh, z + dh + 0.39)
        for j in range(-11, 12):
            x = mid + 2.35 * j
            w.block(x - 0.19, x + 0.19, -0.37, 0.66, h, h + 1.24)
        w.block(mid - 26.8, mid + 26.8, -0.4, 0.74, h + 1.18, h + 1.41)
        # Glazed entrance marquee, iron fascia and supports.
        w.block(mid - 10.4, mid + 10.4, 0, 4.6, 4.91, 5.07, SLATE)
        for k in (-3, -2, -1, 1, 2, 3):
            x = mid + k * 3.24
            w.column(x, 0.04, 4.94, 0.104, 4.4)
            w.block(x - 0.11, x + 0.11, 4.29, 4.51, 0, 4.91, SLATE, True, False)
            rod(w, (x, 4.4, 3.47), (x, 2.81, 4.96), 0.08, SLATE)
    elif i in (14, 15, 16, 20, 21, 22):
        n = round(w.length / 4.28)
        for j in range(n):
            x = (j + 0.5) * w.length / n
            w.opening(x, w.length / n - 0.48, 0.55, 6.78, 7.01, arch=1.77, through=True)
            w.column(x - w.length / (2 * n), 0.25, 7.11, 0.34, 0.45, True)
        w.block(-0.15, w.length + 0.15, -0.15, 0.84, 7, 7.39)
    elif i in (3, 9):
        # Long platform roofs on the yard side. Existing passages stay open.
        for j in range(19):
            x = (j + 0.5) * w.length / 19
            w.column(x, 0.01, 5.26, 0.14, 4.65)
            rod(w, (x, 4.65, 4.1), (x, 7, 5.61), 0.086, SLATE)
        w.plane([(0, 0, 6.12), (w.length, 0, 6.12), (w.length, 7.4, 5.3), (0, 7.4, 5.3)], SLATE)
        w.block(0, w.length, 7.27, 7.43, 5.03, 5.33, SLATE)


def detail(key, w, i, cfg):
    h = sum(cfg["levels"])
    mid = w.length / 2
    if key == "FExtZStation":
        station(w, i, h)
    elif key == "FExtZHotel":
        if i in (4, 6):
            w.block(0.13, w.length - 0.13, -9.6, 0.64, h - 0.18, h + 2.9)
            w.ring(mid, -4.95, h + 2.7, h + 4.3, 5.16, 5.16, PLASTER, 32)
            dome(w, mid, -4.95, h + 4.29, 5.46, 5.78 if i == 4 else 4.12, 16)
            w.ring(mid, -4.95, h + 8.26, h + 12.72, 0.42, 0.047, SLATE)
            for x in (1, mid, w.length - 1):
                w.column(x, 5.59, h, 0.46, 0.88)
        if i == 5:
            for x in (mid - 34, mid, mid + 34):
                portico(w, x, 4, 3.12, 5.34, h - 6.94, 1.18, False)
                w.balcony(x, 10.45, 7.27, 1.63)
                w.pediment(x, h + 0.62, 12.4, 2.35, 1.95)
            for j in range(-12, 13):
                x = mid + j * 3.68
                w.block(x - 0.21, x + 0.21, -0.35, 0.32, h, h + 1.11)
            w.block(0, w.length, -0.41, 0.4, h + 1.09, h + 1.27)
    elif key == "FExtZYusupova" and i in (15, 17, 19):
        for j in (-1, 1):
            for x in (mid + 6.6 * j, mid + 7.61 * j):
                w.column(x, 4.83, h - 0.37, 0.32, 0.5)
            if i == 17:
                statue(w, mid + j * 4.1, 0, h + 0.25, 0.81)
        w.balcony(mid, 5.12, 9.25, 1.26)
        w.pediment(mid, h, 16.25, 2.62 if i == 17 else 1.31, 0.86)
    elif key == "FExtZ70" and i == 2:
        for j in (-2, -1, 1, 2):
            w.column(mid + j * 2.65, cfg["levels"][0], h - 0.42, 0.36, 0.56)
        w.pediment(mid, h, 13.4, 2.23, 0.96)
    elif key == "FExtZ88" and i == 57:
        for x in (10, mid, w.length - 10):
            w.balcony(x, cfg["levels"][0], 7.36, 1.27)
            w.block(x - 4, x + 4, -0.78, 0.31, h - 0.23, h + 1.17)
        raised(w, mid, 46, h, 7.2, dict(cfg, spacing=4.3))
    elif (key, i) in [
        ("FExtZ74", 4),
        ("FExtZ47", 2),
        ("FExtZ78", 7),
        ("FExtZ49", 3),
        ("FExtZ83", 2),
        ("FExtZ116", 0),
    ]:
        # Distinct corner treatments at Liteyny and Ligovskaya.
        x = w.length - 4.6 if key in ("FExtZ74", "FExtZ49") else 4.6
        for z in [sum(cfg["levels"][:j]) for j in range(1, len(cfg["levels"]))]:
            w.balcony(x, z, 6.35, 1.09)
        if key in ("FExtZ74", "FExtZ83"):
            w.block(x - 4.26, x + 4.26, -8.25, 0.4, h - 0.1, h + 1.54)
            dome(w, x, -3.96, h + 1.49, 4.36, 4.62, 14)
            w.ring(x, -3.96, h + 6.04, h + 8.52, 0.21, 0.03, SLATE)
        else:
            w.pediment(x, h, 8.73, 2.21, 0.68)
            w.block(x - 4.6, x + 4.6, -0.13, 0.77, h - 0.21, h + 0.14)


def radial(w, x, y, r, i, n):
    a = 2 * pi * i / n

    def p(t):
        return w.at(x + r * cos(a) + t * sin(a), y + r * sin(a) - t * cos(a), 0)[:2]

    return Wall(w.b, p(0), p(1))


def drum(w, x, y, z, r, h, n, belfry=False):
    for k in (0, h - 0.6):
        w.ring(x, y, z + k, z + k + 0.62, 1.06 * r, 1.065 * r, STONE, n * 3)
    if not belfry:
        w.ring(x, y, z + 0.59, z + h - 0.58, r, r, PLASTER, n * 3)
    for j in range(n):
        v = radial(w, x, y, r + 0.026, j, n)
        a = pi * r / n
        v.column(-a * 0.92, z + 0.61, z + h - 0.58, a * 0.137, -0.06)
        if belfry:
            v.block(-a, -0.74 * a, -0.55, 0.09, z + 0.58, z + h - 0.6)
            v.opening(0, 1.56 * a, z + 0.7, z + h - 0.7, z + h - 0.46, arch=0.81 * a, through=True)
        else:
            v.panel(-0.48 * a, 0.48 * a, z + 1, z + h - 1.11, 0.04, GLASS)
            v.block(-0.055, 0.055, 0.04, 0.12, z + 0.96, z + h - 1.08)
            v.arcade_band(0, 1.06 * a, z + 1, z + h - 1, 0.54 * a)
    if belfry:
        w.ring(x, y, z + h * 0.42, z + h * 0.78, 1.19, 0.47, SLATE, 24)
        w.ring(x, y, z + h * 0.77, z + h, 0.19, 0.19, SLATE)
    height = r * 1.04
    dome(w, x, y, z + h, r * 1.09, height, n)
    t = z + h + height
    w.ring(x, y, t - 0.08, t + 1.06, 0.21 * r, 0.13 * r, SLATE, 24)
    solid(w, x, y, t + 1.33, 0.39, 0.39, 0.4)
    cross(w, x, y, t + 1.62, 3.17 if n > 8 else 1.93)


def axis(p, batch):
    return Wall(batch, point(*p), point(p[0] + 1, p[1] - 0.25))


def church():
    b = Batch()
    w = axis(CHURCH, b)
    w.block(-15, 15, -14.5, 14.5, -0.19, 16.1, PLASTER, True)
    w.block(-15.53, 15.53, -15, 15, -0.2, 1.6, SLATE, True)
    w.block(-15.64, 15.64, -15.32, 15.32, 15.85, 16.6)
    w.block(-15.23, 15.23, -14.81, 14.81, 16.59, 17.45, SLATE)
    for j in range(4):
        side = radial(w, 0, 0, 14.5 if j % 2 else 15, j, 4)
        for x in (-12.63, -9.25, 9.25, 12.63):
            side.panel(x - 0.84, x + 0.84, 3.41, 9.45, 0.08, GLASS)
            side.arcade_band(x, 1.92, 3.41, 9.63, 0.98)
            side.block(x - 0.071, x + 0.071, 0.08, 0.2, 3.4, 9.46)
            side.column(x - 1.44, 1.65, 14.93, 0.32, 0.21, True)
            side.panel(x - 0.8, x + 0.8, 11.43, 13.8, 0.12, GLASS)
        if j == 0:
            w.ring(14, 0, 0.01, 13.3, 6.81, 6.81, PLASTER, 32)
            w.ring(14, 0, 13.3, 16.29, 7.13, 1.21, SLATE, 32)
            w.block(14, 20, -4.43, 4.43, -0.1, 13, STONE, True, False)
            for i in range(-3, 4):
                v = radial(w, 14, 0, 6.82, i, 16)
                v.panel(-0.74, 0.74, 3.6, 10.27, 0.04, GLASS)
                v.arcade_band(0, 1.62, 3.44, 10.42, 0.76)
            continue
        portico(side, 0, 6, 2.69, 1.57, 12.72, 3.39, True)
        for step in range(9):
            side.block(
                -7.93, 7.93, 4.21 + step * 0.38, 4.6 + step * 0.38, -0.11, 1.55 - step * 0.166, STONE, True
            )
        for x in (-5.34, 0, 5.34):
            side.panel(x - 1.14, x + 1.14, 1.49, 6.07, 0.04, GLASS)
            side.pediment(x, 6.18, 3.44, 0.78, 0.26)
            side.arcade_band(x, 2.33, 8, 12.31, 1.12)
            side.panel(x - 1, x + 1, 8.25, 11.46, 0.06, GLASS)
    drum(w, 0, 0, 17.3, 7.49, 9.21, 16)
    for x in (-10.58, 10.58):
        for y in (-10.26, 10.26):
            drum(w, x, y, 17.33, 3.33, 5.68, 8, x < 0 and y > 0)
    return b


def monument():
    b = Batch()
    w = axis(MONUMENT, b)
    z = 0
    for i, (r, t) in enumerate(
        [(4.33, 0.29), (3.95, 0.58), (3.64, 0.84), (2.93, 1.22), (2.74, 4.29), (2.92, 4.53)]
    ):
        w.block(-r, r, -r * 0.62, r * 0.62, z, t, SLATE if i == 4 else STONE, True)
        z = t
    horse(w, 0, 0, z, 2.03, pi / 2)
    solid(w, 0.22, 0, z + 4.02, 0.71, 0.83, 1.12)
    solid(w, 0.13, 0, z + 5.33, 0.41, 0.42, 0.48)
    w.ring(0.09, 0, z + 5.59, z + 5.91, 0.54, 0.42, SLATE, 20)
    for s in (-1, 1):
        rod(w, (0.19, s * 0.53, z + 3.51), (-0.21, s * 0.84, z + 2.14), 0.25, SLATE)
        rod(w, (0.1, s * 0.63, z + 4.47), (-0.98, s * 0.48, z + 3.77), 0.2, SLATE)
    for i in range(4):
        v = radial(w, 0, 0, 6 if i % 2 == 0 else 4, i, 4)
        a = 4 if i % 2 == 0 else 6
        v.block(-a, a, -0.09, 0.09, 0.04, 0.87, SLATE, True, False)
        for j in range(-a, a):
            v.ring(j, 0, 0.01, 0.95, 0.055, 0.05, SLATE)
        v.block(-a, a, -0.064, 0.064, 0.82, 0.91, SLATE)
    return b


def ground():
    cells = defaultdict(list)
    for (x, y), tile in tiles([LAND]):
        cells[x // 2, y // 2].append(tile)
    return cells


def pad(x, y):
    return f"FPadExtZ{x}_{y}".replace("-", "N")


def expected():
    return set(LOTS) | {"FExtZChurch", "FExtZMonument"} | {pad(*cell) for cell in ground()}


def terrain(slab):
    batches = defaultdict(Batch)
    for cell, polys in ground().items():
        for poly in polys:
            slab(batches[cell], drawing_rings(poly), -0.485, -0.035, ROAD, True)
    slab(batches[10, -3], drawing_rings([SQUARE]), -0.027, 0.044, PAVING, False)

    # Mitred stone kerbs and embedded track. Share cuts across pad boundaries.
    def ribbon(line, width, offset, z, mat):
        outline = strip(line, width, offset)
        for i, (a, b) in enumerate(zip(line, line[1:])):
            n = 1 + int(dist(a, b) / 48)

            def interp(p, q, t):
                return tuple(x + (y - x) * t / n for x, y in zip(p, q))

            for j in range(n):
                e, north = interp(a, b, j + 0.5)
                cell = int(e // (TILE * 2)), int(north // (TILE * 2))
                # West approach laps the previously accepted bridgehead.
                if cell not in batches:
                    cell = min(batches, key=lambda xy: dist(cell, xy))
                ends = [interp(outline[i], outline[i + 1], t) for t in (j, j + 1)]
                ends += [interp(outline[-i - 1], outline[-i - 2], t) for t in (j + 1, j)]
                batches[cell].face([(*point(*v), z) for v in ends], mat)

    for i, (_, line, width) in enumerate(ROADS):
        z = 0.054 + i * 0.0018
        ribbon(line, width, 0, z, PAVING)
        if i < 15:
            for side in (-1, 1):
                ribbon(line, 0.21, side * (width / 2 + 0.1), z + 0.001, PLASTER)
    for line in (ROADS[0][1], ROADS[1][1]):
        for d in (-2.32, -0.8, 0.8, 2.32):
            ribbon(line, 0.097, d, 0.087, SLATE)
    for d in (-0.76, 0.76):
        ribbon(RAIL_LOOP, 0.097, d, 0.089, SLATE)
    return batches


def recipe(*builders):
    """Keep local changes to a landmark out of unrelated FBX signatures."""
    return sha256("\n".join(getsource(fn) for fn in builders).encode()).hexdigest()


def generate(stage, export, roof, slab, xyz, cache):
    assert stage == "Z"
    out = {}
    facade_recipe = recipe(detail)
    station_recipe = recipe(detail, station, clock)
    for key, cfg in LOTS.items():
        party = [i for i in range(len(rings(key)[0])) if blocked(key, i)]

        def parcel():
            batch = build_lot(
                key, roof, slab, lots=LOTS, rings=rings, gates=gates, detail=detail, party=party
            )
            return export(key, batch, point(*rings(key)[0][0]))

        revision = station_recipe if key == "FExtZStation" else facade_recipe
        out[key] = cache.asset(key, (revision, cfg, gates(key), party), parcel)
    for key, p, fn in [("FExtZChurch", CHURCH, church), ("FExtZMonument", MONUMENT, monument)]:
        revision = recipe(fn, axis, radial, drum) if fn == church else recipe(fn, axis, radial)
        out[key] = cache.asset(key, (revision, p), lambda: export(key, fn(), point(*p)))
    for (x, y), batch in terrain(slab).items():
        key = pad(x, y)
        out[key] = cache.wrap(export)(key, batch, point((2 * x + 1) * TILE, (2 * y + 1) * TILE))
    assert set(out) == expected()
    return out
