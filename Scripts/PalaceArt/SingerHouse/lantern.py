"""The lantern corner, corrugated copper bell, glass ball and roof trusses."""

from front import *


def roofstrip(w, a, b, c, d, mat):
    w.g.add([w.p(*p) for p in (a, b, c, d)], [(0, 1, 2, 3)], mat)


def mansard(w):
    # Convex slate-like apron, rolled seams and a flatter inner pitch.
    profile = [
        (-0.015, 23.161),
        (0.127, 24.103),
        (0.419, 25.137),
        (0.873, 25.919),
        (1.603, 26.819),
        (2.493, 27.319),
        (3.124, 27.505),
        (6.221, 27.36),
        (8.061, 26.342),
    ]
    for (x, z), (u, v) in zip(profile, profile[1:]):
        roofstrip(w, (0, x, z), (w.w, x, z), (w.w, u, v), (0, u, v), "Zinc")
    for x in row(0.043, w.w - 0.043, round(w.w / 0.72)):
        pipe(w, [(x, y, z) for y, z in profile], 0.028, P)
    for k in range(7):
        y, z = profile[k]
        w.box(0, w.w, y - 0.027, y + 0.095, z - 0.046, z + 0.017, "Zinc")
    w.box(0, w.w, 0.33, 7.867, 22.996, 23.78, "Zinc")
    for x in [0, w.w]:
        w.g.add(
            [w.p(x, y, z) for y, z in profile] + [w.p(x, 8.061, 23.161)],
            [list(range(len(profile) + 1))[:: (1 if x == 0 else -1)]],
            "Zinc",
        )
    w.box(0, w.w, 7.961, 8.102, 22.82, 26.36, "Zinc")


def tower(w):
    # Profile picked from 1904 plates 23, 24 and the built elevations.
    base = [
        (23.14, 3.98),
        (24.4, 4.118),
        (25.3, 4.061),
        (26.42, 3.919),
        (28.08, 3.715),
        (29.742, 3.442),
        (31.206, 3.126),
        (32.004, 2.833),
    ]
    w.lathe(0, 0, base, "Bottle", 48)
    for sector in range(48):
        for band in range(3, 7):
            (z, r), (t, q) = base[band : band + 2]
            if (sector + band) % 4 not in (0, 2):
                continue
            pts = []
            for n, h, d in [
                (sector, z, r),
                (sector + 1, z, r),
                (sector + 1, t, q),
                (sector, t, q),
            ]:
                a = n * pi / 24
                pts.append(w.p((d + 0.012) * cos(a), (d + 0.012) * sin(a), h))
            w.g.add(
                pts, [(0, 1, 2, 3)], "Sea" if (sector + band) % 4 == 0 else "BottlePale"
            )
    for (z, r), (t, q) in zip(base, base[1:]):
        w.lathe(0, 0, [(t - 0.081, q + 0.071), (t + 0.041, q + 0.078)], B, 48)
    for i in range(48):
        a = 2 * pi * i / 48

        def radial(d, z):
            return (d * cos(a), d * sin(a), z)

        pipe(
            w, [radial(r + 0.026, z) for z, r in base], 0.058 if i % 6 else 0.151, B, 8
        )
        if i % 6 == 0:
            for j in (-1, 1):
                pipe(
                    w,
                    [
                        (
                            (r + 0.104) * cos(a) - j * 0.133 * sin(a),
                            (r + 0.104) * sin(a) + j * 0.133 * cos(a),
                            z,
                        )
                        for z, r in base
                    ],
                    0.039,
                    H,
                )
            frame = w.g.wall(
                w.p(*radial(3.127, 0))[:2],
                w.p(3.127 * cos(a) - sin(a), 3.127 * sin(a) + cos(a), 0)[:2],
            )
            for j in (-1, 1):
                coil(frame, 0.452 * j, -0.087, 31.364, j * 0.39, 0.664, 0.068, P)
                leaf(frame, (0, -0.157, 30.023), (j * 0.76, -0.069, 31.74), 0.17, B)
            oval(frame, 0, -0.171, 31.43, 0.388, 0.168, 0.534, P)
            blossom(frame, 0, -0.366, 31.444, 0.252, H)
            for k in range(3):
                leaf(
                    frame,
                    (0, -0.282 - k * 0.13, 30.721 - k * 0.998),
                    (0.224 * (-1) ** k, -0.492 - 0.133 * k, 29.52 - k * 0.998),
                    0.079,
                    H,
                )
    w.lathe(
        0,
        0,
        [
            (31.86, 2.84),
            (32.02, 3.169),
            (32.205, 3.118),
            (32.268, 3.246),
            (32.48, 3.049),
            (32.55, 2.927),
        ],
        B,
        48,
    )
    cap = [
        (32.475, 2.914),
        (32.76, 2.843),
        (33.32, 2.462),
        (33.77, 2.052),
        (34.18, 1.53),
        (34.462, 1.204),
        (34.651, 1.064),
        (34.783, 0.937),
    ]
    w.lathe(0, 0, cap, P, 48)
    for i in range(32):
        a = i * pi / 16
        pipe(w, [radial(r, z) for z, r in cap], 0.064, B, 8)
        oval(w, *radial(3.109, 32.17), 0.099, 0.098, 0.107, H)
    for j in range(1, 9):
        z = 32.60 + j * 0.218
        d = next(
            r + (z - a) * (q - r) / (b - a)
            for (a, r), (b, q) in zip(cap, cap[1:])
            if a <= z <= b
        )
        w.lathe(0, 0, [(z, d + 0.03), (z + 0.056, d + 0.032)], B, 40)
    w.lathe(
        0,
        0,
        [
            (34.61, 0.91),
            (34.78, 1.216),
            (34.912, 1.238),
            (35.062, 0.889),
            (35.527, 0.604),
            (36.117, 0.62),
            (36.367, 0.825),
            (36.45, 0.803),
        ],
        B,
        36,
    )
    for j in (-1, 1):
        a = w.p(j * 0.755, -0.249, 0)
        f = w.g.wall(a[:2], w.p(j * 0.755 + 1, -0.249, 0)[:2])
        g = Body()
        figure(g.wall(), j, True)
        w.g.add(
            [f.p(x * j - 0.119 * j * z, y, 34.861 + 1.052 * z) for x, y, z in g.v],
            [t if j > 0 else t[::-1] for t in g.f],
            B,
        )
    # Backlit body, 15-degree meridians, oblique sign ribbon with isolated inscription.
    z0 = 37.739
    oval(w, 0, 0, z0, 1.348, 1.348, 1.348, "Opal", 48, 24)
    for i in range(24):
        a = pi * i / 12
        pipe(
            w,
            [
                radial(1.412 * cos(t), z0 + 1.412 * sin(t))
                for t in row(-pi / 2, pi / 2, 22)
            ],
            0.017,
            P,
        )
    for t in row(-pi / 2, pi / 2, 10)[1:-1]:
        z = z0 + 1.4 * sin(t)
        r = 1.414 * cos(t)
        w.lathe(0, 0, [(z - 0.017, r), (z + 0.017, r)], B, 48)
    for i in range(72):
        a, b = i * pi / 36, (i + 1) * pi / 36

        def ribbon(ang, f):
            z = 0.66 * cos(ang) + f
            return (
                sqrt(2.093 - z * z) * cos(ang),
                sqrt(2.093 - z * z) * sin(ang),
                z0 + z,
            )

        roofstrip(
            w,
            ribbon(a, -0.187),
            ribbon(b, -0.187),
            ribbon(b, 0.187),
            ribbon(a, 0.187),
            B,
        )
        for k in (-0.188, 0.188):
            pipe(w, [ribbon(a, k), ribbon(b, k)], 0.021, H)
    w.lathe(0, 0, [(39.114, 0.149), (39.222, 0.106), (39.329, 0.01)], H, 12)


def gable(w, height=2.2):
    # Shallow courtyard wing with a standing seam ridge.
    for j in (-1, 1):
        x = 3.55 * j
        for d in row(0.064, w.w - 0.064, round(w.w / 0.84)):
            pipe(w, [(d, 0, 23.101 + height), (d, x, 23.091)], 0.023, P)
        v = [
            w.p(*p)
            for p in [
                (0, 0, 23.1 + height),
                (w.w, 0, 23.1 + height),
                (w.w, x, 23.09),
                (0, x, 23.09),
            ]
        ]
        w.g.add(v, [(0, 1, 2, 3) if j == 1 else (3, 2, 1, 0)], "Zinc")
    w.box(0, w.w, -0.12, 0.12, 23 + height, 23.18 + height, B)


def chimney(w):
    w.box(-0.51, 0.51, -0.373, 0.373, -1.92, 1.073, "Brick")
    for z in (0.841, 1.127):
        w.box(-0.58, 0.58, -0.419, 0.419, z, z + 0.104, G)
    for x in [-0.27, 0.27]:
        w.lathe(
            x,
            0,
            [
                (1.18, 0.167),
                (1.41, 0.148),
                (1.462, 0.185),
                (1.809, 0.179),
                (1.846, 0.206),
                (1.948, 0.192),
            ],
            "Brick",
            12,
        )
        w.lathe(x, 0, [(1.94, 0.131), (1.953, 0.153)], D, 12)


def skylight(w):
    w.box(-2.31, 2.31, -0.961, 0.961, -0.179, 0.22, "Zinc")
    for j in [-1, 1]:
        a, b = sorted([0, j * 0.949])
        z, v = (0.256, 0.915) if j < 0 else (0.915, 0.256)
        roofstrip(w, (-2.29, a, z), (2.29, a, z), (2.29, b, v), (-2.29, b, v), "Bottle")
        for x in row(-2.289, 2.289, 9):
            pipe(w, [(x, a, z), (x, b, v)], 0.036, P)
        f = w.g.wall(w.p(j * 2.311, 0, 0)[:2], w.p(j * 2.311, j, 0)[:2])
        f.prism([(-0.96, 0.204), (0.96, 0.204), (0, 0.916)], -0.031, 0.043, B)
    w.box(-2.35, 2.35, -0.091, 0.091, 0.891, 0.99, "Zinc")


def scales(w):
    # Staggered pressed metal scallops. The lower edge stands proud of the roof plane.
    for a, z, b, h, n in [
        (0.127, 24.103, 0.419, 25.137, 4),
        (0.419, 25.137, 0.873, 25.919, 3),
        (0.873, 25.919, 1.603, 26.819, 4),
        (1.603, 26.819, 2.493, 27.319, 3),
    ]:
        for i in range(n):
            for j in range(4):
                x = -0.66 + 0.44 * j + 0.22 * (i % 2)
                loop = [(-1, 1), (1, 1)] + [
                    (cos(t), 0.48 - 0.48 * sin(t)) for t in row(0, pi, 6)
                ]
                pts = []
                for u, v in loop:
                    t = (i + v) / n
                    pts.append(
                        w.p(
                            x + 0.219 * u,
                            a + t * (b - a) - 0.058 + 0.049 * v,
                            z + t * (h - z),
                        )
                    )
                w.g.add(
                    pts, [list(reversed(range(len(pts))))], "Zinc" if (j + i) % 7 else P
                )
