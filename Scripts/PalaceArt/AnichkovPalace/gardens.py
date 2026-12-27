"""Landscape, formal approaches, gates, Rossi pavilions and unloaded review floor."""

from order import *
from random import Random
from palace import railing


def warrior():
    begin("Guard")
    block(0, 0, 0, 1.08, 0.96, 0.35, L)
    # Contrapposto, short tunic, body armour, cuirass, cloak and crested helmet.
    for j in S:
        foot = (j * 0.216, -0.038 + j * 0.096, 0.448)
        knee = (j * 0.16, -0.107 + j * 0.11, 1.045)
        hip = (j * 0.144, 0, 1.628)
        box(foot[0], foot[1] - 0.063, foot[2], 0.247, 0.465, 0.194, L, bevel=0.049)
        rod(foot, knee, 0.092, M, 10, 0.143)
        rod(knee, hip, 0.128, M, 10, 0.162)
        globe(*knee, 0.132, M, 8)
    spin(
        0,
        0,
        [
            (1.267, 0.445),
            (1.44, 0.381),
            (1.618, 0.31),
            (1.739, 0.361),
            (1.893, 0.3),
            (2.228, 0.442),
            (2.39, 0.319),
            (2.475, 0.122),
        ],
        M,
        13,
        ratio=0.644,
    )
    for i in range(-4, 5):
        rod((i * 0.087, -0.168, 1.263), (i * 0.059, -0.157, 1.682), 0.043, L, 6, 0.019)
    spin(
        0.072,
        0,
        [
            (2.369, 0.112),
            (2.501, 0.137),
            (2.603, 0.192),
            (2.794, 0.214),
            (2.913, 0.093),
        ],
        M,
        11,
    )
    spin(
        0.065,
        0,
        [(2.738, 0.226), (2.801, 0.257), (2.964, 0.188), (3.029, 0.064)],
        L,
        12,
    )
    box(0.062, -0.188, 2.669, 0.073, 0.106, 0.091, M, bevel=0.02)
    pipe(
        [
            (0.053, -0.254, 2.844),
            (0.053, -0.168, 3.151),
            (0.053, 0.108, 3.159),
            (0.053, 0.299, 2.902),
        ],
        0.065,
        M,
        7,
    )
    for side in S:
        p = (side * 0.349, 0, 2.247)
        q = (side * 0.48, -0.01, 1.896)
        e = (side * 0.546, -0.263, 2.233 if side < 0 else 1.775)
        rod(p, q, 0.157, M, 10, 0.119)
        rod(q, e, 0.121, M, 9, 0.087)
        globe(*e, 0.106, M, 8)
    rod((-0.549, -0.256, 0.348), (-0.549, -0.256, 3.48), 0.032, I, 6)
    rod((0.493, -0.2, 1.59), (0.493, -0.31, 1.59), 0.456, L, 16)
    globe(0.493, -0.333, 1.59, 0.111, M, 10)
    spin(
        -0.18, 0.192, [(0.578, 0.304), (1.462, 0.414), (2.34, 0.234)], L, 10, ratio=0.44
    )


def pavilion():
    warrior()
    for north, y, d in [(True, 67.18, 19.74), (False, 158.71, 21.64)]:
        k = "RossiNorth" if north else "RossiSouth"
        x = 1516.92 if north else 1517.56
        with group(k, 1512, y, "Garden"):
            with edge((1503.16, y - d / 2), (1503.16, y + d / 2)) as length:
                niche = {i: {0: (0, None)} for i in [1, 2, 4, 5]}
                wall(length, 8.316, [(1.257, "Apsis")], 7, B, "pavilion", niche)
                for i in (0, 1, 3, 4, 6, 7):
                    column(i * length / 7, -0.394, 0.529, 6.744, 0.403)
                for i in [1, 2, 4, 5]:
                    xw = length * (i + 0.5) / 7
                    box(xw, -0.036, 3.54, 1.957, 0.164, 4.717, L)
                    arch(xw, -0.102, 4.923, 1.017, 0.956, 0.104, 0.25, M)
                    block(xw, -0.516, 0, 1.499, 1.244, 1.267, L, True)
                    box(xw, -0.55, 1.26, 1.607, 1.3, 0.143, M)
                    at("Guard", xw, -0.633, 1.31)
                    # Trophies in the frieze above the figures.
                    rod((xw, -0.119, 6.626), (xw, -0.288, 6.626), 0.428, M, 18)
                    for j in S:
                        for dz in [-0.27, 0.1, 0.414]:
                            rod(
                                (xw, -0.177, 6.447),
                                (xw + 0.957 * j, -0.177, 6.626 + dz),
                                0.057,
                                M,
                                6,
                            )
                railing(length, -0.076, 8.466, round(length / 0.392))
                for j in [0, 1, 3, 4, 6, 7]:
                    block(length * j / 7, 0, 8.317, 0.72, 0.68, 1.116, M)
            for s in S:
                a = (1503.15, y + s * d / 2)
                b = (x, y + s * d / 2)
                with edge(*((a, b) if s > 0 else (b, a))) as w:
                    wall(
                        w,
                        8.316,
                        [(1.362, "Apsis")],
                        3,
                        B,
                        "pavilion",
                        {1: {0: (0, None)}} if s == (1 if north else -1) else {},
                    )
                    railing(w, -0.076, 8.466, round(w / 0.46))
                    for i in [0.06, 0.342, 0.658, 0.94]:
                        column(i * w, -0.24, 0.5, 6.723, 0.414)
                    if s == (1 if north else -1):
                        block(w * 0.5, -0.51, 0, 1.65, 1.22, 1.304, M, True)
                        at("Guard", w * 0.5, -0.64, 1.291)
                block(
                    x - 0.34,
                    -y + s * (d / 2 + 5.73) / 2,
                    0,
                    0.68,
                    d / 2 - 5.73,
                    8.316,
                    B,
                    True,
                )
            pts = [
                (
                    x + 5.86 * cos(pi / 2 - i * pi / 5),
                    y + 5.86 * sin(pi / 2 - i * pi / 5),
                )
                for i in range(6)
            ]
            for j, (a, b) in enumerate(zip(pts, pts[1:])):
                with edge(a, b) as length:
                    wall(length, 8.316, [(0.99, "Apsis")], 1, B, "pavilion")
                    for i in range(6):
                        depth = (6 - i) * 0.332 + 0.44
                        flare = depth * tan(pi / 10)
                        ring = [
                            (-flare, -depth),
                            (length + flare, -depth),
                            (length, 0),
                            (0, 0),
                        ]
                        lower = verts([(u, v, 0.165 * i) for u, v in ring])
                        upper = verts([(u, v, 0.165 * (i + 1)) for u, v in ring])
                        face(upper, L)
                        face(lower[::-1], L)
                        for n in range(4):
                            face([lower[n - 1], lower[n], upper[n], upper[n - 1]], L)
                    hull(length * 0.5, -0.22, 0.495, length, 0.44, 0.99)
                    hull(length * 0.5, -1.436, 0.366, length, 1.992, 0.266, 4, 0.99)
                    column(0.049, -0.34, 0.491, 6.796, 0.413)
                    railing(length, -0.296, 8.731, 8)
                    block(0.033, -0.31, 8.554, 0.644, 0.698, 1.074, M)
            spin(
                x - 0.09,
                -y,
                [(8.22, 6.21), (8.56, 6.29), (8.62, 6.38), (8.75, 6.39)],
                M,
                32,
            )
            spin(x - 0.09, -y, [(8.751, 6.31), (9.677, 0.15)], T, 32)
            roof(1502.89, y - d / 2 - 0.22, x + 0.32, y + d / 2 + 0.22, 8.32, 1.986)


def rail():
    begin("Railing")
    block(0, 0, 0, 3.99, 0.45, 0.424, G, True)
    box(0, 0, 0.442, 4, 0.57, 0.113, M)
    for i in range(20):
        x = (i - 9.5) * 0.2
        post(x, 0, 0.48, 2.695, 0.029, I, 6)
        post(x, 0, 3.171, 0.174, 0.059, D, 5, 0.007)
        if i % 2 == 0:
            pipe(
                [
                    (
                        x + 0.1 + 0.119 * cos(k * pi / 4),
                        -0.021,
                        2.73 + 0.173 * sin(k * pi / 4),
                    )
                    for k in range(9)
                ],
                0.023,
                I,
                5,
            )
    for z in [0.61, 2.531, 2.948]:
        box(0, 0, z, 4, 0.104, 0.096, I)
    hull(0, 0, 1.793, 4, 0.128, 2.646)
    begin("Pier")
    for z, w, h, t in [
        (0, 1.04, 0.55, G),
        (0.56, 0.879, 2.79, M),
        (3.35, 1.046, 0.217, L),
        (3.567, 1.203, 0.163, M),
    ]:
        block(0, 0, z, w, w, h, t)
    hull(0, 0, 1.82, 0.991, 0.991, 3.64)
    spin(
        0,
        0,
        [
            (3.73, 0.266),
            (3.887, 0.155),
            (4.032, 0.29),
            (4.247, 0.347),
            (4.45, 0.185),
            (4.473, 0.242),
        ],
        I,
        12,
    )
    begin("Leaf")
    for i in range(14):
        x = 0.092 + i * 0.181
        post(x, 0, 0.064, 3.786, 0.034, I, 6)
        post(x, 0, 3.838, 0.199, 0.073, D, 6, 0.006)
        if i in (0, 13):
            box(x, 0, 2, 0.119, 0.152, 4, I)
    for z in [0.138, 0.87, 3.226, 3.685]:
        box(1.263, 0, z, 2.543, 0.137, 0.099, I)
    for j in [-1, 1]:
        if j == 1:
            pipe(
                [
                    (
                        1.27 + 0.79 * cos(pi * i / 12),
                        -0.096,
                        2.02 + 0.828 * sin(pi * i / 12),
                    )
                    for i in range(25)
                ],
                0.042,
                I,
                6,
            )
        pipe(
            [
                (
                    1.266 + j * (0.461 + 0.319 * cos(i * 0.28)),
                    0.013,
                    1.621 + 0.59 * sin(i * 0.28) + 0.033 * i,
                )
                for i in range(24)
            ],
            0.032,
            D,
            6,
        )
    hull(1.259, 0, 2, 2.518, 0.14, 4)


def enclosure(p, q, solid=True):
    with edge(p, q) as w:
        if solid:
            block(w / 2, 0, 0, w + 0.03, 0.61, 3.92, B, True)
            box(w / 2, 0, 0.342, w + 0.058, 0.736, 0.678, G)
            box(w / 2, 0, 3.857, w + 0.08, 0.825, 0.292, M)
            box(w / 2, 0, 4.007, w + 0.075, 0.884, 0.087, H)
            for i in range(round(w / 5) + 1):
                block(i * w / max(1, round(w / 5)), 0, 0, 0.589, 0.79, 3.89, M)
        else:
            n = round(w / 4.44)
            for i in range(n):
                at("Railing", w * (i + 0.5) / n, sx=w / n / 4)
                if i:
                    at("Pier", w * i / n)


def pair_gate():
    # Paired one-bay porticoes either side of the open carriage way.
    begin("Gatehouse")
    for i in S:
        x = i * 4.596
        for sign in S:
            column(x + sign * 1.249, -0.441, 0.007, 4.454, 0.377, False)
        for side in S:
            block(x + side * 1.406, 0.24, 0, 0.793, 0.672, 4.553, B, True)
        box(x, 0, 4.637, 4.148, 2.258, 0.401, M)
        box(x, 0, 4.969, 4.481, 2.524, 0.285, L)
        gable(x, -0.366, 5.201, 4.684, 0.962, 1.026)
        hull(x, 0, 4.878, 4.1, 2.19, 0.74)
        for j in range(9):
            post(x + (j - 4) * 0.228, 0.123, 0.036, 4.158, 0.039, I, 6)
        for z in [0.196, 2.35, 3.73]:
            box(x, 0.12, z, 2.01, 0.108, 0.13, I)
        hull(x, 0.071, 2.033, 2.162, 0.113, 4.066)
    for x, y, a in [
        (1573.88, 59.266, 2.682),
        (1646.78, 57.737, pi),
        (1645.67, 164.516, 0),
    ]:
        with pos(x, y, 0, a):
            at("Gatehouse")
            for s in S:
                at("Leaf", s * 2.674, 0.431, 0, pi / 2 if y < 100 else -pi / 2)
    with group("Boundaries", 1560, 114, "Garden"):
        enclosure((1516.8, 57.21), (1568.21, 56.59))
        enclosure((1579.61, 62.15), (1581.28, 66.43))
        enclosure((1581.28, 66.43), (1587.78, 69.28))
        enclosure((1631.38, 69.76), (1636.06, 60.728))
        enclosure((1636.06, 60.728), (1640.57, 57.74))
        enclosure((1653.06, 57.71), (1662.658, 56.98))
        enclosure((1631.1, 154.27), (1639.43, 164.61))
        enclosure((1651.95, 164.54), (1661.4, 164.37))
        enclosure((1503.12, 77.04), (1503.12, 109.41), False)
        enclosure((1503.12, 115.33), (1503.12, 147.98), False)
        for y in [109.41, 115.33]:
            at("Pier", 1503.118, -y)
            at("Leaf", 1503.6, -y)
        enclosure((1503.12, 169.49), (1504.79, 235.53))
        enclosure((1504.79, 235.53), (1596.91, 234.89))
    # Three-part service entrance on the Fontanka, including the two wickets.
    with group("Postern", 1733, 176, "Services"):
        with edge((1731.311, 180.71), (1733.597, 171.768)) as w:
            x = w * 0.5
            for s in S:
                block(x + s * (x - 0.269), 0.104, 0, 0.54, 0.968, 9.816, B, True)
                block(x + s * 2.692, 0.104, 0, 0.896, 0.968, 9.816, B, True)
                block(x + s * 3.579, 0.104, 2.756, 1.003, 0.968, 7.06, B, True)
                at("Leaf", x + s * 2.019, 0.72, 0, pi / 2)
            arch(x, 0.107, 3.667, 2.248, 2.248, 0, 0.97, B, cap=6.149)
            arch(x, -0.359, 3.667, 2.248, 2.248, 0.259, 0.26, M)
            hull(x, 0.101, 7.974, 4.48, 0.97, 3.648)
            for i in range(17):
                a = (i + 0.5) * pi / 17
                rod(
                    (x + 2.251 * cos(a), -0.466, 3.667 + 2.251 * sin(a)),
                    (x + 2.998 * cos(a), -0.466, 3.667 + 2.998 * sin(a)),
                    0.165,
                    M,
                    4,
                    0.228,
                )
            box(x, 0, 9.886, w + 0.229, 1.455, 0.341, M)
            for i in range(7):
                for s in S:
                    box(x + s * 2.693, -0.419, i * 0.45 + 0.31, 0.875, 0.16, 0.369, L)


def forest():
    # Bare tree geometry. Shared templates, non-colliding crowns. Only the trunks block.
    for j in range(3):
        rng = Random(j + 48)
        begin("Linden" + str(j))
        r = 0.241 + j * 0.047
        spin(
            0,
            0,
            [
                (0, r * 1.836),
                (0.56, r * 1.244),
                (1.723, r),
                (4.933, r * 0.828),
                (7.247, r * 0.431),
                (9.384, 0.081),
            ],
            A,
            10,
        )
        hull(0, 0, 2.5, r * 2.27, r * 2.27, 5, 8)

        def limb(start, a, h, length, r, level):
            stop = (
                start[0] + cos(a) * length,
                start[1] + sin(a) * length,
                start[2] + h,
            )
            rod(start, stop, r, A, 5, r * 0.45, False)
            if level:
                for s in S:
                    limb(
                        stop,
                        a + s * rng.uniform(0.31, 1.23),
                        h * rng.uniform(0.487, 0.91),
                        length * rng.uniform(0.441, 0.822),
                        r * 0.526,
                        level - 1,
                    )

        for k in range(12):
            z = 2.93 + k * 0.55
            limb(
                (0, 0, z),
                2.399 * k + j,
                rng.uniform(1.541, 3.217),
                rng.uniform(1.36, 2.493) * (1 - k * 0.049),
                0.122 - k * 0.006,
                3,
            )
    rng = Random(1701)
    points = [(1510 + (0.98 * j % 3), i) for j, i in enumerate(range(176, 231, 9))]
    points += [(x, 227 + rng.random() * 1.5) for x in range(1522, 1591, 9)]
    points += [(x, 62 + rng.random() * 1.2) for x in range(1526, 1563, 9)]
    points += [(1510, y) for y in [84, 92, 101, 124, 134, 141]]
    points += [
        (1528, 87),
        (1536, 89),
        (1541, 81),
        (1559, 88),
        (1567, 87),
        (1574, 97),
        (1577, 83),
        (1531, 144),
        (1535, 133),
        (1560, 142),
        (1574, 135),
        (1584, 175),
        (1587, 202),
        (1575, 189),
        (1549, 181),
        (1540, 193),
        (1546, 199),
        (1534, 168),
        (1524, 184),
        (1530, 205),
        (1556, 214),
        (1594, 185),
        (1594, 209),
        (1589, 216),
        (1585, 76),
        (1574, 147),
        (1583, 157),
    ]
    for j, (x, y) in enumerate(points):
        at("Linden" + str(j % 3), x, -y, 0, rng.uniform(0, tau))


def landscape():
    # Low, frosted winter lawns, unpaved perimeter and compacted granite paths.
    with group("Lawns", 1555, 146, "Garden"):
        for x, y, w, d in [
            (1552, 88.4, 27.56, 17.33),
            (1553, 137.46, 27.56, 18.42),
            (1559, 190, 39, 29.845),
        ]:
            spin(
                x,
                -y,
                [(0.004, w + 0.546), (0.087, w), (0.107, w * 0.946)],
                SN,
                48,
                ratio=d / w,
            )
        for y in [89, 137.9]:
            spin(1647.45, -y, [(0.01, 10.79), (0.121, 10.42)], SN, 32, ratio=0.691)
        for x, y, w, d in [(1703, 93, 12, 4.4), (1701, 138, 11.86, 5)]:
            spin(x, -y, [(0.01, w), (0.11, w - 0.31)], SN, 28, ratio=d / w)
        # Turf and paths are visual layers. The city owns the ground collision.
        face(
            verts(
                [
                    (1505.8, -234.16, 0.015),
                    (1586.2, -234.16, 0.015),
                    (1586.2, -59.04, 0.015),
                    (1505.8, -59.04, 0.015),
                ]
            ),
            "Frost",
        )
        for i, (a, b, w) in enumerate(
            [
                ((1503.12, 112.22), (1588.69, 111.82), 4.371),
                ((1520.24, 75.2), (1519.4, 142.33), 4.072),
                ((1519.4, 142.33), (1529.3, 147.45), 4.08),
                ((1529.3, 147.45), (1529.28, 166.68), 4.083),
                ((1529.28, 166.68), (1519.23, 177.68), 4.08),
                ((1519.23, 177.68), (1517.83, 216.14), 4.072),
                ((1581.3, 69.61), (1584.4, 163), 3.7),
                ((1529.28, 160.2), (1590.6, 161.9), 4.35),
            ]
        ):
            with edge(a, b) as length:
                face(
                    verts(
                        [
                            (0, -w / 2, 0.021 + i * 0.001),
                            (length, -w / 2, 0.021 + i * 0.001),
                            (length, w / 2, 0.021 + i * 0.001),
                            (0, w / 2, 0.021 + i * 0.001),
                        ]
                    ),
                    "Flags",
                )
        for y in [88.4, 137.46, 190]:
            x, w, d = (1552.5, 30.477, 20.23) if y < 150 else (1559, 41.361, 32.012)
            # Joined ribbon for the walks, continuous across the last segment.
            last = None
            for i in range(49):
                a = i * tau / 48
                row = verts(
                    [
                        (
                            x + (w + s * 1.341) * cos(a),
                            -y + (d + s * 1.34) * sin(a),
                            0.037 + (y - 88) * 0.0001,
                        )
                        for s in S
                    ]
                )
                if last:
                    face([last[0], last[1], row[1], row[0]], "Flags")
                last = row
    forest()
    with group("Court", 1613, 152, "Test"):
        # Demo only. No replacement terrain, road or water in the production set.
        block(1604, -148, -0.33, 258, 297, 0.33, "Flags", True)
        # A plain cyclorama floor behind the test pad for street-level views only.
        face(
            verts(
                [
                    (600, -1090, -0.42),
                    (2600, -1090, -0.42),
                    (2600, 900, -0.42),
                    (600, 900, -0.42),
                ]
            ),
            "Frost",
        )
        for a, b in [
            ((1499, 52), (1568, 52)),
            ((1580, 52), (1641, 52)),
            ((1652, 52), (1745, 52)),
        ]:
            with edge(a, b) as length:
                for i in range(round(length / 1.981)):
                    span = length / round(length / 1.981)
                    block(
                        (i + 0.5) * span, 2.035, 0, span - 0.016, 4.14, 0.079, L, True
                    )
                    box((i + 0.5) * span, 4.172, 0.044, span - 0.014, 0.241, 0.124, G)
        with edge(*survey["Bank"][1:3]) as w:
            block(w / 2 + 19, 23, -0.36, w + 43, 46, 0.33, "Flags", True)


def generate():
    stone.active = "Garden"
    pavilion()
    rail()
    pair_gate()
    landscape()
