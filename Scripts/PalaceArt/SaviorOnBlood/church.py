"""Frontages, bell-tower foot, apses and paired porches."""

from stone import *
from crowns import arcade, kokbelt, onion


def window(w, h, high):
    # Local zero is the ledge. Jamb faces and spandrel surround an actual hole.
    a = w / 2
    for s in S:
        block(s * (a + 1.5) / 2, 0.5, 0, 1.5 - a, 1, h + 0.49, B)
    arch(0, 0.5, h, a, 0.39, 0, 1, B, n=10, cap=0.49)
    fan(0, 0.55, h, a, 0.39, W, 10, sill=h)
    for s in S:
        shaft(s * (a + 0.28), -0.21, 0, h + 0.12, 0.166, M, 10)
        box(s * (a + 0.59), -0.09, h / 2, 0.12, 0.19, h, B)
        box(s * (a - 0.04), 0.27, h / 2, 0.089, 0.29, h, T)
        for j in range(5):
            box(s * (a + 0.29), -0.2, h * (0.18 + 0.16 * j), 0.49, 0.46, 0.12, G)
    for j in range(1, 4):
        box(0, 0.45, j * h / 4, w, 0.11, 0.08, I)
    box(0, 0.44, h / 2, 0.05, 0.11, h, I)
    arch(0, -0.12, h, a, 0.41, 0.26, 0.45, M)
    arch(0, -0.14, h, a + 0.22, 0.64, 0.18, 0.51, G)
    cornice(0, -0.12, -0.42, 2.81, 0.59)
    if high:
        for i in S:
            kok(i * 0.63, -0.17, h + 1, 0.49, 0.5)
        rosette(0, -0.28, h + 1.42, 0.39)
    else:
        kok(0, -0.13, h + 0.86, 1.04, 1.52, 6, 0.63)
        for i in S:
            globe(i * 1.23, -0.33, h + 0.94, 0.17, D)
    strip(0, -0.025, -0.85, 2.78, 0.52, F, 4)


def tablet(x, y):
    # Two tablets in the centre bay are separate from the granite courses.
    box(x, y, 2.46, 2.51, 0.27, 2.81, G)
    box(x, y - 0.165, 2.28, 2.14, 0.11, 2.28, R)
    for s in S:
        shaft(x + s * 1.18, y - 0.22, 1.06, 2.17, 0.113, G)
    fan(x, y - 0.226, 3.35, 1.09, 0.77, R)
    arch(x, y - 0.13, 3.32, 1.07, 0.75, 0.22, 0.46, G)
    arch(x, y - 0.13, 3.3, 1.28, 0.97, 0.107, 0.46, M)
    for i in range(12):
        box(x, y - 0.23, 1.56 + 0.127 * i, 1.67 if i % 4 else 1.21, 0.016, 0.027, T)
    rosette(x, y - 0.27, 3.6, 0.30)


def facade():
    for k, h, w in [("LowerLight", 4.24, 1.61), ("UpperLight", 3.09, 1.56)]:
        begin(k)
        window(w, h, k == "UpperLight")
    begin("Lopata")
    for z in [4.53, 13.61]:
        block(0, -0.34, z, 2.48, 0.93, 9.12, B)
        for j in range(3):
            y = z + 1.52 + 2.67 * j
            box(0, -0.83, y, 2.03, 0.22, 2.10, M)
            box(0, -0.95, y, 1.78, 0.08, 1.85, R)
            strip(0, -1.005, y, 0.94, 0.94)
        cornice(0, -0.51, z + 8.29, 2.83, 1.01)
        tooth(0, -1.06, z + 8.06, 7 * 0.37, 7)
        for s in S:
            box(s * 1.18, -0.69, z + 4.03, 0.18, 0.36, 7.99, M)
    begin("Nave")
    at("Nave")
    block(0, 0, 0, 29.3, 25.9, 25.51, B, True)
    block(0, 0, 25.38, 29.5, 26.8, 1.18, H)
    spin(0, 0, [(26.29, 14.4), (29.05, 9.64), (34.49, 8.43)], T, 16)
    for side in S:
        with move(0, side * 14.23, 0, 0 if side == -1 else pi):
            block(0, 1.32, 0, 29.3, 0.75, 25.28, B)
            hull(0, 0.15, 9.9, 29.4, 1.64, 20)
            for i in range(6):
                box(0, 0.16, 0.414 + 0.82 * i, 29.52, 1.72, 0.802, G, bevel=0.042)
            for x in [-10.54, -2.14, 2.14, 10.54]:
                tablet(x, -0.71)
            for z, h in [(4.91, 2.39), (12.03, 4.27), (19.88, 5.55)]:
                block(0, 0.5, z, 29.3, 1, h, B)
            for z in [4.47, 13.10, 22.29, 24.64]:
                cornice(0, -0.1, z, 29.7, 0.91)
            for x, w in [(0, 9), (-10.53, 3), (10.53, 3)]:
                for j in ([x] if w == 3 else [-3, 0, 3]):
                    at("LowerLight", j, 0, 7.30)
                    at("UpperLight", j, 0, 16.3)
                for s in S:
                    a, b = (4.50, 9.03) if w == 9 else (12.03, 14.65)
                    block(s * (a + b) / 2, 0.5, 4.91, b - a, 1, 18.42, B)
            for x in [-13.48, -6.76, 6.76, 13.48]:
                at("Lopata", x)
            tooth(0, -0.33, 24.18, 29.41, 58, 0.6)
            strip(0, -0.022, 23.44, 29.3, 0.64, F, 36)
            for j in range(27):
                arch(1.055 * (j - 13), -0.22, 23.84, 0.39, 0.39, 0.118, 0.41, M, n=6)
            # Curved gable, recessed central field and running voussoirs.
            fan(0, -0.21, 25.41, 8.2, 9.37, B, 24, 0.56)
            fan(0, 6.41, 25.41, 8.2, 9.37, B, 24, 0.56)
            arch(0, 3.05, 25.41, 8.14, 9.34, 0.31, 7.21, T, 0.56, 24)
            fan(0, -0.53, 25.41, 5.69, 6.28, A, 24, 0.49, 0.02, 0 if side == -1 else 1)
            for r, t, w, dep in [
                (5.66, M, 0.32, 0.94),
                (5.96, G, 0.28, 1.1),
                (6.21, M, 0.74, 0.87),
                (6.91, B, 0.71, 1.13),
                (7.57, M, 0.43, 1.42),
                (7.97, T, 0.27, 1.62),
            ]:
                arch(0, -0.22, 25.41, r, r * 1.116, w, dep, t, 0.49, 24)
            for x, z in curve(7.23, 8.05, 36, 0.49)[1:-1]:
                box(x, -0.822, 25.43 + z, 0.34, 0.23, 0.33, M)
            for s in S:
                rod((s * 7.52, -0.65, 25.29), (s * 7.52, -0.65, 30.77), 0.08, D)
                globe(s * 7.52, -0.65, 30.68, 0.22, D)
    # Eastern and western flanks behind the projecting elements.
    for a in [-pi / 2, pi / 2]:
        with move(14.65 * sin(a), 0, 0, a):
            for z in [4.56, 13.14, 22.28, 24.62]:
                cornice(0, 0, z, 27.8, 0.73)
            for x in [-12.41, 12.41]:
                at("Lopata", x)


def apse():
    # The broad central conch rises above its two smaller neighbours.
    for small, r, h, tip in [(True, 4.09, 13.84, 29.1), (False, 10.16, 22.8, 43.32)]:
        name = "Apsidiole" if small else "Sanctuary"
        begin(name)
        if small:
            for s in S:
                at(name, 16.72, s * 9.78, 0, 3 * pi / 4 if s == 1 else 0)
        else:
            at(name, 20.72)
        band(0, r - 0.65, h, B)
        hull(0, 0, h / 2, 2 * r, 2 * r, h, 24)
        for i in range(6):
            band(i * 0.82, r + 0.23, 0.803, G)
        for z in [4.76, h - 1.04, h - 0.46]:
            band(z, r + 0.22, 0.34, M)
            band(z + 0.32, r + 0.35, 0.14, T)
        n = 8 if small else 18
        b = r * tan(pi / n)
        for i in range(n):
            with radial(i, n, r):
                if i >= n // 2 + 1 and i < n - 1:
                    continue
                height = h - 8.67
                rad = 0.64 if small else 0.99
                block(0, 0.26, 4.89, b * 2, 0.68, 1.21, B)
                for s in S:
                    block(s * (b + rad) / 2, 0.26, 6.08, b - rad, 0.68, height + 1.5, B)
                    shaft((rad + 0.31) * s, -0.29, 6.01, height, 0.21)
                fan(0, 0.32, 6.09 + height, rad, 1, W, 12, 0, height)
                for j in range(1, 5):
                    box(0, 0.22, 6.09 + j * height / 5, rad * 2, 0.14, 0.08, I)
                box(0, 0.24, 6.08 + height / 2, 0.09, 0.16, height, I)
                arch(0, -0.19, 6.09 + height, rad, 1, 0.32, 0.82, M, 0.4)
                arch(0, -0.09, 6.09 + height, rad + 0.32, 1.32, 0.19, 0.81, B, 0.4)
                cornice(0, -0.09, 5.62, 2 * b, 0.36)
                if (small and i in (0, 1)) or (not small and i in (1, 3, 6, 8)):
                    tablet(0, -0.24)
        if not small:
            kokbelt(22.69, 10.14, 22, 1.61)
        roof = h + (0.1 if small else 1.74)
        spin(
            0,
            0,
            [
                (roof - 0.2, r + 0.41),
                (roof + 0.23, r + 0.47),
                (roof + 1.46, r * 0.78),
                (roof + 2.38, r * 0.41),
                (roof + 2.79, 1.38),
            ],
            H,
            32,
        )
        rad = 1.19 if small else 1.86
        band(roof + 2.5, rad + 0.32, 0.53, M)
        arcade(roof + 2.96, rad, 1.85 if small else 3.39, 10)
        z = roof + (5.69 if small else 7.24)
        band(z - 0.19, rad + 0.31, 0.53, T)
        onion(z, rad * 1.28, rad * 2.7, tip)
    # Small clergy entrance in the lower eastern conch.
    begin("Clergy")
    at("Clergy", 30.91, 0, 0, pi / 2)
    block(0, 0, 0, 3.91, 0.73, 5.3, G)
    door(0, -0.43, 0.31, 1.03, 2.81)
    hull(0, -0.23, 2.48, 3.88, 1.16, 4.96)
    for j in range(2):
        block(0, -1.29 + 0.41 * j, 0, 3.29, 0.48, 0.155 * (j + 1), G, True)
    block(0, -0.67, 0, 3.29, 0.88, 0.31, G, True)


def door(x, y, z, r, h):
    fan(x, y, z + h, r, r, U, 16, 0, h)
    for s in S:
        shaft(x + s * (r + 0.21), y - 0.13, z, h, 0.19)
        for i in range(4):
            q = z + (0.5 + i) * h / 4
            box(x + s * r / 2, y - 0.073, q, r * 0.83, 0.143, h * 0.21, T)
            box(x + s * r / 2, y - 0.15, q, r * 0.72, 0.062, h * 0.175, U)
            rosette(x + s * r / 2, y - 0.21, q, 0.21)
        globe(x + s * 0.18, y - 0.3, z + 1.19, 0.107, D)
    box(x, y - 0.1, z + h / 2, 0.061, 0.16, h, T)
    arch(x, y - 0.21, z + h, r, r, 0.37, 0.71, M)
    arch(x, y - 0.31, z + h, r + 0.34, r + 0.34, 0.12, 0.67, D)
    fan(x, y - 0.10, z + h, r * 0.95, r * 0.96, A, 16, 0, 0, 6)


def belfry():
    begin("Memorial")
    at("Memorial", -19.2)
    block(0, 0, 0, 15.48, 16.84, 23.7, B, True)
    for i in range(6):
        box(0, 0, 0.411 + 0.82 * i, 15.98, 17.35, 0.807, G, bevel=0.035)
    for z in [4.67, 9.3, 21.7, 23.48]:
        for dz, extra, t in [(0.0, 0.32, G), (0.23, 0.73, M), (0.43, 0.85, T)]:
            block(0, 0, z + dz, 15.6 + extra, 17 + extra, 0.21, t)
    for a in [0, pi, -pi / 2]:
        west = a < 0
        with move(-7.74 if west else 0, 0 if west else -8.42 * cos(a), 0, a):
            # 42 + 42 on the returns, 2 x 24 plus two panels either side of the west arch.
            def shield(x, z):
                box(x, -0.084, z, 1.14, 0.20, 1.62, M)
                box(x, -0.18, z, 1.04, 0.12, 1.46, R)
                fan(x, -0.25, z + 0.37, 0.453, 0.26, A, 10, 0, 1.0, 7)

            for x in (
                [s * (3.52 + j * 1.17) for j in range(4) for s in S]
                if west
                else [(i - 3) * 1.53 for i in range(7)]
            ):
                for j in range(6):
                    shield(x, 11.04 + j * 1.93)
            if west:
                fan(0, -0.31, 17.38, 1.95, 2.52, A, 16, 0.22, 6.94, 6)
                for r, t in [(1.96, D), (2.21, B), (2.48, M), (2.76, T)]:
                    arch(0, -0.35, 17.38, r, r + 0.59, 0.28, 0.96, t, 0.25, 16)
                for s in S:
                    shield(2.42 * s, 20.78)
                    shaft(s * 2.39, -0.47, 10.02, 7.36, 0.32, M, 16)
                    box(s * 2.37, -0.21, 13.55, 0.97, 0.56, 7.04, B)
                cornice(0, -0.4, 9.81, 6.48, 1.07)
            for s in S:
                shaft(s * (7.58 if west else 6.72), -0.18, 9.91, 11.67, 0.33)
            tooth(0, -0.27, 23.1, 15.5, 35, 0.54)
            strip(0, -0.025, 22.58, 15.52, 0.47, F, 26)
            if west:
                for s in S:
                    tablet(s * 5.61, -0.3)
                    for j in (0, 1):
                        box(s * 5.15, -0.21, 6.34 + j * 1.86, 3.54, 0.48, 1.49, M)
                        strip(s * 5.15, -0.464, 6.34 + j * 1.86, 3.18, 1.21, F, 3)
                fan(0, -0.64, 5, 3.19, 3.42, A, 20, 0.17, 4.76, 3)
                arch(0, -0.68, 5, 3.21, 3.42, 0.48, 1.13, D, 0.24, 20)
                arch(0, -0.83, 5, 3.12, 3.33, 0.16, 1.24, T, 0.24, 20)
                for s in S:
                    shaft(3.21 * s, -0.62, 0.31, 4.71, 0.19, T)
                box(0, -0.65, 0.57, 2.4, 0.41, 0.95, M)
                box(0, -0.59, 1.45, 0.55, 0.19, 0.8, M)
                hull(0, -0.45, 2.41, 7.15, 0.88, 4.82)
            else:
                for x in [-5.85 * cos(a)]:
                    tablet(x, -0.32)


def entry():
    begin("Porch")
    for s in S:
        at("Porch", -19.2, 12.27 * s, 0, 0 if s == -1 else pi)
    # A corner vestibule permits approach from the canal as well as along the quay.
    block(0, 0, 0, 8.05, 8.17, 0.96, G, True)
    block(0, 3.42, 0.96, 8, 1.22, 8.26, B, True)
    door(0, 2.78, 0.96, 1.55, 3.45)
    for x in S:
        shaft(x * 2.7, 2.68, 0.96, 4.71, 0.23)
    block(0, 0, 6.03, 8.21, 8.26, 3.28, B, True)
    for j in [0, 1, 2]:
        block(0, 0, 7.2 + j * 0.94, 8.16, 8.16, 0.19, [M, M, T][j])
    kokbelt(9.26, 3.78, 8, 1.42, 0.47)
    kokbelt(11.18, 3.75, 8, 1.15, 0.74)
    spin(
        0,
        0,
        [(12.38, 3.98), (12.8, 3.91), (13.14, 3.14), (20.13, 0.37)],
        H,
        8,
        phase=pi / 8,
    )
    for i in range(8):
        with radial(i, 8, 3.01, 12.74):
            rod((0, 0, 0), (0, 2.75, 7.41), 0.083, D)
            kok(0, 0, 0, 0.82, 0.83)
    globe(0, 0, 20.23, 0.38, D)
    rod((0, 0, 20), (0, 0, 22.21), 0.09, D)
    rod((-0.45, 0, 21.55), (0.45, 0, 21.55), 0.086, D)
    for i in range(4):
        begin("Passion" + str(i + 1))
        # Two arches under one large archivolt in each tympanum.
        for x in [-3.34, 0, 3.34]:
            shaft(x, 0, 0.96, 3.18, 0.407, G, 16)
            for z in [1.12, 1.61, 2.37, 3.65, 4.06]:
                post(x, 0, z, 0.19, 0.63, M)
            hull(x, 0, 2.51, 1.13, 1.13, 3.2, 10)
        for x in [-1.67, 1.67]:
            arch(x, 0, 4.14, 1.22, 1.21, 0, 1.15, B, cap=2.1)
            arch(x, -0.34, 4.14, 1.22, 1.21, 0.41, 1.15, M)
            arch(x, -0.46, 4.14, 1.61, 1.59, 0.094, 1.21, D)
        hull(0, 0, 5.63, 7.95, 1.2, 2.26)
        cornice(0, -0.05, 5.82, 8.13, 1.53)
        fan(0, -0.47, 6.23, 4, 4.65, B, 16, 1)
        fan(0, -0.5, 6.23, 3.61, 4.23, A, 16, 1, 0, [2, 3, 4, 5][i])
        for rr, t, d in [(3.67, D, 1.34), (3.88, M, 1.51), (4.13, H, 1.74)]:
            arch(0, -0.12, 6.19, rr, rr * 1.17, 0.28, d, t, 1, 8)
        for s in S:
            rosette(s * 3.47, -0.66, 5.43, 0.39)
        for j in range(6):
            block(0, -3.04 + j * 0.43, 0, 7.15, 0.451, 0.16 * (j + 1), G)
        block(0, -0.64, 0, 7.15, 0.99, 0.96, G)
        hull(0, -2.015, 0.00, 7.14, 2.58, 1.12, 4, 0.8)
        hull(0, -0.48, 0.46, 7.14, 0.99, 1)
        for s in S:
            for j in range(3):
                block(
                    3.77 * s, -2.82 + j * 0.97, 0, 0.46, 0.99, 0.75 + j * 0.35, M, True
                )
        s = -1 if i in (0, 2) else 1
        a = (0 if s < 0 else pi) if i in (0, 3) else -pi / 2
        at(
            "Passion" + str(i + 1),
            -19.2 + 3.65 * sin(a),
            s * 12.27 - 3.65 * cos(a),
            0,
            a,
        )
    begin("Return")
    for s in S:
        at("Return", -15.57, 12.27 * s, 0, pi / 2)
    block(0, 0, 0, 7.78, 1.09, 7.62, B, True)
    for i in range(6):
        box(0, 0, i * 0.8 + 0.39, 7.87, 1.19, 0.778, G)
    kok(0, -0.56, 5.04, 1.55, 1.35)
    cornice(0, -0.36, 4.48, 8.16, 0.83)


def generate():
    facade()
    apse()
    belfry()
    entry()
