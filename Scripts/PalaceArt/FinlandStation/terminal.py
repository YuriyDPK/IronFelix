"""1870 section, 1905 end wings and the as-built arcades. All bays have deep reveals."""

from stone import *
import stone
from layout import lamps


def bay(name, w, h, r=1.04, door=False, low=False):
    begin(name)
    z0 = 0.5 if door else 1.24
    spring = 4.27 if not low else 3.48
    depth = 0.58
    for i in S:
        block((w / 2 + r) * i / 2, 0, 0.02, w / 2 - r, depth, h - 0.02, B, True)
        block((w / 2 + r) * i / 2, 0, 0, w / 2 - r, 0.74, 0.66, G)
        box(i * (r + 0.099), -0.32, (spring + 0.6) / 2, 0.198, 0.16, spring - 0.6, M)
        for z, d, t in [(spring, 0.24, M), (spring - 0.19, 0.092, L), (0.7, 0.14, M)]:
            box(i * (r + 0.11), -0.36, z, 0.417, 0.33, d, t)
        for z in [1.01, 1.34, 1.67, 2.0, 2.33, 2.66, 2.99, 3.32, 3.65, 3.98]:
            if z < spring - 0.24:
                box(
                    i * (r + w * 0.5) / 2, -0.303, z, w / 2 - r - 0.014, 0.045, 0.302, B
                )
    arch(0, 0, spring, r, r, 0, depth, B, cap=h - spring)
    hull(0, 0, (spring + h) / 2, 2 * r, depth, h - spring)
    arch(0, -0.335, spring, r, r, 0.21, 0.17, M)
    arch(0, -0.425, spring, r + 0.16, r + 0.16, 0.044, 0.08, L)
    box(0, -0.4, spring + r + 0.067, 0.29, 0.27, 0.39, M)
    if not door:
        block(0, 0, 0, r * 2, depth, z0, B)
        block(0, 0, 0.03, r * 2, 0.74, 0.63, G)
        box(0, -0.13, z0, 2 * r + 0.42, 0.72, 0.15, M)
        hull(0, 0, spring / 2, 2 * r, 0.26, spring)
        block(0, 0, z0, 2 * r, 0.098, spring - z0, W)
        for i in [-1, 0, 1]:
            box(i * r * 0.5, -0.002, (z0 + spring) / 2, 0.065, 0.17, spring - z0, U)
        for z in [z0 + 0.11, spring - 0.82, spring - 0.06]:
            box(0, 0, z, 2 * r, 0.168, 0.085, U)
    else:
        for i in S:
            with move(i * (r - 0.06), 0.19, 0.5, -i * pi / 2):
                block(1.48 / 2, 0, 0, 1.48, 0.114, 3.06, P)
                for j in S:
                    for z, hh, t in [(0.6, 0.81, C), (1.96, 1.66, W)]:
                        box(0.74, j * 0.064, z, 1.2, 0.044, hh, t)
                        for l in S:
                            box(0.74, j * 0.086, z + l * hh / 2, 1.27, 0.045, 0.066, D)
                            box(0.74 + l * 0.61, j * 0.086, z, 0.057, 0.045, hh, D)
                    rod((1.2, j * 0.156, 1.16), (1.2, j * 0.156, 1.57), 0.034, D)
                hull(0.74, 0, 1.53, 1.48, 0.13, 3.06)
        block(0, 0, 3.56, r * 2, 0.14, spring - 3.56, W)
        box(0, 0, 3.59, r * 2, 0.3, 0.14, U)
    # Fanlight with glazed radial gores.
    fan = [(u, 0, spring + v) for u, v in curve(r, r, 16)]
    for i, (p, q) in enumerate(zip(fan, fan[1:])):
        ctr = (0, 0, spring)
        for seq in [(ctr, p, q), (ctr, q, p)]:
            face(
                verts(seq),
                W,
                [(0.5 + x / (2 * r), (z - spring) / r) for x, y, z in seq],
            )
        if i % 2 == 0:
            rod(ctr, p, 0.031, U, 6)
    arch(0, 0, spring, r - 0.08, r - 0.08, 0.08, 0.19, U)
    box(0, 0, spring, 2 * r, 0.23, 0.118, U)


def trim(x, y, w, h, t=M):
    for z, d, v in [
        (h - 0.88, 0.09, 0.75),
        (h - 0.32, 0.145, 0.86),
        (h - 0.17, 0.13, 1.02),
        (h, 0.16, 1.23),
    ]:
        box(x, y, z, w, v, d, t)
    tooth(x, y - 0.4, h - 0.55, w, round(w / 0.46), 0.22)
    for i in S:
        strip(x + i * w * 0.25, y - 0.384, h - 0.75, w * 0.5, 0.2, n=round(w / 0.78))


def gable(x, y, z, w, h, clockface=False):
    for side in S:
        p = [
            (x + i * w / 2, y + side * 0.32, z + v * h)
            for i, v in [(-1, 0), (1, 0), (0, 1)]
        ]
        face(verts(p[::-side]), B, [(0, 0), (1, 0), (0.5, 1)])
        rod((x + side * w * 0.5, y, z), (x, y, z + h), 0.34, M, 8)
        for dz, m, t in [(0.16, 0.154, T), (-0.32, 0.08, L)]:
            rod(
                (x + side * (w * 0.5 + 0.2), y - 0.38, z + dz),
                (x, y - 0.38, z + h + dz),
                m,
                t,
                8,
            )
        box(x + side * (w / 2 - 0.28), y, z - 0.31, 0.66, 1, 1.71, M)
        box(x + side * (w / 2 - 0.28), y, z + 0.48, 0.87, 1.18, 0.19, L)
    if clockface:
        clock(x, y - 0.36, z + 0.61, 0.765)
    else:
        rod((x, y - 0.28, z + 0.73), (x, y - 0.5, z + 0.73), 0.59, M, 22)
        rod((x, y - 0.5, z + 0.73), (x, y - 0.51, z + 0.73), 0.387, W, 22)
        box(x, y - 0.53, z + 0.73, 0.77, 0.07, 0.07, M)
        box(x, y - 0.53, z + 0.73, 0.07, 0.07, 0.77, M)


def flight(x, y, w):
    for j in range(4):
        block(x, y - 0.4 - j * 0.4, 0, w, 0.414, 0.5 - 0.125 * j, G)
    block(x, y + 0.06, 0, w, 0.52, 0.5, G, True)
    hull(x, y - 0.85, 0.06, w, 1.62, 0.38, rise=0.5)
    for j in S:
        box(x + j * w / 2, y - 0.8, 0.25, 0.23, 1.76, 0.5, L)


def stacks(x, y, z):
    for h, d, t in [(0, 1, B), (1.55, 1.15, M), (1.73, 1, B), (1.91, 1.22, L)]:
        block(x, y, z + h, d, 0.73 * d, 1.55 if h == 0 else 0.18, t)
    box(x, y, z + 2.1, 0.9, 0.61, 0.07, I)


def shell():
    stone.active = "Terminal"
    bay("Arcade", 26 / 7, 6.6, 1.11)
    bay("Exit", 26 / 7, 6.6, 1.21, True)
    bay("Portal", 4, 6.6, 1.42, True)
    bay("Tall", 3.45, 6.6, 0.91)
    bay("WingDoor", 3.45, 6.6, 1.17, True)
    bay("Upper", 3.45, 5.2, 0.872, low=True)
    bay("End", 3.6, 6.6, 0.91)
    bay("EndUpper", 3.6, 5.2, 0.87, low=True)
    begin("Spine")
    block(0, 7.75, 0, 64, 15.5, 0.5, "Tiled", True)
    block(0, -2, 0, 12, 4, 0.5, "Tiled", True)
    block(0, 7.5, 6.52, 64, 16, 0.21, M, True)
    block(0, -2, 6.52, 12, 4, 0.21, M, True)
    for j in S:
        for a in range(7):
            x = j * (6 + (a + 0.5) * 26 / 7)
            at("Arcade", x, 0)
            at("Exit" if a in (3, 5) else "Arcade", x, 15.5, 0, pi)
        block(j * 6, -2, 0, 0.55, 4, 6.55, B, True)
        trim(19 * j, 0, 26, 6.6)
        trim(19 * j, 15.5, 26, 6.6)
        box(j * 5.96, -2, 0.34, 0.84, 4, 0.68, G)
        for x in (11, 22, 29):
            stacks(j * x, 5.7, 8.06)
    for i in (-4, 0, 4):
        at("Portal", i, -4)
        at("Portal", i, 15.5, 0, pi)
    trim(0, -4, 12.2, 6.6)
    gable(0, -4, 6.64, 12.12, 2.45, True)
    sign(6, 0, -4.65, 6.03, 5.15, 0.59)
    flight(0, -4.28, 12)
    roof(0, 7.75, 6.72, 64, 16.54, 2.04)
    with move(0, 1.8, 0, pi / 2):
        roof(0, 0, 6.8, 12.6, 12.65, 2.38)
    for i in range(-13, 14):
        box(i * 2.35, 7.8, 6.395, 0.208, 15.5, 0.27, C)
    for j in S:
        box(0, 7.75 + j * 6.66, 6.27, 64, 0.28, 0.31, U)
    at("Spine")
    start = len(stone.placements)
    begin("Pavilion")
    block(0, 7.15, 0.01, 17.25, 18, 0.49, "Tiled", True)
    block(0, 7.15, 6.5, 17.25, 18, 0.29, C, True)
    block(0, 7.15, 11.8, 17.25, 18, 0.25, M, True)
    for j in S:
        with move(0, 7.15 + j * 9, 0, 0 if j < 0 else pi):
            for i in range(-2, 3):
                at("WingDoor" if i == 0 else "Tall", i * 3.45, 0)
                at("Upper", i * 3.45, 0, 6.6)
            trim(0, 0, 17.25, 6.6)
            trim(0, 0, 17.25, 11.8)
            # Shallow rake, projecting centre and the high pairs of chimney cheeks in the postcard.
            gable(0, 0, 11.84, 17.34, 2.78)
            box(0, -0.52, 12.42, 4.22, 0.44, 1.76, B)
            gable(0, -0.8, 13.21, 4.68, 1.95)
            for x in (-2.18, 2.18):
                box(x, -0.51, 12, 0.64, 0.99, 3.35, M)
                box(x, -0.51, 13.63, 0.93, 1.24, 0.34, L)
                box(x, -0.51, 13.86, 1.06, 1.31, 0.14, M)
                box(x, -0.99, 12.28, 0.3, 0.095, 1.48, B)
            for x in (-7.81, 7.81):
                box(x, -0.36, 11.86, 0.606, 0.83, 1.36, M)
                box(x, -0.36, 12.61, 0.78, 1.04, 0.195, L)
            for x in [-8.32, -2.16, 2.16, 8.32]:
                box(x, -0.369, 5.85, 0.56, 0.27, 11.65, L)
                box(x, -0.439, 5.87, 0.36, 0.19, 11.41, M)
                for z in [0.53, 6.33, 11.58]:
                    box(x, -0.37, z, 0.84, 0.46, 0.39, M)
            for x in [-6, -2.45, 2.45, 6]:
                box(x, -0.45, 6.38, 1.07, 0.26, 0.4, M)
        with move(j * 8.625, 7.15, 0, j * pi / 2):
            for i in range(-2, 3):
                at("End", 3.6 * i, 0)
                at("EndUpper", 3.6 * i, 0, 6.6)
            trim(0, 0, 18, 11.8)
            trim(0, 0, 18, 6.6)
        for y in [2.4, 11.65]:
            stacks(j * 5.37, y, 13.18)
        for y in (1, 9.3):
            stacks(j * 2.89, y, 14.18)
        for y in (-2.03, -4.1):
            leg(j * 2.16, y, 0.3, 3.94, 0.119, I)
            pipe(
                [
                    (j * 2.15, y, 3.07),
                    (j * 2.07, y, 3.56),
                    (j * 1.76, y, 3.96),
                    (j * 1.13, y, 4.14),
                ],
                0.058,
            )
        for y in (-2.27, 16.54):
            for x in (7.68, -7.68):
                post(x, y, 0.23, 11.39, 0.073, H)
    flight(0, -2.09, 5.2)
    slope(0, -3.32, 4.25, 5.4, 3.21, 0.38, T)
    for i in range(19):
        box((i - 9) * 0.28, -4.87, 3.91, 0.132, 0.093, 0.23, I)
    with move(0, 7.15, 0, pi * 0.5):
        roof(0, 0, 11.97, 18.55, 18.05, 2.67)
    sub = stone.placements[start:]
    del stone.placements[start:]
    for j in S:
        with move(40.625 * j, 0):
            at("Pavilion")
            for zone, key, x, y, z, a, sx in sub:
                at(key, x, y, z, a, zone, sx)


def partition(x, y, length, doors, a=0):
    with move(x, y, 0, a):
        left = -length / 2
        for d in sorted(doors) + [length / 2 + 1.23]:
            right = d - 1.23
            if right > left + 0.002:
                mid = (left + right) / 2
                block(mid, 0, 0.5, right - left, 0.28, 6.02, B, True)
                for b in S:
                    block(mid, b * 0.16, 0.52, right - left, 0.065, 1.19, C)
                    for z in [0.61, 1.69]:
                        box(mid, b * 0.19, z, right - left, 0.127, 0.1, U)
            if d < length / 2:
                block(d, 0, 3.7, 2.46, 0.28, 2.82, B, True)
                for i in S:
                    box(d + i * 1.17, 0, 2.1, 0.139, 0.41, 3.2, U)
                box(d, 0, 3.7, 2.59, 0.48, 0.16, U)
                arch(d, 0, 3.04, 1.12, 0.54, 0, 0.34, C, cap=0.662)
            left = d + 1.23


def fittings():
    begin("Bench")
    for i in S:
        x = i * 1.12
        for j in S:
            leg(x, 0.235 * j, 0.018, 0.48, 0.078, I)
        pipe(
            [(x, -0.282, 0.05), (x, -0.267, 0.45), (x, 0.215, 0.465), (x, 0.36, 1.08)],
            0.042,
        )
        pipe(
            [(x, -0.21, 0.43), (x, -0.22, 0.64), (x, -0.15, 0.73), (x, 0.22, 0.73)],
            0.029,
        )
        globe(x, 0.36, 1.11, 0.07, D)
    for i in range(-2, 3):
        box(0, i * 0.135, 0.5, 2.7, 0.126, 0.055, C, bevel=0.014)
    for i in range(4):
        box(0, 0.222 + i * 0.035, 0.665 + i * 0.128, 2.68, 0.057, 0.12, C, bevel=0.014)
    hull(0, 0, 0.47, 2.67, 0.67, 0.94)
    begin("Valise")
    box(0, 0, 0.184, 0.814, 0.46, 0.368, C, bevel=0.049)
    for i in S:
        for j in S:
            box(0.27 * i, j * 0.232, 0.18, 0.044, 0.019, 0.34, U)
        box(0.27 * i, 0, 0.371, 0.044, 0.415, 0.017, U)
        box(0.27 * i, -0.245, 0.23, 0.077, 0.034, 0.069, D)
        box(0, i * 0.233, 0.253, 0.814, 0.012, 0.02, U)
    pipe([(-0.11, 0, 0.38), (-0.1, 0, 0.438), (0.1, 0, 0.438), (0.11, 0, 0.38)], 0.022)
    hull(0, 0, 0.19, 0.81, 0.45, 0.38)
    begin("Desk")
    for i in S:
        for j in S:
            leg(i * 0.78, j * 0.366, 0, 0.84, 0.069, U)
    box(0, 0, 0.868, 1.86, 0.94, 0.096, C, bevel=0.024)
    box(-0.43, 0, 0.933, 0.56, 0.45, 0.041, M, 0.2)
    post(0.44, 0, 0.931, 0.116, 0.068, I)
    rod((0.45, 0, 1.046), (0.61, 0, 1.29), 0.014, D)
    hull(0, 0, 0.46, 1.86, 0.95, 0.92)
    begin("Chair")
    for i in S:
        for j in S:
            leg(0.242 * i, j * 0.23, 0, 0.48, 0.042, U)
        post(0.24 * i, 0.23, 0.45, 0.67, 0.032, C)
    box(0, 0, 0.47, 0.56, 0.56, 0.085, U, bevel=0.02)
    box(0, 0.22, 0.897, 0.54, 0.064, 0.256, C, bevel=0.02)
    hull(0, 0, 0.55, 0.56, 0.56, 1.1)
    begin("Pendant")
    lantern(0, 0, 0)
    post(0, 0, 0.24, 1.59, 0.023, D)
    for i in range(5):
        with move(a=tau * i / 5):
            pipe(
                [(0, 0, 0.424), (0.146, 0, 0.35), (0.466, 0, 0.46), (0.49, 0, 0.76)],
                0.022,
                D,
            )
            globe(0.49, 0, 0.841, 0.11, J)
    begin("Dial")
    clock(0, 0, 0, 0.552)
    begin("Island")
    for x in (-1.6, 0, 1.6):
        box(x, 0, 0.578, 1.59, 1.86, 1.156, U, bevel=0.023)
        box(x, -0.95, 0.591, 1.36, 0.063, 0.87, C)
        for j in S:
            box(x + j * 0.689, -0.977, 0.59, 0.056, 0.06, 0.93, D)
            box(x, -0.977, 0.59 + j * 0.45, 1.385, 0.062, 0.047, D)
            box(x + j * 0.588, -0.867, 1.934, 0.383, 0.18, 1.59, W)
        for i in range(-6, 7):
            post(x + i * 0.101, -0.88, 1.806, 0.79, 0.011, D, 6)
        arch(x, -0.914, 1.584, 0.402, 0.433, 0.064, 0.128, D)
        sign(12, x, -1, 2.816, 1.372, 0.33)
    for x in [-2.4, -0.8, 0.8, 2.4]:
        for j in S:
            leg(x, j * 0.855, 1.09, 1.95, 0.089, U)
    for z, t, w in [
        (1.168, C, 0.114),
        (2.575, U, 0.103),
        (3.029, C, 0.141),
        (3.14, U, 0.098),
    ]:
        box(0, 0, z, 5.08, 2.25, w, t, bevel=0.036)
    box(0, 0, 2.79, 4.87, 1.83, 0.43, P)
    sign(0, 0, -0.959, 3.54, 2.58, 0.59)
    for i in S:
        post(i, 0, 3.14, 0.66, 0.036, D)
    hull(0, 0, 1.52, 4.84, 1.98, 3.04)
    begin("Parcels")
    block(0, 0, 0, 4, 0.87, 1.095, C, True)
    for x in (-1.86, -0.93, 0, 0.93, 1.86):
        box(x, -0.436, 0.541, 0.127, 0.07, 1.073, U)
    box(0, 0, 1.119, 4.24, 1.022, 0.115, U, bevel=0.017)
    for j in S:
        post(j * 1.98, 0, 1, 1.8, 0.046, D)
    sign(1, 0, 0, 2.6, 4.1, 0.491)
    begin("Register")
    for i in S:
        box(i * 0.87, 0, 1.3, 0.093, 0.48, 2.6, U)
    for i in range(7):
        box(0, 0, i * 0.41 + 0.06, 1.827, 0.56, 0.074, C)
        for j in range(11):
            box(
                (j - 5) * 0.136,
                0.01,
                0.25 + i * 0.41,
                0.12,
                0.343,
                0.215 + 0.04 * (j % 3),
                [V, C, P, U, Q][(j + 2 * i) % 5],
            )
    hull(0, 0, 1.29, 1.82, 0.55, 2.58)


def halls():
    stone.active = "Halls"
    fittings()
    begin("Partitions")
    partition(0, 6.32, 42, [-10, -4, 4, 10])
    for i in S:
        partition(i * 21.1, 7.77, 15.1, [2.45 - 7.77], pi / 2)
        partition(i * 6.28, 10.96, 9, [], pi / 2)
        partition(i * 14, 10.96, 9, [0.84], pi / 2)
        for x in (37.6, 43.65):
            partition(i * x, 7.13, 17.4, [-3, 5], pi / 2)
        for x in (34.82, 46.62):
            partition(i * x, 7.18, 5.74, [])
        sign(2 if i < 0 else 3, i * (21.1 - 0.22), 2.45, 4.14, 2.73, 0.46, -i * pi / 2)
        sign(1 if i < 0 else 4, i * 10, 6.09, 4.14, 2.51, 0.44)
        sign(5, i * 4, 15.14, 4.14, 2.28, 0.421)
        sign(5, i * 26.43, 15.14, 4.14, 2.28, 0.421)
        for x in [9, 16, 19, 23, 29]:
            for y in (0.31, 15.17):
                leg(i * x, y, 0.5, 5.9, 0.228, L)
        for x in [23, 29]:
            for y in (5.96, 10.12):
                at("Bench", i * x, y, 0.5, (-1 if x == 23 else 1) * i * pi / 2)
        for x in (35, 46):
            for y in (4, 10.6):
                at("Desk", x * i, y, 0.5)
                at("Chair", x * i, y + 1, 0.5)
        for x in (35, 46):
            at("Register", x * i, 15.42, 0.5)
        for x in [8, 14, 18]:
            at("Bench", i * x, 0.95, 0.5, pi)
        at("Dial", i * 26, 15, 0.0 + 5.413)
        at("Dial", i * 11, 15.95, 4.32, pi)
        for x in [12, 22.99, 37.26]:
            at("Bench", x * i, 16.98, 0.5, pi, zone="Yard")
        for x in (25, 28.5):
            at("Valise", x * i, 13.07, 0.5, 0.21 * x)
    for i in S:
        for x in [-30, -22]:
            for y in [4.33, 7.84, 11.6, 14.04]:
                leg(x * i, y, 0.5, 5.91, 0.176, C)
        for y in (4.71, 8.08, 11.56):
            box(i * 31.54, y, 3.43, 0.094, 2.48, 3.328, L)
            for z in [1.737, 4.967]:
                box(i * 31.47, y, z, 0.114, 2.56, 0.127, M)
        for j in range(5):
            box(25.7 * i, 0.41, 1.55 + j * 0.173, 9.41, 0.138, 0.088, C)
        at("Valise", 28.91 * i, 6.53, 1.028, 0.13)
        at("Valise", 23.0 * i, 10.64, 1.028, 0.23)
        at("Dial", 7.44 * i, 6.11, 4.18)
    for i in S:
        for x in (4, 8, 12, 16, 20, 24, 28, 30):
            for y in [1.32, 14.18]:
                box(x * i, y, 0.503, 3.98, 0.20, 0.012, U)
        for y in [3.9, 11.8]:
            box(0, y, 6.14, 63.9, 0.26, 0.23, C)
    at("Partitions")
    at("Island", 0, 6.08, 0.5)
    at("Parcels", -16.6, 8.4, 0.5)
    at("Dial", 0, 14.98, 5.34)
    for x in [-16.95, -15.99, -15.09, -19.34, -8.6]:
        at("Valise", x, 9.37, 0.5, 0.058 * x)
    at("Valise", -16, 8.4, 1.677)
    for x in (8, 12, 16, 19):
        at("Desk", x, 9.24, 0.5)
        at("Chair", x, 10.28, 0.5)
        if x != 19:
            at("Register", x, 14.64, 0.5)
    for x, y, z in lamps():
        at("Pendant", x, y, z, zone="Yard" if y > 17 else "Halls")
