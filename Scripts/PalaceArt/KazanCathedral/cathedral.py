"""Cross-shaped exterior. Genuine reveals; the leaves are independent removable meshes."""

from math import cos, sin, pi
from kit import P, S, O, Z, I, G, Wall, Batch, place, turned, module

BASE = 1.2
HEAD = 14.54


def frame(batch, x=0, y=0, ang=0):
    return Wall(batch, (x, y), (x + cos(ang), y + sin(ang)))


site = frame(Batch())


def part(key, x=0, y=0, z=0, angle=0):
    w = module(key)
    place(key, site, x, y, z, rot=angle)
    return w


def bands(w, left, right, d=0):
    for a, b, off, mat in [
        (14.54, 14.82, 0.22, O),
        (14.82, 15.04, 0.31, S),
        (15.04, 15.27, 0.4, S),
        (15.27, 15.39, 0.53, O),
        (15.39, 16.56, 0.36, P),
        (16.56, 16.73, 0.51, S),
        (16.73, 17.1, 0.78, O),
        (17.10, 17.24, 0.91, S),
        (17.24, 17.47, 1.04, O),
        (17.47, 17.55, 1.07, "Frost"),
        (17.55, 18.05, 0.46, S),
        (18.05, 20.91, 0.13, P),
        (20.91, 21.13, 0.3, O),
        (21.13, 21.38, 0.55, S),
        (21.38, 21.47, 0.56, Z),
    ]:
        w.block(left, right, d - 0.65, d + off, a, b, mat)
    for i in range(round((right - left) / 0.58)):
        x = left + (i + 0.5) * (right - left) / round((right - left) / 0.58)
        w.block(x - 0.14, x + 0.14, d + 0.28, d + 0.72, 16.46, 16.76, S)


def trim(w, x, width, b, t, offset=0):
    for i, depth in enumerate((0.11, 0.19, 0.145, 0.27)):
        r = width / 2 + i * 0.079
        for s in (-1, 1):
            w.block(
                x + s * r - 0.045,
                x + s * r + 0.045,
                offset - 0.08,
                offset + depth,
                b - 0.09,
                t + i * 0.084 + 0.08,
                S if i % 2 else O,
            )
        w.block(
            x - r - 0.04,
            x + r + 0.04,
            offset - 0.04,
            offset + depth,
            t + i * 0.084,
            t + i * 0.084 + 0.09,
            O,
        )
    w.block(
        x - width * 0.5 - 0.43,
        x + width * 0.5 + 0.43,
        offset - 0.08,
        offset + 0.38,
        t + 0.32,
        t + 0.49,
        S,
    )
    w.block(
        x - width * 0.5 - 0.37,
        x + width * 0.5 + 0.37,
        offset - 0.05,
        offset + 0.31,
        b - 0.21,
        b,
        S,
    )


def window(name, width, height, rows):
    w = module(name)
    w.block(-width / 2, width / 2, -0.12, -0.055, 0, height, "Glazing")
    for i in range(5):
        x = width * (i / 4 - 0.5)
        r = 0.06 if i % 2 == 0 else 0.023
        w.block(x - r, x + r, -0.06, 0.02, 0, height, "Frame")
    for j in range(rows + 1):
        z = height * j / rows
        w.block(-width / 2, width / 2, -0.05, 0.033, z - 0.028, z + 0.028, "Frame")


def side(w, width, num, apse=False):
    l = -width / 2
    r = width / 2
    w.block(l, r, -0.84, 0.22, -0.25, 1.27, G, True)
    w.block(l, r, -0.8, 0.14, 1.27, 2.4, "Watermark")
    w.block(l, r, -0.86, 0, 2.4, 4.14, P)
    w.block(l, r, -0.86, 0, 10.48, 14.54, P)
    w.block(l, r, -0.88, 0, 14.54, 21.46, P)
    w.block(l, r, -0.82, -0.15, 1.27, 14.6, P, True, False)
    for z, d, h in [
        (1.26, 0.22, 0.11),
        (2.36, 0.21, 0.17),
        (3.85, 0.32, 0.14),
        (11.3, 0.24, 0.14),
        (14.34, 0.32, 0.2),
    ]:
        w.block(l, r, -0.02, d, z, z + h, S)
    bands(w, l, r)
    step = width / num
    for j in range(num):
        x = l + (j + 0.5) * step
        h = 1.04
        for side in (-1, 1):
            w.block(
                x + min(side * h, side * step / 2),
                x + max(side * h, side * step / 2),
                -0.86,
                0,
                4.14,
                10.48,
                P,
            )
        place("TallWindow", w, x, -0.3, 4.14)
        trim(w, x, 2 * h, 4.14, 10.48)
        w.block(x - 1.09, x + 1.09, -0.03, 0.06, 11.91, 13.83, "Watermark")
        w.block(x - 0.98, x + 0.98, 0.06, 0.12, 12, 13.74, S)
        if apse:
            place("Procession", w, x, 0.17, 18.23)
        else:
            place("Wreath", w, x, 0.17, 12.92)
        px = x - step / 2
        for z0, z1, a, b, m in [
            (1.22, 1.64, 0.72, 0.53, G),
            (1.64, 1.83, 0.64, 0.49, O),
            (1.83, 13.05, 0.5, 0.34, O),
            (13.05, 13.82, 0.56, 0.45, O),
            (13.82, 14.2, 0.69, 0.55, S),
            (14.2, 14.54, 0.79, 0.62, O),
        ]:
            w.block(px - a, px + a, -0.16, b, z0, z1, m)
        place("Palmette", w, px, 0.47, 13.45)
        if not apse:
            w.block(
                x - step * 0.46, x + step * 0.46, 0.13, 0.22, 18.42, 20.45, "Watermark"
            )
            w.block(x - step * 0.42, x + step * 0.42, 0.22, 0.29, 18.56, 20.31, O)


def end(w, kind):
    west = kind == "West"
    axes = (
        [-12, -8, -4, 0, 4, 8, 12]
        if kind != "South"
        else [-13, -9.9, -6.7, -3.45, 0, 3.45, 6.7, 9.9, 13]
    )
    left = -15
    w.block(-15, 15, -0.92, 0.25, -0.25, BASE, G, True)
    w.block(-15, 15, -0.92, 0.02, 10.06, 14.54, P)
    w.block(-15, 15, -0.92, 0.01, 14.54, 21.4, P)
    bands(w, -15, 15)
    for i, x in enumerate(axes):
        door = i % 2 == 1 if kind != "South" else i % 2 == 0
        half = 1.56 if x == 0 else 1.04 if door else 1.23
        w.block(left, x - half, -0.91, 0, BASE, 10.06, P, True)
        left = x + half
        if door:
            w.block(x - half, x + half, -0.88, 0, 6.89, 10.06, P)
            place(
                "Paradise" if kind == "North" and not x else "Leaf",
                w,
                x,
                -0.28,
                BASE,
                (1 if not x else 2.08 / 3.12, 1, 1),
            )
            trim(w, x, half * 2, BASE, 6.89)
            for z in [7.64, 9.58]:
                w.block(x - half - 0.19, x + half + 0.19, 0, 0.18, z, z + 0.104, S)
            w.block(x - half, x + half, 0, 0.079, 7.77, 9.58, I)
            place("Verse" + kind + str(i), w, x, 0.09, 8.65)
        else:
            w.block(x - half, x + half, -0.94, 0, BASE, 2.57, "Watermark", True)
            w.block(x - half, x + half, -0.94, 0, 7.56, 10.06, P)
            w.block(x - half, x + half, -1.02, -0.88, 2.57, 7.56, "Watermark", True)
            trim(w, x, 2 * half, 2.57, 7.56)
            turned(w, x, -0.02, [(2.56, 0.79), (2.73, 0.86), (2.81, 0.69)], O)
            if kind == "North":
                place(
                    ["Vladimir", "Andrew", "John", "Nevsky"][i // 2], w, x, -0.03, 2.81
                )
            w.block(x - 1.433, x + 1.433, 0, 0.13, 10.76, 13.67, "Watermark")
            w.block(x - 1.35, x + 1.35, 0.13, 0.2, 10.84, 13.59, S)
            place(
                "Panel"
                + str(
                    (i // 2 if kind != "South" else (i - 1) // 2)
                    + dict(North=0, West=4, South=8)[kind]
                ),
                w,
                x,
                0.19,
                10.96,
            )
    w.block(left, 15, -0.91, 0, BASE, 10.06, P, True)
    # The side landings are independent of the city surface.
    depth = {"North": 40.4 - 28.35, "West": 11.6, "South": 8.0}[kind]
    w.block(-14, 14, 0, depth, -0.21, BASE, "Step", True)
    for j in range(8):
        z = BASE - 0.15 * j
        a = depth + 0.40 * j
        w.block(-14 - 0.16 * j, 14 + 0.16 * j, a, a + 0.4, -0.17, z, "Step", True)
        w.block(
            -14 - 0.16 * j, 14 + 0.16 * j, a + 0.37, a + 0.424, z - 0.092, z - 0.015, G
        )
        for s in (-1, 1):
            w.block(
                min(11 * s, 13.9 * s),
                max(11 * s, 13.9 * s),
                a + 0.01,
                a + 0.36,
                z,
                z + 0.025,
                "Frost",
            )
    # Portico column matrix, omit bays on the two rear ranks at the entry.
    for j in range(2 if west else 4):
        for i in range(6):
            if j >= 2 and i in (2, 3):
                continue
            place(
                "Corinthian",
                w,
                (i - 2.5) * 4.32,
                depth - 1.45 - j * (7.22 if west else (depth - 2.83) / 3),
                BASE,
            )
    w.block(-13.38, 13.38, 0.02, depth - 0.53, HEAD, 17.4, O)
    for i in range(12):
        for j in range(4 if not west else 5):
            sy = (depth - 0.7) / (4 if not west else 5)
            place(
                "Coffer",
                w,
                (i - 5.5) * 2.12,
                (j + 0.5) * sy,
                HEAD,
                (1.02, sy / 2.08, 1),
            )
    for a, b, p, m in [
        (HEAD, 14.96, 0.28, O),
        (14.96, 15.28, 0.39, S),
        (15.28, 15.45, 0.54, O),
        (15.45, 16.53, 0.39, P),
        (16.53, 16.83, 0.6, O),
        (16.83, 17.19, 0.87, S),
        (17.19, 17.48, 1.12, O),
        (17.48, 17.62, 1.18, "Frost"),
    ]:
        w.block(-13.15 - p, 13.15 + p, depth - 0.58, depth - 0.58 + p, a, b, m)
        for s in (-1, 1):
            w.block(13.16 * s - p, 13.16 * s + p, 0.03, depth - 0.56, a, b, m)
    place("Frieze" + kind, w, 0, depth - 0.18, 15.98)
    for i in range(47):
        x = (i - 23) * 0.58
        w.block(x - 0.15, x + 0.15, depth - 0.22, depth + 0.19, 16.41, 16.74, S)
    # Solid pediment, sloping raking cornices and winter weathering
    for a, b, z, m in [
        (0.0, 0.13, 0, O),
        (0.18, 0.32, 0.17, S),
        (0.33, 0.56, 0.31, O),
        (0.34, 0.59, 0.56, "Frost"),
    ]:
        for s in [-1, 1]:
            points = [
                w.at(x, y, h + t)
                for t in (z, z + 0.17)
                for x, y, h in [
                    (0, 0.05, 22.64),
                    (s * 14.14, 0.05, 17.57),
                    (s * 14.14, depth + b, 17.57),
                    (0, depth + b, 22.64),
                ]
            ]
            from modules import BOX

            w.b.add(points, [f[::s] for f in BOX], m)
    w.plane([(-13.87, depth, 17.46), (0, depth, 22.62), (13.87, depth, 17.46)], S)
    place("Glory" if kind == "North" else "StoneGlory", w, 0, depth + 0.02, 19.37)


def make():
    window("TallWindow", 2.08, 6.34, 8)
    w = part("ShellSanctuary")
    for x, y, ang, name in [
        (0, 28.35, 0, "North"),
        (0, -28.35, pi, "South"),
        (41.2, 0, -pi / 2, "West"),
    ]:
        end(frame(w.b, x, y, ang), name)
    for x, y, ang, width, n in [
        (28.1, 15, 0, 26.2, 6),
        (28.1, -15, pi, 26.2, 6),
        (-20.15, 15, 0, 10.3, 2),
        (-20.15, -15, pi, 10.3, 2),
    ]:
        side(frame(w.b, x, y, ang), width, n)
    for s in (-1, 1):
        for sign in (-1, 1):
            side(frame(w.b, 15 * s, 21.675 * sign, -s * pi / 2), 13.35, 3)
    for y in (-11.55, 11.55):
        side(frame(w.b, -25.3, y, pi / 2), 6.9, 1)
    # East apse with its own exterior relief band
    for i in range(5):
        a, b = [pi / 2 + pi * j / 5 for j in (i, i + 1)]
        u, v = [(-25.3 + 6 * cos(t), 8.1 * sin(t)) for t in (a, b)]
        side(
            frame(
                w.b,
                *[(x + y) * 0.5 for x, y in zip(u, v)],
                __import__("math").atan2(u[1] - v[1], u[0] - v[0]),
            ),
            __import__("math").dist(u, v),
            1,
            True,
        )
    # only the roof spans the nave, leaving a separate interior volume
    for x0, x1, y0, y1 in [
        (-25.3, 41.2, -15, 15),
        (-15, 15, 15, 28.35),
        (-15, 15, -28.35, -15),
    ]:
        w.block(x0, x1, y0, y1, 21.26, 21.48, Z)
        w.block(x0 + 0.42, x1 - 0.42, y0 + 0.39, y1 - 0.39, 21.48, 21.61, Z)
        for i in range(1, int((x1 - x0) / 0.72)):
            x = x0 + i * 0.72
            w.block(x - 0.025, x + 0.025, y0 + 0.22, y1 - 0.22, 21.48, 21.68, "Rib")
    turned(w, -24, 0, [(21.13, 7.8), (21.52, 7.83), (22.58, 0.15)], Z, 48)
    for i in range(7):
        h = 21.52 + i * 0.48
        r = 14.83 - i * 0.76
        w.block(-r, r, -r, r, h, h + 0.5, O)
        w.block(-r - 0.12, r + 0.12, -r - 0.12, r + 0.12, h + 0.43, h + 0.53, S)
