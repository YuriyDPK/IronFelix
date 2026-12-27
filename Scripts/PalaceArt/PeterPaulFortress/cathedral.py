"""Individual silhouette of the cathedral and the connected grand ducal chapel."""

from parts import *


def local(g):
    return g.wall((206, 1426), (206 + cos(0.457), 1426 + sin(0.457)))


def finial(w, x, y, z, h, metal="Gold"):
    w.lathe(
        x,
        y,
        [
            (z, 0.12 * h),
            (z + h * 0.21, 0.19 * h),
            (z + h * 0.3, 0.215 * h),
            (z + h * 0.53, 0.08 * h),
            (z + h * 0.6, 0.035 * h),
        ],
        metal,
        16,
    )
    w.box(
        x - 0.028 * h,
        x + 0.028 * h,
        y - 0.022 * h,
        y + 0.022 * h,
        z + 0.59 * h,
        z + h,
        metal,
    )
    w.box(
        x - 0.145 * h,
        x + 0.145 * h,
        y - 0.029 * h,
        y + 0.029 * h,
        z + 0.832 * h,
        z + 0.875 * h,
        metal,
    )


def dome(w, x, y, b, r, top, far, tomb=False):
    n = 32
    h = top - b
    z = b + h * 0.36
    w.lathe(
        x,
        y,
        [
            (b, r),
            (b + h * 0.04, 1.08 * r),
            (b + h * 0.07, r),
            (z - 0.65, r),
            (z - 0.41, 1.08 * r),
            (z, 1.08 * r),
        ],
        "Chalk" if tomb else "Ochre",
        n,
    )
    profile = [
        (z, 1.14 * r),
        (z + h * 0.042, 1.12 * r),
        (z + h * 0.10, 0.97 * r),
        (z + h * 0.20, 0.88 * r),
        (z + h * 0.27, 0.73 * r),
        (z + h * 0.32, 0.5 * r),
        (z + h * 0.34, 0.26 * r),
    ]
    w.lathe(x, y, profile, "Slate" if tomb else "Green", n)
    if not far:
        for i in range(16):
            v = facing(w, x, y, i * pi / 8)
            column(v, 0, -r, b + 0.15, z - b - 0.24, 0.27 if tomb else 0.24, "Chalk", 9)
            a = facing(w, x, y, (i + 0.5) * pi / 8)
            a.instance("Fan", 0, -r, b + 0.94, min(1, r * 0.14), 1, (z - b - 1.6) / 3.3)
            pipe(
                v,
                [(0, -d, t) for t, d in profile],
                0.083,
                "Gold" if not tomb else "Green",
            )
    w.lathe(
        x,
        y,
        [
            (b + 0.7 * h, 0.32 * r),
            (b + 0.728 * h, 0.32 * r),
            (b + 0.76 * h, 0.235 * r),
            (b + 0.821 * h, 0.231 * r),
            (b + 0.828 * h, 0.31 * r),
        ],
        "Chalk",
        12,
    )
    finial(w, x, y, b + 0.828 * h, h * 0.172)


def dial(w, b):
    w.prism(
        [(1.62 * cos(i * pi / 20), b + 1.62 * sin(i * pi / 20)) for i in range(40)],
        -0.18,
        0.02,
        "Black",
    )
    for k, d in [(0.09, 1.59), (0.045, 1.18)]:
        w.arc(0, b, d, d, k, -0.23, -0.14, "Gold", 40, 0, 2 * pi)
    for i in range(12):
        a = i * pi / 6
        w.rod(
            1.27 * cos(a),
            b + 1.27 * sin(a),
            1.51 * cos(a),
            b + 1.51 * sin(a),
            -0.25,
            0.052,
            "Gold",
        )
    for a, r in [(1.61, 1.24), (2.59, 0.88)]:
        w.rod(0, b, r * cos(a), b + r * sin(a), -0.28, 0.046, "Gold")


def nave(site, far):
    g = Body()
    w = local(g)
    for l, r, d, e, h in [
        (0, 55.25, -15, 14.33, 16.9),
        (55.25, 63.14, -13.1, 9.24, 15.3),
    ]:
        w.box(l, r, d, e, -0.14, h, "Ochre", not far)
        hip(
            w,
            l - 0.48,
            r + 0.44,
            d - 0.46,
            e + 0.45,
            h,
            5.57 if l == 0 else 3.49,
            "Green",
            not far,
        )
        if far:
            continue
        for a, b in edges(rect(w, l, r, d, e)):
            v = g.wall(a, b)
            v.box(0, v.w, -0.31, 0.11, 0, 1.04, "Quay")
            for k, x in [
                (1.04, 0.37),
                (1.32, 0.27),
                (h - 1.68, 0.22),
                (h - 0.83, 0.37),
                (h - 0.37, 0.52),
            ]:
                v.box(-x * 0.5, v.w + x * 0.5, -x, 0.11, k, k + 0.28, "Chalk")
            n = round(v.w / 6.13)
            for i in range(n + 1):
                x = v.w * i / n
                v.box(x - 0.54, x + 0.54, -0.22, 0.04, 1.34, h - 1.34, "Chalk")
                for t, bottom in [(1.28, 1.68), (h - 2.27, h - 1.64)]:
                    v.box(x - 0.72, x + 0.72, -0.34, 0.04, t, bottom, "Chalk")
                if i < n and v.w > 10:
                    c = x + v.w / (2 * n)
                    v.instance("Abbey", c, -0.025, 3.8, 1.18, 1, 1.49)
    if not far:
        for x, y, a in [(0, -0.55, -pi / 2), (39.94, -15, 0)]:
            v = facing(w, x, y, a)
            v.instance("Portal", 0, -0.04, 0.18, 1.85, 1.25, 1.97)
            canopy(v, 0, 4.7, 7.14, 0.91, 4.56)
            for j in range(3):
                v.box(
                    -4.84,
                    4.84,
                    -5.17 + j * 0.38,
                    -4.47,
                    0.05,
                    0.22 + j * 0.14,
                    "Granite",
                    True,
                )
        v = facing(w, 63.14, -1.92, pi / 2)
        v.prism(
            [
                (-10.92, 15.24),
                (10.92, 15.24),
                (6.75, 16.18),
                (3.36, 20.04),
                (0, 21.21),
                (-3.36, 20.04),
                (-6.75, 16.18),
            ],
            -0.47,
            4,
            "Ochre",
        )
        v.arc(0, 18.48, 1.43, 1.43, 0.34, -0.81, -0.43, "Chalk", 22, 0, 2 * pi)
        for s in (-1, 1):
            v.rod(s * 10.79, 15.63, s * 2.85, 20.56, -0.63, 0.19, "Chalk")
    dome(w, 42.23, -0.31, 19.37, 5.81, 39.86, far)
    site.put("FarNave" if far else "Nave", g, "Cathedral", "r2594681", far)


def bell(site, far):
    g = Body()
    w = facing(local(g), 7.49, -0.41)
    for i, (r, b, h) in enumerate(
        [(7.44, 16.85, 28.94), (6.32, 28.94, 40.86), (5.25, 40.86, 51.57)]
    ):
        a = 1.5
        if i:
            for x in (-1, 1):
                for y in (-1, 1):
                    w.box(
                        min(x * r, x * a),
                        max(x * r, x * a),
                        min(y * r, y * a),
                        max(y * r, y * a),
                        b,
                        h,
                        "Ochre",
                    )
        else:
            w.box(-r, r, -r, r, b, h, "Ochre")
        w.box(-r - 0.41, r + 0.41, -r - 0.41, r + 0.41, h - 0.78, h + 0.06, "Chalk")
        if i:
            # Cross-shaped clear ringing chamber, corner piers, visible bell.
            w.box(-r, r, -r, r, b, b + 1.64, "Ochre")
            w.lathe(
                0,
                0,
                [
                    (b + 2.55, 1.5),
                    (b + 2.81, 1.44),
                    (b + 3.47, 1.02),
                    (b + 5.23, 0.73),
                    (b + 5.68, 0.13),
                    (h, 0.13),
                ],
                "Bell",
                12,
            )
        if far:
            # At 400–850 m the cornice arris defines the apparent width of each tier.
            w.box(-r - 0.73, r + 0.73, -r - 0.73, r + 0.73, h - 0.21, h + 0.02, "Chalk")
            if i < 2:
                for j in [1, 3]:
                    v = facing(w, 0, 0, pi * j / 2)
                    v = facing(v, 0, -r)
                    for sign in (-1, 1):
                        R = 14.97 if i == 0 else 8.19
                        v.prism(
                            [
                                (sign * r, b),
                                (sign * R, b),
                                (sign * R, b + 1.53),
                                (sign * (r + 0.99), b + 4.02),
                                (sign * r, b + 7.82),
                            ],
                            -0.47,
                            1.59,
                            "Ochre",
                        )
            continue
        for j in range(4):
            v = facing(w, 0, 0, pi * j / 2)
            v = facing(v, 0, -r)
            for z, d, t in [
                (b + 0.08, 0.28, 0.23),
                (b + 1.26, 0.21, 0.23),
                (h - 1.38, 0.29, 0.12),
                (h - 0.56, 0.57, 0.29),
                (h - 0.21, 0.73, 0.23),
            ]:
                v.box(-r - d, r + d, -d, 0.11, z, z + t, "Chalk")
            if i == 0:
                v.instance("Fan", 0, -0.07, b + 2.1, 1.52, 1, 1.77)
            else:
                v.box(-a, a, 0, r - 0.31, h - 2.68, h, "Ochre")
                v.arc(0, h - 4.15, a, a, 0.34, -0.48, 0.24, "Chalk", 14)
                v.prism(
                    [
                        (a * cos(t * pi / 14), h - 4.15 + a * sin(t * pi / 14))
                        for t in range(15)
                    ]
                    + [(-a, h - 2.51), (a, h - 2.51)],
                    0,
                    r - 0.31,
                    "Ochre",
                )
            for s in [-1, 1]:
                for x in [r - 0.46, r - 1.59]:
                    column(v, s * x, -0.17, b + 1.39, h - b - 2.53, 0.39, "Chalk", 12)
                v.box(
                    s * 1.65 - 0.155,
                    s * 1.65 + 0.155,
                    -0.22,
                    0.05,
                    b + 1.55,
                    h - 4.07,
                    "Chalk",
                )
                if i < 2:
                    v.rod(s * 2.53, h - 2.97, 0, h - 1.53, -0.42, 0.155, "Chalk", 0.49)
                if i < 2 and j % 2 == 1:
                    # Curved volutes bracing the west front.
                    R = 14.97 if i == 0 else 8.19
                    v.prism(
                        [
                            (s * r, b),
                            (s * R, b),
                            (s * R, b + 0.96),
                            (s * (r + 0.99), b + 3.85),
                            (s * r, b + 7.82),
                        ],
                        -0.24,
                        1.59,
                        "Ochre",
                    )
                    v.rod(
                        s * R, b + 0.96, s * (r + 0.98), b + 3.9, -0.47, 0.17, "Chalk"
                    )
                    v.arc(
                        s * (R - 0.94),
                        b + 1.34,
                        0.78,
                        0.78,
                        0.2,
                        -0.54,
                        -0.24,
                        "Chalk",
                        15,
                        0,
                        2 * pi,
                    )
    w.lathe(
        0,
        0,
        [(51.47, 5.89), (52.2, 5.78), (54.6, 4.85), (55.59, 3.06), (56, 2.77)],
        "Green",
        16,
    )
    for i in range(4):
        v = facing(w, 0, 0, pi * i / 2)
        v = facing(v, 0, -5.21)
        v.prism(
            [
                (3.81 * cos(t * pi / 18), 51.53 + 4.49 * sin(t * pi / 18))
                for t in range(19)
            ],
            -0.52,
            2.11,
            "Chalk",
        )
        if not far:
            dial(facing(v, 0, -0.56), 53.54)
    for z, r, h in [(55.55, 3.26, 6.17), (69.33, 2.13, 4.66)]:
        w.lathe(
            0,
            0,
            [
                (z, r + 0.43),
                (z + 0.38, r + 0.32),
                (z + 0.66, r),
                (z + h - 0.39, r),
                (z + h, r + 0.29),
            ],
            "Chalk",
            8,
        )
        for i in range(8):
            v = facing(w, 0, 0, pi / 8 + i * pi / 4)
            if far:
                v.box(-r * 0.21, r * 0.21, -r, -r * 0.8, z + 0.9, z + h - 0.66, "Black")
            else:
                v.instance(
                    "Blind", 0, -0.93 * r, z + 0.77, r * 0.24, 1, (h - 1.21) / 3.26
                )
    w.lathe(
        0,
        0,
        [(61.67, 3.87), (62.33, 4.05), (63.4, 3.94), (66.6, 2.62), (69.4, 2.38)],
        "Green",
        16,
    )
    w.lathe(0, 0, [(73.86, 2.71), (74, 2.64), (115.31, 0.26)], "Gold", 8)
    oval(w, 0, 0, 115.76, 0.81, 0.81, 0.81, "Gold", 12, 8)
    w.box(-0.11, 0.11, -0.11, 0.11, 116.36, 122.5, "Gold")
    w.box(-1.65, 1.65, -0.11, 0.11, 120.52, 120.77, "Gold")
    # Keep the weather vane, cross and needle ribs identical on the distant version.
    for i in range(8):
        v = facing(w, 0, 0, i * pi / 4)
        pipe(v, [(2.64, 0, 74), (0.26, 0, 115.31)], 0.031, "Gold", 4)
    figure(w, -0.76, -0.22, 116.6, 3.21, "Gold", True)
    pipe(
        w,
        [(-1, 0.11, 118.09), (-2.87, 0.55, 118.49), (-3.46, 0.86, 118.03)],
        [0.47, 0.21, 0.02],
        "Gold",
    )
    site.put("FarSpire" if far else "Spire", g, "Cathedral", "r2594681", far)


def crypt(site, far):
    g = Body()
    w = local(g)
    for a, b, d, e, h in [
        (36, 46.94, 14.3, 25.9, 9.16),
        (36, 70.15, 19.64, 33.52, 10.76),
        (70.14, 80, 19.61, 25.64, 9.44),
        (79.83, 114.09, 13.43, 33.46, 17.92),
    ]:
        w.box(a, b, d, e, -0.05, h, "Ochre", not far)
        hip(w, a - 0.32, b + 0.31, d - 0.36, e + 0.36, h, 3.84, "Slate", not far)
        if not far:
            for p, q in edges(rect(w, a, b, d, e)):
                v = g.wall(p, q)
                v.box(0, v.w, -0.31, 0.04, 0.05, 0.92, "Granite")
                v.box(0, v.w, -0.48, 0.11, h - 0.61, h, "Chalk")
                n = round(v.w / 5)
                for i in range(n):
                    x = v.w * i / n
                    column(v, x, -0.16, 0.85, h - 1.29, 0.34, "Chalk", 10)
                    v.instance(
                        "Fan", x + v.w * 0.5 / n, 0, 2.16, 1.4, 1, (h - 4.36) / 3.21
                    )
    if not far:
        v = facing(w, 96.87, 33.46, pi)
        canopy(v, 0, 5.53, 8.48, 2.52, 3.95)
        v.instance("Portal", 0, -0.25, 0.25, 1.91, 1, 1.97)
    dome(w, 96.95, 23.41, 19.44, 9.54, 48, far, True)
    site.put("FarCrypt" if far else "Crypt", g, "Cathedral", "r2594692", far)


def build(site, far):
    for f in (nave, bell, crypt):
        f(site, far)
