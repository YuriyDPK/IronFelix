"""Triumphal arch, vault, Doric frieze, river gates and roof groups."""

from math import sin, cos, pi
from atelier import (
    models,
    kit,
    frame,
    place,
    along,
    turn,
    tube,
    skin,
    wreath,
    slab,
    crown,
    string,
    archivolt,
    arch,
    obstacle,
)


def trophies(w, x, y, z, r, anchor):
    # Naval trophies are modelled in shallow relief on the metopes.
    def line(points, rad):
        tube(w, [(x + dx * r, y + h * r, z + dz * r) for dx, h, dz in points], rad * r)

    for s in (-1, 1):
        line([(s * 0.8, 0.02, -0.73), (0, 0.08, 0), (-s * 0.88, 0.04, 0.86)], 0.065)
        if anchor:
            line(
                [
                    (0, 0.17, -0.74),
                    (s * 0.32, 0.16, -0.65),
                    (s * 0.65, 0.1, -0.38),
                    (s * 0.73, 0.04, -0.15),
                ],
                0.106,
            )
            line([(0, 0.1, 0.49), (s * 0.63, 0.07, 0.49)], 0.068)
        else:
            slab(
                w,
                [
                    (x + s * r * a, z + r * b)
                    for a, b in [
                        (0.12, 0.15),
                        (0.47, 0.67),
                        (0.96, 0.87),
                        (0.98, -0.28),
                        (0.51, -0.47),
                    ]
                ],
                y - 0.02,
                y + 0.07 * r,
                "Carving",
            )
    if anchor:
        line([(0, 0.18, -0.78), (0, 0.23, 0.69)], 0.1)
        line(
            [
                (0.145 * cos(i * pi / 6), 0.2, 0.69 + 0.145 * sin(i * pi / 6))
                for i in range(13)
            ],
            0.064,
        )
    else:
        line(
            [
                (0.65 * cos(i * pi / 10), 0.3, 0.65 * sin(i * pi / 10))
                for i in range(21)
            ],
            0.091,
        )
        tube(
            w,
            [(x, y + 0.38 * r, z + q * r) for q in (-0.579, -0.38, 0, 0.38, 0.579)],
            [r * v for v in (0.04, 0.378, 0.548, 0.378, 0.04)],
            "Carving",
            10,
        )


def order(w, a, b, d, count, rich=False):
    w.block(a, b, d - 0.29, d + 0.10, 14.18, 14.54, "Lime")
    w.block(a, b, d - 0.18, d + 0.164, 14.52, 14.615, "Lime")
    w.block(a, b, d - 0.26, d + 0.025, 14.61, 15.77, "Ochre")
    crown(w, a - 0.25, b + 0.25, d)
    pitch = (b - a - 0.58) / (count - 1)
    for i in range(count):
        x = a + 0.29 + i * pitch
        w.block(x - 0.30, x + 0.30, d + 0.02, d + 0.115, 14.6, 15.68, "Lime")
        for q in (-1, 0, 1):
            w.block(
                x + 0.219 * q - 0.068,
                x + 0.219 * q + 0.068,
                d + 0.08,
                d + 0.19,
                14.63,
                15.66,
                "Lime",
            )
        w.block(x - 0.34, x + 0.34, d + 0.06, d + 0.259, 15.61, 15.72, "Lime")
        w.block(x - 0.26, x + 0.26, d + 0.21, d + 0.865, 15.83, 16.088, "Lime")
        if rich:
            for j in range(6):
                w.ring(
                    x - 0.26 + j * 0.104,
                    d + 0.137,
                    14.4,
                    14.523,
                    0.04,
                    0.032,
                    "Carving",
                    7,
                )
            if i < count - 1:
                trophies(w, x + 0.5 * pitch, d + 0.04, 15.09, 0.465, i % 2)


def wing(w, x, y, z, s):
    for i in range(8):
        t = i / 7
        tube(
            w,
            [
                (x + s * a, y + b, z + c)
                for a, b, c in [
                    (0.09, 0.09, 0.09),
                    (0.37, 0.125, 0.23 - 0.21 * t),
                    (0.72, 0.1, 0.38 - 0.42 * t),
                    (1.19 - 0.26 * t, 0.07, 0.63 - 0.72 * t),
                    (1.41 - 0.34 * t, 0.04, 0.84 - 1.11 * t),
                ]
            ],
            [0.13, 0.12, 0.099, 0.063, 0.008],
            "Carving",
            6,
        )


def arms():
    w = kit("Escutcheon")
    for s in (-1, 1):
        wing(w, 0, 0.04, 0, s)
        tube(
            w,
            [
                (0, 0.13, 0.06),
                (s * 0.13, 0.26, 0.23),
                (s * 0.21, 0.19, 0.59),
                (s * 0.37, 0.20, 0.63),
                (s * 0.50, 0.19, 0.58),
            ],
            [0.18, 0.13, 0.099, 0.136, 0.015],
        )
        for i in range(4):
            tube(
                w,
                [
                    (s * 0.09, 0.03, -0.05),
                    (s * (0.22 + 0.045 * i), 0.11, -0.36),
                    (s * (0.51 - 0.103 * i), 0.045, -0.54 - i * 0.056),
                ],
                [0.08, 0.12, 0.038],
            )
    slab(
        w,
        [(-0.29, 0.21), (0.29, 0.21), (0.24, -0.26), (0, -0.415), (-0.24, -0.26)],
        0.08,
        0.32,
        "Carving",
    )
    wreath(w, 0, 0.32, -0.04, 0.189)


def pedestal(w, x):
    for z, b, r in [
        (-0.22, 0.19, 2.24),
        (0.19, 0.41, 1.96),
        (0.41, 0.70, 1.72),
        (0.70, 1.22, 1.56),
        (1.22, 1.45, 1.42),
        (1.45, 4.76, 1.33),
        (4.76, 4.95, 1.43),
        (4.95, 5.15, 1.59),
        (5.15, 5.30, 1.47),
    ]:
        w.block(x - r, x + r, 13.93 - r, 13.93 + r, z, b, "Granite", True)
    for j in range(1, 5):
        h = 1.45 + j * 0.66
        w.block(x - 1.34, x + 1.34, 12.59, 15.27, h, h + 0.018, "Shadow")
    place("Nymphs", x, 13.93, 5.3, 0, 1.05, 1.05, 1.12)


def grill(w):
    # Two open leaves in the reveal. Their collision remains outside the carriageway.
    for sign in (-1, 1):
        v = frame(w, sign * 2.965, -0.25, 90 * sign)
        a, b = sorted([0, 2.92 * sign])
        obstacle(v, a, b, -0.064, 0.064, 0, 4.35)
        for j in range(19):
            x = a + j * (b - a) / 18
            h = 4.2 + 0.22 * cos(j * pi / 9)
            turn(
                v,
                x,
                0,
                [(0.12, 0.021), (h, 0.021), (h + 0.04, 0.063), (h + 0.22, 0.006)],
                "Iron",
                6,
            )
        for z in (0.17, 0.47, 1.14, 3.54, 4.09):
            v.block(a, b, -0.046, 0.046, z, z + 0.068, "Iron")
        for j in range(9):
            x = a + (j + 0.5) * (b - a) / 9
            for z in (0.81, 3.86):
                tube(
                    v,
                    [
                        (x + 0.15 * cos(i * pi / 7), 0.015, z + 0.23 * sin(i * pi / 7))
                        for i in range(15)
                    ],
                    0.019,
                    "Iron",
                    5,
                )


def vault():
    w = kit("Coffer")
    for r, dep in ((0.462, 0.063), (0.389, 0.099)):
        tube(
            w,
            [
                (r * cos((i + 0.5) * pi / 4), dep, 0.95 * r * sin((i + 0.5) * pi / 4))
                for i in range(9)
            ],
            0.032,
            "Lime",
            5,
        )
    for j in range(8):
        a = j * pi / 4
        tube(
            w,
            [
                (r * cos(a), d, r * sin(a))
                for r, d in ((0.0, 0.07), (0.17, 0.115), (0.295, 0.044))
            ],
            [0.035, 0.069, 0.008],
            "Carving",
            5,
        )
    # Follow the intrados, with the flower facing the centre of curvature.
    w = kit("Barrel")
    source = models.pop("Coffer")
    for i in range(9):
        a = (i + 0.5) * pi / 9
        r = 3.046
        off = len(w.b.verts)
        for x, y, z in source.verts:
            w.b.verts.append(
                ((r - y) * cos(a) - x * sin(a), z, 4.95 + (r - y) * sin(a) + x * cos(a))
            )
        w.b.faces.extend(tuple(j + off for j in f) for f in source.faces)
        w.b.slots.extend(source.slots)
    for i in range(15):
        place("Barrel", 0, -6.76 + 0.966 * i, 0, 0, 1, 0.966, 1)


def triumph(w):
    arms()
    a = 14.315
    arch(frame(w, 0, 11.06), a, 3.05, 4.95, 22.95, 16.51)
    f = frame(w, 0, 11.92)
    arch(f, a, 4.85, 4.85, 0.86, 16.51)
    # Cut stone arch, recessed archivolt of military and naval trophies.
    archivolt(f, 4.84, 6.35, 4.85, -0.03, 0.026, "Lime")
    archivolt(f, 4.855, 6.35, 4.85, 0.018, 0.235, "Ochre", 39, 0.004)
    slab(
        f,
        [(-0.38, 9.69), (0.38, 9.69), (0.57, 11.28), (-0.57, 11.28)],
        0.0,
        0.314,
        "Lime",
    )
    for r in (3.08, 3.44, 4.39, 4.66):
        archivolt(f, r, r + 0.089, 4.95, -0.885, -0.739, "Lime")
    for i in range(-6, 7):
        t = pi / 2 + i * 0.224
        if i and abs(i) > 1:
            trophies(f, 3.95 * cos(t), -0.828, 4.95 + 3.95 * sin(t), 0.51, i % 2)
    place("Escutcheon", 0, 11.165, 8.955)
    for s in (-1, 1):
        x = s * 3.955
        f.block(x - 0.846, x + 0.846, -0.90, -0.792, 0.03, 4.94, "Lime")
        for z in (1.3, 2.48, 3.66):
            trophies(f, x, -0.775, z, 0.59, z != 2.48)
        l, r = sorted([s * 4.85, s * a])
        string(f, l, r)
        f.block(l, r, 0.0, 0.135, -0.21, 0.68, "Granite")
        for j in range(11):
            for i in range(11):
                left = l + (i - (j % 2) * 0.5) * 0.995
                f.block(
                    max(l, left),
                    min(r, left + 0.975),
                    -0.012,
                    0.067,
                    0.71 + 0.329 * j,
                    1.021 + 0.329 * j,
                    "Ochre",
                )
        pedestal(w, s * 9.18)
        cx = s * 9.18
        f.block(cx - 1.90, cx + 1.90, 0, 0.037, 12, 13.5, "Shadow")
        for i in (-1, 0, 1):
            wreath(f, cx + 1.18 * i, 0.15, 12.75, 0.48)
        for i in (-1, 1):
            turn(
                f,
                cx + 0.59 * i,
                0.127,
                [
                    (12.09, 0.032),
                    (12.80, 0.05),
                    (12.96, 0.102),
                    (13.1, 0.066),
                    (13.35, 0.012),
                ],
                "Carving",
                9,
            )
        for sy in (-1, 1):
            w.block(
                s * 12.69 - 1.51,
                s * 12.69 + 1.51,
                sy * 10.15 - 1.48,
                sy * 10.15 + 1.48,
                20.075,
                20.58,
                "Marble",
            )
            place(
                {
                    (-1, -1): "Warrior",
                    (-1, 1): "ElementHero1",
                    (1, -1): "ElementHero2",
                    (1, 1): "ElementHero3",
                }[s, sy],
                s * 12.69,
                sy * 10.15,
                20.58,
                -s * sy * 30 + (180 if sy < 0 else 0),
                1.18,
                1.18,
                4.30 / 3.35,
            )
    order(f, -a, a, 0, 19, True)
    rear = frame(w, 0, -11.89, 180)
    archivolt(rear, 3.05, 4.22, 4.95, -0.035, 0.17, "Ochre", 33, 0.005)
    order(rear, -a, a, 0, 19)
    for s in (-1, 1):
        order(frame(w, s * a, 0, -90 * s), -11.94, 11.94, 0, 16)
    w.block(-a, a, -11.89, 11.92, 16.505, 19.74, "Ochre")
    w.block(-a - 0.33, a + 0.33, -12.22, 12.25, 19.70, 20.08, "Lime")
    for z in (16.88, 19.48):
        w.block(-11.17, 11.17, 11.9, 12.07, z, z + 0.09, "Lime")
    place("Frieze", 0, 11.934, 17.0)
    place("Fame", 0, 12.04, 11.29, 0, 1.067, 1, 3 / 2.1)
    place("FameMirror", 0, 12.0, 11.29, 0, 1.067, 1, 3 / 2.1)
    grill(w)
    vault()


def dolphins():
    w = kit("Crest")
    for i in range(3):
        v = frame(w, 0, 0, i * 120)
        # Inverted dolphins, snouts down, tails interlaced on the pole.
        rings = [
            (2.35, 0.09, 0.08),
            (2.14, 0.18, 0.16),
            (2.0, 0.36, 0.33),
            (1.69, 0.55, 0.49),
            (1.38, 0.69, 0.43),
            (1.07, 0.89, 0.34),
            (0.72, 1.26, 0.26),
            (0.5, 1.74, 0.19),
            (0.32, 2.22, 0.13),
            (0.23, 2.43, 0.07),
        ]
        skin(
            v,
            [
                [
                    (
                        x + r * cos(j * pi / 7),
                        r * sin(j * pi / 7),
                        z + 0.6 * r * cos(j * pi / 7),
                    )
                    for j in range(14)
                ]
                for x, z, r in rings
            ],
            "Bronze",
            caps=True,
        )
        for s in (-1, 1):
            tube(
                v,
                [(0.29, 0.01, 2.23), (0.34, s * 0.27, 2.52), (0.49, s * 0.39, 2.8)],
                [0.08, 0.19, 0.015],
                "Bronze",
            )
            tube(
                v,
                [
                    (1.45, s * 0.32, 0.67),
                    (1.47, s * 0.54, 0.47),
                    (1.03, s * 0.64, 0.21),
                ],
                [0.1, 0.16, 0.026],
                "Bronze",
            )
            v.ring(1.95, s * 0.32, 0.43, 0.54, 0.06, 0.062, "Gilt", 8)
        tube(
            v,
            [(1.27, 0, 1.00), (1.12, 0.01, 1.4), (0.7, 0, 1.52)],
            [0.17, 0.18, 0.01],
            "Bronze",
        )


def river_gate(w):
    """Origin on front of the Neva elevation, facing the river."""
    arch(w, 11.7, 5.5, 5, 21, 16.51)
    for y, rot in [(0, 0), (-21, 180)]:
        f = frame(w, 0, y, rot)
        archivolt(f, 5.5, 6.8, 5, -0.05, 0.24, "Ochre", 37, 0.004)
        for s in (-1, 1):
            l, r = sorted([s * 5.5, s * 6.8])
            for i in range(10):
                f.block(l, r, -0.08, 0.24, 0.50 * i, 0.5 * i + 0.478, "Ochre")
            l, r = sorted([s * 5.5, s * 11.7])
            string(f, l, r)
            f.block(l, r, -0.07, 0.12, -0.2, 0.63, "Granite")
        order(f, -11.7, 11.7, 0, 16, y == 0)
    archivolt(w, 5, 5.6, 5, -20.3, -19.45, "Lime")
    w.block(-11.4, 11.4, -20.75, -0.26, 16.51, 20.26, "Ochre")
    for z, k in [(16.68, 0.22), (19.9, 0.18), (20.11, 0.38)]:
        w.block(-11.4 - k, 11.4 + k, -20.75 - k, k - 0.26, z, z + 0.16, "Lime")
    for s in (-1, 1):
        wreath(w, s * 7.61, -0.12, 18.3, 0.87)
        for j in range(2):
            tube(
                w,
                [
                    (
                        s * (7.58 + t * 0.55),
                        -0.036,
                        18.13 + sin(t * 0.72 + j) * 0.23 - j * 0.215,
                    )
                    for t in range(7)
                ],
                0.067,
            )
    turn(
        w,
        0,
        -10.5,
        [(20.22, 8.50), (22.55, 8.5), (22.64, 8.66), (22.76, 8.66)],
        "Ochre",
        48,
    )
    turn(
        w,
        0,
        -10.5,
        [
            (22.76, 8.78),
            (23.4, 5.2),
            (23.9, 5.2),
            (23.9, 4.2),
            (24.3, 4.2),
            (24.3, 2.6),
            (25.30, 2.6),
        ],
        "Slate",
        48,
    )
    along("Crest", w, 0, -10.5, 25.30)
    turn(
        w,
        0,
        -10.5,
        [(25.3, 0.18), (44.5, 0.07), (44.56, 0.116), (44.7, 0.056)],
        "Frame",
        10,
    )
    along("Fame", w, 0, 0.15, 11.93, 0, 1.14, 1, 1.08)
    along("FameMirror", w, 0, 0.105, 11.93, 0, 1.14, 1, 1.08)
