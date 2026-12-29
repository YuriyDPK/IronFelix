"""Modular SVR rolling stock. Forward +X, railhead z=0. All dimensions in metres."""

import stone
from stone import *
from dispatch import cars, wheel, radii, service, trains
import random


def hoop(x, y, z, r, b, t, n=28):
    pipe(
        [
            (x + r * cos(a), y, z + r * sin(a))
            for a in [tau * i / n for i in range(n + 1)]
        ],
        b,
        t,
        8,
    )


def running():
    for m, r in radii.items():
        begin(m)
        rod((0, -1, 0), (0, 1, 0), 0.087, I, 12)
        drive = m == "Driver"
        for side in S:
            y = 0.796 * side
            ry = r - 0.05
            hoop(0, y, 0, ry, 0.052, K, 36)
            hoop(0, 0.747 * side, 0, ry + 0.046, 0.031, I, 36)
            hoop(0, 0.837 * side, 0, ry - 0.063, 0.047, Q if drive else I, 32)
            count = 16 if drive else 10
            for j in range(count):
                a = j * tau / count
                rod(
                    (0, y, 0),
                    ((ry - 0.039) * cos(a), y, (ry - 0.039) * sin(a)),
                    0.044,
                    Q if drive else I,
                    6,
                    0.026,
                )
            rod((0, side * 0.71, 0), (0, side * 0.923, 0), 0.131, Q if drive else I, 16)
            if drive:
                phase = side * pi / 4
                dx, dz = 0.305 * cos(phase), 0.305 * sin(phase)
                rod((dx, y, dz), (dx, side * 1.03, dz), 0.11, K, 16)
                rod(
                    (-dx * 1.6, y - 0.057, -dz * 1.6),
                    (-dx * 1.6, y + 0.057, -dz * 1.6),
                    0.21,
                    Q,
                    16,
                )
    for name, l in [("Link", 3.62), ("Rod", 2.98)]:
        begin(name)
        box(l / 2, 0, 0, l, 0.065, 0.114, K, bevel=0.014)
        for side in S:
            box(l / 2, 0.032 * side, 0, l - 0.43, 0.011, 0.043, I)
        for x in ([0, l / 2, l] if name == "Link" else [0, l]):
            rod((x, -0.053, 0), (x, 0.053, 0), 0.145, K, 16)
            rod((x, -0.079, 0), (x, 0.079, 0), 0.084, D, 12)
    begin("Slide")
    box(0, 0, 0, 0.33, 0.201, 0.28, K, bevel=0.034)
    rod((0.08, 0, 0), (1.43, 0, 0), 0.052, K)


def framebody(k):
    length, ax = cars[k]
    w = length - 0.96
    loco = k == "H2"
    height = 1.264 if loco else 1.073
    box(0, 0, height, w, 1.42 if loco else 2.64, 0.225, I)
    for s in S:
        x = s * w / 2
        box(x, 0, 1.046, 0.23, 2.695, 0.341, Q if loco else I)
        for i in S:
            rod((x, i * 0.88, 1.052), (x + s * 0.43, i * 0.88, 1.052), 0.104, I, 12)
            rod(
                (x + s * 0.43, i * 0.88, 1.052),
                (x + s * 0.48, i * 0.88, 1.052),
                0.197,
                K,
                16,
            )
        pipe(
            [
                (x, 0, 0.98),
                (x + s * 0.32, 0, 0.89),
                (x + s * 0.42, 0, 0.79),
                (x + s * 0.48, 0, 1.02),
            ],
            0.042,
        )
        box(
            0,
            s * (0.63 if loco else 1.03),
            height - 0.211,
            w,
            0.122,
            0.29,
            I,
            bevel=0.02,
        )
        for n, x in enumerate(ax):
            if wheel(k, n) == "Driver":
                continue
            box(x, s * 0.95, 0.54, 0.24, 0.253, 0.22, I, bevel=0.025)
            for i in range(4):
                box(x, s * 0.975, 0.676 + 0.048 * i, 0.64 + 0.155 * i, 0.16, 0.03, K)
            for i in S:
                rod(
                    (x + i * 0.47, 0.968 * s, 0.77),
                    (x + i * 0.58, 0.968 * s, 1.034),
                    0.047,
                    I,
                )
    hull(0, 0, 0.632, w, 2.51, 1.11)
    return w


def engine():
    begin("H2")
    w = framebody("H2")

    def tube(x, y, z, l, r, t, n=26):
        rod((x, y, z), (x + l, y, z), r, t, n)

    tube(-3.49, 0, 2.378, 5.86, 0.831, P, 36)
    tube(2.33, 0, 2.378, 1.829, 0.84, I, 36)
    for x in [-2.5, -1.62, -0.43, 0.646, 1.617, 2.36, 3.985]:
        tube(x, 0, 2.378, 0.049, 0.85, D if x < 2.35 else K, 36)
    for x, r, t in [
        (4.16, 0.746, K),
        (4.235, 0.705, I),
        (4.31, 0.45, I),
        (4.385, 0.106, D),
    ]:
        tube(x, 0, 2.378, 0.077, r, t)
    for i in range(20):
        a = i * pi / 10
        tube(4.28, 0.627 * cos(a), 2.378 + 0.627 * sin(a), 0.088, 0.041, K, 6)
        if i % 5 == 0:
            rod(
                (4.43, 0, 2.378), (4.43, 0.28 * cos(a), 2.378 + 0.28 * sin(a)), 0.022, K
            )
    spin(
        3,
        0,
        [
            (3, 0.42),
            (3.24, 0.42),
            (3.32, 0.236),
            (3.99, 0.313),
            (4.12, 0.382),
            (4.24, 0.39),
        ],
        I,
        24,
    )
    post(3, 0, 4.14, 0.055, 0.406, D, 24)
    for x in [-1.25, 1.24]:
        spin(
            x,
            0,
            [
                (3, 0.507),
                (3.213, 0.487),
                (3.32, 0.377),
                (3.726, 0.385),
                (3.81, 0.42),
                (3.9, 0.339),
                (3.948, 0.218),
            ],
            P,
            22,
        )
        for z in [3.324, 3.77]:
            post(x, 0, z, 0.036, 0.405, D, 24)
    post(0.08, 0, 3.06, 0.71, 0.078, D)
    spin(0.08, 0, [(3.433, 0.21), (3.58, 0.133), (3.72, 0.09)], D, 12)
    block(-3.51, 0, 1.39, 2.247, 2.824, 1.03, P)
    block(-3.51, 0, 2.42, 2.247, 2.8, 1.19, W)
    for i in S:
        y = i * 1.423
        for x in (-4.603, -3.56, -2.433):
            box(x, y, 3.014, 0.133, 0.123, 1.26, P)
        for z in [2.4, 3.55, 1.63]:
            box(-3.52, y, z, 2.32, 0.083, 0.101, D)
        sign(11, -3.48, i * 1.48, 2.033, 0.88, 0.395, pi if i > 0 else 0)
        box(-3.56, i * 1.19, 1.45, 2.08, 0.646, 0.13, I)
        for a in range(3):
            box(-4.178, i * 1.31, 0.533 + 0.282 * a, 0.752, 0.324, 0.066, I)
        box(0.84, i * 1.035, 1.738, 6.51, 0.607, 0.123, I)
        box(0.84, i * 1.33, 1.741, 6.51, 0.027, 0.067, D)
        tube(2.544, i * 1.065, 0.798, 1.026, 0.336, I)
        for x in (2.5, 3.52):
            tube(x, i * 1.065, 0.798, 0.086, 0.36, K)
        for z in (0.612, 0.98):
            box(1.82, i * 1.065, z, 1.511, 0.146, 0.064, K)
        pipe(
            [
                (2.95, i * 1.067, 1.006),
                (2.951, i * 1.058, 1.38),
                (3.049, i * 0.73, 2.29),
            ],
            0.133,
            I,
        )
        pipe(
            [
                (-2.41, i * 0.926, 2.61),
                (3.95, i * 0.926, 2.61),
                (4.193, i * 0.588, 2.43),
            ],
            0.032,
            D,
        )
        for x in (-2, -1, 0, 1, 2, 3):
            rod((x, i * 0.706, 2.608), (x, i * 0.94, 2.61), 0.03)
        tube(4.059, i * 1.025, 1.733, 0.322, 0.205, I)
        tube(4.38, i * 1.025, 1.733, 0.043, 0.15, J)
        for j in range(5):
            rod(
                (4.59, i * (0.12 + j * 0.209), 0.888),
                (4.93, i * (0.12 + j * 0.209), 0.242),
                0.033,
                I,
            )
    for a in range(-4, 5):
        slope(-3.49, 0.353 * a, 3.934 - 0.019 * a * a, 2.78, 0.355, -0.038 * a, I)
    box(4.913, 0, 0.26, 0.127, 2.36, 0.108, I)
    tube(3.96, 0, 3.365, 0.443, 0.285, I)
    tube(4.4, 0, 3.365, 0.045, 0.211, J)
    hull(-3.5, 0, 2.58, 2.276, 2.837, 2.51)
    hull(0.953, 0, 2.413, 6.77, 2.44, 1.676)
    begin("Tender")
    w = framebody("Tender")
    block(-0.12, 0, 1.18, w - 0.33, 2.69, 1.389, P, True)
    for j in S:
        for z in [1.315, 2.343, 2.556]:
            box(-0.12, j * 1.352, z, w - 0.35, 0.056, 0.06, D)
        for x in [-2.31, -0.86, 0.749, 2.11]:
            box(x, j * 1.36, 1.936, 0.069, 0.056, 1.219, I)
        box(0.65, j * 0.994, 2.82, 3.33, 0.115, 0.61, I)
        if j == 1:
            post(-1.86, 0, 2.55, 0.17, 0.578, I)
        box(-1.269, j * 0.951, 0.671, 2.223, 0.238, 0.317, I)
    rng = random.Random(293)
    for i in range(123):
        x = rng.uniform(-0.951, 2.22)
        y = rng.uniform(-0.922, 0.922)
        box(
            x,
            y,
            2.969 - 0.191 * abs(y) + rng.uniform(-0.22, 0.19),
            0.409,
            0.35,
            0.629,
            I,
            rng.random(),
            0.059,
        )


def wagon(k):
    begin(k)
    w = framebody(k)
    if k in ["OpenWagon", "TimberFlat"]:
        for j in range(32):
            box((j - 15.5) * w / 32, 0, 1.235, w / 32 - 0.006, 2.783, 0.127, C)
        for i in S:
            for j in range(7):
                x = w * (j - 3) / 6
                box(
                    x,
                    i * 1.383,
                    1.649,
                    0.084,
                    0.085,
                    1.314 if k == "OpenWagon" else 1.583,
                    I,
                )
            if k == "OpenWagon":
                for j in range(5):
                    box(0, i * 1.314, 1.379 + 0.18 * j, w, 0.088, 0.173, C)
                    box(i * w / 2, 0, 1.379 + 0.18 * j, 0.097, 2.67, 0.173, C)
            else:
                box(i * w / 2, 0, 1.449, 0.081, 2.758, 0.355, C)
        hull(0, 0, 1.5, w, 2.75, 0.8)
        return
    passenger = k in ("SecondD", "ThirdE")
    first = k == "SecondD"
    b = w - 1.534 if passenger else w - 0.28
    t = P if first else C if passenger else Q if k == "BoxGa" else U
    block(0, 0, 1.18, b, 2.738, 2.234, t, True)
    for a in range(-5, 6):
        slope(0, a * 0.275, 3.729 - 0.011 * a * a, w + 0.25, 0.278, -0.022 * a, I)
    box(0, 0, 3.468, b, 2.658, 0.261, t)
    for i in S:
        for z in [1.289, 2.133, 3.346]:
            box(0, i * 1.385, z, b, 0.073, 0.066, D if passenger else I)
        for j in range(6):
            z = 1.364 + j * 0.127
            box(0, i * 1.373, z, b, 0.022, 0.015, U)
        if passenger:
            n = 5 if first else 8
            for j in range(n):
                x = b * (j - (n - 1) / 2) / (n + 0.56)
                for dx in ((-0.336, 0.336) if first else (0,)):
                    width = 0.585 if first else 0.763
                    box(x + dx, i * 1.391, 2.735, width + 0.09, 0.08, 1.064, U)
                    box(x + dx, i * 1.438, 2.737, width, 0.026, 0.964, W)
                    box(x + dx, i * 1.465, 3.005, width, 0.033, 0.039, C)
                if i == 1:
                    post(x, 0, 3.703, 0.227, 0.103, I)
            for side in S:
                sign(
                    9 if first else 10,
                    side * (b / 2 - 0.45),
                    i * 1.421,
                    1.771,
                    0.696,
                    0.417,
                    pi if i > 0 else 0,
                )
                post(side * w / 2, i * 1.22, 1.149, 2.341, 0.039)
                for j in range(3):
                    box(
                        side * (b / 2 + 0.39),
                        i * 1.305,
                        0.472 + j * 0.241,
                        0.811,
                        0.325,
                        0.061,
                        C,
                    )
            box(i * (b / 2 + 0.058), 0, 2.218, 0.091, 0.863, 2.106, U)
            box(i * (b / 2 + 0.11), 0, 2.682, 0.043, 0.703, 0.835, W)
            box(i * w / 2, 0, 2.144, 0.069, 2.511, 0.073, I)
            for j in range(-5, 6):
                post(i * w / 2, j * 0.221, 1.188, 0.97, 0.019)
        else:
            box(0, i * 1.441, 2.239, 2.539, 0.121, 2.056, C)
            for j in range(-6, 7):
                box(j * 0.191, i * 1.507, 2.236, 0.014, 0.026, 2.036, U)
            for j in range(-3, 4):
                if j:
                    box(j * b / 6, i * 1.441, 2.284, 0.092, 0.084, 2.244, I)
            for side in S:
                rod(
                    (side * 1.39, i * 1.455, 1.291),
                    (side * b * 0.48, i * 1.455, 3.31),
                    0.038,
                    I,
                )
                box(side * b * 0.373, i * 1.47, 2.79, 1.043, 0.061, 0.49, W)
                for j in range(4):
                    box(
                        side * b * 0.373,
                        i * 1.51,
                        2.62 + 0.115 * j,
                        1.04,
                        0.044,
                        0.027,
                        I,
                    )
            if k == "BaggageGe":
                sign(1, 0, i * 1.542, 2.574, 1.673, 0.375, pi if i > 0 else 0)
                for side in S:
                    box(side * (b / 2 - 0.461), i * 1.48, 2.196, 0.774, 0.057, 1.966, U)


def generate():
    stone.active = "Stock"
    running()
    engine()
    for k in list(cars)[2:]:
        wagon(k)
    for t in trains:
        for obj in service(t):
            at(obj["mesh"], *obj["origin"])
            stone.placements[-1].append(obj["pitch"])
