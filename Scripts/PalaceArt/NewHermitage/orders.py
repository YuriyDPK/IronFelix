"""Elevations in survey metres. Klenze profiles, pilasters, glazing and terracotta."""

from math import sin, cos, pi
from atelier import (
    kit,
    along,
    prof,
    sash,
    turn,
    tube,
    panels,
    skin,
)

PLINTH = 1.42
BELT = 9.94
EAVE = 19.48
ATTIC = 24.2
MASK = 18.94


def row(a, b, n):
    return [a + (b - a) * (i + 0.5) / n for i in range(n)]


def spiral(w, x, y, z, r, side, m="Terra", n=14):
    pts = []
    for j in range(n + 1):
        a = j * 2.7 * pi / n
        scale = 1 - 0.86 * j / n
        pts.append((x + side * r * scale * cos(a), y, z + r * scale * sin(a)))
    tube(w, pts, r * 0.113, m, 5)


def kits():
    w = kit("Pilaster")
    w.block(-0.277, 0.277, -0.108, 0.181, 0, 7.27, "Lime")
    for h, z, t, d in [
        (0.402, 0.01, 0.17, 0.284),
        (0.356, 0.17, 0.26, 0.241),
        (0.334, 0.28, 0.345, 0.238),
        (0.303, 0.35, 0.45, 0.207),
        (0.324, 6.873, 6.948, 0.228),
        (0.361, 7.346, 7.439, 0.274),
        (0.411, 7.44, 7.554, 0.297),
    ]:
        w.block(-h, h, -0.127, d, z, t, "Lime")
    prof(
        w,
        -0.337,
        0.337,
        0,
        [(0.05, 6.93), (0.18, 6.93), (0.204, 7.127), (0.277, 7.38), (0.05, 7.38)],
    )
    for s in (-1, 1):
        spiral(w, 0.242 * s, 0.295, 7.29, 0.102, s, "Carving")
    for j in range(7):
        x = (j - 3) * 0.082
        z = 7.154 + j % 2 * 0.118
        tube(
            w,
            [
                (x, 0.18, 6.94),
                (x, 0.249, 7.055),
                (x, 0.31, z),
                (x + 0.014, 0.333, z + 0.055),
            ],
            [0.016, 0.046, 0.039, 0.006],
            "Carving",
            5,
        )
    w = kit("Scroll")
    for s in (-1, 1):
        spiral(w, s * 0.278, 0.076, 0.26, 0.162, s)
        tube(
            w,
            [
                (0, 0.062, 0.025),
                (0.138 * s, 0.061, 0.093),
                (0.262 * s, 0.064, 0.115),
                (0.351 * s, 0.065, 0.201),
            ],
            [0.013, 0.028, 0.031, 0.011],
            "Terra",
            4,
        )
        for k in range(2):
            tube(
                w,
                [
                    (0.019 * s, 0.05, 0.06),
                    ((0.045 + k * 0.028) * s, 0.083, 0.194),
                    ((0.03 + 0.132 * k) * s, 0.064, 0.396 - k * 0.08),
                ],
                [0.012, 0.041, 0.009],
                "Terra",
                5,
            )
    w = kit("Balcony")
    for z in (0.055, 0.14, 0.746, 0.848):
        w.block(-0.503, 0.503, -0.026, 0.03, z, z + 0.034, "Iron")
    for x in (-0.48, 0, 0.48):
        w.block(x - 0.018, x + 0.018, -0.015, 0.009, 0.057, 0.854, "Iron")
    for s in (-1, 1):
        spiral(w, 0.232 * s, 0.018, 0.34, 0.175, s, "Iron", 15)
        spiral(w, 0.31 * s, 0.019, 0.607, 0.123, -s, "Iron", 12)
        tube(
            w,
            [
                (s * 0.04, 0, 0.16),
                (s * 0.047, 0, 0.38),
                (s * 0.14, 0.009, 0.588),
                (s * 0.2, 0.016, 0.642),
            ],
            [0.018, 0.025, 0.014, 0.017],
            "Iron",
            5,
        )
    w = kit("AtticPanel")
    for i in (-1, 0, 1):
        z = 1.02 + i * 0.64
        for s in (-1, 1):
            spiral(w, s * 0.238, 0.091, z, 0.19, s, "Terra")
            tube(
                w,
                [
                    (0, 0.078, z - 0.33),
                    (0.109 * s, 0.1, z - 0.14),
                    (0.237 * s, 0.107, z - 0.194),
                    (0.417 * s, 0.094, z - 0.11),
                ],
                [0.016, 0.048, 0.045, 0.009],
                "Terra",
                5,
            )
    w.block(-0.016, 0.016, 0.049, 0.112, 0.011, 2.1, "Terra")
    w = kit("Spout")
    turn(
        w,
        0,
        0.195,
        [(0.36, 0.097), (0.7, 0.097), (17.92, 0.1), (18.34, 0.1), (18.47, 0.133)],
        "Lime",
        10,
    )
    for z in [1, 4, 7, 10, 13, 16, 18.3]:
        turn(w, 0, 0.195, [(z, 0.114), (z + 0.086, 0.114)], "Carving", 10)
        w.block(-0.046, 0.046, -0.036, 0.14, z + 0.019, z + 0.067, "Iron")
    skin(
        w,
        [
            [(r * cos(i * pi / 6), y + r * sin(i * pi / 6), z) for i in range(12)]
            for z, y, r in [
                (18.4, 0.195, 0.102),
                (18.61, 0.21, 0.115),
                (19.20, 0.826, 0.105),
                (19.38, 0.83, 0.157),
                (19.53, 0.825, 0.19),
            ]
        ],
        "Lime",
        caps=True,
    )
    skin(
        w,
        [
            [
                (
                    0.107 * cos(i * pi / 6),
                    y + 0.107 * sin(i * pi / 6) * cos(t),
                    z + 0.107 * sin(i * pi / 6) * sin(t),
                )
                for i in range(12)
            ]
            for z, y, t in [
                (0.43, 0.195, 0),
                (0.28, 0.225, 0.45),
                (0.19, 0.373, 1.32),
                (0.17, 0.53, 1.41),
            ]
        ],
        "Lime",
        caps=True,
    )


def mould(w, x, z, t, width, full=True):
    h = width / 2
    for s in (-1, 1):
        for j, (a, b, d) in enumerate(
            [(-0.028, 0.076, 0.113), (0.074, 0.141, 0.184), (0.141, 0.198, 0.136)]
        ):
            l, r = sorted([x + s * (h + a), x + s * (h + b)])
            w.block(l, r, -0.044, d, z - 0.026, t + b, "Lime")
            if full and j == 2:
                l, r = sorted([x + s * (h + 0.139), x + s * (h + 0.29)])
                w.block(l, r, 0.014, 0.154, t - 0.201, t + 0.198, "Lime")
    for a, b, d in [(-0.019, 0.063, 0.113), (0.063, 0.13, 0.184), (0.13, 0.196, 0.137)]:
        w.block(x - h - b, x + h + b, -0.079, d, t + a, t + b, "Lime")
    w.block(x - h - 0.214, x + h + 0.214, -0.262, 0.172, z - 0.165, z - 0.014, "Lime")


def lip(w, x, h, z, ac=True, count=1):
    prof(
        w,
        x - h,
        x + h,
        0,
        [
            (-0.095, z),
            (0.124, z),
            (0.148, z + 0.136),
            (0.211, z + 0.195),
            (0.236, z + 0.224),
            (0.291, z + 0.241),
            (0.32, z + 0.33),
            (0.406, z + 0.405),
            (0.438, z + 0.523),
            (-0.095, z + 0.523),
        ],
    )
    w.block(x - h - 0.025, x + h + 0.025, -0.11, 0.449, z + 0.514, z + 0.555, "Slate")
    if ac:
        for i in range(count):
            along(
                "Anthemion",
                w,
                x + (2 * i - count + 1) * h / (count + 1),
                0.206,
                z + 0.555,
                0,
                1.07,
                0.87,
                0.79,
            )
        for s, k in [(-1, "AnthemionL"), (1, "AnthemionR")]:
            along(k, w, x + s * (h - 0.17), 0.206, z + 0.555, 0, 0.93, 0.87, 0.79)


def lower(w, a, b, groups, blind=False, base=2.86, top=5.81, full=True):
    holes = []
    for x, n, pitch, width in groups:
        for j in range(n):
            u = x + pitch * (j - (n - 1) / 2)
            holes.append((u, base, top, width, "Glass"))
            sash(w, u, base, top, width, 3)
            mould(w, u, base, top, width)
        half = ((n - 1) * pitch + width) * 0.5
        for i in range(n + 1):
            q = x + pitch * (i - n / 2)
            d = 0.216
            w.block(q - d, q + d, -0.106, 0.198, base - 0.023, top + 0.479, "Lime")
            for z, h in [(base, 0.107), (top + 0.279, 0.167)]:
                w.block(q - d - 0.073, q + d + 0.073, -0.121, 0.26, z, z + h, "Lime")
        lip(w, x, half + 0.5 * (pitch - width) + 0.351, top + 0.44, full, max(1, n - 1))
        w.block(
            x - half - 0.81,
            x + half + 0.81,
            -0.081,
            0.235,
            base - 0.238,
            base - 0.155,
            "Lime",
        )
    panels(w, a, b, PLINTH, BELT, holes)


def niche(w, x, k):
    # A true deep recess sculpted within the body of the wall.
    z, t = 2.65, 5.918
    h = 0.921
    w.panel(x - h, x + h, z, t, -1.03, "Recess")
    for s in (-1, 1):
        u = x + s * h
        w.block(u - 0.042, u + 0.042, -1.05, 0.018, z, t, "Lime")
        u = x + s * 1.374
        w.block(u - 0.175, u + 0.175, -0.06, 0.165, z - 0.046, t + 0.571, "Lime")
        for low, high in [(z, z + 0.131), (t + 0.404, t + 0.577)]:
            w.block(u - 0.243, u + 0.243, -0.054, 0.256, low, high, "Lime")
    for v in (z - 0.033, t + 0.046):
        w.block(x - h, x + h, -1.068, 0.033, v - 0.04, v + 0.04, "Lime")
    mould(w, x, z, t, 2 * h)
    lip(w, x, 1.701, t + 0.564)
    w.block(x - 1.621, x + 1.621, -0.13, 0.345, z - 0.239, z, "Lime")
    along(f"Master{k:02}", w, x, -0.32, z + 0.005)
    w.b.apertures += 1


def niches(w, a, b, locations, first):
    last = a
    for i, x in enumerate(locations):
        w.panel(last, x - 0.92, PLINTH, BELT, 0, "Ochre")
        w.panel(x - 0.92, x + 0.92, PLINTH, 2.65, 0, "Ochre")
        w.panel(x - 0.92, x + 0.92, 5.918, BELT, 0, "Ochre")
        niche(w, x, first + i)
        last = x + 0.92
    w.panel(last, b, PLINTH, BELT, 0, "Ochre")


def band(
    w, a, b, top=True, rich=True, basement=True, crown_only=False, foot_only=False
):
    if basement:
        w.block(a, b, -0.29, 0.076, -0.31, PLINTH, "Rapakivi")
        for i in range(1, round((b - a) / 1.87)):
            x = a + i * (b - a) / round((b - a) / 1.87)
            w.block(x - 0.009, x + 0.009, 0.064, 0.085, 0, PLINTH, "Recess")
        for z, h, d, m in [
            (1.409, 0.163, 0.158, "Lime"),
            (1.574, 0.288, 0.089, "Lime"),
            (1.862, 0.069, 0.17, "Lime"),
        ]:
            w.block(a, b, -0.119, d, z, z + h, m)
    if foot_only:
        return
    if not crown_only:
        prof(
            w,
            a,
            b,
            0,
            [
                (-0.11, 9.112),
                (0.097, 9.112),
                (0.147, 9.188),
                (0.161, 9.245),
                (0.113, 9.253),
                (0.113, 9.757),
                (0.245, 9.826),
                (0.258, 9.954),
                (0.266, 9.997),
                (-0.11, 9.997),
            ],
        )
    if not top:
        return
    w.block(a, b, -0.103, 0.14, 17.503, 18.157, "Lime")
    w.block(a, b, -0.104, 0.219, 17.719, 17.809, "Lime")
    w.block(a, b, -0.104, 0.167, 18.105, 18.711, "Carving")
    prof(
        w,
        a,
        b,
        0,
        [
            (-0.15, 18.649),
            (0.273, 18.649),
            (0.283, 18.734),
            (0.418, 18.783),
            (0.422, 18.941),
            (0.55, 18.988),
            (0.593, 19.103),
            (0.754, 19.161),
            (0.757, 19.292),
            (0.816, 19.356),
            (0.823, EAVE),
            (-0.15, EAVE),
        ],
    )
    n = max(1, round((b - a) / 0.947))
    if rich:
        for j, x in enumerate(row(a, b, n)):
            along("Scroll", w, x, 0.174, 18.179, 0, (b - a) / n, 1, 0.98)
            if j % 2 == 0:
                along("Lion", w, x, 0.715, 18.947, 0, 0.567, 0.65, 0.56)
    for x in row(a, b, max(1, round((b - a) / 0.248))):
        w.block(x - 0.077, x + 0.077, 0.244, 0.443, 18.753, 18.899, "Lime")


def herm(w, x, z, t, scale=1):
    h = 0.67 * scale
    along("Herm", w, x, 0.067, t - h, 0, scale, scale, scale)
    skin(
        w,
        [
            [
                (x + r * s, y, v)
                for s, y in [(-1, -0.242), (1, -0.242), (1, 0.167), (-1, 0.167)]
            ]
            for v, r in [(z, 0.11 * scale), (t - h, 0.178 * scale)]
        ],
        "GraniteDark",
        caps=True,
    )
    w.block(
        x - 0.177 * scale, x + 0.177 * scale, -0.25, 0.211, z, z + 0.114, "GraniteDark"
    )


def console(w, x, z, k):
    prof(
        w,
        x - 0.591,
        x + 0.591,
        0,
        [
            (-0.091, z - 1.09),
            (0.211, z - 0.969),
            (0.334, z - 0.632),
            (0.768, z - 0.402),
            (0.857, z - 0.124),
            (-0.091, z - 0.124),
        ],
        "GraniteDark",
    )
    w.block(x - 0.758, x + 0.758, -0.12, 1.173, z - 0.154, z, "GraniteDark")
    along(f"Master{k:02}", w, x, 0.594, z)


def upper(w, a, b, locations, kind="double", pilasters=True):
    holes = []
    for x in locations:
        z = 10.341
        t = 15.257
        wid = 3.63
        fill = "Glass"
        if kind == "high":
            wid, t = 3.839, 17.017
        if kind in ("single", "plain", "flank"):
            wid = 1.76
        if kind == "blind":
            fill = "Recess"
        holes.append((x, z, t, wid, fill))
        mould(w, x, z, t, wid, False)
        if kind == "high":
            for j in (-1, 0, 1):
                sash(w, x + j * wid / 3, z, t, wid / 3, 6)
            for s in (-1, 1):
                u = x + s * wid / 6
                herm(w, u, z, 14.745, 0.725)
                w.block(u - 0.131, u + 0.131, -0.164, 0.137, 14.763, t, "Copper")
            w.block(x - wid / 2, x + wid / 2, -0.211, 0.154, 14.746, 14.88, "Lime")
            w.block(x - wid / 2, x + wid / 2, -0.234, 0.053, 16.681, t, "Carving")
            along("Canal", w, x, 0.038, 15.419, 0, 1.007, 0.82, 1.11)
        elif kind in ("single", "plain", "flank"):
            sash(w, x, z, t, wid, 4)
        else:
            if fill == "Glass":
                for s in (-1, 1):
                    sash(w, x + wid * 0.25 * s, z, t, wid * 0.5)
            else:
                for s in (-1, 1):
                    q = x + s * wid * 0.25
                    w.block(
                        q - 0.76, q + 0.76, -0.238, -0.126, z + 0.151, t - 0.18, "Lime"
                    )
                    w.block(
                        q - 0.68,
                        q + 0.68,
                        -0.145,
                        -0.101,
                        z + 0.261,
                        t - 0.288,
                        "Ochre",
                    )
            herm(w, x, z, t)
        if kind != "high":
            base = wid / 2 + 0.319
            lip(w, x, base, 15.46, kind in ("court", "blind", "plain"))
            if kind in ("double", "single", "flank"):
                relief = (
                    "Acanthus"
                    if kind != "double"
                    else ("Glory" if locations.index(x) % 2 == 0 else "Genius")
                )
                along(
                    relief,
                    w,
                    x,
                    0,
                    16.046,
                    0,
                    1.03,
                    0.874,
                    0.94 if relief != "Genius" else 1.185,
                )
        if kind == "double":
            for s in (-1, 1):
                along("Pilaster", w, x + s * 2.659, 0.004, 9.961)
    panels(w, a, b, BELT, EAVE, holes)
    if pilasters and kind != "double":
        for x in [(x + y) / 2 for x, y in zip(locations, locations[1:])] + [
            a + 0.372,
            b - 0.372,
        ]:
            along("Pilaster", w, x, 0.011, 9.961, 0, 0.9, 1, 1)
    if kind == "double":
        for x in [a + 0.363, b - 0.363]:
            along("Pilaster", w, x, 0.013, 9.961)
