"""Anichkov residence, Cabinet and service ranges. Coordinates on the Nevsky drawing."""

from order import *
from layout import service_bounds

grand = [(1.38, "Sash"), (6.39, "Bel"), (12.32, "Attic")]
garden = [(0.37, "Basement"), (2.37, "GardenSash"), (6.39, "Bel"), (12.32, "Attic")]
cabinet = [(1.06, "Cab"), (6.19, "Piano")]
plain = [(1.05, "CourtSash"), (5.11, "CourtSash")]
serv = [(1, "CourtSash"), (5.39, "CourtSash"), (9.64, "Small")]


def railing(length, y, z, n):
    for i in range(n):
        x = (i + 0.5) * length / n
        spin(
            x,
            y,
            [
                (z, 0.112),
                (z + 0.18, 0.073),
                (z + 0.42, 0.127),
                (z + 0.53, 0.093),
                (z + 0.72, 0.098),
            ],
            M,
            6,
        )
    for k in (0, 0.81):
        box(length / 2, y, z + k, length, 0.337, 0.17, M)


def flue(x, y, z):
    block(x, -y, z, 1.11, 0.82, 2.52, B)
    for v in [2.28, 2.5]:
        box(x, -y, z + v, 1.29, 0.975, 0.14, M)
    for i in S:
        post(x + i * 0.289, -y, z + 2.53, 0.39, 0.148, I, 8)


def entrance():
    # The east projection is hollow up to the winter garden. A north-south carriage drive.
    with group("Entry", 1622, 112):
        p = survey["Anichkov"]
        for i in (5, 7):
            with edge(p[i], p[i + 1]) as w:
                c = w * 0.5
                for s in S:
                    block(
                        c + s * (w + 5.88) / 4,
                        0.42,
                        0,
                        (w - 5.88) / 2,
                        0.85,
                        5.91,
                        B,
                        True,
                    )
                arch(c, 0.419, 3.54, 2.94, 1.89, 0, 0.84, B, cap=2.37)
                arch(c, -0.061, 3.54, 2.94, 1.89, 0.32, 0.335, M)
                hull(c, 0.424, 5.68, 5.89, 0.87, 0.49)
                with move(z=5.91):
                    wall(w, 5.88, [(0.768, "Glazed")], 3, B, "hall", base=0.41)
        with edge(p[6], p[7]) as w:
            with move(z=5.91):
                wall(w, 5.88, [(0.768, "Glazed")], 5, B, "hall", base=0.41)
            # Open rusticated arches (1870s). Later glazing omitted.
            pitch = w / 5
            width = 1.092
            r = (pitch - width) / 2
            for i in range(5):
                x = (i + 0.5) * pitch
                arch(x, 0.38, 3.669, r, 1.457, 0, 0.76, B, cap=2.241)
                arch(x, -0.041, 3.669, r, 1.457, 0.197, 0.26, M)
                box(x, -0.106, 5.263, 0.421, 0.38, 0.483, M)
                hull(x, 0.38, 5.541, 2 * r, 0.76, 0.696)
            for i in range(6):
                x = w * i / 5
                block(x, 0.221, 0, width, 1.093, 5.885, B, True)
                for j in range(8):
                    box(x, -0.349, j * 0.45 + 0.241, 1.128, 0.134, 0.422, L)
                for z in [0.196, 3.628, 5.432]:
                    box(x, 0.183, z, 1.27, 1.435, 0.214, M)
                block(x, -0.19, 5.74, 0.61, 0.536, 5.29, M)
                box(x, -0.24, 10.72, 0.91, 0.651, 0.3, M)
            box(w / 2, -0.26, 5.74, w + 0.35, 1.21, 0.32, M)
        with edge((1616, 121.5), (1616.2, 103.7)) as w:
            wall(w, 16.78, grand, 5, M, "grand", {2: {0: (0.0, "Lobby")}}, base=0.33)
            # Zimin: the entrance was flush with the court. Recessed portico inside Rahau's projection.
            for x in (-5.85, -1.96, 1.96, 5.85):
                column(w * 0.5 + x, -1.36, 0, 5.29, 0.437, False)
            box(w * 0.5, -0.87, 5.419, 13.07, 2.1, 0.263, M)
        block(1621.68, -112.65, 5.64, 11.21, 17.23, 0.27, M, True)
        roof(1615.7, 103.52, 1627.9, 121.92, 11.8, 1.96)
        for i in range(4):
            box(1621.63, -(106.23 + i * 4.25), 5.58, 10.56, 0.439, 0.21, L)
        for y in [106.3, 112.6, 119.0]:
            post(1622, -y, 4.65, 0.996, 0.031, I)
            globe(1622, -y, 4.54, 0.192, D)


def palace():
    p = survey["Anichkov"]
    with group("Residence", 1605, 112):
        for i, n in enumerate(
            [0, 8, 3, 4, 5, 0, 0, 0, 5, 4, 3, 12, 3, 2, 15, 2, 3, 2, 1, 3]
        ):
            if not n:
                continue
            with edge(p[i], p[(i + 1) % len(p)]) as w:
                special = {}
                if i in (10, 11, 12, 14, 16, 2, 1):
                    for j in range(n):
                        if (
                            n == 3
                            or i == 11
                            and (j < 3 or j >= 9)
                            or i == 14
                            and 6 <= j <= 8
                        ):
                            special[j] = {1: (6.3, "Arch")}
                if i == 14:
                    for j in [6, 7, 8]:
                        special[j] = {2: (6.3, "Arch")}
                    special[7].update({0: (0, None), 1: (0.16, "Door")})
                if i in (4, 8):
                    special[2] = {0: (0.48, "Door")}
                if i == 1:
                    special[4] = {0: (0.18, "Door")}
                wall(
                    w,
                    16.78,
                    garden if i == 14 else grand,
                    n,
                    B,
                    "grand" if i in [2, 3, 9, 10, 11, 12, 14, 16, 17] else "hall",
                    special,
                    base=0.264 if i == 14 else 0.79,
                )
                if i in [4, 8]:
                    steps(w / 2, 3.42, 3, 0.16)
                if i in [11, 14, 1, 2, 10, 12, 16]:
                    railing(w, -0.093, 16.914, int(w / 0.47))
                    for j in range(0, n + 1, 3):
                        block(j * w / n, 0, 16.78, 0.719, 0.68, 1.056, M)
                if i in [11, 14]:
                    for j in (3, n - 3):
                        at("Drain", w * j / n, -0.19)
                if i in (2, 12, 16):
                    gable(w / 2, 0.017, 16.823, w, 2.297, 0.73, True)
        # Continuous roofs and raised cross wings. Eaves follow the original skew.
        hip([p[17], p[2], p[3], p[16]], 16.78, 2.38)
        hip([p[13], p[10], p[11], p[12]], 16.78, 2.38)
        hip([p[15], p[4], p[9], p[14]], 16.78, 3.31, 1)
        roof(1593.25, 153.31, 1604.1, 161, 16.78, 1.43)
        for y in [86, 101, 123, 136]:
            for x in [1598, 1611]:
                flue(x, y, 18.36)
        for y in [73, 150]:
            for x in [1604, 1612, 1625]:
                flue(x, y, 18.24)
    with group("Portico", 1592, 111.62):
        with edge(p[14], p[15]) as w:
            with move(w / 2, 0):
                # See Baranovsky 1904, garden photograph and 1917 concert.
                steps(0, 12.77, 1, 0.16, 3.21)
                # The glazed projecting vestibule appears in the Red Cross album (GA RF).
                for side in S:
                    block(side * 1.285, -0.669, 0.16, 0.099, 1.361, 2.781, U, True)
                    box(side * 1.285, -0.677, 2.16, 0.128, 1.092, 1.081, W)
                    for j in [-1, 0, 1]:
                        box(
                            side * 1.285,
                            -0.669 + j * 0.539,
                            2.16,
                            0.146,
                            0.039,
                            1.167,
                            U,
                        )
                with move(0, -1.318, 0.16):
                    doors(2.61, 2.682)
                    for s in S:
                        box(s * 0.549, -0.131, 1.914, 0.752, 0.074, 0.951, W)
                        box(s * 0.549, -0.18, 1.914, 0.043, 0.033, 0.946, U)
                    hull(0, 0, 1.34, 2.59, 0.213, 2.68)
                    gable(0, 1.315, 2.762, 3.05, 0.53, 1.734)
                box(0, -0.906, 3.064, 3.061, 1.906, 0.096, H)
                for x in [-5.79, -1.93, 1.93, 5.79]:
                    column(x, -2.496, 0.16, 4.97, 0.47, False)
                block(0, -1.686, 5.13, 13.32, 3.372, 0.459, L, True)
                for z, d in [(5.66, 3.62), (5.85, 3.84)]:
                    box(0, -d / 2, z, 13.65, d, 0.19, M)
                with move(-6.48):
                    railing(12.96, -3.39, 6.03, 31)
                for x in (-5.89, -1.964, 1.964, 5.89):
                    block(x, -0.479, 5.967, 0.944, 0.762, 10.41, M)
                    for z in [6.127, 15.626, 16.083]:
                        box(x, -0.525, z, 1.13, 0.91, 0.273, M)
                box(0, -0.489, 16.51, 13.157, 1.243, 0.57, M)
                gable(0, -0.672, 16.931, 13.36, 2.99, 0.689, True)
                block(0, 3.476, 16.79, 12.72, 7.44, 3.42, B)
                box(0, 3.472, 20.216, 13.31, 7.99, 0.397, M)
                for sign in S:
                    x = sign * 4.829
                    for y in [-0.344, -0.291]:
                        pipe(
                            [
                                (x + 1.052 * j / 8, y, 19.389 + 0.391 * (j / 8) ** 2)
                                for j in range(-8, 9)
                            ],
                            0.083,
                            M,
                        )
                    for j in S:
                        globe(x + 1.052 * j, -0.355, 19.831, 0.148, M)
                for x in [-6, 6]:
                    post(x, -0.056, 20.29, 0.41, 0.166, M)
                    globe(x, -0.056, 20.769, 0.22, M)
    entrance()
    with group("Chapels", 1625, 75):
        for y in [75.99, 147.45]:
            with pos(1624.82, y):
                spin(
                    0,
                    0,
                    [
                        (17.1, 5.92),
                        (18.66, 5.92),
                        (18.74, 6.139),
                        (18.95, 6.108),
                        (19.11, 5.849),
                    ],
                    M,
                    36,
                )
                spin(
                    0,
                    0,
                    [
                        (19.09 + 2.63 * sin(i * pi / 20), 5.946 * cos(i * pi / 20))
                        for i in range(10)
                    ],
                    T,
                    40,
                )
                for i in range(20):
                    a = tau * i / 20
                    pipe(
                        [
                            (
                                5.967 * cos(a) * cos(j * pi / 20),
                                5.967 * sin(a) * cos(j * pi / 20),
                                19.09 + 2.64 * sin(j * pi / 20),
                            )
                            for j in range(10)
                        ],
                        0.061,
                        H,
                        5,
                    )
                if y < 100:
                    # Church side and bell screen visible in RCIN 2700518.
                    spin(
                        0,
                        0,
                        [
                            (21.51, 1.49),
                            (21.89, 1.55),
                            (22.05, 1.29),
                            (23.325, 1.29),
                            (23.44, 1.55),
                            (23.666, 1.56),
                        ],
                        M,
                        20,
                    )
                    for i in range(8):
                        with move(a=tau * i / 8):
                            box(0, -1.3, 22.633, 0.391, 0.12, 0.927, W)
                    spin(
                        0,
                        0,
                        [
                            (23.68, 1.39),
                            (24.021, 1.47),
                            (24.463, 1.23),
                            (24.933, 0.503),
                            (25.17, 0.142),
                        ],
                        T,
                        24,
                    )
                    globe(0, 0, 25.25, 0.214, D)
                    post(0, 0, 25.43, 1.83, 0.061, D)
                    box(0, 0, 26.67, 1.03, 0.102, 0.113, D)
                    # RCIN 2700518 shows an arched middle light with a lower opening each side.
                    with move(6.036, 0, 0, pi / 2):
                        box(0, 0, 17.432, 12.743, 1.113, 1.285, M)
                        for sign in S:
                            for x in [1.894 * sign, 5.764 * sign]:
                                block(x, 0, 17.39, 1.049, 1.265, 3.694, B)
                                box(x, -0.627, 19.783, 0.716, 0.299, 3.023, M)
                                box(x, 0, 21.113, 1.258, 1.562, 0.361, M)
                                box(x, 0, 21.342, 1.361, 1.631, 0.114, T)
                            box(3.819 * sign, 0, 20.646, 3.049, 1.147, 0.411, M)
                            box(3.819 * sign, 0, 20.92, 3.198, 1.34, 0.138, T)
                        arch(0, 0, 20.741, 1.358, 1.196, 0.587, 1.283, M)
                        arch(0, -0.051, 20.741, 1.936, 1.774, 0.148, 1.487, T)
                        for x, r, z in [
                            (0, 0.79, 21.431),
                            (-3.812, 0.592, 20.347),
                            (3.812, 0.592, 20.347),
                        ]:
                            box(x, 0, z, 2.866, 0.337, 0.221, U)
                            spin(
                                x,
                                0,
                                [
                                    (z - r * 1.92, r),
                                    (z - r * 1.769, r * 0.98),
                                    (z - r * 1.52, r * 0.769),
                                    (z - r * 0.51, r * 0.503),
                                    (z - r * 0.361, r * 0.217),
                                ],
                                I,
                                16,
                            )
                            post(x, 0, z - 0.563, 0.551, 0.078, I)
                            post(x, 0, z - r * 2.087, 0.274, 0.087, I)
                            for bar in [18.417, 18.783, 19.179]:
                                box(x, -0.508, bar, 2.92, 0.109, 0.071, I)
                else:
                    post(0, 0, 21.38, 1.39, 0.31, T)
                    globe(0, 0, 22.85, 0.25, D)


def office():
    # The courtyard ranges facing one another were built in 1936-37. Keep both courts open.
    for name, pairs in [
        (
            "NorthOffice",
            [
                (1662, 103.9),
                (1674.6, 104.1),
                (1674.9, 73.8),
                (1729, 75.2),
                (1725.7, 105.15),
                (1740.9, 105.4),
                (1746.2, 57.8),
                (1662.3, 56.5),
            ],
        ),
        (
            "SouthOffice",
            [
                (1660.62, 169.91),
                (1733.61, 171.78),
                (1739, 123.2),
                (1723.71, 122.79),
                (1719.7, 155.4),
                (1672, 153.4),
                (1674.9, 121.58),
                (1663.13, 121.31),
            ],
        ),
    ]:
        north = name == "NorthOffice"
        with group(name, 1700, 78 if north else 146, "Cabinet"):
            ceiling(pairs, 11.86)
            for i, (p, q) in enumerate(zip(pairs, pairs[1:] + pairs[:1])):
                with edge(p, q) as w:
                    state = "cabinet" if i in ((5, 6) if north else (1,)) else "hall"
                    if i == 7:
                        state = "court"
                    n = round(w / 4.64) if state == "cabinet" else round(w / 4.06)
                    special = {}
                    if i in ((1, 2, 3) if north else (3, 4, 5)):
                        special[n // 2] = {0: (0.16, "Door")}
                    if i == 7:
                        # Two full-height projecting porticoes per west wall.
                        for j in [0, n - 1]:
                            special[j] = {0: (0, None), 1: (0, None)}
                    wall(w, 11.86, cabinet, n, B, state, special)
                    if i == 7:
                        for x in [5.92, w - 5.92]:
                            for offset in [-5.16, -2.61, 2.61, 5.16]:
                                at("Ionic", x + offset, -0.71)
                            block(x, -0.145, 0, 9.78, 0.43, 10.36, B)
                            arch(x, -0.354, 6.21, 3.54, 3.52, 0.392, 0.43, M)
                            box(x, -0.827, 10.86, 11.929, 2.023, 0.831, M)
                            gable(x, -0.087, 11.59, 11.981, 2.73, 1.66, True)
                    if state == "cabinet":
                        for j in range(1, n):
                            box(j * w / n, -0.437, 11.48, 0.57, 0.53, 0.648, M)
                            for a in [-0.15, 0, 0.15]:
                                box(j * w / n + a, -0.735, 11.48, 0.058, 0.099, 0.46, L)
            if north:
                hip([pairs[2], pairs[3], pairs[6], pairs[7]], 11.86, 2.81)
                hip([pairs[0], pairs[1], pairs[2], pairs[7]], 11.86, 2.78, 1)
                hip([pairs[4], pairs[5], pairs[6], pairs[3]], 11.86, 2.75, 1)
                for x in [1669, 1682, 1698, 1716, 1734]:
                    flue(x, 67, 13.43)
            else:
                hip([pairs[0], pairs[1], pairs[4], pairs[5]], 11.86, 2.68)
                hip([pairs[0], pairs[5], pairs[6], pairs[7]], 11.86, 2.67, 1)
                hip([pairs[4], pairs[1], pairs[2], pairs[3]], 11.86, 2.68, 1)
                for x in [1668, 1687, 1707, 1726]:
                    flue(x, 163, 13.33)
    with group("Colonnade", 1736, 114, "Cabinet"):
        # Two ranks of five Ionic supports. The passage runs beside the middle pair.
        with edge((1739, 123.2), (1740.9, 105.4)) as w:
            for y in [1.32, 5.84]:
                for j in range(5):
                    at("Ionic", 1.24 + (w - 2.48) * j / 4, y)
            box(w / 2, 3.53, 11.068, w + 0.367, 7.53, 1.19, B)
            hull(w / 2, 3.53, 11.068, w + 0.367, 7.53, 1.19)
            for y in [-0.25, 7.41]:
                box(w / 2, y, 10.568, w + 0.223, 0.675, 0.25, M)
                box(w / 2, y, 11.717, w + 0.323, 0.989, 0.376, M)
                for j in range(17):
                    x = (j + 0.5) * w / 17
                    box(x, y, 11.064, 0.552, 0.552, 0.639, M)
                    for a in [-0.145, 0, 0.145]:
                        box(
                            x + a,
                            y + (0.308 if y > 0 else -0.308),
                            11.064,
                            0.068,
                            0.084,
                            0.53,
                            L,
                        )
            for j in range(4):
                x = 1.24 + (w - 2.48) * (j + 0.5) / 4
                box(x, 3.54, 10.462, 3.177, 3.346, 0.107, M)
                post(x, 3.54, 10.284, 0.166, 0.51, L, 16)
            box(w / 2, 3.53, 11.931, w + 0.53, 8.094, 0.088, H)
            for i in S:
                with move(w / 2 + i * 4.29, 1.5, 0, i * pi / 2):
                    for j in range(18):
                        x = (j + 0.5) * 0.177
                        post(x, 0, 0, 3.68, 0.041, I, 6)
                        post(x, 0, 3.68, 0.237, 0.088, D, 6, 0.007)
                    for z in [0.21, 1.356, 3.41]:
                        box(1.59, 0, z, 3.19, 0.126, 0.089, I)
                    hull(1.59, 0, 1.762, 3.19, 0.156, 3.525)


def back_ranges():
    # Three-storey service range, turned wings around an open stable yard.
    p = survey["Stable"]
    with group("Stables", 1695, 206, "Services"):
        ceiling(p, 13.54)
        for i, (a, b) in enumerate(zip(p, p[1:] + p[:1])):
            with edge(a, b) as w:
                if w < 2.78:
                    block(w / 2, 0.345, 0, w, 0.694, 13.54, R, True)
                    continue
                n = round(w / 3.716)
                line = serv
                if i in (5, 9):
                    line = [(0.51, "StableArch"), (5.42, "CourtSash"), (9.71, "Small")]
                special = {n // 2: {0: (0.18, "Door")}} if i in (5, 8, 9, 13) else {}
                wall(w, 13.54, line, n, R, "stable", special)
                if i in (14, 18):
                    for s in S:
                        at("Drain", w * 0.5 + s * w * 0.337, -0.23)
                    box(w / 2, 0, 13.96, w * 0.42, 0.677, 0.986, B)
                    box(w / 2, -0.053, 14.54, w * 0.426, 1.014, 0.18, M)
        hip([p[15], p[9], p[10], p[13]], 13.54, 2.32, 1)
        hip([p[15], p[18], p[6], p[9]], 13.54, 2.35)
        hip([p[6], p[18], p[0], p[1]], 13.54, 2.52, 1)
        hip([p[10], p[11], p[12], p[13]], 13.54, 1.304)
        for x, y in [
            (1668, 189),
            (1668, 213),
            (1681, 227),
            (1703, 231),
            (1720, 205),
            (1722, 191),
        ]:
            flue(x, y, 15.23)
    # Wing Z. Distinct from the late theatre building at the SW corner.
    p = survey["WingZ"]
    with group("RearWing", 1694, 257, "Services"):
        ceiling(p, 9.132)
        for i, (a, b) in enumerate(zip(p, p[1:] + p[:1])):
            with edge(a, b) as w:
                if w < 2.86:
                    block(w / 2, 0.35, 0, w, 0.7, 9.132, R, True)
                    continue
                n = round(w / 3.93)
                wall(
                    w,
                    9.132,
                    plain,
                    n,
                    R,
                    "",
                    {n // 2: {0: (0.14, "Door")}} if i in (7, 14) else {},
                )
        hip([p[9], p[13], p[5], p[8]], 9.132, 1.76)
        hip([p[0], p[1], p[2], p[13]], 9.132, 1.994, 1)
        flue(1687, 253, 10.14)
        flue(1704, 264, 10.22)
    # Curved service wing between the house and the southern edge of the garden.
    p = survey["WingK"]
    with group("ServiceArc", 1606, 194, "Services"):
        ceiling(p, 9.04)
        for i, (a, b) in enumerate(zip(p, p[1:] + p[:1])):
            with edge(a, b) as w:
                n = max(1, round(w / 3.917))
                special = {n // 2: {0: (0.16, "Door")}} if i in (2, 11, 15) else {}
                wall(w, 9.04, plain, n, B, "hall" if 8 <= i <= 15 else "", special)
                if i in range(8, 16):
                    for t in (0, w):
                        block(t, -0.046, 0.66, 0.399, 0.264, 7.66, M)

        def resample(pts):
            lengths = [0]
            for a, b in zip(pts, pts[1:]):
                lengths.append(lengths[-1] + dist(a, b))
            for j in range(37):
                x = lengths[-1] * j / 36
                i = next(
                    (k for k in range(len(pts) - 1) if lengths[k + 1] >= x),
                    len(pts) - 2,
                )
                f = (x - lengths[i]) / (lengths[i + 1] - lengths[i])
                yield tuple(v + (u - v) * f for v, u in zip(pts[i], pts[i + 1]))

        last = None
        for a, b in zip(resample(p[8:17]), resample(p[7::-1] + [p[18], p[17]])):
            row = verts(
                [
                    (a[0], -a[1], 9.04),
                    ((a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, 11.42),
                    (b[0], -b[1], 9.04),
                ]
            )
            if last:
                for j in range(2):
                    face([last[j], row[j], row[j + 1], last[j + 1]], H)
            last = row
        for x, y in [(1609, 169), (1619, 192), (1616, 212), (1601, 229)]:
            flue(x, y, 10.31)


def generate():
    components()
    palace()
    office()
    back_ranges()
    lost_services()


def lost_services():
    # Projected from the demolition plan and the pre-war plan, not present in the modern OSM ring.
    for name, x1, y1, x2, y2 in service_bounds():
        with group(name, (x1 + x2) / 2, (y1 + y2) / 2, "Services"):
            industrial = name == "Power"
            p = [(x1, y2), (x2, y2), (x2, y1), (x1, y1)]
            for i, (a, b) in enumerate(zip(p, p[1:] + p[:1])):
                with edge(a, b) as length:
                    n = round(length / (4.55 if industrial else 3.819))
                    fenestration = (
                        [(0.718, "High"), (6.277, "CourtSash"), (10.006, "Small")]
                        if industrial
                        else serv
                    )
                    special = {n // 2: {0: (0.14, "Door")}} if i in (0, 2) else {}
                    wall(length, 13.61, fenestration, n, R, "stable", special)
            roof(x1, y1, x2, y2, 13.61, 2.079)
            for x in [x1 + 8, x2 - 6]:
                flue(x, (y1 + y2) * 0.5, 15.25)
            if industrial:
                for x in [x1 + 1.6, x2 - 1.6]:
                    block(x, -y1, 0, 1.25, 1.299, 14.22, R, True)
                    box(x, -y1, 14.21, 1.52, 1.51, 0.25, M)
            else:
                with edge((x2, 233.881), (1660.88, 233.881)) as w:
                    for side in S:
                        block(
                            w * 0.5 + side * (w * 0.5 - 0.546),
                            0,
                            0,
                            1.094,
                            1.09,
                            4.17,
                            B,
                            True,
                        )
                        box(
                            w * 0.5 + side * (w * 0.5 - 0.546),
                            0,
                            4.161,
                            1.31,
                            1.323,
                            0.245,
                            M,
                        )
