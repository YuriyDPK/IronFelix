"""Monastic courts, service ranges and winter avenues. Survey coordinates in EN metres."""

from cathedral import *
from random import Random


def cloister(site):
    g = Body()
    w = g.wall()
    w.instance("Sash", 0, -0.08, 1.43, 0.88, 1, 1.01)
    w.instance("Fan", 0, -0.07, 6.51, 0.99, 1, 1.17)
    for x in [-1.52, 1.52]:
        w.box(x - 0.19, x + 0.19, -0.25, 0.04, 1.02, 10.81, "Chalk")
        for z in [1.01, 5.25, 10.12]:
            w.box(x - 0.28, x + 0.28, -0.35, 0.04, z, z + 0.38, "Ivory")
    for i in [-1, 1]:
        w.rod(i * 1.21, 10.21, 0, 10.95, -0.37, 0.102, "Ivory", 0.48)
    # Flatten window subparts once, keeping the resulting bay instanced.
    for name, vs in g.groups.items():
        module = site.models[name]
        for x, y, z, a, s, t, u in vs:
            ix = len(g.v)
            g.v.extend((x + i * s, y - j * t, z + k * u) for i, j, k in module.v)
            g.f.extend(tuple(ix + j for j in reversed(f)) for f in module.f)
            g.slots.extend(module.slots)
    g.groups = {}
    site.module("CloisterBay", g)
    g = Body()
    w = g.wall()
    ring(
        w, 0, 0, [(12.6, 7.63), (14.78, 7.45), (19.83, 6.64), (21.64, 6.22)], "Ice", 16
    )
    for i in range(8):
        v = radial(w, 0, 0, i, 8, 6.5)
        for s in [-1, 1]:
            column(v, s * 1.63, -0.43, 13.09, 7.53, 0.39, "Ivory")
        v.box(-0.98, 0.98, -0.25, 0.16, 14.31, 18.55, "Glass")
        v.arc(0, 18.54, 0.99, 1.17, 0.23, -0.52, 0.05, "Ivory")
        for j in range(5):
            v.box(-1.06, 1.06, -0.33, 0, 14.3 + j, 14.37 + j, "Chalk")
        baroque(v, 0, 19.94, 1.87, 1.19)
    ring(w, 0, 0, [(20.6, 6.91), (21, 7.19), (21.45, 7.41)], "Ivory", 16)
    crown(w, 0, 0, 21.43, 7.38, 4.76)
    orb(w, 0, 0, 26, 3.54, 6.58)
    cross(w, 0, 0, 36.3, 3.83)
    site.module("CornerChurch", g)

    # Main ranges around the court, projecting transepts, returns facing the square.
    def range_(label, rects, chapels=(), service=False):
        g = Body()
        w = church(g)
        for l, r, d, e in rects:
            a, b, u, t = (l, r, d, e) if r - l > e - d else (d, e, -r, -l)
            v = w if r - l > e - d else facing(w, 0, 0, pi / 2)
            h = 8.99 if service else 11.83
            v.box(a, b, u, t, -0.2, h, "Lime" if service else "Ice", True)
            hip(
                v,
                a - 0.49,
                b + 0.49,
                u - 0.42,
                t + 0.42,
                h,
                2.24 if service else 3.07,
                "Snow",
                False,
            )
            for j in range(int((b - a) / 13)):
                x = a + 7 + j * 13
                y = (u + t) / 2 + 1.48
                v.box(
                    x - 0.48, x + 0.48, y - 0.41, y + 0.41, h + 1.51, h + 3.99, "Lime"
                )
                v.box(
                    x - 0.66, x + 0.66, y - 0.6, y + 0.58, h + 3.88, h + 4.19, "Chalk"
                )
            for p in (
                v.sub(a, b, u),
                v.sub(b, a, t),
                facing(v, b, u, pi / 2).sub(0, t - u),
                facing(v, a, t, -pi / 2).sub(0, t - u),
            ):
                for z, o, hz, m in [
                    (0, 0.19, 0.98, "Granite"),
                    (h * 0.46, 0.26, 0.23, "Chalk"),
                    (h - 0.67, 0.33, 0.28, "Ivory"),
                    (h - 0.34, 0.48, 0.36, "Chalk"),
                ]:
                    p.box(-0.12, p.w + 0.12, -o, 0.08, z, z + hz, m)
                n = max(1, round(p.w / 4.42))
                for j in range(n):
                    x = (j + 0.5) * p.w / n
                    if j == n // 2 and n >= 6:
                        p.instance("Portal", x, -0.21, 0.19, 1.23, 1, 1.16)
                        p.instance("Fan", x, -0.135, h * 0.56, 1, 1, h * 0.095)
                        if not service:
                            baroque(p, x, h - 0.14, 3.1, 1.69)
                            for s in [-1, 1]:
                                column(p, x + s * 1.71, -0.25, 1.07, h - 1.6, 0.36)
                    else:
                        p.instance(
                            "CloisterBay", x, -0.034, 0.03, p.w / n / 4.16, 1, h / 11.83
                        )
        for x, y in chapels:
            w.instance("CornerChurch", x, y, 0)
        site.put(label, g, "Monastery", "FExtTConvent")

    for s, tag in [(-1, "N"), (1, "S")]:

        def mirror(items):
            return [(l, r, d, e) if s == 1 else (-r, -l, d, e) for l, r, d, e in items]

        range_(
            "Cloister" + tag,
            mirror(
                [
                    (99, 114, -74, 74),
                    (63, 99, -75, -61),
                    (63, 99, 66, 80),
                    (57, 76, 80, 104),
                    (56, 77, 59, 81),
                    (57, 76, -83, -60),
                    (63, 79, -112, -75),
                    (21, 63, -112, -98),
                    (21, 43, -139, -112),
                    (21, 62, -163, -140),
                ]
            ),
            [(s * 67, -71), (s * 67, 71)],
        )
        range_(
            "Returns" + tag,
            mirror([(62, 83, -163, -145), (54, 63, -141, -112), (78, 84, -128, -109)]),
            service=True,
        )
    range_("EastRange", [(-57, 57, 104, 118), (-77, -57, 104, 118), (57, 77, 104, 118)])
    range_(
        "Dependencies",
        [
            (114, 130, -6, 16),
            (130, 141, -16, 14),
            (-145, -114, 2, 11),
            (-158, -145, -7, 34),
            (-145, -108, 72, 81),
        ],
        service=True,
    )
    # South service court. Fit to TAnnex site limits.
    g = Body()
    w = g.wall()
    for l, r, d, e in [
        (4656, 4752, 822.3, 833),
        (4656, 4666, 833, 856),
        (4743, 4755, 833, 871),
        (4693, 4743, 853, 871),
        (4705, 4717, 871, 884),
    ]:
        w.box(l, r, d, e, 0, 8.2, "Pale", True)
        v = w if r - l > e - d else facing(w, 0, 0, pi / 2)
        a, b, u, t = (l, r, d, e) if v is w else (d, e, -r, -l)
        hip(v, a - 0.32, b + 0.32, u - 0.34, t + 0.34, 8.2, 2.13, "Snow", False)
        for x in (
            v.sub(a, b, u),
            v.sub(b, a, t),
            facing(v, b, u, pi / 2).sub(0, t - u),
            facing(v, a, t, -pi / 2).sub(0, t - u),
        ):
            n = round(x.w / 4)
            for i in range(n):
                k = x.w * (i + 0.5) / n
                x.instance(
                    "Portal" if i == n // 2 else "Sash",
                    k,
                    -0.05,
                    0.21 if i == n // 2 else 1.22,
                    1,
                    1,
                    0.87,
                )
                x.instance("Sash", k, -0.05, 4.95, 1, 1, 0.85)
            x.box(0, x.w, -0.3, 0.1, 7.93, 8.22, "Chalk")
    site.put("ServiceCourt", g, "Institute", "FExtTAnnex")


def rails(site):
    g = Body()
    w = g.wall()
    for z in (0.13, 1.85, 2.1):
        w.box(-1.25, 1.25, -0.04, 0.04, z, z + 0.062, "Black")
    for i in range(-5, 6):
        x = i * 0.225
        w.box(x - 0.018, x + 0.018, -0.024, 0.024, 0.1, 2.24, "Black")
        w.lathe(x, 0, [(2.15, 0.023), (2.24, 0.069), (2.41, 0.006)], "Black", 6)
        if i < 5:
            w.arc(x + 0.112, 1.82, 0.094, 0.194, 0.019, -0.02, 0.024, "Iron", 7)
    site.module("Grille", g)
    g = Body()
    w = g.wall()
    w.box(-0.485, 0.485, -0.5, 0.5, 0.12, 3.52, "Ivory")
    for z, a, b in [
        (0, 0.69, 0.43),
        (0.49, 0.58, 0.21),
        (2.98, 0.55, 0.16),
        (3.36, 0.63, 0.24),
    ]:
        w.box(-a, a, -a, a, z, z + b, "Granite" if z == 0 else "Chalk")
    w.lathe(
        0,
        0,
        [
            (3.59, 0.41),
            (3.72, 0.27),
            (3.93, 0.19),
            (4.13, 0.42),
            (4.37, 0.49),
            (4.44, 0.37),
            (4.55, 0.18),
        ],
        "Bell",
    )
    oval(w, 0, 0, 4.61, 0.12, 0.12, 0.17, "Bell")
    site.module("VasePier", g)


def fence(w, a, b, size=1):
    v = w.g.wall(a, b)
    n = math.ceil(v.w / 2.63)
    for j in range(n):
        v.instance("Grille", (j + 0.5) * v.w / n, 0, 0.24, v.w / n / 2.5, 1, size)
    v.box(0, v.w, -0.14, 0.14, 0.08, 0.42, "Granite")
    v.box(0, v.w, -0.09, 0.09, 0, 2.36 * size, None, True)


def promenade(site):
    rails(site)
    garden(site)
    g = Body()
    w = church(g)
    for s in [-1, 1]:
        for x in [4.23, 12.67, 21.17]:
            w.instance("VasePier", s * x, -157.3, 0.15, 1.14, 1.14, 1.17)
            w.box(s * x - 0.63, s * x + 0.63, -157.96, -156.64, 0, 4.12, None, True)
        fence(w, w.p(s * 4.23, -157.3, 0)[:2], w.p(s * 21.22, -157.3, 0)[:2], 1.68)
        fence(w, w.p(s * 4.21, -157.3, 0)[:2], w.p(s * 4.76, -151.4, 0)[:2], 1.65)
        for a, b in [
            ((5, -53), (16, -53)),
            ((16, -53), (23, -49)),
            ((23, -49), (27, -41)),
            ((27, -41), (27, -26)),
        ]:
            fence(w, w.p(a[0] * s, a[1], 0)[:2], w.p(b[0] * s, b[1], 0)[:2], 1.3)
            w.instance("VasePier", a[0] * s, a[1], 0.13, 0.79, 0.79, 0.9)
    v = institute(g)
    for s in [-1, 1]:
        # Shallow bow of the entrance rail as drawn on Quarenghi's ground plan.
        arc = [
            (s * x, -50.6 - 15.15 * math.cos(min(1, x / 79) * pi / 2) ** 2)
            for x in [4.06, 13, 22, 32, 41, 50, 59, 68, 78, 87, 98, 110]
        ]
        for a, b in zip(arc, arc[1:]):
            fence(v, v.p(*a, 0)[:2], v.p(*b, 0)[:2])
            v.instance("VasePier", *a, 0.16, 0.71, 0.71, 0.73)
        fence(v, v.p(*arc[0], 0)[:2], v.p(s * 4.21, -61.34, 0)[:2])
        fence(v, v.p(*arc[-1], 0)[:2], v.p(s * 110, -40, 0)[:2])
    site.put("HistoricGates", g, "Grounds", "Quarenghi / PastVu")
    g = Body()
    w = g.wall()
    # Review ground never goes into the city as an overlay.
    for i in range(4):
        for j in range(6):
            w.box(
                4390 + 99 * i,
                4489 + 99 * i,
                801 + 110 * j,
                911 + 110 * j,
                -0.59,
                0.037,
                "Snow",
                True,
            )
    site.put("WinterBase", g, "Review", "review-only")
    g = Body()
    w = g.wall()
    rng = Random(1701)

    def tree(v, x, y):
        s = rng.uniform(0.72, 1.32)
        v.instance(
            "Linden" + str(rng.randrange(2)), x, y, 0.04, s, s, s, rng.uniform(0, 359)
        )
        v.box(x - 0.17, x + 0.17, y - 0.17, y + 0.17, 0, 2.9, None, True)

    def road(points, width, z=0.055, walk=False):
        for a, b in zip(points, points[1:]):
            v = g.wall(a, b)
            v.box(
                -0.01,
                v.w + 0.01,
                -width / 2,
                width / 2,
                -0.13,
                z,
                "Sleet" if walk else "Path",
                True,
            )
            if walk:
                for s in [-1, 1]:
                    x = s * width / 2
                    v.box(0, v.w, x - 0.09, x + 0.09, 0.02, z + 0.023, "Lime")
            else:
                for y in [-1.46, 0, 1.46]:
                    v.box(0, v.w, y - 0.107, y + 0.107, z, z + 0.01, "Sets")
                for s in [-1, 1]:
                    y = s * (width / 2 + 1.2)
                    v.box(0, v.w, y - 1.19, y + 1.19, -0.12, 0.165, "Sleet", True)
                    y = s * (width / 2 + 0.065)
                    v.box(0, v.w, y - 0.09, y + 0.09, 0.038, 0.18, "Granite")

    road([(4390, 1015), (4413, 1015), (4443, 1014), (4637, 1006), (4681, 1005)], 9)
    road([(4640, 805), (4640, 832), (4637, 1006)], 7, 0.06)
    road([(4390, 1263), (4419, 1273), (4474, 1294), (4534, 1294), (4592, 1295)], 9)
    road([(4390, 803), (4450, 805), (4640, 805), (4786, 800)], 8, 0.062)
    road([(4390, 1248), (4488, 1159), (4523, 1131)], 6, 0.064)
    w = church(g)
    v = institute(g)

    def trail(v, pts, b, z):
        road([v.p(x, y, 0)[:2] for x, y in pts], b, z, True)

    for s in [-1, 1]:
        for k in range(26):
            for j in [17, 38, 86]:
                tree(
                    v,
                    s * (j + rng.uniform(-1, 1)),
                    -79 - 8.5 * k + rng.uniform(-0.72, 0.72),
                )
        for k in range(8):
            tree(v, s * (21 + k * 8), -35 + rng.uniform(-1, 1))
            tree(v, s * (21 + k * 8), -18 + rng.uniform(-1, 1))
        trail(v, [(s * 12, -46), (s * 79, -46), (s * 79, -9), (s * 13, -9)], 3.3, 0.136)
        trail(
            w,
            [
                (s * 3, -61),
                (s * 37, -49),
                (s * 53, -22),
                (s * 53, 26),
                (s * 37, 51),
                (s * 4, 63),
            ],
            4.49,
            0.142,
        )
        trail(w, [(s * 31, 0), (s * 95, 0)], 6.41, 0.158)
        for i in range(13):
            a = pi * (i + 0.45) / 13
            tree(w, s * (9 + 59 * sin(a)), 74 * cos(a) - 4)
            if i in (0, 1, 11, 12):
                tree(w, s * (21 + 59 * sin(a)), 85 * cos(a) + 2)
    trail(w, [(0, -66), (0, -45)], 14, 0.165)
    trail(v, [(-81, -46), (-98.3, -46)], 3.7, 0.16)
    trail(v, [(0, -26), (0, -20.3)], 13.78, 0.114)
    for u, h in [(v, -21), (w, -60)]:
        for i in [-1, 1]:
            for j in range(9):
                oval(
                    u,
                    i * (6.4 + j * 0.83),
                    h + rng.uniform(-0.27, 0.45),
                    0.006,
                    1.26,
                    0.62 + rng.random() * 0.37,
                    0.146 + rng.random() * 0.057,
                    "Frost",
                    9,
                    5,
                )
    trail(v, [(0, -21), (0, -12.1)], 33, 0.165)
    trail(v, [(-81, -6), (81, -6)], 4, 0.147)
    site.put("WinterPaths", g, "Grounds", "T road centrelines / Samsonov")


def garden(site):
    for seed in range(2):
        rng = Random(1917 + seed)
        g = Body()
        w = g.wall()
        pipe(
            w,
            [
                (0, 0, 0),
                (0.09, 0, 2),
                (0.04, 0.1, 4.23),
                (-0.21, 0.26, 6.53),
                (0.17, 0.18, 9.71),
            ],
            [0.24, 0.17, 0.138, 0.093, 0.027],
            "Bark",
            8,
        )
        for j in range(14):
            a = 2.4 * j
            t = rng.uniform(1.7, 3.66)
            z = 2.3 + j * 0.36
            v = facing(w, 0, 0, a)
            pipe(
                v,
                [
                    (0, 0.13, z),
                    (0.47, 0.08, z + 0.87),
                    (t * 0.72, 0.26, z + 1.55),
                    (t, -0.08, z + 3.46),
                ],
                [0.119, 0.09, 0.062, 0.015],
                "Bark",
                5,
            )
            for i in [-1, 1]:
                pipe(
                    v,
                    [
                        (0.72 * t, 0.26, z + 1.55),
                        (0.78 * t, i * 0.9, z + 2.01),
                        (t * 0.91, i * 1.22, z + rng.uniform(2.6, 4.14)),
                    ],
                    [0.043, 0.028, 0.008],
                    "Bark",
                    4,
                )
                pipe(
                    v,
                    [(0.78 * t, i * 0.9, z + 2.01), (0.69 * t, i * 1.29, z + 2.97)],
                    [0.022, 0.008],
                    "Bark",
                    4,
                )
        site.module("Linden%d" % seed, g)
