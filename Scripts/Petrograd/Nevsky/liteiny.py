"""L. Additive geometry along Liteiny and the left bank of the Fontanka."""

from functools import lru_cache
from math import cos, sin, pi, dist, ceil
from modules import Wall, Batch, PLASTER, STONE, GLASS, SLATE, ROAD, RIVER
from continuous import build_lot
from continuous_landmarks import statue
from north import portico
from north_plan import strip, point, drawing_rings, divide, TILE
from north_surfaces import PAVING, quay
from isaac_landmarks import order, dome, cross
from palace_forms import rod, solid
from znamenskaya import radial, drum, recipe
from liteiny_plan import LOTS, COAST, WATER, ROADS, rings, gates, blocked, clusters, pads, pad, expected
from plan_geometry import edges


def aligned(b, e, n, skew=0):
    return Wall(b, point(e, n), point(e + 1, n + skew))


def belfry(w, h, r, spire):
    """Two diminishing arched stages, open upper lantern and a needle."""
    for j in range(2):
        next_h = h + r * (1.9 if j else 1.65)
        if not j:
            w.block(-r, r, -r, r, h - 0.3, next_h, PLASTER)
        for i in range(4):
            side = radial(w, 0, 0, r, i, 4)
            for s in (-1, 1):
                side.block(*sorted((s * 0.58 * r, s * r)), -0.41 * r, 0.05, h, next_h)
                side.column(s * r * 0.76, h + 0.14, next_h - 0.18, r * 0.081, 0.25)
            side.opening(0, 1.24 * r, h + 0.45, next_h - 0.22, next_h, arch=0.62 * r, through=bool(j))
            if not j:
                side.panel(-0.53 * r, 0.53 * r, h + 0.48, next_h - 0.8, 0.052, GLASS)
        if j:
            w.ring(0, 0, h + r * 0.7, h + r * 1.52, 0.46 * r, 0.14 * r, SLATE)
        w.block(-r - 0.39, r + 0.39, -r - 0.39, r + 0.39, next_h - 0.18, next_h + 0.39)
        h = next_h + 0.39
        r *= 0.79
    dome(w, 0, 0, h, r * 1.49, r * 1.29, 12)
    z = h + r * 1.26
    w.ring(0, 0, z, z + spire, 0.39 * r, 0.056, SLATE, 20)
    solid(w, 0, 0, z + spire, 0.33, 0.33, 0.33)
    cross(w, 0, 0, z + spire + 0.15, 1.89)


def cathedral(slab, roof):
    """The measured west projection is the colonnade. Do not close it with another wall."""
    b = Batch()
    r = rings("FExtLTransfiguration")[0]
    walls = drawing_rings([r[:18]])[0]
    for i, (p, q) in enumerate(edges(walls)):
        w = Wall(b, p, q)
        h = 17.05
        w.block(0, w.length, -0.41, 0, -0.17, h, PLASTER, True)
        w.block(0, w.length, -0.42, 0.19, 0, 1.04, SLATE)
        if w.length > 5:
            count = max(1, round(w.length / 5.4))
            for j in range(count):
                x = (j + 0.5) * w.length / count
                w.panel(x - 1.09, x + 1.09, 2.4, 10.96, 0.07, GLASS)
                w.block(x - 0.06, x + 0.06, 0.02, 0.17, 2.4, 11.02)
                w.block(x - 1.18, x + 1.18, 0.02, 0.19, 8.94, 9.1)
                w.block(x - 1.31, x + 1.31, 0.02, 0.28, 2.18, 2.43)
                w.pediment(x, 11.19, 3.21, 0.69, 0.31)
            w.cornice(h)
        if i == 17:
            portico(w, w.length / 2, 4, 4.35, 1.02, 13.61, 8.19, True)
            for j in range(6):
                w.block(
                    -0.15,
                    w.length + 0.15,
                    8.94 + j * 0.38,
                    9.33 + j * 0.38,
                    -0.1,
                    1.02 - 0.16 * j,
                    STONE,
                    True,
                )
        if i in (3, 13):
            for x in (1, 4.9, w.length - 4.9, w.length - 1):
                w.column(x, 1, 14.74, 0.61, 0.41)
            w.pediment(w.length / 2, 14.82, w.length, 2.31, 0.91)
    roof(b, [walls], 17.05, 2.2, False)
    v = aligned(b, 2248.6, 639.4, -0.031)
    # 41.5 m from grade to the cross. Four satellite drums.
    drum(v, 0, 0, 17, 8.51, 10.85, 16)
    for x in (-11.55, 11.55):
        for y in (-11.55, 11.55):
            drum(v, x, y, 17, 3.31, 6.17, 8)
    # Low fence of captured gun barrels and slack chains. Leave entries on all four axes.
    for j in range(64):
        if j % 16 in (0, 15):
            continue

        def at(t, z):
            a = 2 * pi * (j + t) / 64
            return 29 * cos(a), 20.9 * sin(a), z

        x, y, _ = at(0, 0)
        v.ring(x, y, 0.05, 0.31, 0.44, 0.44, STONE)
        v.ring(x, y, 0.3, 1.61, 0.14, 0.24, SLATE)
        v.ring(x, y, 1.61, 1.69, 0.27, 0.27, SLATE)
        if j % 16 == 14:
            continue
        for t in range(4):

            def link(s):
                return at(s, 1.41 - 0.37 * sin(pi * s))

            rod(v, link(t / 4), link((t + 1) / 4), 0.042, SLATE)
        edge = Wall(b, v.at(*at(0, 0))[:2], v.at(*at(1, 0))[:2])
        edge.block(0, edge.length, -0.12, 0.12, -0.1, 1.46, SLATE, True, False)
    return b


def courthouse(slab):
    # Fire damage in February 1917. Preserve an open shell on the former Arsenal site.
    b = Batch()
    loops = drawing_rings(rings("FExtLCourt"))
    slab(b, [loops[1][::-1]], -0.086, 0.009, SLATE, False)
    for j, r in enumerate(loops):
        for i, (p, q) in enumerate(edges(r)):
            w = Wall(b, p, q)
            n = round(w.length / 4.15) | 1
            for a in range(n):
                x = w.length * a / n
                length = w.length / n
                center = x + length / 2
                main = not j and i == 3 or j and i == 0
                gate = main and a == n // 2
                h = 15.28 - (1.14 if (a + 2 * i) % 12 < 2 else 0)
                w.block(x, x + length, -0.48, 0, 3.92 if gate else -0.12, h, PLASTER, True, False)
                for z, top in ((0, 5.4), (5.4, 10.54), (10.54, h)):
                    width = 3.55 if gate and not z else (1.84 if z else 2.37)
                    sill = z + (0 if gate and not z else 0.83)
                    w.panel(x, center - width / 2, z, top)
                    w.panel(center + width / 2, x + length, z, top)
                    w.panel(center - width / 2, center + width / 2, z, sill)
                    w.opening(
                        center, width, sill, top - 0.69, top, arch=0 if z else 0.94, through=True, door=True
                    )
                w.block(x, x + length, -0.26, 0.15, 5.23, 5.46, SLATE)
                if h > 15:
                    w.block(x, x + length, -0.35, 0.49, h - 0.2, h + 0.31)
                if a % 3 == 0:
                    w.block(x, x + 0.65, -0.48, 0.04, h, h + 0.3 + (a % 5) * 0.24, SLATE)
            if i == 3 and not j:
                for index in (-3, -2, -1, 1, 2, 3):
                    w.column(w.length / 2 + index * 4.05, 5.5, 15, 0.53, 0.52)
                w.pediment(w.length / 2, 15.48, 26, 3.35, 0.83)
    return b


def bay(w, x, z, h, width):
    """Faceted oriel with narrow returns, spandrel panels and a capped roof."""
    p = [(x - width / 2, 0.01), (x - width * 0.32, 1.41), (x + width * 0.32, 1.41), (x + width / 2, 0.01)]
    for a, c in zip(p, p[1:]):
        v = Wall(w.b, w.at(*a, 0)[:2], w.at(*c, 0)[:2])
        n = max(1, round((h - z) / 3.9))
        for i in range(n):
            low = z + (h - z) * i / n
            high = z + (h - z) * (i + 1) / n
            v.panel(0, v.length, low, high)
            v.panel(0.19, v.length - 0.19, low + 0.61, high - 0.6, 0.045, GLASS)
            v.block(-0.08, v.length + 0.08, -0.06, 0.22, low, low + 0.17)
            v.block(v.length / 2 - 0.04, v.length / 2 + 0.04, 0.04, 0.12, low + 0.58, high - 0.58)
    w.block(x - width / 2, x + width / 2, 0, 1.46, h, h + 0.21, SLATE)
    w.block(x - width / 2, x + width / 2, 0, 1.46, z - 0.19, z)


def detail(key, w, i, cfg):
    x = w.length / 2
    z = cfg["levels"][0]
    h = sum(cfg["levels"])
    b = w.b
    if key == "FExtLMuruzi":
        if i in (3, 10):
            # Paired lancets above the principal storey and alternating parapet caps.
            n = max(2, round(w.length / 4.32))
            for j in range(n):
                a = w.length * (j + 0.5) / n
                for d in (-1, 1):
                    w.column(a + 1.72 * d, z + 0.14, h - 0.51, 0.14, 0.35)
                    w.block(a + 1.72 * d - 0.28, a + 1.72 * d + 0.28, -0.35, 0.42, h, h + 1.21)
                for side in (-1, 1):
                    rod(w, (a + 1.64 * side, 0.51, h - 2.25), (a, 0.51, h - 0.38), 0.117)
                if j % 4 == 1:
                    bay(w, a, z + 0.5, h - 3.68, 3.81)
                    w.balcony(a, h - 3.67, 4.04, 1.47)
        if i == 5:
            for j in range(5):
                height = j * 4.26
                w.ring(x, -1.34, height, height + 4.25, 2.33, 2.33, PLASTER, 12)
                w.ring(x, -1.34, height + 4.11, height + 4.4, 2.54, 2.54, STONE, 12)
                for k in range(4):
                    v = radial(w, x, -1.34, 2.34, k + 2, 12)
                    v.panel(-0.41, 0.41, height + 0.83, height + 3.46, 0.036, GLASS)
            w.ring(x, -1.34, 21.3, h + 1.57, 2.34, 2.41, STONE, 12)
            dome(w, x, -1.34, h + 1.53, 2.69, 3.19, 12)
            w.ring(x, -1.34, h + 4.62, h + 6.57, 0.14, 0.025, SLATE)
    elif key == "FExtLOfficers":
        if i == 17:
            # Corner pavilion with a high, faceted tent and metal finial.
            a = 4.2
            w.block(a - 5, a + 5, -9.6, 0.47, h - 0.04, h + 3.61)
            w.ring(a, -4.43, h + 3.61, h + 4.31, 6.27, 5.9, STONE, 8)
            w.ring(a, -4.43, h + 4.3, h + 13.54, 5.9, 1.03, SLATE, 8)
            w.ring(a, -4.43, h + 13.54, h + 15.03, 1.03, 0.82, STONE, 8)
            w.ring(a, -4.43, h + 15, h + 19.2, 0.82, 0.03, SLATE, 8)
        if i in (9, 17):
            for j in range(round(w.length / 9)):
                a = (j + 0.5) * w.length / round(w.length / 9)
                w.pediment(a, h - 0.31, 6.43, 2.62, 0.76)
                w.balcony(a, z, 6.1, 1.13)
                for k in (-1, 1):
                    w.column(a + k * 3.13, z + 0.25, h - 0.22, 0.39, 0.45)
    elif key == "FExtLYusupova" and i == 0:
        w.balcony(x, z, 10.32, 2.43)
        for j in (-3, -2, -1, 1, 2, 3):
            a = x + j * 3.25
            w.column(a, z + 0.07, h - 0.52, 0.46, 0.54)
            if abs(j) == 1:
                order(w, a, 1.93, 0.18, z - 0.29, 0.38)
            w.block(a - 0.64, a + 0.64, -0.39, 0.69, h, h + 1.16)
            solid(w, a, 0.1, h + 1.41, 0.34, 0.34, 0.51, STONE)
        w.pediment(x, h, 12.76, 2.45, 0.89)
        for a in (4.11, w.length - 4.11):
            bay(w, a, z, h - 0.82, 4.77)
    elif key == "FExtLHospital" and i == 13:
        portico(w, x, 8, 3.28, 0.53, 10.41, 4.09, True)
        w.stairs(x, 25, 4, 0.136, 1.46)
        w.block(x - 1.21, x + 1.21, 21.4, 23.79, -0.08, 0.38, STONE, True)
        w.block(x - 0.82, x + 0.82, 21.8, 23.41, 0.38, 3.07, SLATE, True)
        statue(w, x, 22.63, 3.08, 1.08)
        for j in range(-9, 10):
            if abs(j) < 2:
                continue
            a = x + j * 5.26
            w.block(a - 0.31, a + 0.31, 35.81, 36.57, -0.09, 2.76, STONE, True)
            if j in (-2, 9):
                continue
            w.block(a, a + 5.26, 36, 36.3, 0.06, 2.21, SLATE, True, False)
            for b0 in (0.36, 2.12):
                w.block(a, a + 5.26, 36.04, 36.18, b0, b0 + 0.11, SLATE)
            for k in range(1, 17):
                t = a + k * 0.309
                w.block(t, t + 0.044, 36.08, 36.16, 0.27, 2.44, SLATE)
    elif key == "FExtLArsenal" and i in (7, 8):
        for j in range(round(w.length / 12)):
            a = w.length * (j + 0.5) / round(w.length / 12)
            w.column(a - 4.79, 0.16, h - 0.14, 0.54, 0.42, True)
            w.column(a + 4.79, 0.16, h - 0.14, 0.54, 0.42, True)
        if i == 8:
            w.pediment(x, h, 31.2, 3.64, 0.8)
            for j in (-3, -2, -1, 1, 2, 3):
                w.column(x + j * 4.3, 0.23, h - 0.23, 0.56, 0.81)
    elif key == "FExtLAppanages" and i == 1:
        portico(w, x, 6, 3.64, z, h - z - 1.42, 1.49, True)
    elif key in ("FExtLMarble", "FExtLNaryshkin") and i == (9 if key == "FExtLMarble" else 5):
        for j in (-1, 1):
            w.column(x + j * 4.65, z, h - 0.44, 0.47, 0.44)
            w.column(x + j * 5.65, z, h - 0.44, 0.47, 0.44)
        w.balcony(x, z, 11.67, 1.22)
        w.pediment(x, h, 13.13, 2.21, 0.72)
    elif key in ("FExtLPel", "FExtLSheremetev") and i == (0 if key == "FExtLPel" else 1):
        for j in (-1, 1):
            a = x + j * x * 0.63
            bay(w, a, z, h - 0.75, 5.3)
            w.pediment(a, h, 6.25, 2.06, 1.53)
        w.balcony(x, z, 10.85, 1.25)
    elif key == "FExtLSergius" and i == 1:
        portico(w, x, 4, 3.79, 0.45, 10.31, 2.82, True)
        drum(aligned(b, 2087, 1058), 0, 0, 11.75, 6.8, 6.23, 12)
        belfry(aligned(b, 2065, 1058), 11.74, 3.86, 8.88)
    elif key == "FExtLSimeon" and i == 1:
        drum(aligned(b, 1882, 145), 0, 0, 11.54, 7.23, 9.61, 12)
        belfry(aligned(b, 1858, 142, 0.104), 11.57, 3.8, 12.61)
        w.pediment(x, 10.52, 6.77, 2.55, 0.59)
    elif key == "FExtLAnnenkirche" and i == 3:
        portico(w, x, 4, 2.81, 0.47, 10.73, 2.16, True)
        v = aligned(b, 2224, 850)
        v.ring(0, 0, 12.18, 14.63, 9.24, 9.24, PLASTER, 24)
        dome(v, 0, 0, 14.54, 9.61, 3.54, 16)
        for j in range(9):
            a = j * pi / 8
            order(v, 10.5 * cos(a), -10.5 * sin(a), 0.21, 11.9, 0.45)
        u = aligned(b, 2224, 805)
        u.ring(0, 0, 12.27, 17.35, 3.43, 3.43, PLASTER, 16)
        dome(u, 0, 0, 17.3, 3.64, 3.25, 12)
        cross(u, 0, 0, 20.59, 1.94)


@lru_cache(None)
def party(key):
    return [i for i in range(len(rings(key)[0])) if blocked(key, i)]


def parcel(key, roof, slab):
    if key == "FExtLCourt":
        return courthouse(slab)
    if key == "FExtLTransfiguration":
        return cathedral(slab, roof)
    return build_lot(key, roof, slab, lots=LOTS, rings=rings, gates=gates, detail=detail, party=party(key))


def block(keys, roof, slab):
    result = Batch()
    for k in keys:
        b = parcel(k, roof, slab)
        offset = len(result.verts)
        result.verts.extend(b.verts)
        result.faces.extend(tuple(j + offset for j in f) for f in b.faces)
        result.hulls.extend(b.hulls)
        result.slots.extend(b.slots)
        result.apertures += b.apertures
    return result


def terrain(slab, openings=None):
    batches = {}
    for cell, polys in pads().items():
        b = batches[cell] = Batch()
        for poly in polys:
            slab(b, drawing_rings(poly), -0.485, -0.035, ROAD, True)

    def cell(x, y):
        ij = (x // 2, y // 2)
        return batches[ij] if ij in batches else batches[min(batches, key=lambda k: dist(k, ij))]

    for (x, y), a, b in divide(COAST):
        for u, v in (openings(a, b) if openings else [(a, b)]):
            quay(Wall(cell(x, y), point(*u), point(*v)))

    # West streets use existing support. Keep the surface, curb and rail cuts in register.
    def ribbon(line, width, d, z, mat):
        outline = strip(line, width, d)
        for i, (a, b) in enumerate(zip(line, line[1:])):
            n = ceil(dist(a, b) / 48)

            def interp(p, q, t):
                return tuple(x + (y - x) * t / n for x, y in zip(p, q))

            for j in range(n):
                e, north = interp(a, b, j + 0.5)
                corners = [interp(outline[i], outline[i + 1], t) for t in (j, j + 1)]
                corners += [interp(outline[-i - 1], outline[-i - 2], t) for t in (j + 1, j)]
                cell(int(e // TILE), int(north // TILE)).face([(*point(*v), z) for v in corners], mat)

    for i, (_, line, width) in enumerate(ROADS):
        z = 0.036 + i * 0.0017
        ribbon(line, width, 0, z, PAVING)
        for side in (-1, 1):
            ribbon(line, 0.19, side * (width / 2 + 0.1), z + 0.001, PLASTER)
    for offset in (-2.32, -0.8, 0.8, 2.32):
        ribbon([(1991, -513), *ROADS[0][1]], 0.096, offset, 0.092, SLATE)
    return batches


def generate(stage, export, roof, slab, xyz, cache):
    assert stage == "L"
    out = {}
    revision = recipe(parcel, block, detail, belfry, bay, aligned, drum, radial)
    for key, keys in clusters().items():
        origin = point(*rings(keys[0])[0][0])
        inputs = [(k, LOTS[k], gates(k), party(k)) for k in keys]
        code = (
            recipe(courthouse)
            if key == "FExtLCourt"
            else (revision, recipe(cathedral)) if key == "FExtLTransfiguration" else revision
        )
        out[key] = cache.asset(key, (code, inputs), lambda: export(key, block(keys, roof, slab), origin))
    for (x, y), b in terrain(slab).items():
        key = pad(x, y)
        out[key] = cache.wrap(export)(key, b, point((2 * x + 1) * TILE, (2 * y + 1) * TILE))
    river = Batch()
    slab(river, drawing_rings([WATER]), -3.58, -3.50, RIVER, False)
    key = "FStreetExtLNeva"
    out[key] = cache.wrap(export)(key, river, point(2040, 1460))
    assert set(out) == expected()
    return out
