"""Historic railings, forecourt basin, memorials. Never generate a street or a shared ground surface."""

from math import cos, sin, pi, tau, dist
from kit import place, module, turned, tube, Wall, G, I
from cathedral import part, site, frame
from statuary import marshal
from siteplan import monuments, path, pool, park


def arc_points(pts, count):
    lens = [dist(a, b) for a, b in zip(pts, pts[1:])]
    out = []
    for j in range(count):
        d = sum(lens) * j / (count - 1)
        for a, b, l in zip(pts, pts[1:], lens):
            if d <= l + 0.0001:
                out.append(tuple(x + (y - x) * d / l for x, y in zip(a, b)))
                break
            d -= l
    return out


def iron():
    w = module("FencePier")
    turned(
        w,
        0,
        0,
        [
            (-0.09, 0.76),
            (0.65, 0.76),
            (0.71, 0.61),
            (0.91, 0.662),
            (0.98, 0.59),
            (3.98, 0.59),
            (4.13, 0.72),
            (4.36, 0.71),
            (4.47, 0.56),
        ],
        "Red",
        32,
    )
    for j in range(12):
        u = frame(w.b, 0, 0, j * tau / 12)
        u.block(-0.083, 0.083, 0.554, 0.611, 0.99, 4.03, "Red")
    turned(
        w,
        0,
        0,
        [
            (4.89 + 0.47 * sin(k * pi / 24), 0.47 * cos(k * pi / 24))
            for k in range(-11, 12)
        ],
        G,
        24,
    )
    w.block(-0.58, 0.58, -0.58, 0.58, -0.08, 4.47, G, True, False)
    w = module("FenceGrille")
    w.block(-6.3, 6.3, -0.48, 0.48, -0.1, 0.64, G)
    w.block(-6.3, 6.3, -0.51, 0.51, 0.64, 0.74, "Red")
    w.block(-6.3, 6.3, -0.32, 0.32, -0.09, 4, G, True, False)
    for z in (0.79, 3.54, 4.06):
        w.block(-6.28, 6.28, -0.076, 0.076, z, z + 0.104, I)
    for i in range(-34, 35):
        x = i * 0.164
        w.block(x - 0.018, x + 0.018, -0.024, 0.024, 0.77, 4.19, I)
        turned(
            w,
            x,
            0,
            [
                (4.098, 0.041),
                (4.175, 0.045),
                (4.222, 0.022),
                (4.279, 0.049),
                (4.452, 0.004),
            ],
            I,
            6,
        )
    for x in (-5.85, 0, 5.85):
        for s in (-1, 1):
            if x * s > 0:
                continue
            for k in (-1, 1):
                tube(
                    w,
                    [
                        (x, 0.054, 2.24 + 0.92 * k),
                        (x + 0.93 * s, 0.054, 2.24 + 0.34 * k),
                        (x + 1.86 * s, 0.054, 2.24),
                    ],
                    0.047,
                    I,
                )
                for i in range(4):
                    a = 0.31 + i * 0.286
                    tube(
                        w,
                        [
                            (
                                x + s * (a + 0.19 * cos(j * 0.32)),
                                0.081,
                                2.24 + k * (0.191 + 0.194 * sin(j * 0.32)),
                            )
                            for j in range(21)
                        ],
                        0.024,
                        I,
                        6,
                    )
        if not x:
            for j in range(12):
                a = j * tau / 12
                tube(
                    w,
                    [
                        (r * cos(a), 0.12, r * sin(a) + 2.24)
                        for r in (0.09, 0.28, 0.441)
                    ],
                    [0.048, 0.086, 0.029],
                    I,
                )
    for i in range(-12, 13):
        tube(
            w,
            [
                (i * 0.43 + 0.197 * cos(k * 0.38), 0.044, 3.865 + 0.216 * sin(k * 0.38))
                for k in range(18)
            ],
            0.023,
            I,
            5,
        )
    # The two unoccupied terminations, not the unrealised statues, are visible on
    # Plate 6. Their plan controls are w1216689589 and w1216689591.
    v = module("FenceTermination")
    for start, end, rx, ry, m in [
        (-0.08, 0.38, 1.26, 2.60, G),
        (0.38, 0.57, 1.21, 2.51, "Red"),
        (0.57, 0.84, 1.14, 2.43, G),
        (0.84, 1.07, 1.08, 2.3, "Red"),
        (1.07, 4.14, 0.98, 2.19, "Red"),
        (4.14, 4.33, 1.056, 2.28, G),
        (4.33, 4.54, 1.143, 2.42, "Red"),
        (4.54, 4.81, 1.25, 2.55, G),
        (4.81, 4.88, 1.255, 2.56, "Frost"),
    ]:
        v.block(-rx, rx, -ry, ry, start, end, m)
    v.block(-1.23, 1.23, -2.55, 2.55, -0.08, 4.88, G, True, False)
    place("FenceTermination", site, 83.52, 54.15, rot=-5)
    place("FenceTermination", site, 79.31, -51.48, rot=5)
    p = arc_points(path("151672020"), 14)
    for x, y in p:
        place("FencePier", site, x, y)
    for a, b in zip(p, p[1:]):
        u = Wall(site.b, a, b)
        place("FenceGrille", u, u.length / 2, scale=(u.length / 12.6, 1, 1))


def park_modules():
    w = module("Railing")
    for z in (0.24, 0.88):
        w.block(-1, 1, -0.027, 0.027, z, z + 0.045, I)
    w.block(-1, 1, -0.05, 0.05, -0.05, 0.963, I, True, False)
    for j in range(12):
        x = -1 + j / 6
        turned(
            w, x, 0, [(0.152, 0.019), (0.977, 0.019), (1, 0.042), (1.112, 0.004)], I, 6
        )
    turned(
        w,
        -1,
        0,
        [
            (0.01, 0.087),
            (0.12, 0.087),
            (0.18, 0.056),
            (0.98, 0.043),
            (1.04, 0.081),
            (1.14, 0.043),
        ],
        I,
        8,
    )
    w = module("GardenBed")
    for j in range(48):
        a = j * tau / 48
        r = 1.99 + 0.08 * sin(j * 6.738)
        turned(
            w,
            r * cos(a),
            r * sin(a),
            [(0, 0.37), (0.16, 0.29), (0.212, 0.073)],
            "Frost",
            6,
        )
    turned(w, 0, 0, [(0, 2.06), (0.17, 1.94), (0.22, 0.1)], "Earth", 36)
    for s in (-1, 1):
        for x, y in [(9, 71), (15, 81), (13, 93), (22, 112), (12, 118), (29, 118)]:
            place("GardenBed", site, x * s, y, 0.092, (1.9, 1.63, 1))
    for j, (a, b) in enumerate(zip(park, park[1:] + park[:1])):
        u = Wall(site.b, a, b)
        # Maintain the existing central walk, secondary gates and links to the avenue.
        n = max(1, round(u.length / 2))
        for k in range(n):
            x, y, _ = u.at(u.length * (k + 0.5) / n, 0, 0)
            if (
                abs(x) < 7
                or (y > 125 and abs(abs(x) - 27) < 3.3)
                or min(dist((x, y), p) for p in monuments.values()) < 8
            ):
                continue
            place(
                "Railing",
                u,
                u.length * (k + 0.5) / n,
                0,
                0.09,
                (u.length / n / 2, 1, 1),
            )


def make():
    iron()
    park_modules()
    w = module("Chain")
    turned(
        w,
        -0.916,
        0,
        [
            (0.17, 0.155),
            (0.25, 0.155),
            (0.344, 0.123),
            (0.79, 0.083),
            (0.863, 0.141),
            (0.99, 0.112),
            (1.052, 0.08),
            (1.13, 0.098),
            (1.2, 0.042),
        ],
        I,
        14,
    )
    for j in range(25):
        x = (j - 12) * 0.074
        tube(
            w,
            [
                (
                    x + 0.068 * cos(t * 0.62832),
                    0.036 * sin(t * 0.62832) if j % 2 else 0,
                    0.649
                    + 0.312 * x * x
                    + (0.036 * sin(t * 0.62832) if not j % 2 else 0),
                )
                for t in range(11)
            ],
            0.011,
            I,
            5,
        )
    w.block(-0.92, 0.92, -0.078, 0.078, -0.01, 1.04, I, True, False)
    for name, (x, y) in monuments.items():
        marshal(name)
        p = part("Shell" + name, x, y)
        for b, t, r, m in [
            (-0.12, 0.21, 2.32, G),
            (0.21, 0.41, 2.01, G),
            (0.41, 0.6, 1.8, "Red"),
            (0.6, 0.69, 1.68, "Red"),
            (0.69, 0.86, 1.47, G),
            (0.86, 3.08, 1.31, "Red"),
            (3.08, 3.18, 1.44, G),
            (3.18, 3.34, 1.58, "Red"),
            (3.34, 3.45, 1.42, G),
        ]:
            p.block(-r, r, -r, r, b, t, m, True)
        place(name, site, x, y, 3.45)
        for j in range(24):
            a = tau * j / 24
            v = frame(p.b, -7 * sin(a), 7 * cos(a), a)
            place("Chain", frame(site.b, x + v.x, y + v.y, a))
            v.block(-0.936, 0.936, -0.187, 0.187, -0.04, 0.193, G)
        nameplate(name, p)
    p = part("ShellBasin", *pool)
    p.ring(0, 0, 0.09, 0.19, 4.8, 4.8, "Slush", 64)
    for j in range(48):
        a = j * tau / 48
        v = frame(p.b, -4.76 * sin(a), 4.76 * cos(a), a)
        v.block(-0.328, 0.328, -0.275, 0.275, 0.047, 0.478, "Red", True)
        v.block(-0.337, 0.337, -0.32, 0.32, 0.478, 0.553, "Frost")
    turned(p, 0, 0, [(0.19, 0.51), (0.36, 0.63), (0.57, 0.4), (0.77, 0.21)], G)


def nameplate(k, w):
    import lettering

    lettering._CHARS.update(
        {
            "Ф": [
                lettering._stem(43),
                [
                    (43 + 41 * cos(i * pi / 8), 50 + 31 * sin(i * pi / 8), 10)
                    for i in range(17)
                ],
            ],
            "1": [[(10, 81, 8), (33, 99, 12), (33, 3, 13)], lettering._bar(13, 54, 4)],
            "8": [
                [
                    (32 + 27 * cos(i * pi / 8), z + 24 * sin(i * pi / 8), 10)
                    for i in range(17)
                ]
                for z in (25, 75)
            ],
            "2": [
                [
                    (4, 78, 11),
                    (13, 93, 9),
                    (35, 98, 11),
                    (52, 82, 12),
                    (48, 60, 11),
                    (4, 5, 10),
                    (58, 5, 12),
                ]
            ],
            "3": [
                [
                    (5, 88, 10),
                    (27, 99, 11),
                    (53, 86, 11),
                    (49, 64, 11),
                    (27, 53, 9),
                    (52, 41, 11),
                    (55, 18, 11),
                    (34, 4, 11),
                    (4, 13, 10),
                ]
            ],
            "4": [lettering._stem(45), [(45, 99, 9), (3, 30, 9), (62, 30, 10)]],
            "5": [
                [
                    (53, 94, 12),
                    (12, 94, 12),
                    (9, 53, 9),
                    (34, 56, 10),
                    (53, 42, 12),
                    (53, 17, 11),
                    (34, 4, 11),
                    (4, 12, 10),
                ]
            ],
        }
    )
    for j, text in enumerate(
        [
            "ФЕЛЬДМАРШАЛУ",
            "КНЯЗЮ",
            "КУТУЗОВУ СМОЛЕНСКОМУ" if k == "Kutuzov" else "БАРКЛАЮ ДЕ ТОЛЛИ",
            "1812" if k == "Kutuzov" else "1812 1813 1814 И 1815",
        ]
    ):
        lettering.TEXT = [text]
        lettering.WIDTH = [min(len(text) * 0.124, 2.25)]
        v = lettering.inscription(0)
        w.b.add(
            [(x, y * 0.162 + 1.309, z * 0.18 + 2.36 - j * 0.22) for x, y, z in v.verts],
            v.faces,
            "Gold",
        )
