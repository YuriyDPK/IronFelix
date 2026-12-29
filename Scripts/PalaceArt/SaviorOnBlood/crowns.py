"""Silhouette, pierced drums, bell stage and champlevé patterns."""

from stone import *

E = "Azure Jade Ivory Amber".split()


def cross(z, h):
    def p(x, v):
        return (x * h, 0, z + v * h)

    globe(0, 0, z + 0.055 * h, 0.07 * h, D)
    rod(p(0, 0), p(0, 1), h * 0.019, D, 8)
    for k, w, tilt in [(0.72, 0.235, 0), (0.885, 0.115, 0), (0.5, 0.136, -0.04)]:
        rod(p(-w, k - tilt), p(w, k + tilt), h * 0.017, D, 8)
        for s in S:
            globe(*p(s * w, k + tilt * s), h * 0.031, D, 8)
            pipe(
                [
                    p(0, k + w * 0.69 * s),
                    p(w * 0.43 * s, k + w * 0.48 * s),
                    p(w * 0.69 * s, k),
                ],
                h * 0.007,
                D,
                4,
            )
    globe(*p(0, 1), h * 0.02, D)
    for s in S:
        pipe([p(0, 0.15), p(s * 0.15, 0.28), p(s * 0.235, 0.72)], h * 0.005, D, 4)


def onion(z, r, h, top, mode="plain"):
    profile = [
        (0, 0.72),
        (0.09, 0.86),
        (0.215, 0.965),
        (0.33, 1),
        (0.435, 0.966),
        (0.535, 0.869),
        (0.64, 0.708),
        (0.747, 0.455),
        (0.83, 0.265),
        (0.91, 0.132),
        (1, 0.054),
    ]
    if mode == "plain":
        spin(0, 0, [(z + f * h, r * q) for f, q in profile], D, 40)
    else:
        spiral = mode == "Spiral"
        n = 80 if spiral else 20
        rows = []
        for j, (f, q) in enumerate(profile):
            phi = (
                2.3 * f
                if spiral
                else (j % 2 * pi / n if mode != "Braid" else 0.141 * j)
            )

            def pt(i, b):
                a = tau * i / n + phi
                return (r * q * b * cos(a), r * q * b * sin(a), z + f * h)

            rows.append(
                verts(
                    [
                        pt(i, 1 + 0.05 * sin(i * pi / 8) ** 2 if spiral else 1)
                        for i in range(n)
                    ]
                )
            )
        for j, (a, b) in enumerate(zip(rows, rows[1:])):
            for i in range(n):
                u = (i + 1) % n
                ids = [a[i], a[u], b[u], b[i]]
                if spiral:
                    face(
                        ids,
                        E[[0, 0, 0, 3, 2, 2, 2, 1, 1, 1, 3, 0, 0, 2, 2, 2][i % 16]],
                        smooth=True,
                    )
                    continue
                q = i % 4
                flat = False
                if mode == "Braid":
                    k = [0, 1, 3, 2][q]
                    flat = q in (1, 0)
                elif mode == "Checks":
                    k = [1, 3, 0, 2][(i + j * 2 + j // 2) % 4]
                elif mode == "Melon":
                    k = [0, 2, 1, 3][q]
                    flat = q % 2 == 0
                else:
                    k = [2, 1, 0, 1][(i + j // 2) % 4]
                if flat:
                    face(ids, E[k], smooth=True)
                else:
                    xyz = [mpt for mpt in zip(*[models[current]["v"][v] for v in ids])]
                    X, Y, Z = [sum(c) / 4 for c in xyz]
                    tip = verts([(1.142 * X, 1.142 * Y, Z + 0.015 * h)])[0]
                    for l in range(4):
                        face(
                            [ids[l - 1], ids[l], tip], E[k], [(0, 0), (1, 0), (0.5, 1)]
                        )
        for i in range(n):
            face(
                [rows[0][(i + 1) % n], rows[0][i], verts([(0, 0, z)])[0]],
                D,
                [(0, 0), (1, 0), (0, 1)],
            )
    spin(
        0,
        0,
        [(z + h - 0.1, 0.104 * r), (z + h + 0.07, 0.11 * r), (z + h + 0.24, 0.052 * r)],
        D,
    )
    cross(z + h + 0.12, (top - z - h - 0.12) / 1.02)


def arcade(z, r, h, n, openwork=False):
    # Regular polygon with the normals of its sides aligned to the openings.
    b = r * tan(pi / n)
    w = b * 0.72
    for i in range(n):
        with radial(i, n, r, z):
            shaft(-b, 0, 0, h, b * 0.25, M)
            arch(0, 0, h, w, w, b * 0.29, b * 0.60, M, n=10)
            if not openwork:
                fan(0, 0.13, h, w, w, W, 10, sill=h)
                box(0, 0.09, h / 2, 0.055, 0.085, h, I)
                box(0, 0.09, h * 0.55, w * 2, 0.085, 0.055, I)
    if not openwork:
        band(z - 0.05, r - 0.18, h + w, B, max(16, n * 2))
    band(z + h + w, r + 0.21, 0.34, M, max(n, 16))
    band(z + h + w + 0.31, r + 0.3, 0.16, T, max(n, 16))


def kokbelt(z, r, n, h, point=0):
    band(z - 0.19, r + 0.14, 0.26, T)
    band(z, r, h, B)
    for i in range(n):
        with radial(i, n, r + 0.02, z):
            kok(0, 0, 0, r * tan(pi / n) * 0.74, h, 6, point)


def generate():
    global current
    begin("SideDrum")
    band(25.5, 4.78, 2.4, H)
    kokbelt(26.65, 4.68, 12, 1.14)
    kokbelt(28.6, 4.14, 10, 1.44)
    band(30.08, 3.54, 0.8, M)
    band(30.26, 3.72, 0.23, T)
    arcade(30.75, 3.21, 3.28, 12)
    band(35.12, 3.88, 0.45, B)
    band(35.55, 3.98, 0.24, M)
    band(35.78, 3.83, 0.5, D)
    for i in range(32):
        with radial(i, 32, 3.86, 35.35):
            globe(0, 0, 0, 0.18, M, 6)
    for x, y, current in [
        (-9.45, -9.6, "Braid"),
        (9.45, -9.6, "Checks"),
        (9.45, 9.6, "Diamonds"),
        (-9.45, 9.6, "Melon"),
    ]:
        at("SideDrum", x, y)
        begin(current)
        onion(36, 4.32, 9.36, 51.35, current)
        at(current, x, y)
    begin("Lantern")
    at("Lantern")

    def oct(z, r, h, t):
        band(z, r / cos(pi / 8), h, t, 8, pi / 8)

    oct(26, 7.5, 11.38, B)
    for z, r, h, t in [
        (34.3, 7.76, 0.49, M),
        (35, 7.83, 0.36, T),
        (36.55, 7.94, 0.39, M),
        (36.94, 8, 0.23, T),
    ]:
        oct(z, r, h, t)
    oct(37.1, 6.81, 10.96, B)
    for i in range(8):
        with radial(i, 8, 7.48, 37.14):
            b = 7.48 * tan(pi / 8)
            for s in S:
                block(2.31 * s, 0.15, 0, 1.64, 1.31, 7.25, B)
                shaft(1.59 * s, -0.62, 0, 7.06, 0.185)
                for j in range(5):
                    box(2.32 * s, -0.52, 0.68 + 1.42 * j, 1.02, 0.16, 1.01, M)
                    strip(2.32 * s, -0.61, 0.68 + 1.42 * j, 0.8, 0.82)
            fan(0, 0.4, 7, 1.56, 1.94, W, sill=7)
            for k in range(1, 7):
                box(0, 0.31, k * 1.1, 3.02, 0.1, 0.07, I)
            box(0, 0.31, 4.1, 0.07, 0.1, 8.2, I)
            for rr, w, t in [
                (1.55, 0.47, B),
                (2, 0.21, M),
                (2.2, 0.38, B),
                (2.54, 0.3, M),
                (2.82, 0.14, D),
            ]:
                arch(0, -0.17, 7, rr, rr * 1.28, w, 1.24, t, 0.48)
            for j in range(7):
                box(-2.58 + 0.86 * j, -0.11, -1.34, 0.74, 0.12, 0.87, G)
    oct(47.47, 7.35, 2.12, H)
    kokbelt(49.17, 6.59, 16, 1.43)
    spin(
        0,
        0,
        [
            (50.48, 6.9),
            (50.65, 6.94),
            (51.16, 6.04),
            (52, 5.25),
            (53, 4.98),
            (62.71, 2.16),
        ],
        H,
        8,
        phase=pi / 8,
    )
    for i in range(8):
        with radial(i, 8, 5.09, 51.16):
            for x in [-1.22, 1.22]:
                shaft(x, 0.06, 0, 3.64, 0.25)
                spin(x, 0.06, [(3.63, 0.43), (4.13, 0.37), (5.14, 0.056)], T, 8)
            kok(0, 0, 3.5, 1.14, 1.53, 6, 0.34)
            fan(0, 0.02, 3.5, 0.92, 1.34, W, 12, 0.37, 3.5)
            rod((0, 0.02, 0.1), (0, 3.07, 11.52), 0.125, D)
            rod((2.12, 0.1, 0.1), (0.83, 3.07, 11.52), 0.138, M)
    kokbelt(62.44, 2.30, 10, 0.65)
    arcade(63.44, 1.57, 2.01, 10)
    band(66.27, 1.98, 0.41, D)
    current = "Crown"
    begin(current)
    onion(66.6, 2.77, 6.05, 81, "Spiral")
    at(current)
    begin("Bells")
    at("Bells", -19.2)
    band(22.8, 7.54, 3.41, B)
    kokbelt(25.86, 7.6, 16, 1.6)
    kokbelt(28.43, 6.78, 12, 1.82, 0.52)
    band(30.17, 6.84, 0.77, M)
    band(30.87, 6.93, 0.19, T)
    # Freestanding piers and archivolts with cast bells behind them.
    for i in range(8):
        with radial(i, 8, 5.86, 31):
            shaft(-2.42, 0, 0, 5.37, 0.78, B, 16)
            for sx in S:
                shaft(sx * 1.81, -0.56, 0, 5.22, 0.25, M)
            for r, w, t in [
                (1.7, 0.3, M),
                (2, 0.34, B),
                (2.34, 0.16, D),
                (2.5, 0.19, M),
            ]:
                arch(0, -0.08, 5.22, r, r, w, 1.22, t, 0.32)
            box(0, 0, 0.71, 4, 0.09, 0.11, I)
            for j in range(-5, 6):
                box(0.32 * j, 0, 0.36, 0.044, 0.08, 0.72, I)
            rod((0, 1.48, 3.6), (0, 1.48, 7.68), 0.086, I)
            spin(
                0,
                1.48,
                [
                    (2.54, 1.19),
                    (2.77, 1.2),
                    (3.04, 0.98),
                    (3.49, 0.78),
                    (4.09, 0.67),
                    (4.37, 0.53),
                    (4.48, 0.23),
                ],
                T,
                16,
            )
            globe(0, 1.48, 2.5, 0.21, I)
    band(38.08, 5.63, 0.94, T)
    kokbelt(38.91, 5.2, 16, 1.04)
    band(40.03, 4.84, 0.58, M)
    arcade(40.54, 4.19, 2.93, 16)
    band(44.63, 4.81, 0.36, B)
    band(44.96, 4.96, 0.28, M)
    band(45.19, 4.78, 0.42, D)
    onion(45.45, 5.10, 10.48, 63)
