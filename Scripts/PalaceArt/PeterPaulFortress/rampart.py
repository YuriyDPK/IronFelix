"""Cross sections along paired outside/inside stations. Gates interrupt both faces."""

from base import *
from parts import figure

# Each item joins the last pair of the previous sector.
SECTORS = [
    ("Zotov", [(1, 119), (2, 118)]),
    ("Vasilevskaya", ["Vasily", (4, 113)]),
    ("Trubetskoy", [(5, 110), (12, 9), (14, 7), (15, 5), (16, 103)]),
    ("Ekaterininskaya", [(17, 99)]),
    ("Naryshkin", [(18, 98), (19, 95), (20, 91), (21, 90)]),
    ("Nevskaya", ["Neva", (23, 80)]),
    ("Gosudarev", [(24, 75), (29, 68), (39, 32), (41, 31)]),
    ("Petrovskaya", ["Peter", (51, 24)]),
    ("Menshikov", [(52, 22), (55, 20), (56, 19), (61, 18), (62, 14)]),
    ("Kronverkskaya", ["Kronverk", (65, 5)]),
    ("Golovkin", [(66, 4), (72, 2), (75, 0), (76, 142), (84, 140)]),
    ("Nikolskaya", ["Nikolsky", (92, 130)]),
    ("ZotovNorth", [(94, 129), (98, 128), (0, 127)]),
]


def guard(w, h):
    w.lathe(
        0,
        0,
        [
            (h - 2.5, 0.15),
            (h - 1.6, 0.67),
            (h - 1.1, 0.76),
            (h - 0.8, 1.16),
            (h - 0.5, 1.3),
            (h, 1.31),
            (h + 0.14, 1.21),
            (h + 2.42, 1.16),
            (h + 2.55, 1.32),
            (h + 2.73, 1.29),
        ],
        "RoseGrey",
        12,
    )
    w.lathe(
        0,
        0,
        [
            (h + 2.73, 1.33),
            (h + 2.9, 1.26),
            (h + 3.32, 1),
            (h + 3.6, 0.54),
            (h + 3.64, 0.18),
            (h + 4, 0.13),
        ],
        "RoseDark",
        16,
    )
    oval(w, 0, 0, h + 4.09, 0.21, 0.21, 0.21, "RoseGrey")
    for i in range(6):
        v = facing(w, 0, 0, i * pi / 3 + pi / 12)
        v.box(-0.09, 0.09, -1.23, -1, h + 0.7, h + 1.79, "Black")


def half(g, a, b, h, stone, far, stair=False):
    p = [a[0], b[0], b[1], a[1]]
    if not convex(outward(p)):
        # Kinks at the return behind a flank require two convex hulls.
        for tri in ears(p):
            pris(g, tri, -0.2, h, "RoseDark" if stone else "Clay", not far)
    else:
        pris(g, p, -0.2, h, "RoseDark" if stone else "Clay", not far)
    w = g.wall(*p[:2])
    q = g.wall(*p[2:])
    if far:
        w.box(0, w.w, -0.22, 0.47, h - 0.01, h + 1.1, "Quay")
        return
    m = "RoseGrey" if stone else "Lime"
    w.box(0, w.w, -0.31, 0.1, -0.15, 0.84, "RoseDark")
    w.box(0, w.w, -0.33, 0.16, 0.82, 1.02, m)
    if stone:
        n = max(1, round(w.w / 4))
        for i in range(n):
            w.instance(
                "Ashlar",
                (i + 0.5) * w.w / n,
                0,
                1.02,
                w.w / n / 4,
                1,
                (h - 1.51) / 5.88,
            )
    w.box(-0.06, w.w + 0.06, -0.31, 0.3, h - 0.58, h - 0.23, m)
    w.box(0, w.w, -0.1, 0.4, h - 0.23, h + 0.9, m, True)
    w.box(0, w.w, -0.22, 0.47, h + 0.9, h + 1.1, "Quay")
    q.box(0, q.w, -0.12, 0.06, 0.02, h - 0.23, "Lime")
    q.box(0, q.w, -0.21, 0.04, 0.05, 0.79, "Quay")
    q.box(0, q.w, -0.24, 0.11, h - 0.45, h + 0.04, "Chalk")
    n = max(1, round(q.w / 4.7))
    if q.w > 2.65:
        for i in range(n):
            x = (i + 0.5) * q.w / n
            q.instance(
                "Portal" if i % 6 == 2 else "Fan",
                x,
                -0.12,
                0.2 if i % 6 == 2 else 1.28,
                0.9,
                1,
                1.43 if i % 6 == 2 else 1.06,
            )
            if q.w > 7:
                q.box(x - 0.08, x + 0.08, -0.28, -0.04, h - 0.23, h + 0.75, "Clay")
    n = max(1, round(q.w / 2.5))
    for i in range(n):
        if not stair or i * q.w / n < q.w - 4:
            q.instance("Fence", (i + 0.5) * q.w / n, 0.05, h, q.w / (n * 2.5))
    if stone and w.w > 14:
        for i in range(round(w.w / 9)):
            w.instance(
                "Vault", (i + 0.5) * w.w / round(w.w / 9), -0.11, 1.0, 0.73, 0.77, 0.88
            )
    if stair:
        # Narrow external flights against the rear wall, 16 cm risers.
        for i in range(50):
            x = q.w - 21 + i * 0.36
            q.box(
                x,
                x + 0.362,
                -3.15,
                0.02,
                0,
                0.165 + (i + 1) * (h - 0.165) / 50,
                "Quay",
                True,
            )
        q.box(q.w - 3, q.w, -3.15, 0.02, 0, h, "Quay", True)
        pipe(
            q,
            [(q.w - 21, -3.06, 1.1), (q.w - 3, -3.06, h + 1), (q.w, -3.06, h + 1)],
            0.057,
            "Black",
        )
        for i in range(0, 51, 3):
            q.box(
                q.w - 21 + i * 0.36 - 0.04,
                q.w - 21 + i * 0.36 + 0.04,
                -3.1,
                -3,
                0.165 + i * (h - 0.165) / 50,
                1.16 + i * (h - 0.165) / 50,
                "Black",
            )


def gateway(g, k, h, far):
    w, L = gateframe(g, k)
    r = 2.48 if k in ("Peter", "Neva", "John") else 2.12
    if k == "Kronverk":
        r = 2.135
    z = 3.12 if k == "Peter" else 2.81
    w.box(-3.62, 3.62, 0, L, z + r, h, "Lime", not far)
    for s in (-1, 1):
        w.box(
            min(3.62 * s, r * s), max(3.62 * s, r * s), 0, L, 0, z + r, "Lime", not far
        )
    if far:
        w.box(-3.62, 3.62, -0.3, 1, h, h + 1.08, "Chalk")
        if k == "Peter":
            w.box(-4, 4, -0.79, 0.67, h, 14.4, "Lime")
            w.prism(
                [
                    (4.18 * cos(i * pi / 10), 14.38 + 2.01 * sin(i * pi / 10))
                    for i in range(11)
                ],
                -0.91,
                0.67,
                "Chalk",
            )
        if k in ["Neva", "John"]:
            w.prism([(-6.48, h + 1), (6.48, h + 1), (0, h + 3.26)], -1.6, 0.15, "Lime")
        return
    for i in range(20):
        a, b = pi * i / 20, pi * (i + 1) / 20
        w.prism(
            [
                (r * cos(a), z + r * sin(a)),
                (r * cos(a), z + r + 0.01),
                (r * cos(b), z + r + 0.01),
                (r * cos(b), z + r * sin(b)),
            ],
            0,
            L,
            "Lime",
        )
    for i in range(1, round(L / 3.6)):
        y = i * L / round(L / 3.6)
        w.arc(0, z, r - 0.14, r - 0.14, 0.18, y - 0.17, y + 0.17, "Chalk", 17)
        for s in (-1, 1):
            w.box(s * r - 0.14, s * r + 0.14, y - 0.17, y + 0.17, 0.145, z, "Chalk")
    for v, out in [(w, True), (facing(w, 0, L, pi), False)]:
        main = out and k == "Peter"
        neva = out and k == "Neva"
        m = "Granite" if neva else "Lime" if main or not out else "Clay"
        R = 8.15 if main else 6.46 if neva else 4.18
        top = 9.18 if main else h + 0.63
        for s in (-1, 1):
            u = s * (R + r) / 2
            v.box(u - (R - r) / 2, u + (R - r) / 2, -0.63, 0.19, 0.01, top, m)
            v.box(u - (R - r) / 2, u + (R - r) / 2, -0.87, 0.09, 0.04, 0.81, "Quay")
            for i in range(1, int(top / 0.55)):
                v.box(
                    u - (R - r) / 2 + 0.02,
                    u + (R - r) / 2 - 0.02,
                    -0.68,
                    -0.58,
                    0.42 + i * 0.55,
                    0.95 + i * 0.55,
                    m,
                )
            for x in (s * (r + 0.56), s * (R - 0.57)):
                if neva:
                    v.box(x - 0.74, x + 0.74, -1.65, -0.48, 0.08, 3.05, "Granite")
                    column(v, x, -1.14, 3, top - 3, 0.525, "Lime")
                else:
                    v.box(x - 0.4, x + 0.4, -0.92, -0.61, 0.71, top, "Chalk")
                    v.box(x - 0.54, x + 0.54, -1, -0.56, top - 0.5, top - 0.2, "Chalk")
            if main:
                v.instance("Blind", s * 5.31, -0.71, 1.41, 0.94, 1, 1.02)
                figure(v, s * 5.31, -1.04, 1.49, 2.77)
            if neva:
                oval(v, s * (R - 0.51), -0.94, top + 1.18, 0.43, 0.43, 0.43, "Granite")
        v.box(-R, R, -0.626, 0.2, z + r, top, m)
        v.arc(
            0, z, r, r, 0.41, -0.91, 0.02, "Quay" if neva else "Chalk", 19, grout=0.022
        )
        for s in (-1, 1):
            v.box(
                s * (r + 0.15) - 0.15,
                s * (r + 0.15) + 0.15,
                -0.94,
                0.04,
                0.09,
                z,
                "Chalk",
            )
            v.box(
                s * (r + 0.2) - 0.33,
                s * (r + 0.2) + 0.33,
                -1.02,
                0.04,
                z - 0.17,
                z + 0.08,
                "Chalk",
            )
        for i, d in enumerate([0.91, 1.05, 1.24]):
            v.box(
                -R - 0.18,
                R + 0.18,
                -d - (0.6 if neva else 0),
                0.04,
                top - 0.26 + i * 0.21,
                top - 0.04 + i * 0.21,
                "Chalk",
            )
        if main:
            v.box(-3.8, 3.8, -0.81, 0.46, top, top + 5.23, "Lime")
            v.box(-3, 3, -0.89, -0.67, top + 0.87, top + 4.44, "Bell")
            for s in (-1, 1):
                v.box(
                    3.43 * s - 0.32,
                    3.43 * s + 0.32,
                    -1.01,
                    0.36,
                    top,
                    top + 5.1,
                    "Chalk",
                )
                v.prism(
                    [
                        (s * 3.58, top),
                        (s * 7.71, top),
                        (s * 7.71, top + 1.8),
                        (s * 4.68, top + 2.51),
                        (s * 3.58, top + 4.51),
                    ],
                    -0.6,
                    0.2,
                    "Lime",
                )
                v.arc(
                    s * 6.86,
                    top + 1.35,
                    0.67,
                    0.67,
                    0.16,
                    -0.87,
                    -0.56,
                    "Chalk",
                    17,
                    0,
                    pi * 2,
                )
                for i in range(7):
                    v.rod(
                        s * 0.26,
                        top - 1.32,
                        s * (2.03 - i * 0.106),
                        top - 0.38 - i * 0.21,
                        -1.23,
                        0.117,
                        "Bell",
                        0.42,
                    )
                    v.rod(
                        s * 0.29,
                        top - 2.63,
                        s * (0.42 + 0.103 * i),
                        top - 1.42,
                        -1.27,
                        0.063,
                        "Bell",
                        0.31,
                    )
                oval(v, s * 0.47, -1.26, top - 0.78, 0.28, 0.18, 0.28, "Bell")
                v.rod(
                    s * 0.51,
                    top - 0.78,
                    s * 0.87,
                    top - 0.91,
                    -1.41,
                    0.091,
                    "Gold",
                    0.21,
                )
            oval(v, 0, -1.24, top - 1.67, 0.63, 0.24, 0.82, "Bell")
            oval(v, 0, -1.52, top - 1.65, 0.32, 0.073, 0.43, "Gold")
            for j in range(9):
                figure(
                    v, (j - 4) * 0.615, -0.98, top + 1.14, 1.01 + (j % 3) * 0.14, "Wood"
                )
            figure(v, 0, -1.04, top + 2.42, 1.42, "Wood", True)
            for q in (-1, 1):
                for i in range(3):
                    column(
                        v, q * (1.34 + 0.5 * i), -1, top + 2.23, 1.4, 0.105, "Wood", 7
                    )
                v.prism(
                    [
                        (q * 1, top + 3.53),
                        (q * 2.7, top + 3.53),
                        (q * 1.85, top + 4.03),
                    ],
                    -1.11,
                    -0.84,
                    "Wood",
                )
            v.prism(
                [
                    (3.95 * cos(a * pi / 24), top + 5.16 + 1.82 * sin(a * pi / 24))
                    for a in range(25)
                ],
                -0.72,
                0.37,
                "Lime",
            )
            v.arc(0, top + 5.16, 3.95, 1.85, 0.29, -1.05, 0.51, "Chalk", 23)
            v.box(-4.2, 4.2, -1.13, 0.53, top + 5, top + 5.29, "Chalk")
        elif neva or (out and k == "John"):
            v.prism([(-R, top + 0.3), (R, top + 0.3), (0, top + 2.37)], -1.51, 0.02, m)
            for s in (-1, 1):
                v.rod(
                    0, top + 2.44, s * (R + 0.32), top + 0.26, -1.9, 0.18, "Chalk", 1.94
                )
                if neva:
                    v.rod(
                        s * 1.35,
                        top + 0.79,
                        -s * 1.35,
                        top + 1.54,
                        -1.71,
                        0.075,
                        "Bell",
                    )
                    v.arc(
                        0,
                        top + 1.16,
                        0.52,
                        0.52,
                        0.09,
                        -1.74,
                        -1.52,
                        "Bell",
                        20,
                        0,
                        2 * pi,
                    )
        else:
            v.box(-R, R, -0.48, 0, top + 0.3, top + 0.79, m)


def signal(g, h, far):
    w = g.wall((300, 1231), (301, 1231))
    w.lathe(0, 0, [(h, 4.35), (h + 6.48, 4.3), (h + 6.95, 4.66)], "Ochre", 8)
    w.lathe(
        0,
        0,
        [(h + 6.95, 4.94), (h + 7.61, 4.1), (h + 9.4, 3.54), (h + 10.3, 1.3)],
        "Green",
        8,
    )
    w.lathe(0, 0, [(h + 9.9, 0.26), (h + 22, 0.115)], "Wood", 8)
    if not far:
        for i in range(8):
            v = facing(w, 0, 0, (i + 0.5) * pi / 4)
            v.instance("Sash", 0, -4.04, h + 2.25)
            v.box(-1.68, -1.23, -4.26, -3.78, h, h + 6.86, "Chalk")
        w.lathe(0, 0, [(h + 10, 1.65), (h + 11, 1.42), (h + 11.7, 0.58)], "Slate", 8)
        for i in [-1, 1]:
            v = facing(w, i * 8, 3, (-0.8 if i > 0 else -0.1))
            v.box(-0.61, 0.61, -1, 1.54, h, h + 0.91, "Wood")
            pipe(
                v,
                [
                    (0, 1.11, h + 1.33),
                    (0, 0, h + 1.46),
                    (0, -2.14, h + 1.81),
                    (0, -2.25, h + 1.83),
                ],
                [0.34, 0.27, 0.15, 0.19],
                "Black",
                12,
            )


def build(site, far):
    exterior, inside, inner = CITY["walls"]["Fort"]

    def pair(indices):
        i, j = indices
        rim = {
            5: (59, 1280),
            12: (28, 1267),
            14: (29, 1205),
            15: (89, 1225),
            16: (91, 1268),
        }
        if i in rim:
            return exterior[i], rim[i]
        return exterior[i], (inside if i in (12, 14, 15) else inner)[j]

    last = pair((0, 127))

    def run(key, path, section, h, stone, last, ref):
        g = Body()
        for j, station in enumerate(path):
            if isinstance(station, str):
                v, l = gateframe(g, station)

                def side(x):
                    return v.p(x, 0, 0)[:2], v.p(x, l, 0)[:2]

                half(g, last, side(-3.59), h, stone, far)
                gateway(g, station, h, far)
                last = side(3.59)
            else:
                half(
                    g,
                    last,
                    station,
                    h,
                    stone,
                    far,
                    key in ("Nevskaya", "Kronverkskaya") and j == 1,
                )
                last = station
        if key == "Naryshkin":
            signal(g, h, far)
        for idx in {"Trubetskoy": [14], "Gosudarev": [29], "Naryshkin": [19]}.get(
            key, []
        ):
            v = facing(g.wall(), *exterior[idx])
            if far:
                v.lathe(
                    0, 0, [(h, 1.3), (h + 2.77, 1.29), (h + 4.31, 0.16)], "RoseGrey", 8
                )
            else:
                guard(v, h)
        site.put(("Far" if far else "") + key, g, section, ref, far)
        return last

    for i, (name, indices) in enumerate(SECTORS):
        path = [a if isinstance(a, str) else pair(a) for a in indices]
        last = run(
            name,
            path,
            (
                "West"
                if i in (0, 1, 2, 3, 11, 12)
                else "North" if i >= 8 else "South" if i <= 5 else "East"
            ),
            8.22,
            2 <= i <= 6,
            last,
            "r227969",
        )
    a, c = CITY["walls"]["East"]
    # Two parallel legs around the north court of the Ioannovsky ravelin.
    run(
        "Ioannovsky",
        [(a[105], a[56]), (a[106], a[26]), "John", (a[5], a[18])],
        "East",
        6.96,
        False,
        (a[94], a[90]),
        "r2594679",
    )
    run(
        "RavelinNorth",
        ["Postern", (a[18], c[5])],
        "East",
        6.96,
        False,
        (a[10], c[0]),
        "r2594679",
    )
    run(
        "RavelinCourt",
        [(a[9], c[1]), (a[5], c[4])],
        "East",
        6.96,
        False,
        (a[10], c[0]),
        "r2594679",
    )
    a = CITY["walls"]["West"][0]
    run(
        "Alekseevsky",
        [(a[i], a[j]) for i, j in [(7, 31), (8, 30), (9, 27), (10, 19), (12, 13)]],
        "West",
        6.96,
        False,
        (a[6], a[3]),
        "r2594690",
    )
