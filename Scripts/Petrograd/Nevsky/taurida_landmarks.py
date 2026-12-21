"""Silhouettes and street fronts for the December 1917 Taurida package."""

from math import cos, sin, pi
from modules import Wall, Batch, PLASTER, STONE, GLASS, SLATE
from east_landmarks import turned
from isaac_landmarks import order, cross, dome
from north import portico
from north_plan import point, drawing_rings
from palace_forms import solid
from continuous import build_lot
from plan_geometry import edges
from liteiny import aligned
from znamenskaya import radial
from taurida_plan import LOTS, rings, gates


def append(dst, b):
    offset = len(dst.verts)
    dst.verts.extend(b.verts)
    dst.faces.extend(tuple(j + offset for j in f) for f in b.faces)
    dst.hulls.extend(b.hulls)
    dst.slots.extend(b.slots)
    dst.apertures += b.apertures


def body(key, roof, slab, loops, levels, spacing, style="plain", access=False):
    cfg = dict(LOTS[key], levels=levels, spacing=spacing, style=style)
    return build_lot(
        key,
        roof,
        slab,
        lots={key: cfg},
        rings=lambda _: loops,
        gates=gates if access else lambda _: [],
        detail=lambda *_: None,
    )


def colonnade(w, n, gap, z, h, depth, r):
    # Central pediment, sloping returns and the dentils beneath its lower cornice.
    half = (n - 1) * gap * 0.5 + 1.6 * r
    for i in range(n):
        order(w, (i - (n - 1) * 0.5) * gap, depth, z, h, r)
    for dz, thick, d, mat in [(0, 0.36, 0.91, STONE), (0.36, 1.05, 0.63, PLASTER), (1.41, 0.3, 1.1, STONE)]:
        w.block(-half - 0.24, half + 0.24, -0.36, depth + d, z + h + dz, z + h + dz + thick, mat)
    for i in range(2 * n - 1):
        x = (i - n + 1) * gap / 2
        w.block(x - 0.28, x + 0.28, depth + 0.62, depth + 0.88, z + h + 0.45, z + h + 1.35)
    w.pediment(0, z + h + 1.71, 2 * half + 0.42, half * 0.255, depth + 1.11)


def palace(roof, slab):
    # Split the wings and the low connectors at the measured inside corners.
    key = "FExtTPalace"
    a, hole = rings(key)
    b = Batch()
    parts = [
        ([a[13:30], hole], [5.9, 5.25], 3.64, True),
        ([a[60:] + a[:7]], [5.9, 5.25], 3.64, False),
        ([[a[i] for i in (12, 13, 29, 30)]], [7.38], 4.7, False),
        ([[a[i] for i in (6, 7, 59, 60)]], [7.38], 4.7, False),
        ([a[7:9] + a[12:13] + a[30:60]], [7.1, 6.1], 4.15, False),
    ]
    for loops, levels, spacing, access in parts:
        append(b, body(key, roof, slab, loops, levels, spacing, "plain", access))
    # Front looks north. Local +Y is the outward normal in reflected drawing metres.
    w = Wall(b, point(3558.5, 1207.5), point(3557.5, 1207.53))
    w.block(-12.9, 12.9, -0.15, 6.25, -0.13, 0.77, STONE, True)
    w.stairs(0, 26, 5, 0.154, 1.35)
    colonnade(w, 6, 4.35, 0.76, 10.96, 5.08, 0.77)
    for i, j in [(14, 17), (2, 5)]:
        d = Wall(b, point(*a[i]), point(*a[j]))
        portico(d, d.length * 0.5, 4, 3.54, 0.48, 9.3, 1.52, True)
    # Low spherical cap and glazed drum above the central hall.
    w = aligned(b, 3557.8, 1185.5)
    w.ring(0, 0, 13, 16.76, 16.9, 16.9, PLASTER, 48)
    drum(w, 0, 0, 16.7, 15.1, 7.15, 24, False)
    dome(w, 0, 0, 23.78, 15.21, 6.74, 24)
    w.ring(0, 0, 30.43, 30.86, 1.94, 1.8, SLATE, 32)
    return b


def institute(roof, slab):
    key = "FExtTInstitute"
    # Replace the footprint of the projecting portico with an open seven-bay arcade.
    r = rings(key)[0]
    b = body(key, roof, slab, [r[:5] + r[11:]], [4.4, 5.42, 4.8], 3.65)
    a, c = point(*r[4]), point(*r[11])
    w = Wall(b, tuple((x + y) / 2 for x, y in zip(a, c)), c)
    s = 4.23
    for i in range(-3, 4):
        w.opening(i * s, 3.16, 0.11, 3.92, 4.47, 1.58, through=True)
        for side in (-1, 1):
            t = i * s + side * 1.58
            w.block(
                min(t, i * s + side * s / 2), max(t, i * s + side * s / 2), -0.42, 8, 0, 4.47, STONE, True
            )
        d = Wall(b, w.at(i * s, 8, 0)[:2], w.at(i * s + 1, 8, 0)[:2])
        d.opening(0, 3.16, 0.11, 3.92, 4.47, 1.58, through=True)
        for j in range(12):

            def curve(u, y):
                return w.at(i * s + 1.58 * cos(pi * u / 12), y, 2.34 + 1.58 * sin(pi * u / 12))

            b.face([curve(j, 0), curve(j, 8), curve(j + 1, 8), curve(j + 1, 0)], STONE)
    w.block(-15.27, 15.27, -0.16, 8.35, 4.46, 4.9, STONE)
    w.block(-15.27, 15.27, -0.16, 8.35, -0.1, 0.12, STONE)
    colonnade(w, 8, s, 4.9, 9.78, 6.88, 0.715)
    # Shallow projecting end pavilions with contrasting belt courses.
    for i in (1, 13):
        f = Wall(b, point(*r[i]), point(*r[i + 1]))
        for z in (4.11, 9.61, 14.61):
            f.block(-0.49, f.length + 0.49, 0, 0.61, z, z + 0.26)
        for side in (0.8, 2.1, f.length - 2.1, f.length - 0.8):
            f.column(side, 4.4, 14.51, 0.45, 0.26, True)
        f.pediment(f.length * 0.5, 14.91, f.length * 0.94, 2.98, 0.65)
    return b


def drum(w, x, y, z, r, h, n, open_bays):
    w.ring(x, y, z - 0.3, z + 0.49, r * 1.078, r * 1.051, STONE, n * 2)
    if not open_bays:
        w.ring(x, y, z + 0.45, z + h - 0.32, r, r, PLASTER, n * 2)
    for i in range(n):
        d = radial(w, x, y, r + 0.036, i, n)
        a = r * sin(pi / n)
        d.column(-0.91 * a, z + 0.49, z + h - 0.33, min(0.42, 0.177 * a), 0.066)
        width = a * 1.23
        if open_bays:
            for t in (-1, 1):
                d.block(*sorted((a * t, 0.615 * a * t)), -0.92, 0.1, z + 0.41, z + h - 0.28, PLASTER)
            d.opening(0, width, z + 0.5, z + h - 1.09, z + h - 0.24, width / 2, through=True)
        else:
            d.panel(-0.60 * a, 0.60 * a, z + 1, z + h - 1.2, 0.085, GLASS)
            d.block(-0.064, 0.064, 0.055, 0.16, z + 0.96, z + h - 1.16)
            d.arcade_band(0, width, z + 0.95, z + h - 0.94, width * 0.36)
        if i % 2 == 0 and h > 8:
            d.pediment(0, z + h - 0.75, a * 1.4, 0.61, 0.41)
    w.ring(x, y, z + h - 0.47, z + h, r * 1.05, r * 1.11, STONE, n * 2)


def onion(w, x, y, z, r, h):
    profile = [
        (0, 0.66),
        (0.09, 0.9),
        (0.25, 1),
        (0.41, 0.94),
        (0.58, 0.68),
        (0.74, 0.33),
        (0.89, 0.115),
        (1, 0.072),
    ]
    turned(w, x, y, [(z + t * h, r * v) for t, v in profile], SLATE, 32)
    solid(w, x, y, z + h, r * 0.17, r * 0.17, r * 0.18, STONE)
    cross(w, x, y, z + h, r * 0.94)


def bell(w, x, y, z, scale):
    s = scale
    drum(w, x, y, z, 4.92 * s, 12 * s, 8, True)
    turned(
        w,
        x,
        y,
        [
            (z + t * s, r * s)
            for t, r in [(12, 5.48), (13, 5.32), (15.1, 4.74), (16.4, 3.48), (17.2, 2.6), (18, 2.6)]
        ],
        SLATE,
        24,
    )
    drum(w, x, y, z + 18 * s, 2.44 * s, 6.15 * s, 8, False)
    onion(w, x, y, z + 24.15 * s, 3.04 * s, 6.62 * s)


def cathedral(roof, slab):
    key = "FExtTCathedral"
    b = Batch()
    walls = drawing_rings(rings(key))[0]
    for i, (a, c) in enumerate(edges(walls)):
        f = Wall(b, a, c)
        width = f.length
        f.block(0, width, -0.52, 0, -0.17, 34.21, PLASTER, True)
        f.block(-0.14, width + 0.14, -0.27, 0.53, -0.17, 1.50, SLATE)
        for z, d, t in [
            (1.48, 0.76, 0.32),
            (9.05, 0.69, 0.34),
            (10.1, 0.92, 0.46),
            (29.98, 0.74, 0.56),
            (32.4, 1.14, 1.3),
            (33.7, 1.52, 0.62),
        ]:
            f.block(-0.33, width + 0.33, -0.11, d, z, z + t)
        if width < 2:
            continue
        bays = max(1, round(width / 6.12))
        dx = width / bays
        for j in range(bays):
            x = (j + 0.5) * dx
            for z, top, rad in [(2.25, 8.45, 1.17), (12.48, 24.52, 1.43)]:
                half = min(dx * 0.261, rad)
                f.panel(x - half, x + half, z, top, 0.048, GLASS)
                f.arcade_band(x, half * 2, z, top + 0.67, half * 0.7)
                f.block(x - 0.068, x + 0.068, 0.05, 0.22, z, top)
                f.block(x - half, x + half, 0.06, 0.22, top - 2.37, top - 2.24)
                f.block(x - half - 0.32, x + half + 0.32, 0.1, 0.76, z - 0.24, z + 0.02)
            f.pediment(x, 25.61, dx * 0.81, 1.02, 0.58)
            solid(f, x, 0.084, 28.32, min(1.0, dx * 0.21), 0.139, 1.25, GLASS)
            for sign in (-1, 1):
                u = x + sign * dx * 0.398
                order(f, u, 0.43, 10.56, 19.65, min(0.62, 0.085 * dx))
                f.block(u - 0.51, u + 0.51, 0, 1.17, 1.62, 9.0)
                f.block(u - 0.67, u + 0.67, -0.38, 1.14, 34.22, 35.18)
    roof(b, [walls], 34.18, 4, False)
    w = aligned(b, 4646, 1295.8, -0.028)
    # The four bell towers are distinct from the main drum. No unbuilt gate belfry.
    for x in (-19.4, 19.4):
        for y in (-18.1, 18.1):
            w.block(x - 5.7, x + 5.7, y - 5.7, y + 5.7, 33.91, 41, PLASTER)
            w.block(x - 6.1, x + 6.1, y - 6.1, y + 6.1, 40.5, 41.21)
            bell(w, x, y, 41.2, 1.0)
    w.ring(0, 0, 34, 41.23, 18.46, 17.92, PLASTER, 32)
    drum(w, 0, 0, 41, 15.9, 17.73, 16, False)
    dome(w, 0, 0, 58.61, 17.48, 16, 32)
    drum(w, 0, 0, 74.55, 4.05, 7.24, 10, False)
    onion(w, 0, 0, 81.79, 4, 8.15)
    for i in range(4):
        f = radial(w, 0, 0, 17.7, i, 4)
        f.pediment(0, 34.33, 24, 6.55, 8)
    door = Wall(b, point(4607.3, 1295.7), point(4607.3, 1294.7))
    door.block(-6, 6, -0.46, 1.11, 0, 1.56, STONE, True)
    door.stairs(0, 12.36, 9, 0.174, 1.14)
    door.panel(-1.85, 1.85, 1.39, 7.8, 0.22, GLASS)
    door.pediment(0, 9.11, 11.86, 2.72, 1.42)
    return b


def water_tower(roof, slab):
    b = Batch()
    w = aligned(b, 3565, 1386)
    w.ring(0, 0, -0.1, 2.13, 10.56, 10.5, SLATE, 8)
    w.ring(0, 0, 2.13, 38.16, 10.18, 10.18, PLASTER, 8)
    for i in range(8):
        d = radial(w, 0, 0, 9.43, i + 0.5, 8)
        d.block(-3.94, 3.94, -4, 0, -0.08, 36, STONE, True, False)
        for z in (2, 9, 16, 23, 30, 36.8):
            d.block(-4.2, 4.2, -0.33, 0.55, z, z + 0.48)
        for x in (-1.68, 1.68):
            d.column(x * 2.08, 0.1, 37.1, 0.31, 0.34, True)
            for j in range(4):
                z = 3.38 + 7 * j
                d.panel(x - 0.82, x + 0.82, z, z + 4.38, 0.11, GLASS)
                d.arcade_band(x, 1.64, z, z + 4.69, 0.75)
        solid(d, 0, 0.17, 34, 1.24, 0.15, 1.24, GLASS)
        for j in range(5):
            d.block(-3.8 + j * 1.6, -2.62 + j * 1.6, -0.11, 0.48, 37.8, 39)
    w.ring(0, 0, 38.12, 44, 10.5, 0.57, SLATE, 8)
    w.ring(0, 0, 43.98, 45, 0.58, 0.21, STONE)
    return b


def decoration(key, w, i, cfg):
    h = sum(cfg["levels"])
    x = w.length / 2
    if key == "FExtTGuards" and w.length > 36:
        for j in range(round(w.length / 8)):
            a = (j + 0.5) * w.length / round(w.length / 8)
            w.column(a, 4.29, h - 0.28, 0.46, 0.32, True)
        w.block(0, w.length, 0, 0.48, h, h + 0.48)
        if w.length > 67:
            w.pediment(x, h, 19.3, 3.13, 0.65)
    elif key in ("FExtTArakcheev", "FExtTHouse45") and w.length > 34:
        w.pediment(x, h, 14.6, 2.48, 0.49)
        for d in (-6, -3.6, 3.6, 6):
            w.column(x + d, 4.7, h - 0.16, 0.48, 0.56)
    elif key == "FExtTKikin" and i == 0:
        c = aligned(w.b, 4159, 1382)
        c.block(-10, 10, -8, 8, h - 0.13, h + 4.6, PLASTER)
        c.block(-10.22, 10.22, -8.4, 8.4, h + 4.59, h + 5.11)
        c.pediment(0, h + 5.12, 20, 3.13, 8.27)
        for x in range(-8, 9, 4):
            c.panel(x - 0.88, x + 0.88, h + 1.2, h + 3.89, 8.05, GLASS)
    elif key == "FExtTSorrow" and i == 0:
        c = aligned(w.b, 2605, 1282)
        drum(c, 0, 0, h, 6.09, 6, 12, False)
        dome(c, 0, 0, h + 6, 6.51, 5.94, 16)
        cross(c, 0, 0, h + 11.89, 2.31)
    elif key == "FExtTSign" and i == 11:
        c = aligned(w.b, 3842, 1103)
        for x in (-8, 0, 8):
            drum(c, x, 0, h, 3.4, 5, 8, False)
            onion(c, x, 0, h + 4.98, 3.88, 7 if x == 0 else 5.8)


def convent(b):
    for e, n in [(4552, 1364), (4723, 1366), (4555, 1220), (4725, 1220)]:
        w = aligned(b, e, n)
        w.block(-6, 6, -6, 6, 10.4, 15, PLASTER)
        bell(w, 0, 0, 15, 0.58)
    for sign in [-1, 1]:
        # Low iron screen facing the square, with an open axis to the west door.
        d = Wall(b, point(4496, 1295 + sign * 5.7), point(4496, 1295 + sign * 19))
        for i in range(3):
            x = d.length * i / 3
            d.block(x - 0.65, x + 0.65, -0.69, 0.69, 0, 5.43, PLASTER, True)
            d.block(x - 0.8, x + 0.8, -0.81, 0.81, 5.4, 5.78)
            solid(d, x, 0, 6.26, 0.5, 0.5, 0.61, STONE)
            d.block(x + 0.59, x + d.length / 3 - 0.54, -0.14, 0.14, 0.12, 0.43, SLATE)
            for j in range(1, 13):
                t = x + 0.62 + 0.24 * j
                d.block(t, t + 0.066, -0.04, 0.04, 0.3, 3.92, SLATE)
