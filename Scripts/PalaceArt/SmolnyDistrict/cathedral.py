"""Smolny Cathedral. Pavlov survey 1908 and the 1900–01 west elevation."""

from institute import *
from parts import figure


def orb(w, x, y, z, r, h, m="Slate", n=24):
    profile = [
        (0, 0.41),
        (0.075, 0.6),
        (0.14, 0.81),
        (0.25, 0.97),
        (0.39, 1),
        (0.48, 0.95),
        (0.59, 0.8),
        (0.74, 0.48),
        (0.82, 0.31),
        (0.91, 0.18),
        (1, 0.13),
    ]
    w.lathe(x, y, [(z + t * h, r * k) for t, k in profile], m, n)
    for i in range(n // 2):
        v = facing(w, x, y, 4 * pi * i / n)
        pipe(
            v,
            [(r * k, 0, z + t * h) for t, k in profile],
            0.035 * r,
            "Bell" if m == "Gold" else "Roof",
            5,
        )
    w.lathe(x, y, [(z + h - 0.07, r * 0.18), (z + h + 0.13, r * 0.18)], "Gold")


def cross(w, x, y, top, h):
    z = top - h
    oval(w, x, y, z + 0.09 * h, h * 0.086, h * 0.086, h * 0.092, "Gold")
    for s in [0, pi / 2]:
        v = facing(w, x, y, s)
        v.rod(0, z, 0, top, -0.014 * h, 0.021 * h, "Gold")
        for l, a, k in [(0.156, 0.77, 0), (0.235, 0.61, 0), (0.171, 0.35, -0.066)]:
            v.rod(
                -l * h,
                z + (a - k) * h,
                l * h,
                z + (a + k) * h,
                -0.018 * h,
                0.018 * h,
                "Gold",
            )
        for d in (-1, 1):
            pipe(
                v,
                [
                    (d * 0.215 * h, 0, z + 0.62 * h),
                    (d * 0.27 * h, 0, z + 0.23 * h),
                    (d * 0.72 * h, 0, z - 0.2 * h),
                ],
                0.008 * h,
                "Bell",
                4,
            )


def scroll(w, x, y, z, r):
    pts = []
    for i in range(22):
        t = i * pi / 14
        pts.append(
            (x + r * (1 - i / 27) * cos(t), y, z + abs(r) * (1 - i / 27) * sin(t))
        )
    pipe(w, pts, 0.104 * abs(r), "Ivory")


def baroque(w, x, z, r, high):
    # Broken segmental pediment and stucco crest.
    w.arc(x, z, r, high, 0.31, -0.62, 0.02, "Ivory", 20)
    w.arc(x, z + 0.26, r + 0.17, high, 0.15, -0.79, 0.07, "Chalk", 20)
    for s in [-1, 1]:
        scroll(w, x + s * 0.33 * r, -0.76, z + high * 0.36, s * 0.26 * r)
        pipe(
            w,
            [
                (x + s * 0.21 * r, -0.63, z),
                (x + s * 0.49 * r, -0.66, z + high * 0.12),
                (x + s * 0.67 * r, -0.63, z + 0.23),
            ],
            0.12,
            "Ivory",
        )
    oval(w, x, -0.78, z + 0.35 * high, 0.53, 0.26, 0.68, "Chalk")


def bay(w, x, z, r, upper=False):
    w.instance("Abbey", x, -0.15, z, r / 0.8, 1, 1.52)
    for s in [-1, 1]:
        col = x + s * (r + 0.46)
        column(w, col, -0.32, z - 0.25, 6.6, 0.245, "Ivory")
        w.box(col - 0.43, col + 0.43, -0.72, 0.05, z - 0.66, z - 0.26, "Chalk")
    if upper:
        baroque(w, x, z + 9, r + 1.12, 1.12)
    else:
        pediment(w, x, r + 0.84, z + 9.57, 1.03, "Ice", 0.43)
    w.box(x - r - 0.83, x + r + 0.83, -0.65, 0.21, z - 0.47, z - 0.12, "Ivory")


def pilaster(w, x, z, t, r):
    w.box(x - r * 1.25, x + 1.25 * r, -0.65, 0.1, z, t, "Ivory")
    column(w, x, -0.69, z, t - z, r, "Ivory", 16)
    capital(w, x, -0.69, t - 0.34, r, "Chalk")


def belt(w, l, r, z, b=1):
    for a, k, m in [
        (-1.6, 0.52, "Chalk"),
        (-1.29, 0.49, "Ice"),
        (-0.63, 0.88, "Ivory"),
        (-0.42, 1.1, "Chalk"),
        (-0.17, 1.34, "Ivory"),
        (0.02, 1.38, "Snow"),
    ]:
        w.box(
            l - 0.07,
            r + 0.07,
            -k * b,
            0.2,
            z + a,
            z
            + a
            + (
                0.69
                if m == "Ice"
                else 0.305 if a < -0.42 else 0.259 if a < 0 else 0.092
            ),
            m,
        )


def ring(w, x, y, profile, m="Ivory", n=40):
    w.lathe(x, y, profile, m, n)


def radial(w, x, y, i, n, r):
    a = 2 * pi * i / n
    return facing(w, x + sin(a) * r, y - cos(a) * r, a)


def crown(w, x, y, z, r, h):
    p = [
        (0, 1),
        (0.12, 1.01),
        (0.32, 0.954),
        (0.51, 0.827),
        (0.72, 0.638),
        (0.88, 0.49),
        (1, 0.39),
    ]
    ring(w, x, y, [(z + h * a, r * v) for a, v in p], "Slate", 48)
    for i in range(16):
        v = facing(w, x, y, i * pi / 8)
        pipe(v, [(0, -r * k, z + h * b) for b, k in p], r * 0.016, "Roof")


def belfry(w):
    # Origin at the crossing roof. Upper loggia has real light between the piers.
    ring(w, 0, 0, [(34.9, 6.24), (37.7, 6.24), (38.9, 5.47), (51.27, 5.47)], "Ice", 16)
    for b in (37.9, 50.9, 62.59):
        ring(
            w,
            0,
            0,
            [
                (b - 0.37, 5.86),
                (b, 6.07),
                (b + 0.23, 6.39),
                (b + 0.54, 6.32),
                (b + 0.69, 6.62),
            ],
            "Ivory",
            16,
        )
        ring(w, 0, 0, [(b + 0.68, 6.64), (b + 0.81, 6.65)], "Snow", 16)
    for i in range(4):
        v = radial(w, 0, 0, i, 4, 5.36)
        v.box(-2.87, 2.87, -0.08, 1.9, 38, 51, "Ice")
        v.box(-1.22, 1.22, -0.18, 0.05, 39.4, 46.6, "Glass")
        v.arc(0, 46.6, 1.2, 1.5, 0.28, -0.38, 0.05, "Ivory")
        for j in range(-2, 3):
            v.box(
                j * 0.44 - 0.042, j * 0.44 + 0.042, -0.25, -0.11, 39.3, 46.6, "Painted"
            )
        for j in range(9):
            v.box(-1.24, 1.24, -0.26, -0.12, 39.4 + j * 0.88, 39.48 + j * 0.88, "Chalk")
        baroque(v, 0, 48.19, 2.08, 1.17)
        for s in [-1, 1]:
            p = s * 2.35
            column(v, p, -0.04, 38.64, 11.31, 0.53, "Ivory")
            column(v, p, 0.16, 51.58, 10.48, 0.5, "Ivory")
            capital(v, p, 0.16, 61.87, 0.5)
            v.box(p - 0.64, p + 0.64, 0.37, 2.4, 51.39, 62.47, "Ice")
        v.arc(0, 58.25, 1.83, 2.8, 0.56, -0.1, 1.35, "Chalk")
        baroque(v, 0, 60.87, 2.56, 1.32)
        v.box(-2.79, 2.79, 0.12, 1.36, 61.84, 62.69, "Ice")
    ring(
        w,
        0,
        0,
        [
            (53.48, 1.39),
            (53.72, 1.45),
            (54.14, 1.1),
            (55.77, 0.68),
            (56.18, 0.24),
            (61.6, 0.1),
        ],
        "Bell",
        16,
    )
    crown(w, 0, 0, 63.26, 5.4, 4.2)
    ring(w, 0, 0, [(66.77, 2.57), (67.47, 2.98), (67.79, 3.37)], "Gold", 18)
    orb(w, 0, 0, 67.62, 3.78, 7.44)
    cross(w, 0, 0, 80.22, 5.21)


def crossing(site):
    g = Body()
    w = church(g)
    # Crossing drum with 12 framed lights. Upper lantern, bulb and cross.
    ring(w, 0, 0, [(33.44, 15.9), (39, 15.71), (43, 14.01), (56.86, 14.01)], "Ice", 48)
    for z in [41.18, 54.95]:
        ring(
            w,
            0,
            0,
            [
                (z, 14.24),
                (z + 0.21, 14.65),
                (z + 0.56, 14.69),
                (z + 0.69, 15.28),
                (z + 1.11, 15.32),
            ],
            "Ivory",
            48,
        )
    for i in range(12):
        v = radial(w, 0, 0, i, 12, 13.93)
        v.instance("Abbey", 0, -0.19, 42.86, 2.11, 1, 1.77)
        for s in [-1, 1]:
            column(v, s * 2.63, -0.25, 42.19, 12.58, 0.51, "Ivory")
        baroque(v, 0, 53.79, 2.74, 2.51)
    crown(w, 0, 0, 56.04, 14.82, 15.38)
    for i in range(8):
        v = radial(w, 0, 0, i, 8, 11.91)
        v.box(-1.64, 1.64, -0.17, 2.96, 57.56, 64.78, "Ice")
        v.instance("Fan", 0, -0.26, 58.5, 1.32, 1, 1.79)
        baroque(v, 0, 64.56, 1.86, 1.84)
    ring(
        w,
        0,
        0,
        [
            (70.76, 5.85),
            (71.79, 6.73),
            (72.08, 6.77),
            (72.51, 5.43),
            (78.46, 5.43),
            (78.72, 6.61),
        ],
        "Slate",
        24,
    )
    for i in range(8):
        v = radial(w, 0, 0, i, 8, 5.19)
        v.instance("Fan", 0, -0.29, 72.27, 1.33, 1, 1.62)
        column(v, 1.95, -0.14, 72.1, 6.32, 0.37, "Chalk")
    crown(w, 0, 0, 78.53, 6.71, 2.79)
    orb(w, 0, 0, 81.18, 4.06, 7.14)
    cross(w, 0, 0, 93.7, 5.46)
    site.put("Lantern", g, "Cathedral", "Pavlov 1908")
    g = Body()
    belfry(g.wall())
    site.module("Campanile", g)


def make(site):
    crossing(site)
    g = Body()
    w = church(g)
    for x in (-12.77, 12.77):
        for y in (-12.77, 12.77):
            w.instance("Campanile", x, y, 0)
    w.box(-25.78, 25.78, -25.5, 24.3, 0, 35.81, "Ice", True)
    hip(w, -26.4, 26.4, -26.2, 24.8, 35.83, 4.68, "Snow")
    for i in range(4):
        d = [25.5, 25.78, 24.3, 25.78][i]
        v = radial(w, 0, 0, i, 4, d)
        v.box(-25.86, 25.86, -0.11, 0.34, 0, 2.11, "Granite")
        for z in (18.23, 35.71):
            belt(v, -25.8, 25.8, z)
        for s in [-1, 1]:
            for a in [9.44, 16.23, 24.22]:
                for z, t in [(2.3, 16.76), (18.68, 34.19)]:
                    pilaster(v, a * s, z, t, 0.83)
            for a in [12.83, 20.4]:
                bay(v, a * s, 4.12, 1.34)
                bay(v, a * s, 21.5, 1.33, True)
            v.box(
                min(s * 7.8, s * 17.53),
                max(s * 7.8, s * 17.53),
                -0.61,
                0.12,
                0,
                2.74,
                "Granite",
            )
        # Paired Ionic/Corinthian orders on the projecting entrance bays.
        dep = [14.27, 2.22, 5.49, 2.22][i]
        v.box(-8.97, 8.97, -dep, 0.16, 0.06, 35.72, "Ice", True)
        if i == 0:
            for s in [-1, 1]:
                a = 9.91 * s
                v.box(a - 5.06, a + 5.06, -6.22, 0.13, 0.06, 35.6, "Ice", True)
                p = v.sub(a, a + 1, -6.22)
                for z in [18.23, 35.68]:
                    belt(p, -5.12, 5.12, z)
                bay(p, 1.61 * s, 4.05, 1.21)
                bay(p, 1.61 * s, 21.52, 1.14, True)
                for z, t in [(2.28, 16.7), (18.7, 34.22)]:
                    pilaster(p, s * 4.01, z, t, 0.73)
                q = facing(v, s * 8.98, (-dep - 6.2) / 2, s * pi / 2)
                for z in [18.23, 35.68]:
                    belt(q, -4.24, 4.23, z)
                bay(q, 0, 4.09, 1.13)
                bay(q, 0, 21.49, 1.11, True)
        p = v.sub(0, 1, -dep)
        for z in [18.25, 35.74]:
            belt(p, -9, 9, z)
        p.box(-9.24, 9.24, -0.58, 0.21, 0.03, 3.32, "Granite")
        for s in [-1, 1]:
            for a in [4.51, 7.34]:
                pilaster(p, s * a, 3.21, 16.89, 0.94)
                pilaster(p, s * a, 18.75, 34.23, 0.81)
            oval(p, s * 6, -0.42, 15.14, 0.91, 0.36, 0.91, "Chalk")
        p.instance(
            "Portal" if i != 2 else "Abbey",
            0,
            -0.64,
            2.12,
            2.74,
            2,
            2.99 if i != 2 else 1.77,
        )
        p.arc(0, 9.45, 2.48, 3.09, 0.39, -1.05, -0.27, "Ivory", 23)
        baroque(p, 0, 13.76, 3.43, 2.02)
        oval(p, 0, -0.38, 26.19, 3.03, 0.22, 4.01, "Glass", 28, 14)
        p.arc(0, 26.19, 2.95, 4.12, 0.66, -0.91, -0.06, "Chalk", 36, 0, pi * 2)
        p.arc(0, 26.19, 2.85, 4, 0.12, -0.98, -0.19, "Ivory", 36, 0, pi * 2)
        for k in range(6):
            a = pi * k / 6
            p.rod(
                -2.9 * cos(a),
                26.19 - 3.98 * sin(a),
                2.9 * cos(a),
                26.19 + 3.98 * sin(a),
                -0.69,
                0.061,
                "Painted",
            )
        baroque(p, 0, 31.14, 3.45, 1.92)
        p.prism(
            [
                (7.44 * cos(a * pi / 28), 35.89 + 4.32 * sin(a * pi / 28))
                for a in range(29)
            ],
            -0.53,
            3.17,
            "Ice",
        )
        p.arc(0, 35.81, 7.34, 4.32, 0.51, -1, 3.52, "Ivory", 27)
        p.arc(0, 35.94, 7.77, 4.65, 0.18, -1.23, 3.55, "Snow", 27)
        for s in [-1, 1]:
            figure(p, s * 2.18, -0.99, 36.11, 2.39, "Ivory", True)
            scroll(p, s * 3.93, -1.12, 36.66, s * 0.83)
        oval(p, 0, -1.03, 37.44, 1.21, 0.52, 1.64, "Chalk")
        if i != 2:
            steps(p, 0, -6.18, 11.36, 0.165, 1.95, 13, 0.37)
            p.box(-5.66, 5.66, -1.38, -0.16, 0, 2.115, "Granite", True)
    site.put("Resurrection", g, "Cathedral", "FExtTCathedral")
