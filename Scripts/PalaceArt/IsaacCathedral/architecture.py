"""I01. Local X points towards the sanctuary. Y points towards Nicholas I."""

from math import sin, cos, pi, tau, radians
from mathutils import Vector
from modules import Wall, Batch, BOX
from order import column

M, S, G, B, P, R, D = "Marble", "Stone", "Granite", "Bronze", "Patina", "Roof", "Shadow"
LEVEL = 2.60
STEPS = 16
# Portico front, wall (back of recess + 35 cm), outside of stairs, top landing.
SIDES = ((44.0, 26.65, 48.8, 44.75), (50.55, 44.95, 55.6, 51.25))


def direct(b):
    return Wall(b, (0, 0), (1, 0))


def prism(w, poly, d, e, mat):
    """Extrude a clockwise section in the XZ plane towards positive Y."""
    pts = [w.at(x, y, z) for y in [d, e] for x, z in poly]
    n = len(poly)
    faces = [tuple(reversed(range(n))), tuple(range(n, n * 2))]
    for i in range(n):
        k = (i + 1) % n
        faces.append((i, k, k + n, i + n))
    w.b.add(pts, faces, mat)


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
                k, left = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                faces.append((k, left, left + n, k + n))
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


def cornice(w, a, b, d, attic=False):
    for bot, top, reach, mat in (
        [
            (33.30, 33.42, 0.15, S),
            (33.42, 33.6, 0.27, M),
            (33.6, 34.06, 0.22, S),
            (34.06, 34.22, 0.84, M),
            (34.22, 34.4, 0.91, S),
            (34.4, 34.68, 0.78, M),
            (34.68, 34.85, 0.99, M),
            (34.85, 35.074, 1.04, R),
        ]
        if attic
        else [
            (21.6, 21.88, 0.08, S),
            (21.88, 22.17, 0.16, M),
            (22.17, 22.54, 0.22, S),
            (22.54, 22.64, 0.36, M),
            (22.64, 22.8, 0.46, M),
            (22.8, 24.17, 0.18, G),
            (24.17, 24.3, 0.34, M),
            (24.3, 24.44, 0.45, S),
            (24.44, 24.58, 0.51, M),
            (24.58, 25.22, 0.33, S),
            (25.22, 25.38, 1.02, M),
            (25.38, 25.48, 1.12, S),
            (25.48, 25.83, 0.94, M),
            (25.83, 25.98, 1.13, S),
            (25.98, 26.16, 1.25, M),
        ]
    ):
        # Mitre both outside corners. No coincident ends at the orthogonal return.
        w.b.add(
            [
                w.at(x, y, h)
                for h in (bot, top)
                for x, y in (
                    (a + 0.28, d - 0.28),
                    (b - 0.28, d - 0.28),
                    (b + reach, d + reach),
                    (a - reach, d + reach),
                )
            ],
            BOX,
            mat,
        )
    z = 33.6 if attic else 24.58
    count = max(1, round((b - a) / 0.86))
    for i in range(count):
        x = a + (b - a) * (i + 0.5) / count
        w.block(
            x - 0.18,
            x + 0.18,
            d + 0.18,
            d + 0.76,
            z + 0.06,
            z + (0.46 if attic else 0.65),
            M,
        )
        w.block(x - 0.15, x + 0.15, d + 0.38, d + 0.65, z, z + 0.09, S)
        if not attic:
            for j in [-1, 0, 1]:
                h = x + j * (b - a) / count / 3
                w.block(
                    h - 0.079, h + 0.079, d + 0.24, d + 0.48, z - 0.25, z - 0.083, S
                )


def casing(w, c, r, b, t, d, e, th, m):
    for k in (-1, 1):
        x = c + k * (r + th / 2)
        w.block(x - th / 2, x + th / 2, d, e, b, t, m)
    for z in (b, t - th):
        w.block(c - r, c + r, d, e, z, z + th, m)


def arc(w, c, z, r, th, d, e, m, n=40):
    for i in range(n):
        a, b = i * pi / n, (i + 1) * pi / n
        prism(
            w,
            [
                (c + q * cos(t), z + q * sin(t))
                for q, t in ((r, a), (r, b), (r + th, b), (r + th, a))
            ],
            d,
            e,
            m,
        )


def cut(w, c, r, z, top, d, mat):
    # Spandrels above a real aperture and the curved reveal
    for i in range(40):
        a, b = i * pi / 40, (i + 1) * pi / 40
        x, y = c + r * cos(a), c + r * cos(b)
        za, zb = z + r * sin(a), z + r * sin(b)
        prism(w, [(y, zb), (y, top), (x, top), (x, za)], d - 1, d, mat)


def fanlight(w, r, z, b):
    w.block(-r, r, -0.46, -0.38, b, z, "Glass")
    prism(
        w,
        [(r * cos(k * pi / 40), z + r * sin(k * pi / 40)) for k in range(40, -1, -1)],
        -0.46,
        -0.38,
        "Glass",
    )
    for x in range(-4, 5):
        h = x * r / 5
        a = 0.088 if x % 2 == 0 else 0.035
        w.block(h - a, h + a, -0.42, -0.22, b, z, B)
    for j in range(8):
        h = b + (z - b) * j / 8
        w.block(-r, r, -0.39, -0.21, h, h + (0.12 if j % 2 == 0 else 0.06), B)
    for d in (0.36, 0.68, 1):
        arc(w, 0, z, r * d - 0.055, 0.088, -0.39, -0.21, B)
    for i in range(1, 16):
        t = i * pi / 16
        tube(
            w,
            [
                (q * r * cos(t), -0.27, z + q * r * sin(t))
                for q in (0.36 if i % 2 else 0, 1)
            ],
            0.044,
            B,
        )
    w.block(-r, r, -0.38, -0.16, z - 0.09, z + 0.09, B)


def opening(kind):
    b = Batch()
    w = direct(b)
    glass = kind in ("Aisle", "Altar")
    r, z = (
        (2.65, 14.4)
        if kind == "Aisle"
        else (
            (6.01, 14.0)
            if kind == "Portal"
            else ((2.84, 14.0) if kind == "Niche" else (3.45, 14.0))
        )
    )
    if glass:
        fanlight(w, r, z, 4.35)
        w.block(-r, r, -0.95, 0.05, LEVEL, 4.35, S)
        w.block(-r - 0.52, r + 0.52, -0.62, 0.49, 4.17, 4.44, M)
    else:
        if kind != "Niche":
            prism(
                w,
                [
                    (r * cos(k * pi / 40), z + r * sin(k * pi / 40))
                    for k in range(40, -1, -1)
                ],
                -0.67,
                -0.355,
                B if kind == "Portal" else S,
            )
        if kind == "Niche":
            # Concave conch, radial ashlars and inset bronze doors.
            for j in range(20):
                p, q = pi * j / 20, pi * (j + 1) / 20
                a, c = -r * cos(p), -r * cos(q)
                y1, y2 = -0.37 - r * sin(p), -0.37 - r * sin(q)
                w.plane(
                    [(a, y1, LEVEL), (a, y1, 17.1), (c, y2, 17.1), (c, y2, LEVEL)], S
                )
                w.plane([(a, 0, 17.1), (c, 0, 17.1), (c, y2, 17.1), (a, y1, 17.1)], S)
            z = 17.1
            w.block(-r, r, -0.4, 0.15, z - 0.04, z + 0.38, M)
            for i in (-1, 0, 1):
                theta = i * 1.013
                # Three small doors per exedra, including the false leaves.
                dx, dy = r * sin(theta), -0.37 - r * cos(theta)
                sub = Wall(b, (dx, dy), (dx + cos(theta), dy + sin(theta)))
                small_door(sub)
        else:
            portal(w)
            # Deep jambs between the bronze frame and the monumental outer arch.
            for k in (-1, 1):
                u = sorted([k * 2.95, k * r])
                w.block(*u, -0.822, -0.192, LEVEL, 14, M)
                if kind == "Portal":
                    w.block(*sorted([k * 4.29, k * r]), -0.68, 0.014, LEVEL, 14, M)
    for left, h, y, m in [
        (0, 0.18, 0.13, S),
        (0.18, 0.22, 0.21, M),
        (0.4, 0.13, 0.31, S),
        (0.53, 0.07, 0.39, M),
    ]:
        if kind != "Niche":
            arc(w, 0, z, r + left, h, -0.5, y, m)
        for k in (-1, 1):
            x = k * (r + left + h / 2)
            w.block(x - h / 2, x + h / 2, -0.55, y, LEVEL, z, m)
            if left == 0:
                w.block(
                    k * (r + 0.3) - 0.47,
                    k * (r + 0.3) + 0.47,
                    -0.19,
                    0.55,
                    z - 0.26,
                    z + 0.03,
                    M,
                )
    if kind == "Niche":
        return b
    # Keystone with volute and leaf ribs
    prism(
        w,
        [
            (-0.26, z + r - 0.18),
            (-0.49, z + r + 0.85),
            (0.49, z + r + 0.85),
            (0.26, z + r - 0.18),
        ],
        -0.05,
        0.5,
        M,
    )
    for j in range(-2, 3):
        tube(
            w,
            [
                (0.125 * j, 0.49 + 0.18 * cos(t), z + r + 0.41 + 0.28 * sin(t))
                for t in (i * 0.26 - 1.6 for i in range(13))
            ],
            0.049,
            S,
        )
    if kind == "Aisle":
        for k in (-1, 1):
            x = 3.74 * k
            w.block(x - 0.77, x + 0.77, -0.18, 0.88, 2.4, 4.36, G)
            turned(
                w,
                x,
                0.45,
                [
                    (4.35, 0.76),
                    (4.59, 0.76),
                    (4.73, 0.65),
                    (4.91, 0.54),
                    (15.94, 0.47),
                    (16.1, 0.54),
                    (16.67, 0.75),
                    (16.9, 0.75),
                ],
                "Column",
                20,
            )
            for i in range(16):
                a = tau * i / 16
                tube(
                    w,
                    [
                        (x + q * cos(a), 0.45 + q * sin(a), h)
                        for h, q in [
                            (16.06, 0.51),
                            (16.42, 0.57),
                            (16.56, 0.74),
                            (16.48, 0.76),
                        ]
                    ],
                    [0.06, 0.102, 0.091, 0.036],
                    B,
                )
            w.block(x - 0.79, x + 0.79, -0.29, 1.24, 16.79, 17.1, M)
        for h, e, y in [
            (17.08, 17.36, 1.26),
            (17.36, 17.96, 1.16),
            (17.96, 18.16, 1.46),
        ]:
            w.block(-4.65, 4.65, -0.25, y, h, e, M)
        prism(w, [(-4.7, 18.13), (0, 19.96), (4.7, 18.13)], -0.23, 1.09, S)
        for k in (-1, 1):
            ridge(w, k, 4.96, 18.07, 20.0, 0.22, -0.16, 1.53, M)
    return b


def stud(w, x, y, z, r):
    pts = [
        w.at(x + q * cos(tau * j / 10), y + h, z + q * sin(tau * j / 10))
        for h, q in [(0, r), (0.03, r), (0.067, r * 0.63), (0.092, r * 0.31)]
        for j in range(10)
    ]
    w.b.add(
        pts,
        [
            (k, k + 10, k - j + (j + 1) % 10 + 10, k - j + (j + 1) % 10)
            for k in range(30)
            for j in [k % 10]
        ]
        + [tuple(range(10)), tuple(range(39, 29, -1))],
        P,
    )


def portal(w):
    start = len(w.b.verts)
    # Side ornament and triple bronze leaf panels are independent of figurative reliefs.
    w.block(-4.15, 4.15, -0.94, -0.77, LEVEL, 14, D)
    w.block(-3.76, 3.76, -0.77, -0.45, 13.5, 14, M)
    for k in (-1, 1):
        cx = 1.45 * k
        w.block(cx - 1.443, cx + 1.443, -0.805, -0.704, 2.61, 9.685, B)
        for i, (left, h) in enumerate([(3.12, 4.63), (4.99, 7.8), (8.15, 9.53)]):
            for r, e, a in [
                (1.076, -0.56, 0.077),
                (1.153, -0.60, 0.049),
                (1.202, -0.61, 0.045),
                (1.28, -0.558, 0.052),
            ]:
                casing(
                    w,
                    cx,
                    r,
                    left - r + 1.076 - a,
                    h + r - 1.076 + a,
                    -0.735,
                    e,
                    a,
                    B if a != 0.049 else P,
                )
            for x in (-1.24, 1.24):
                for z in (left - 0.09, h + 0.09):
                    stud(w, cx + x, -0.548, z, 0.09)
            if i == 1:
                for j in range(17):
                    t = (j + 0.5) * pi / 17
                    tube(
                        w,
                        [
                            (cx + q * cos(t), -0.656, 6.83 + q * 0.82 * sin(t))
                            for q in (0.14, 0.925)
                        ],
                        [0.018, 0.072],
                        P,
                        7,
                    )
                arc(w, cx, 6.83, 0.948, 0.076, -0.711, -0.624, B)
        for j in range(23):
            stud(w, 2.811 * k, -0.682, 2.83 + j * 0.294, 0.06)
        for z in (2.91, 4.81, 7.975):
            for j in range(8):
                stud(w, cx - 1.0 + j * 2 / 7, -0.665, z, 0.066)
        # Recessed Greek-key border on the moving leaves.
        for sign in (-1, 1):
            for i in range(23):
                xx = cx + sign * 1.225
                zz = 2.85 + 0.291 * i
                for a, c, bottom, h in [
                    (-0.047, 0.054, 0, 0.033),
                    (0.021, 0.054, 0.03, 0.20),
                    (-0.052, 0.051, 0.195, 0.227),
                    (-0.052, -0.023, 0.095, 0.21),
                ]:
                    w.block(xx + a, xx + c, -0.628, -0.535, zz + bottom, zz + h, B)
        # cast foliate scrolls over the leaves
        for sign in (-1, 1):
            for j in range(3):
                path = []
                for i in range(25):
                    t = i * 0.32
                    r = 0.32 - 0.03 * t
                    path.append(
                        (
                            cx + sign * (0.316 + 0.423 * j + r * cos(t)),
                            -0.594,
                            10.03 + r * sin(t),
                        )
                    )
                tube(w, path, 0.035, P)
        w.block(k * 3.309 - 0.386, k * 3.309 + 0.386, -0.85, -0.54, LEVEL, 13.55, B)
        for j in range(-4, 5):
            x = k * 3.309 + 0.072 * j
            tube(w, [(x, -0.554, 2.9), (x, -0.554, 9.44)], 0.034, P)
            tube(w, [(x, -0.554, 11.38), (x, -0.554, 13.32)], 0.034, P)
        for z in (2.74, 9.53, 10.82, 13.36):
            w.block(k * 3.3 - 0.46, k * 3.3 + 0.46, -0.85, -0.4, z, z + 0.185, B)
        for j in range(6):
            a = pi * j / 5
            tube(
                w,
                [
                    (k * 3.3 + 0.34 * cos(a), -0.56, 9.81),
                    (k * 3.3 + 0.31 * cos(a), -0.32, 10.22),
                    (k * 3.3 + 0.43 * cos(a), -0.31, 10.47),
                    (k * 3.3 + 0.52 * cos(a), -0.43, 10.4),
                ],
                [0.045, 0.073, 0.11, 0.053],
                B,
            )
        # Palmettes either side of the transom.
        for sign in (-1, 1):
            for i in range(5):
                h = 2.45 + 0.28 * i
                tube(
                    w,
                    [
                        (k * h, -0.568, 9.78),
                        (k * h + 0.052 * sign, -0.444, 10.02),
                        (k * h + 0.119 * sign, -0.492, 10.217),
                    ],
                    [0.023, 0.068, 0.011],
                    P,
                    6,
                )
    bronze_end = len(w.b.verts)
    for r, e, th in (
        (3.72, -0.16, 0.135),
        (3.855, -0.045, 0.19),
        (4.045, 0.083, 0.215),
    ):
        casing(w, 0, r, 2.6, 13.32 + (r - 3.72), -0.825, e, th, M)
    for z in (9.67, 10.44, 10.77, 10.94, 13.19):
        w.block(-2.968, 2.968, -0.808, -0.52, z, z + 0.1, B)
    w.block(-2.94, 2.94, -0.798, -0.706, 9.7, 13.25, B)
    for j in range(41):
        x = (j - 20) * 0.141
        w.block(x - 0.042, x + 0.042, -0.701, -0.48, 10.85, 10.965, P)
    for z, y, width in [(13.61, 0.22, 4.51), (13.75, 0.4, 4.72)]:
        w.block(-width, width, -0.5, y, z, z + 0.245, M)
    for z in (3.4, 4.05, 4.69, 5.51, 6.33, 7.15, 7.97, 8.79, 9.61):
        stud(w, 0, -0.565, z, 0.082)
    tube(w, [(0, -0.591, 2.65), (0, -0.591, 9.7)], 0.064, P)

    # Bead-and-reel along the projecting outer architrave.
    for j in range(41):
        x = (j - 20) * 0.212
        w.block(x - 0.06, x + 0.06, 0.117, 0.29, 13.50, 13.67, S)
    for k in (-1, 1):
        for j in range(53):
            z = 2.84 + j * 0.20
            stud(w, 4.135 * k, 0.074, z, 0.064)
        tube(w, [(k * 4.244, 0.086, 2.77), (k * 4.244, 0.086, 13.5)], 0.043, S)
        for j in range(3):
            tube(
                w,
                [
                    (
                        k * (4.014 + j * 0.124),
                        0.30 + 0.24 * cos(t),
                        13.11 + 0.45 * sin(t),
                    )
                    for t in (i * 0.243 - 1.6 for i in range(16))
                ],
                0.078,
                M,
            )
        w.block(*sorted((k * 4.0, k * 4.34)), 0.04, 0.39, 12.95, 13.56, M)
    # Adapt the bronze joinery to KGIOP's 5.90 × 10.85 survey. Trim stays in place.
    for i in range(start, len(w.b.verts)):
        x, y, z = w.b.verts[i]
        if i < bronze_end or y <= -0.3:
            w.b.verts[i] = (door_x(x), y, door_z(z))


def remap(u, nodes):
    for (a, b), (c, d) in zip(nodes, nodes[1:]):
        if u <= c:
            return b + (u - a) * (d - b) / (c - a)
    return u


def door_x(x):
    return (-1 if x < 0 else 1) * remap(
        abs(x),
        [
            (0, 0),
            (0.375, 0.445),
            (2.525, 1.895),
            (2.9, 2.34),
            (3.72, 2.95),
            (4.15, 3.54),
            (5, 5),
        ],
    )


def door_z(z):
    return remap(
        z,
        [
            (2.6, 2.6),
            (3.12, 3.17),
            (4.63, 4.37),
            (4.99, 4.86),
            (7.8, 7.74),
            (8.15, 8.22),
            (9.53, 9.42),
            (10.44, 10.36),
            (11.2, 11.38),
            (13.1, 13.03),
            (13.55, 13.45),
            (14, 14),
        ],
    )


def small_door(w):
    w.block(-0.93, 0.93, -0.22, 0.21, LEVEL, 6.64, "Wood")
    for j in range(3):
        z = LEVEL + j * 1.21
        w.block(-0.93, 0.93, 0.18, 0.242, z, z + 1.205, B)
        casing(w, 0, 0.706, z + 0.14, z + 1.06, 0.228, 0.284, 0.078, P)
        for k in range(-3, 4):
            for h in (z + 0.083, z + 1.15):
                stud(w, k * 0.245, 0.223, h, 0.052)
    casing(w, 0, 0.932, LEVEL, 6.78, -0.18, 0.34, 0.175, M)
    w.block(-1.16, 1.16, -0.19, 0.41, 6.76, 6.945, M)
    for i in range(-4, 5):
        h = 0.192 * i
        tube(w, [(h - 0.1, 0.222, 6.24), (h + 0.1, 0.222, 6.58)], 0.023, P)
        tube(w, [(h + 0.1, 0.222, 6.24), (h - 0.1, 0.222, 6.58)], 0.023, P)


def ridge(w, k, span, z, peak, th, d, e, mat):
    p = [(k * span, z), (k * span, z + th), (0, peak + th), (0, peak)]
    prism(w, p if k < 0 else p[::-1], d, e, mat)


def gable():
    b = Batch()
    w = direct(b)
    prism(w, [(-19.68, 25.9), (0, 33.422), (19.68, 25.9)], -1.8, 0, B)
    cornice(w, -19.7, 19.7, 0)
    for k in (-1, 1):
        for span, z, high, th, depth, m in [
            (18.35, 25.56, 32.62, 0.11, 0.35, S),
            (19.73, 25.22, 32.73, 0.27, 0.54, M),
            (20.32, 25.29, 33.0, 0.56, 0.56, S),
            (20.78, 25.62, 33.56, 0.229, 1.17, M),
            (20.93, 25.786, 33.789, 0.13, 1.32, R),
        ]:
            ridge(w, k, span, z, high, th, -1.7, depth, m)
        for j in range(22):
            x = (j + 0.48) * 0.89
            z = 33.05 - 0.382 * x
            w.block(k * x - 0.174, k * x + 0.174, 0.48, 1.025, z, z + 0.624, M)
        for z, top, hw, m in [(26.13, 27.15, 1.263, S), (27.15, 27.4, 1.39, M)]:
            w.block(k * 18.25 - hw, k * 18.25 + hw, -1.62, 1.13, z, top, m)
    w.block(-2, 2, -1.87, 0.52, 32.98, 33.95, S)
    w.block(-2.04, 2.04, -1.91, 0.54, 33.76, 33.94, M)
    return b


def portico(w, j):
    d, rear, foot, edge = SIDES[j % 2]
    # Wrap-around granite stylobate. Fine risers only on the approach.
    width = 20.24
    landing = rear - 0.6
    w.block(-width, width, landing, edge, -0.25, LEVEL, G, True)
    clearance = 6.6 if j % 2 == 0 else 10.6
    if j == 3:
        clearance = 0
    for i in range(STEPS if clearance else 0):
        da = edge + (foot - edge) * i / STEPS
        dz = LEVEL * (1 - i / STEPS)
        w.block(
            -clearance, clearance, da, da + (foot - edge) / STEPS, -0.21, dz, G, True
        )
        w.block(
            -clearance,
            clearance,
            da + (foot - edge) / STEPS - 0.01,
            min(foot, da + (foot - edge) / STEPS + 0.016),
            dz - 0.062,
            dz - 0.004,
            "Column",
        )
    for i in range(4):
        da = edge + (foot - edge) * i / 4
        dz = LEVEL * (1 - i / 4)
        for k in (-1, 1):
            x1 = width + i * 0.96
            x2 = x1 + 0.96
            left, r = sorted((k * clearance, k * x2))
            w.block(left, r, da, da + (foot - edge) / 4, -0.23, dz, G, True)
            left, r = sorted((k * x1, k * x2))
            w.block(left, r, 33.16 if j % 2 == 0 else 45.06, da, -0.23, dz, G, True)
    # Paving inlays cut at the portico boundary.
    for i in range(-10, 11):
        for k in range(int((edge - rear) / 2)):
            x, y = i * 1.90, rear + 1.01 + k * 2
            w.plane(
                [
                    (x - 0.938, y, 2.606),
                    (x, y - 0.97, 2.606),
                    (x + 0.938, y, 2.606),
                    (x, y + 0.97, 2.606),
                ],
                "Column",
            )
    # Ceiling with a stepped coffer edge and dropped centre rose
    w.block(-19.7, 19.7, rear - 0.16, d - 0.23, 21.6, 26.06, S)
    rows = 6 if j % 2 == 0 else 2
    for ix in range(14):
        for iy in range(rows):
            x = (ix - 6.5) * 2.65
            step = (d - rear) / rows
            y = rear + (iy + 0.5) * step
            for rim, drop in [(1.25, 0.14), (1.105, 0.215), (0.963, 0.297)]:
                q = rim * step / 2.65
                for sign in (-1, 1):
                    w.block(
                        x - rim,
                        x + rim,
                        y + sign * q - 0.065,
                        y + sign * q + 0.065,
                        21.56 - drop,
                        21.611,
                        S,
                    )
                    w.block(
                        x + sign * rim - 0.066,
                        x + sign * rim + 0.066,
                        y - q + 0.065,
                        y + q - 0.065,
                        21.56 - drop,
                        21.611,
                        S,
                    )
            turned(
                w,
                x,
                y,
                [
                    (21.344, 0.042),
                    (21.365, 0.126),
                    (21.394, 0.087),
                    (21.406, 0.22),
                    (21.49, 0.33),
                    (21.516, 0.41),
                    (21.613, 0.41),
                ],
                M,
                10,
            )
    for k in (-1, 1):
        # close returns behind the freestanding triangular tympanum
        side = Wall(w.b, w.at(k * 19.7, d, 0)[:2], w.at(k * 19.7, d - k, 0)[:2])
        left, r = sorted((0, k * (d - rear)))
        cornice(side, left, r, 0)
        ridge(w, k, 20.72, 25.8, 33.73, 0.155, rear - 0.07, d - 0.22, R)
        for i in range(1, 29):
            x = i * 0.706
            h = 33.89 - x * 0.38265
            w.block(
                k * x - 0.025,
                k * x + 0.025,
                rear - 0.04,
                d - 0.21,
                h - 0.073,
                h + 0.087,
                R,
            )
    prism(w, [(-20, 25.68), (0, 33.39), (20, 25.68)], rear - 0.22, d - 1.47, S)
    # marble tablets carry separately modelled fire-gilt lettering
    a = [23.5, 13.4, 26.8, 30.5][j] / 2 + 0.91
    w.block(-a, a, d + 0.14, d + 0.226, 22.815, 24.133, M)
    casing(w, 0, a - 0.118, 22.854, 24.105, d + 0.21, d + 0.276, 0.075, S)


def masonry(w, a, b, d, low=LEVEL, high=21.6):
    # Shallow relieved joints over a continuous masonry back.
    if b <= a:
        return
    w.block(a, b, d - 1, d - 0.022, low, high, M)
    rows = max(2, round((high - low) / 1.52))
    for j in range(rows):
        left = a
        while left < b:
            r = min(b, left + (2.97 if left != a or j % 2 == 0 else 1.53))
            z = low + j * (high - low) / rows
            w.block(
                left + 0.007,
                r - 0.007,
                d - 0.038,
                d,
                z + 0.007,
                z + (high - low) / rows - 0.007,
                M,
            )
            left = r


def pilaster(w, c, d):
    for h, t, r, e, m in [
        (2.6, 3.8, 1.34, 0.59, G),
        (3.8, 4.0, 1.24, 0.57, M),
        (4.0, 4.21, 1.32, 0.68, S),
        (4.21, 19.84, 1.07, 0.38, M),
        (19.84, 20.05, 1.14, 0.42, S),
        (20.05, 21.32, 1.16, 0.47, S),
        (21.32, 21.6, 1.45, 0.65, M),
        (26.16, 26.48, 1.63, 0.88, M),
        (26.48, 27.3, 1.48, 0.76, G),
        (27.3, 33.3, 1.24, 0.32, S),
    ]:
        w.block(c - r, c + r, d - 0.43, d + e, h, t, m)
    for i in range(-5, 6):
        x = c + i * 0.21
        tube(
            w,
            [
                (x, d + a, h)
                for a, h in ((0.42, 20.13), (0.65, 20.58), (0.78, 20.67), (0.73, 20.57))
            ],
            [0.053, 0.091, 0.088, 0.048],
            M,
        )
        tube(
            w,
            [
                (x, d + a, h)
                for a, h in (
                    (0.45, 20.56),
                    (0.65, 21.06),
                    (0.795, 21.17),
                    (0.72, 21.01),
                )
            ],
            [0.053, 0.091, 0.088, 0.048],
            S,
        )


def build():
    import lettering

    main = Batch()
    models = {"Shell": main, "Order": column(), "Gable": gable()}
    poses = {"Shell": [(0, 0, 0, 0, 1, 1, 1)]}

    def add(key, w, x, y, z, j):
        poses.setdefault(key, []).append((*w.at(x, y, z), j * 90, 1, 1, 1))

    w = direct(main)
    w.block(-43.8, 43.8, -23.32, 23.32, -0.25, 34.81, M, True)
    w.block(-44.95, 44.95, -26.65, 26.65, -0.247, LEVEL, G, True)
    w.block(-44.95, 44.95, -26.65, 26.65, 21.6, 34.96, M)
    w.block(-44.87, 44.87, -26.59, 26.59, 34.96, 35, R)
    for j in range(4):
        t = radians(j * 90)
        w = Wall(main, (0, 0), (round(cos(t)), round(sin(t))))
        long = j % 2 == 0
        d, rear, foot, edge = SIDES[j % 2]
        wing = 44.95 if long else 26.65
        portico(w, j)
        add("Gable", w, 0, d, 0, j)
        nm = "Frieze" + ["South", "West", "North", "East"][j]
        models[nm] = lettering.inscription(j)
        add(nm, w, 0, d + 0.223, 23.47, j)
        # 8 across plus two returns on the long porticos
        for sign in (-1, 1):
            for ix in (0.5, 1.5, 2.5, 3.5):
                add("Order", w, sign * ix * 5.30, d - 1.09, LEVEL, j)
            if long:
                for ix in (1.5, 3.5):
                    for y in (d - 6.15, d - 11.21):
                        add("Order", w, sign * ix * 5.30, y, LEVEL, j)
        gaps = []
        if long:
            gaps.append((0, 6.01, 14.0, "Portal"))
            for k in (-1, 1):
                gaps.extend(
                    [(k * 12.6, 2.84, 17.1, "Niche"), (k * 35.8, 2.65, 14.4, "Aisle")]
                )
        else:
            gaps.append((0, 3.45, 14.0, "WestPortal" if j == 1 else "Altar"))
            for k in (-1, 1):
                gaps.append((k * 16.1, 2.65, 14.4, "Aisle"))
        a = -wing + 1.10
        for x, r, z, name in sorted(gaps):
            if name not in models:
                models[name] = opening(name)
            add(name, w, x, rear, 0, j)
            masonry(w, a, x - r, rear)
            if name == "Niche":
                masonry(w, x - r, x + r, rear, z + 0.18)
            else:
                cut(w, x, r, z, 21.6, rear, M)
            a = x + r
        masonry(w, a, wing - 1.10, rear)
        # The portal and recesses are closed at ground level. Shallow reveals remain walkable.
        w.block(-wing, wing, rear - 1.35, rear - 0.16, 2.3, 21.6, M, True, False)
        if not long:
            w.block(-wing + 1.30, wing - 1.30, rear - 0.92, rear - 0.89, 2.6, 21.6, D)
        w.block(-wing, wing, rear - 0.16, rear + 0.14, 0.29, 2.51, G)
        w.block(-wing, wing, rear - 0.22, rear + 0.31, 2.51, 2.594, S)
        for k in (-1, 1):
            off = 42.7 if long else 24.3
            pilaster(w, k * off, rear)
            if long:
                # A continuous arris bridges the two ashlar returns without doubled
                # perpendicular end caps or a projecting edge of the dark reveal.
                left, right = sorted((k * 43.84, k * 44.971))
                w.block(left, right, 25.54, 26.671, LEVEL, 21.6, M)
                # The north and south transepts project past the lower aisles.
                left, h = sorted((k * 19.79, k * 28.28))
                w.block(left, h, rear - 0.3, 33.08, -0.24, 34.94, M, True)
                w.block(left, h, 26.59, 33.08, 34.94, 35, R)
                w.block(left - 0.05, h + 0.05, rear - 0.11, 33.28, 0, LEVEL, G)
                pilaster(w, k * 26.24, 33.08)
                cornice(w, left, h, 33.08)
                side = Wall(
                    main,
                    w.at(k * 28.28, 33.08, 0)[:2],
                    w.at(k * 28.28, 33.08 - k, 0)[:2],
                )
                ll, hh = sorted((k * 6.43, 0))
                cornice(side, ll, hh, 0)
                # The return cap steps over the horizontal flashing at the internal corner.
                first = len(main.verts)
                cornice(side, ll, hh, 0, True)
                for vi in range(first, len(main.verts)):
                    xx, yy, zz = main.verts[vi]
                    main.verts[vi] = (xx, yy, zz + 0.012)
                w.block(k * 42.7 - 2.37, k * 42.7 + 2.37, 21.97, 26.65, 35, 35.9, S)
                w.block(k * 42.7 - 2.54, k * 42.7 + 2.54, 21.82, 26.82, 35.63, 35.86, G)
        for k in (-1, 1):
            a, c = sorted((k * (28.28 if long else 19.7), k * wing))
            cornice(w, a, c, rear)
            masonry(w, a, c, rear + 0.063, 26.16, 33.3)
            if long:
                cornice(w, a, c, rear, True)
        top = 33.08 if long else rear
        if long:
            w.block(-19.795, 19.795, rear - 0.4, top, 26.08, 34.96, M)
            w.block(-19.79, 19.79, 26.59, top, 34.96, 35, R)
        limit = 28.28 if long else wing
        cornice(w, -limit, limit, top, True)
        # Folds run radially out of the junction with the raised circular base.
        for i in range(28):
            x = (i - 13.5) * 1.51
            start = 20.0 if long else max(20.0, abs(x) + 0.05)
            w.block(x - 0.018, x + 0.018, start, top - 0.24, 34.997, 35.052, R)
    return models, poses
