"""Architectural sections in survey metres. Wall.at uses positive depth outwards."""

from math import sin, cos, pi, tau, atan2, degrees
from mathutils import Vector
from modules import Wall, Batch

P, S, O, R, G, I, Z = (
    "Plaster",
    "Stucco",
    "Order",
    "Relief",
    "Plinth",
    "Ironwork",
    "Roof",
)
models, poses = {}, {}


def module(name):
    assert name not in models
    models[name] = Batch()
    return Wall(models[name], (0, 0), (1, 0))


def place(name, w, x=0, y=0, z=0, scale=(1, 1, 1), rot=0):
    poses.setdefault(name, []).append(
        (*w.at(x, y, z), degrees(atan2(w.s, w.c)) + rot, *scale)
    )


def tube(w, path, r, mat, n=8):
    pts = list(map(Vector, path))
    verts, faces = [], []
    u = None
    for i, p in enumerate(pts):
        tangent = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        if u is None:
            u = tangent.orthogonal().normalized()
        v = tangent.cross(u).normalized()
        u = v.cross(tangent)
        for j in range(n):
            a = tau * j / n
            verts.append(
                w.at(
                    *(
                        p
                        + (u * cos(a) + v * sin(a))
                        * (r[i] if isinstance(r, list) else r)
                    )
                )
            )
            if i:
                k, l = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                faces.append((k, l, l + n, k + n))
    faces.extend((tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts)))))
    w.b.add(verts, faces, mat)


def turned(w, x, y, profile, mat, n=24):
    pts = [
        w.at(x + r * cos(j * tau / n), y + r * sin(j * tau / n), z)
        for z, r in profile
        for j in range(n)
    ]
    faces = []
    for i in range(len(profile) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.extend((tuple(reversed(range(n))), tuple(range(len(pts) - n, len(pts)))))
    w.b.add(pts, faces, mat)


def cornice(w, a, b, extra=0):
    for z, t, d, m in [
        (18.48, 18.64, 0.15, S),
        (18.64, 18.79, 0.21, S),
        (18.79, 18.88, 0.28, S),
        (18.88, 19.05, 0.34, S),
        (19.05, 19.15, 0.42, R),
        (19.15, 19.91, 0.16, P),
        (19.9, 19.98, 0.33, S),
        (20, 20.23, 0.25, S),
        (20.22, 20.33, 0.5, S),
        (20.32, 20.61, 0.3, S),
        (20.61, 20.76, 0.81, S),
        (20.76, 20.87, 0.91, S),
        (20.87, 21.03, 0.96, S),
        (21.03, 21.09, 1.05, Z),
    ]:
        w.block(a, b, -0.14, d + extra, z, t, m)
    for count, z, t, d, wd in [
        (round((b - a) / 0.19), 19.97, 20.19, 0.41, 0.057),
        (round((b - a) / 0.6), 20.31, 20.64, 0.69, 0.122),
    ]:
        for i in range(count):
            u = a + (b - a) * (i + 0.5) / count
            w.block(u - wd, u + wd, 0.215, d + extra, z, t, R)


def meander(w, a, b, y=0):
    w.block(a, b, -0.08, y + 0.105, 7.77, 8.48, P)
    for z, t, d in [
        (7.66, 7.75, 0.145),
        (7.74, 7.8, 0.21),
        (8.44, 8.52, 0.23),
        (8.5, 8.62, 0.29),
        (8.61, 8.72, 0.39),
        (8.72, 8.86, 0.48),
        (8.85, 8.94, 0.52),
    ]:
        w.block(a, b, -0.06, y + d, z, t, S)
    n = max(1, round((b - a) / 0.78))
    step = (b - a) / n
    for i in range(n):
        path = [
            (0, 0),
            (0.82, 0),
            (0.82, 0.47),
            (0.27, 0.47),
            (0.27, 0.23),
            (0.53, 0.23),
        ]
        u = a + i * step
        for (x, z), (q, k) in zip(path, path[1:]):
            w.block(
                u + min(x, q) * step - 0.037,
                u + max(x, q) * step + 0.037,
                y + 0.10,
                y + 0.157,
                7.84 + min(z, k),
                7.92 + max(z, k),
                R,
            )
        w.block(u + 0.96 * step, u + 1.04 * step, y + 0.10, y + 0.157, 7.84, 8.43, R)


def corinthian():
    w = module("Corinthian")
    w.block(-0.655, 0.655, -0.655, 0.655, 0, 0.135, G)
    turned(
        w,
        0,
        0,
        [
            (0.13, 0.62),
            (0.16, 0.66),
            (0.22, 0.67),
            (0.26, 0.65),
            (0.29, 0.57),
            (0.34, 0.54),
            (0.36, 0.585),
            (0.405, 0.585),
            (0.44, 0.55),
            (0.48, 0.52),
        ],
        G,
        40,
    )
    turned(
        w,
        0,
        0,
        [
            (0.47, 0.54),
            (0.52, 0.525),
            (1.6, 0.511),
            (3.1, 0.503),
            (5.4, 0.478),
            (7.5, 0.445),
            (8.12, 0.424),
            (8.15, 0.47),
            (8.23, 0.47),
            (8.26, 0.428),
            (8.78, 0.486),
            (9.05, 0.59),
            (9.29, 0.74),
        ],
        O,
        48,
    )
    # Serrated, cupped acanthus leaves, two staggered whorls and curled tips.
    for layer in (0, 1):
        for j in range(8):
            a = (j + 0.5 * layer) * tau / 8

            def offset(r, x, z):
                return (cos(a) * r - sin(a) * x, sin(a) * r + cos(a) * x, z)

            rows = []
            for t, rad, width in [
                (0, 0.432, 0.06),
                (0.17, 0.48, 0.117),
                (0.3, 0.51, 0.157),
                (0.36, 0.52, 0.094),
                (0.51, 0.54, 0.164),
                (0.6, 0.56, 0.11),
                (0.73, 0.59, 0.15),
                (0.8, 0.62, 0.082),
                (0.94, 0.663, 0.095),
                (1, 0.718, 0.066),
                (0.952, 0.75, 0.01),
            ]:
                rows.append(
                    [
                        offset(
                            rad + layer * 0.065 + 0.026 * cos(k * pi / 2),
                            width * k / 3,
                            8.205
                            + 0.32 * layer
                            + t * (0.58 + 0.125 * layer)
                            - 0.034 * abs(k) / 3,
                        )
                        for k in range(-3, 4)
                    ]
                )
            for row, nxt in zip(rows, rows[1:]):
                for k in range(6):
                    w.plane([row[k], row[k + 1], nxt[k + 1], nxt[k]], O)
            tube(w, [r[3] for r in rows], 0.014, O, 5)
    for i in range(4):
        v = Wall(w.b, (0, 0), (cos(i * pi / 2), sin(i * pi / 2)))
        for s in (-1, 1):
            path = [(0.25 * s, 0.497, 8.73), (0.32 * s, 0.545, 8.95)]
            for j in range(19):
                a = pi - j * 0.33
                r = 0.205 - 0.008 * j
                path.append(
                    (s * (0.55 + r * cos(a)), 0.577 + 0.005 * j, 9.118 + r * sin(a))
                )
            tube(v, path, 0.048, O)
        for z, r in [(9.29, 0.737), (9.36, 0.772), (9.455, 0.797)]:
            v.block(-r, r, r - 0.39, r, z, z + 0.073, O)
    w.block(-0.74, 0.74, -0.74, 0.74, 9.29, 9.55, O)
    t = module("Tuscan")
    turned(
        t,
        0,
        0,
        [
            (0, 0.62),
            (0.15, 0.62),
            (0.22, 0.55),
            (0.31, 0.52),
            (8.78, 0.43),
            (8.88, 0.49),
            (9.13, 0.5),
            (9.32, 0.68),
            (9.4, 0.7),
        ],
        S,
        36,
    )
    t.block(-0.7, 0.7, -0.7, 0.7, 9.4, 9.55, S)


def balusters(w, x, y, z, width, count, mat=S):
    for j in range(count):
        u = x + width * ((j + 0.5) / count - 0.5)
        turned(
            w,
            u,
            y,
            [
                (z, 0.072),
                (z + 0.083, 0.073),
                (z + 0.105, 0.041),
                (z + 0.23, 0.07),
                (z + 0.38, 0.032),
                (z + 0.44, 0.054),
                (z + 0.505, 0.058),
            ],
            mat,
            7,
        )
    w.block(x - width / 2, x + width / 2, y - 0.122, y + 0.122, z + 0.5, z + 0.586, mat)


def architrave(w, x, b, h, r, d, mat):
    path = (
        [(x - r, d, b), (x - r, d, h)]
        + [
            (x - r * cos(i * pi / 20), d, h + r * sin(i * pi / 20))
            for i in range(1, 21)
        ]
        + [(x + r, d, b)]
    )
    tube(w, path, 0.067, mat)
    tube(w, [(u, v - 0.036, z) for u, v, z in path], 0.099, mat)


def sash(w, b, t, width, rows, arched=False, grate=False):
    a = width / 2
    h = t - a if arched else t
    # Deep jambs with separate back glass, sash, muntins and sloping sill.
    w.panel(-a, a, b, h, -0.229, "Glazing")
    for s in (-1, 1):
        w.block(s * a - 0.046, s * a + 0.046, -0.25, 0.04, b, h, S)
        w.block(
            s * (a - 0.07) - 0.047, s * (a - 0.07) + 0.047, -0.23, -0.131, b, h, "Frame"
        )
    w.block(-a, a, -0.25, 0.035, b - 0.04, b + 0.045, S)
    w.block(-a, a, -0.25, 0.03, h - 0.03, h + 0.04, S)
    w.block(-0.042, 0.042, -0.234, -0.125, b, h, "Frame")
    for j in range(rows + 1):
        z = b + (h - b) * j / rows
        w.block(-a, a, -0.216, -0.129, z - 0.032, z + 0.034, "Frame")
    if grate:
        for j in range(-3, 4):
            w.block(j * 0.16 - 0.017, j * 0.16 + 0.017, -0.07, -0.029, b, h, I)
        for z in [b + 0.18, h - 0.18]:
            w.block(-a, a, -0.074, -0.021, z, z + 0.036, I)
    if arched:
        for i in range(20):

            def arc(j, d):
                return (-a * cos(j * pi / 20), d, h + a * sin(j * pi / 20))

            w.plane([(0, -0.224, h), arc(i, -0.224), arc(i + 1, -0.224)], "Glazing")
            w.plane([arc(i, 0), arc(i, -0.23), arc(i + 1, -0.23), arc(i + 1, 0)], S)
        architrave(w, 0, b, h, a, 0.026, S)
        w.block(-0.044, 0.044, -0.23, -0.115, h, t, "Frame")
    w.block(-a - 0.126, a + 0.126, -0.22, 0.19, b - 0.102, b - 0.035, Z)
    w.block(-a - 0.092, a + 0.092, -0.12, 0.146, b - 0.21, b - 0.102, S)


def infill(name, order=False, court=False, gate=False):
    w = module(name)
    a = 1.6
    # Per-course masonry with actual voids for all four sash assemblies.
    openings = [
        (0.42, 1.6, 0.59),
        (3.26, 6.31, 0.745),
        (9.61, 13.97, 0.80),
        (15.75, 17.92, 0.712),
    ]
    if gate:
        openings = openings[2:]
        w.block(-a, a, -0.42, -0.31, -0.18, 7.7, "Oak")
        for i in (-1, 1):
            for j in range(3):
                for k in (0, 1):
                    x = i * (0.38 + 0.693 * k)
                    z = 0.18 + j * 1.41
                    w.block(x - 0.313, x + 0.313, -0.35, -0.223, z, z + 1.3, "Oak")
                    w.block(
                        x - 0.24, x + 0.24, -0.24, -0.172, z + 0.08, z + 1.22, "Oak"
                    )
            w.block(1.37 * i - 0.08, 1.37 * i + 0.08, -0.32, 0.14, 0, 4.35, G)
        for i in range(17):
            x = (i - 8) * 0.16
            w.block(
                x - 0.019, x + 0.019, -0.3, -0.129, 4.34, 4.35 + 1.0 * cos(x * 1.13), I
            )
        w.block(-1.38, 1.38, -0.29, -0.091, 4.25, 4.39, I)
        for j in range(20):

            def pt(k, y, extra=0):
                return (
                    -1.42 * cos(k * pi / 20),
                    y,
                    4.34 + (1 + extra) * sin(k * pi / 20) + extra * 0.34,
                )

            l, r = pt(j, 0), pt(j + 1, 0)
            w.plane([l, (l[0], 0, 7.8), (r[0], 0, 7.8), r], P)
            w.plane([l, r, pt(j + 1, -0.33), pt(j, -0.33)], G)
            w.plane(
                [
                    pt(j, 0.074),
                    pt(j, 0.074, 0.19),
                    pt(j + 1, 0.074, 0.19),
                    pt(j + 1, 0.074),
                ],
                S,
            )
        for x in (-1.51, 1.51):
            w.block(x - 0.09, x + 0.09, -0.26, 0, 0, 7.79, P)
    last = 7.7 if gate else -0.2
    for b, t, r in openings:
        cuts = [last] + [z for z in [2.41, 2.69, 7.78, 8.94] if last < z < b] + [b]
        for lo, hi in zip(cuts, cuts[1:]):
            w.panel(-a, a, lo, hi, 0, G if lo < 2.4 else P)
        for l, u in [(-a, -r), (r, a)]:
            w.panel(l, u, b, t, 0, G if b < 1 else P)
        arched = order and b == 9.61
        if arched:
            for i in range(20):

                def edge(k):
                    return (-r * cos(k * pi / 20), 0, t - r + r * sin(k * pi / 20))

                p, q = edge(i), edge(i + 1)
                w.plane([p, (p[0], 0, t), (q[0], 0, t), q], P)
        sash(w, b, t, 2 * r, 2 if t < 2 or t > 15 else 4, arched, b < 1 and not court)
        last = t
    w.panel(-a, a, last, 21, 0, P)
    w.block(-a, a, -0.37, -0.286, 7.75 if gate else -0.16, 21, P)
    for z, h, d in (
        [(8.9, 0.13, 0.24), (14.43, 0.144, 0.17)]
        if court
        else [(8.92, 0.11, 0.31), (9.5, 0.117, 0.18)]
    ):
        w.block(-a, a, -0.13, d, z, z + h, S)
    if court:
        w.block(-a, a, -0.08, 0.29, 20.7, 21.06, S)
        return
    if not gate:
        masonry(w, -a, a)
        w.block(-a, a, -0.06, 0.105, 2.39, 2.67, S)
        balusters(w, 0, 0.084, 2.68, 1.49, 6)
        for j in range(12):
            z = 2.67 + j * 0.424
            u = 0.79 if z < 6.4 else 0.012
            for l, r in [(-a, -u), (u, a)]:
                w.block(l, r, -0.024, 0.049, z, z + 0.39, P)
        w.plane(
            [
                (-0.107, 0.11, 6.3),
                (-0.28, 0.11, 7.68),
                (0.28, 0.11, 7.68),
                (0.107, 0.11, 6.3),
            ],
            S,
        )
        for s in (-1, 1):
            for j in range(1, 4):
                tube(
                    w,
                    [
                        (s * (0.1 + 0.19 * j), 0.063, 6.34),
                        (s * (0.32 + 0.25 * j), 0.063, 7.67),
                    ],
                    0.018,
                    S,
                    4,
                )
        w.block(-0.77, 0.77, -0.03, 0.113, 6.3, 6.4, S)
    meander(w, -a, a)
    balusters(w, 0, 0.154, 8.99, 1.54, 6)
    if not order:
        for s in (-1, 1):
            w.block(s * 0.866 - 0.065, s * 0.866 + 0.065, -0.033, 0.135, 9.6, 14.61, S)
            w.block(s * 0.937 - 0.099, s * 0.937 + 0.099, -0.03, 0.234, 14.05, 14.71, R)
        for z, t, r, d in [
            (13.97, 14.12, 0.99, 0.175),
            (14.12, 14.57, 0.96, 0.072),
            (14.56, 14.69, 1.09, 0.237),
            (14.69, 14.82, 1.17, 0.33),
            (14.82, 14.86, 1.2, 0.36),
        ]:
            w.block(-r, r, -0.05, d, z, t, S)
        for s in (-1, 1):
            tube(
                w,
                [
                    (0.21 * s, 0.134, 14.31),
                    (0.42 * s, 0.156, 14.25),
                    (0.71 * s, 0.14, 14.46),
                ],
                0.048,
                R,
                6,
            )
        tube(
            w,
            [
                (0.159 * cos(i * tau / 20), 0.164, 14.344 + 0.159 * sin(i * tau / 20))
                for i in range(21)
            ],
            0.044,
            R,
        )
    cornice(w, -a, a, 0.12 if order else 0)
    if not order:
        balusters(w, 0, 0.025, 21.07, 2.89, 11)
        w.block(-1.6, -1.36, -0.13, 0.165, 21.05, 21.69, S)
        w.block(1.36, 1.6, -0.13, 0.165, 21.05, 21.69, S)
    else:
        w.block(-a, a, -0.21, 0.38, 21.08, 22.07, P)
        w.block(-a, a, -0.26, 0.47, 22.064, 22.18, S)


def masonry(w, a, b):
    # Recessed joint lines dividing the granite courses around basement windows.
    for j in range(4):
        z = j * 0.595
        gap = 0.64 if j < 3 else 0
        for lo, hi in [(a, -gap), (gap, b)]:
            if hi - lo < 0.08:
                continue
            u = (hi + lo) / 2 + (0.16 if j % 2 else -0.16)
            for x1, x2 in [(lo, u - 0.007), (u + 0.007, hi)]:
                w.block(x1, x2, -0.024, 0.028, z + 0.008, z + 0.587, G)


def dormer():
    w = module("Dormer")
    for s in (-1, 1):
        x = 0.624 * s
        w.block(x - 0.063, x + 0.063, -1.7, 0.062, -0.25, 1.14, Z)
        for t in (0, 0.067):
            w.plane(
                [
                    (x, 0.14, 1.14 + t),
                    (0, 0.14, 1.79 + t),
                    (0, -2.4, 1.79 + t),
                    (x, -2.4, 1.14 + t),
                ][:: s if t else -s],
                Z,
            )
        tube(w, [(x, 0.122, 1.15), (0, 0.122, 1.808)], 0.065, Z)
    w.plane([(-0.63, 0, 1.15), (0, 0, 1.8), (0.63, 0, 1.15)], S)
    w.block(-0.61, 0.61, -0.135, 0.018, -0.53, 0.174, Z)
    sash(w, 0.185, 1.151, 1.08, 2)
    tube(
        w,
        [
            (0.125 * cos(i * tau / 20), 0.034, 1.38 + 0.125 * sin(i * tau / 20))
            for i in range(21)
        ],
        0.024,
        R,
    )


def sconce():
    w = module("Sconce")
    tube(w, [(0, 0, 0.06), (0, 0.22, 0.02), (0, 0.27, 0.11), (0, 0.27, 0.28)], 0.031, I)
    turned(
        w,
        0,
        0.283,
        [
            (0.25, 0.04),
            (0.3, 0.112),
            (0.34, 0.14),
            (0.37, 0.101),
            (0.64, 0.142),
            (0.69, 0.17),
            (0.73, 0.158),
            (0.817, 0.034),
            (0.872, 0.04),
            (0.933, 0.012),
        ],
        "Bronze",
        8,
    )
    turned(w, 0, 0.283, [(0.37, 0.112), (0.64, 0.15)], "Glazing", 8)
    for i in range(4):
        a = i * pi / 2
        tube(
            w,
            [
                (0.109 * cos(a), 0.283 + 0.109 * sin(a), 0.37),
                (0.15 * cos(a), 0.283 + 0.15 * sin(a), 0.65),
            ],
            0.014,
            I,
            5,
        )
