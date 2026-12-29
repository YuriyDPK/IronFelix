"""Lattice bents, platforms and flat rail panels. Southern extensions are interpretive."""

import stone
from stone import *
from layout import track
from rolling import hoop


def truss():
    begin("Bent")
    for i in S:
        y = i * 7.75
        leg(0, y, 0.5, 7.77, 0.223, I)
        hull(0, y, 4.23, 0.322, 0.322, 7.46)
        for off in [0, 0.961]:
            rod((0, y, 7.64 + off), (0, 0, 9.948 + off), 0.093, I)
        pipe(
            [
                (0, y, 5.08),
                (0, y * 0.965, 5.96),
                (0, y * 0.89, 6.617),
                (0, y * 0.73, 7.27),
                (0, y * 0.5, 7.823),
                (0, y * 0.28, 8.107),
                (0, 0, 8.22),
            ],
            0.086,
        )
        for j in range(10):
            m = abs(y) / 10
            u = j * m
            h = 9.95 - u * 0.2978
            rod((0, i * u, h), (0, i * (u + m), h + 0.731), 0.044, I, 5)
            rod((0, i * u, h + 0.96), (0, i * (u + m), h - 0.23), 0.044, I, 5)
            bottom = 8.242 - 0.016 * u * u - 0.00046 * u**4
            rod((0, i * u, bottom), (0, i * u, h), 0.045)
    rod((0, -7.75, 7.56), (0, 7.75, 7.56), 0.083)
    begin("Lace")
    for i in S:
        with move(0, i * 7.75, 0):
            block(0, 0, 0.5, 1.005, 0.56, 8.87, L, True)
            block(0, 0, 0.5, 1.17, 0.63, 0.77, G)
            for z in (2, 7.4, 8.35, 9.25):
                box(0, 0, z, 1.25, 1.21, 0.183, M)
            post(0, 0, 9.4, 0.61, 0.325, L, 4, 0.065)
        for j in range(24):
            y = (j + 0.5) * 7.75 / 24
            pipe(
                [
                    (
                        0.118,
                        i * (y + 0.157 * cos(a)),
                        10.427 - 0.298 * y + 0.43 * sin(a) - 0.047 * cos(a),
                    )
                    for a in [tau * b / 12 for b in range(13)]
                ],
                0.018,
                M,
                5,
            )
        for j in range(9):
            y = (j + 0.5) * 7.75 / 9
            r = max(0.174, 0.63 - y * 0.085)
            z = 9.083 - 0.157 * y - 0.007 * y * y
            pipe(
                [
                    (0.09, i * (y + r * cos(a)), z + r * sin(a))
                    for a in [tau * b / 12 for b in range(13)]
                ],
                0.028,
                H,
                5,
            )
    begin("Monitor")
    for j in S:
        slope(0, 4.877 * j, 9.448, 7.32, 6.55, -1.944 * j, T, 0.121)
        slope(0, 0.8 * j, 10.655, 7.32, 1.6, -0.475 * j, W, 0.106)
        for y in (1.6, 4.35, 6.97, 7.75):
            box(0, y * j, 10.719 - 0.298 * y, 7.32, 0.11, 0.216, I)
        for i in range(-4, 5):
            rod((i * 0.85, 0, 10.965), (i * 0.85, j * 1.6, 10.492), 0.048, H)
        for x in S:
            rod((x * 3.65, j * 7.75, 6.1), (0, j * 7.75, 8.21), 0.068)
    box(0, 0, 10.977, 7.32, 0.164, 0.161, T)
    for i in range(-10, 11):
        at("Bent", i * 7.31, 24.58)
        if i < 10:
            at("Monitor", (i + 0.5) * 7.31, 24.58)
    for i in S:
        at("Lace", i * 73.1, 24.58, 0, 0 if i > 0 else pi)
    begin("Deck")
    # Overlap only the hidden UCX ends. A ray exactly on a shared edge can miss both hulls.
    block(0, 0, 0, 7, 5.35, 0.49, C)
    hull(0, 0, 0.245, 7.08, 5.35, 0.49)
    for j in S:
        box(0, j * 2.589, 0.483, 7, 0.166, 0.057, L)
        box(0, j * 2.62, 0.35, 7, 0.122, 0.22, G)
    for i in range(32):
        box((i - 15.5) * 7 / 32, 0, 0.494, 0.014, 5.147, 0.013, U)
    begin("IslandDeck")
    block(0, 0, 0, 7, 2.50, 0.5, "Flags")
    hull(0, 0, 0.25, 7.08, 2.50, 0.5)
    for j in S:
        box(0, 1.166 * j, 0.469, 7, 0.178, 0.085, G)
    for i in range(-11, 11):
        at("Deck", 7 * i + 3.5, 18.175)
        at("IslandDeck", 7 * i + 3.5, 31.55)
    begin("Ramp")
    slope(0, 0, 0.155, 2.46, 4, 0.5, C, 0.186)
    hull(0, 0, 0.155, 2.46, 4, 0.19, rise=0.5)
    for j in S:
        for v in [18, 31.55]:
            at("Ramp", j * 79, v, 0, j * pi / 2)
    begin("GantryLamp")
    post(0, 0, 0, 4.57, 0.087, I, 10, 0.06)
    for j in S:
        pipe([(0, 0, 3.8), (j * 0.44, 0, 4.16), (j * 0.52, 0, 4.45)], 0.036)
        lantern(0.52 * j, 0, 4.74)
    hull(0, 0, 2, 0.19, 0.19, 4)
    for u in (-106, -138, -170, -202, 95, 132, 165, 198, 231):
        at("GantryLamp", u, 18)


def railway():
    begin("RailPanel")
    # 68 mm head. Gauge is measured across the inside faces.
    box(0, 0, -0.065, 10, 3.329, 0.148, "Ballast")
    for a in range(14):
        x = 10 * (a - 6.5) / 14
        box(x, 0, -0.042, 0.239, 2.663, 0.107, A, bevel=0.014)
        for i in S:
            box(x, i * 0.796, 0.018, 0.174, 0.26, 0.026, I)
            for j in S:
                box(x, i * 0.796 + j * 0.097, 0.04, 0.043, 0.039, 0.037, K)
    hull(0, 0, -0.085, 10, 3.327, 0.2)
    for i in S:
        for z, d, h, t in [
            (0.012, 0.139, 0.023, I),
            (0.035, 0.031, 0.034, I),
            (0.053, 0.068, 0.024, K),
        ]:
            box(0, i * 0.796, z, 10, d, h, t)
        box(0, 0.834 * i, 0.031, 0.634, 0.017, 0.041, I)
    begin("Stop")
    box(0, 0, 1.061, 0.312, 2.83, 0.354, Q)
    for j in S:
        for i in S:
            rod((i * 0.907, 0.8 * j, 0.024), (0, 0.8 * j, 1.18), 0.102, I)
        rod((-0.283, j * 0.864, 1.061), (0.263, j * 0.864, 1.061), 0.188, I)
    hull(0, 0, 0.648, 1.27, 2.715, 1.254)
    for i in range(6):
        a, v, b = track(i)
        count = round((b - a) / 10)
        step = (b - a) / count
        for n in range(count):
            at("RailPanel", a + (n + 0.5) * step, v, 0, sx=step / 10)
        at("Stop", b + 0.99, v)
    begin("Fence")
    for i in S:
        box(0, 0, 0.508 + i * 0.324, 3, 0.103, 0.119, M)
        rod((-1.5, 0, 0.183 * i + 0.508), (1.5, 0, 0.508 - 0.183 * i), 0.063, L, 5)
    box(0, 0, 0.516, 0.14, 0.162, 1.034, M)
    hull(0, 0, 0.46, 3, 0.13, 0.92)
    for i in S:
        for n in range(7):
            at("Fence", i * (50.9 + n * 3), 15.918, 0.5)
    truss()


def elevation(name, w, d, h, n, storeys, kind):
    begin(name)
    level = (h - 0.48) / storeys
    block(0, 0, 0, w, d, 0.714, G)
    block(0, 0, 0.68, w, d, h - 0.68, kind)
    hull(0, 0, h / 2, w, d, h)
    for j in S:
        with move(0, j * d / 2, 0, pi if j > 0 else 0):
            for floor in range(storeys):
                z = 0.54 + level * floor
                box(0, 0, z, w + 0.33, 0.462, 0.197, L)
                for i in range(n):
                    x = (i - (n - 1) / 2) * w / n
                    if floor == 0 and i == n // 2:
                        box(x, -0.155, 1.662, 2.562, 0.34, 3.324, U)
                        for l in S:
                            box(x + 0.56 * l, -0.335, 1.51, 1.056, 0.06, 2.773, C)
                            box(x + 1.328 * l, -0.246, 1.774, 0.198, 0.392, 3.548, L)
                        box(x, -0.32, 3.356, 3.032, 0.644, 0.183, M)
                        slope(x, -0.941, 3.649, 3.127, 2.144, 0.484, T)
                        continue
                    box(x, -0.086, z + level * 0.487, 1.56, 0.189, 2.329, L)
                    box(x, -0.185, z + level * 0.487, 1.317, 0.059, 2.096, W)
                    box(x, -0.203, z + level * 0.487, 0.081, 0.102, 2.154, M)
                    box(x, -0.203, z + level * 0.487 + 0.398, 1.34, 0.102, 0.069, M)
                    for b in S:
                        box(
                            x,
                            -0.15,
                            z + level * 0.487 + b * 1.136,
                            1.82,
                            0.38,
                            0.153,
                            M,
                        )
            box(0, 0, h - 0.154, w + 0.337, 0.483, 0.315, M)
        with move(j * 0.5 * w, 0, 0, j * pi / 2):
            for a in S:
                box(a * (d * 0.5 - 0.19), -0.091, h / 2, 0.449, 0.28, h, L)
                for m in range(storeys):
                    box(
                        a * d * 0.244,
                        -0.06,
                        0.54 + level * (m + 0.49),
                        1.585,
                        0.226,
                        2.42,
                        L,
                    )
                    box(
                        a * d * 0.244,
                        -0.18,
                        0.54 + level * (m + 0.49),
                        1.331,
                        0.069,
                        2.188,
                        W,
                    )
                    box(
                        a * d * 0.244,
                        -0.213,
                        0.54 + level * (m + 0.49),
                        0.08,
                        0.091,
                        2.19,
                        M,
                    )
            face(
                verts([(-d / 2, 0, h), (d / 2, 0, h), (0, 0, h + 2.18)]),
                kind,
                [(0, 0), (1, 0), (0.5, 1)],
            )
        from terminal import stacks

        stacks(w * j * 0.295, 1.91, h + 1.447)
    roof(0, 0, h, w + 0.915, d + 1, 2.24, H)
    if name == "Warehouse":
        for i in S:
            for j in range(7):
                x = 5 * (j - 3)
                leg(x, i * (d / 2 + 2.69), 0, 3.71, 0.145, U)
                hull(x, i * (d / 2 + 2.69), 0 + 1.77, 0.245, 0.245, 3.54)
            slope(0, i * (d / 2 + 1.65), 3.955, w, 3.64, -0.64 * i, T)


def district():
    stone.active = "District"
    elevation("Warehouse", 34, 13, 5.6, 9, 1, U)
    elevation("Post", 29, 13, 5.35, 9, 1, B)
    elevation("Tenement", 31, 16, 16.9, 11, 4, L)
    elevation("Office", 23, 15, 9.44, 7, 2, R)
    elevation("Workshop", 24, 12, 5.63, 7, 1, C)
    for x, y in [(150, -24), (192, -34), (147, 57), (190, 57), (-114, 74), (-157, 74)]:
        at("Warehouse", x, y)
    for x, y in [(-83, -0.04), (-121, 0), (77, 3.6)]:
        at("Post", x, y)
    for x, y, a in [
        (-91, -57, 0),
        (-53, -57, 0),
        (83, -52, 0.15),
        (22, -57, 0),
    ]:
        at("Tenement", x, y, 0, a)
    for x, y in [(57, -57), (218, 54), (-59, 75), (23, 76), (71, 76), (-137, -55)]:
        at("Office", x, y)
    for x, y in [(-11, 75), (-181, 4), (207, 4), (150, 7)]:
        at("Workshop", x, y)
    begin("YardSigns")
    sign(13, 150, -17.29, 3.101, 3.31, 0.445, pi)
    sign(14, 150, 0.38, 3.114, 3.254, 0.431)
    sign(15, -83, -6.91, 3.15, 3.21, 0.47)
    at("YardSigns")
    begin("Railings")
    block(0, 0, 0, 3.6, 0.334, 0.282, G)
    for j in S:
        box(0, 0, 1.052 + j * 0.58, 3.6, 0.065, 0.067, P)
    for j in range(-8, 9):
        x = j * 0.21
        post(x, 0, 0.28, 1.49, 0.018, P, 6)
        post(x, 0, 1.775, 0.156, 0.054, I, 5, 0.004)
    block(-1.77, 0, 0, 0.23, 0.23, 1.933, P)
    globe(-1.77, 0, 1.957, 0.111, D)
    hull(0, 0, 0.901, 3.6, 0.231, 1.802)
    for i in S:
        for j in range(11):
            at("Railings", i * (51.2 + 3.6 * j), 11.38)
    for j in range(2):
        at("Railings", 58.7 - 3.6 * j, -2.85)
    for j in range(31):
        at("Railings", -140 + 3.6 * j, 62.76)
    begin("Lamp")
    leg(0, 0, 0, 3.94, 0.137, I)
    spin(
        0,
        0,
        [
            (0, 0.293),
            (0.12, 0.293),
            (0.22, 0.211),
            (0.67, 0.185),
            (0.75, 0.225),
            (0.86, 0.119),
        ],
        I,
        12,
    )
    lantern(0, 0, 4.22)
    hull(0, 0, 1.86, 0.27, 0.27, 3.72)
    for x in range(-86, 92, 17):
        at("Lamp", x if abs(x + 1) > 3 else 7, -12)
        at("Lamp", x if abs(x + 1) > 3 else 7, -39)
    begin("News")
    block(0, 0, 0, 2.597, 1.947, 1.225, C, True)
    for i in S:
        for j in S:
            leg(i * 1.175, j * 0.897, 1.19, 1.438, 0.077, U)
        box(i * 1.194, 0, 1.744, 0.08, 1.88, 1.38, P)
    box(0, 0.909, 1.91, 2.421, 0.11, 1.386, C)
    box(0, 0, 1.221, 2.85, 2.44, 0.095, U)
    for j in range(4):
        box((j - 1.5) * 0.546, -0.805, 1.349, 0.456, 0.463, 0.167, L, j * 0.059)
    roof(0, 0, 2.688, 3.227, 2.837, 0.618, P)
    sign(7, 0, -1.16, 2.439, 2.507, 0.422)
    for x in (-48, -27, 54):
        at("News", x, -35, 0, pi)
    begin("Hack")
    for j in S:
        for x, r in [(-0.797, 0.51), (0.77, 0.373)]:
            hoop(x, 0.754 * j, r, r - 0.022, 0.033, I, 18)
            for i in range(12):
                a = pi * i / 6
                rod(
                    (x, 0.754 * j, r),
                    (x + (r - 0.012) * cos(a), 0.754 * j, r + (r - 0.012) * sin(a)),
                    0.017,
                    U,
                    5,
                )
            if j == 1:
                rod((x, -0.84, r), (x, 0.84, r), 0.071, I)
        box(0.784, j * 0.49, 0.693, 3.916, 0.065, 0.091, U)
        pipe(
            [
                (-1.23, 0.643 * j, 0.643),
                (-0.91, 0.643 * j, 1.185),
                (-0.48, 0.643 * j, 1.496),
                (-0.311, 0.643 * j, 1.499),
            ],
            0.032,
            I,
        )
        for i in range(6):
            rod(
                (-0.736, 0.62 * j, 1.083),
                (-1.134 + i * 0.14, 0.621 * j, 1.315 + i * 0.064),
                0.021,
                I,
            )
        box(0.184, j * 0.583, 0.817, 2.303, 0.064, 0.209, P)
    box(0.097, 0, 0.664, 2.445, 1.234, 0.163, P)
    box(-0.615, 0, 0.914, 1, 1.156, 0.267, V, bevel=0.072)
    box(-1.046, 0, 1.182, 0.177, 1.135, 0.616, V, bevel=0.058)
    box(0.852, 0, 1.067, 0.551, 1.143, 0.224, U)
    hull(0.04, 0, 0.605, 2.417, 1.554, 1.2)
    for x in (-36, -25, -14, 12, 21, 30, 55, 62):
        at("Hack", x, -20 + (x % 3), 0, 0.14)
    begin("Court")
    block(0, 0, -0.32, 594, 317, 0.32, "Frost", True)
    at("Court", zone="Test")
    begin("Square")
    box(0, -21, -0.062, 195, 34, 0.144, "Flags")
    hull(0, -21, -0.062, 195, 34, 0.144)
    box(0, -2, -0.051, 98, 4, 0.124, "Flags")
    for j in S:
        for x in range(-89, 90, 4):
            box(x, -24 + 14 * j, 0.021, 3.994, 0.317, 0.053, G)
    for x in range(-85, 92, 7):
        box(x, -39, 0.079, 6.985, 1.863, 0.151, "Snow", bevel=0.038)
    at("Square")
    begin("Lines")
    post(0, 0, 0, 9.86, 0.151, U, 9, 0.084)
    for i in range(4):
        z = 8.156 + i * 0.482
        box(0, 0, z, 0.119, 2.357, 0.112, U)
        for y in (-1, -0.46, 0.46, 1):
            post(0, y, z, 0.189, 0.069, M, 8)
    hull(0, 0, 3, 0.27, 0.27, 6)
    for x in range(-180, 91, 30):
        at("Lines", x + 6, 13.7 if abs(x) > 50 else -7)


def generate():
    stone.active = "Yard"
    railway()
    district()
