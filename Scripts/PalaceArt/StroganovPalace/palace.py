"""Individual elevations. All apertures run through the masonry, including the porter's gate."""

from math import sin, cos, pi
from modules import Wall
from kit import (
    module,
    place,
    solid,
    tube,
    leaf,
    curl,
    fan,
    arc,
    turned,
    frame,
    P,
    O,
    S,
    I,
    G,
    Z,
)
from siteplan import OUT, IN, L, M, NEV, MOI, C, DEPTH
from joinery import SPEC


def shell(key):
    k = "Shell" + key
    w = module(k)
    place(k, w)
    return w


def masonry(w, x0, x1, b, t, rust=False):
    if x1 - x0 <= 0.002:
        return
    if not rust:
        w.block(x0, x1, -0.77, 0, b, t, P)
        return
    w.block(x0, x1, -0.80, -0.034, b, t, "Mortar")
    # Continuous datum for the joints across all bays.
    for j in range(10):
        l = 0.573 + j * 0.394
        w.block(
            x0,
            x1,
            -0.045,
            0.033,
            max(b, l + 0.017),
            min(t, l + 0.393),
            P if j > 0 else "Shade",
        )
    w.block(x0, x1, -0.057, 0.06, b, min(t, 0.604), G)
    w.block(x0, x1, -0.042, 0.029, max(b, 4.478), t, P)


def spandrel(w, x, a, t, h, cap, depth=0.077, radial=False):
    top = t + h + 0.004
    for j in range(24):
        pts = [
            (x + a * sin(q), t + h * cos(q))
            for q in [-pi * 0.5 + pi * (i + j) / 24 for i in [0, 1]]
        ]
        solid(w, pts + [(pts[1][0], top), (pts[0][0], top)], -0.774, depth, P)
    masonry(w, x - a, x + a, top, cap, t < 4.2)


def band(w, ext, base, limit, row, ground=False):
    prev = 0
    for x, key in row:
        a, b, t, h = SPEC[key]
        masonry(w, prev, x - a, base, limit, ground)
        if ground:
            w.block(prev, x - a, -0.76, 0.036, -0.32, limit, G, True, False)
        if key == "Eye":
            for j in range(24):
                pts = [
                    (x + a * sin(q), t - h * cos(q))
                    for q in [-pi * 0.5 + pi * (i + j) / 24 for i in (0, 1)]
                ]
                solid(
                    w, [(pts[0][0], base), (pts[1][0], base)] + pts[::-1], -0.772, 0, P
                )
        elif key != "Arch":
            masonry(w, x - a, x + a, base, b, ground)
        if ground and key not in ("Arch", "StreetDoor", "Lobby"):
            w.block(x - a, x + a, -0.735, -0.18, -0.34, limit, P, True, False)
        if key == "Arch":
            w.block(x - a, x + a, -0.75, 0.066, 4.10, limit, P, True, False)
        spandrel(w, x, a, t, h, limit, 0.034 if ground else 0)
        if key != "Arch":
            place(key, w, x)
        prev = x + a
    masonry(w, prev, ext, base, limit, ground)
    if ground:
        w.block(prev, ext, -0.78, 0.036, -0.32, limit, G, True, False)


def cornice(w, a, b, short=0):
    for l, h, d, m in [
        (0.601, 0.644, 0.089, G),
        (4.33, 4.425, 0.09, O),
        (4.425, 4.523, 0.159, O),
        (4.523, 4.739, 0.132, S),
        (4.739, 4.831, 0.227, O),
        (4.831, 4.932, 0.291, S),
        (4.932, 5.016, 0.226, "Rib"),
    ]:
        if l < 1:
            continue
        w.block(a, b, -0.06, d, l, h, m)
    for l, h, d, m in [
        (13.61, 13.736, 0.122, O),
        (13.736, 13.849, 0.208, S),
        (13.849, 14.028, 0.168, O),
        (14.028, 14.52, 0.115, P),
        (14.52, 14.618, 0.224, S),
        (14.618, 14.757, 0.36, O),
        (14.757, 14.867, 0.382, S),
        (14.867, 14.987, 0.474, O),
        (14.987, 15.123, 0.632, S),
        (15.123, 15.218, 0.592, "Rib"),
        (15.218, 15.246, 0.58, "Frost"),
    ]:
        w.block(a, b, -0.121, d, l - short, h - short, m)
    n = round((b - a) / 0.308)
    for j in range(n):
        x = a + (b - a) * (j + 0.5) / n
        w.block(x - 0.074, x + 0.074, 0.16, 0.286, 14.373 - short, 14.54 - short, S)


def pilaster(w, x, sz=0.274, pier=False):
    if not pier:
        for i in range(10):
            z = 0.631 + i * 0.394
            w.block(x - sz * 1.1, x + sz * 1.1, 0.021, 0.149, z, z + 0.364, O)
        w.block(x - sz, x + sz, -0.051, 0.119, 5, 13.73, O)
        for k in (-1, 1):
            w.block(x + k * sz - 0.04, x + k * sz + 0.04, 0.111, 0.152, 5.21, 13.39, S)
        for z, r, h, d in [
            (5, 0.14, 0.123, 0.23),
            (5.12, 0.071, 0.203, 0.15),
            (5.32, 0.14, 0.117, 0.204),
            (13.01, 0.082, 0.14, 0.182),
            (13.52, 0.11, 0.14, 0.231),
            (13.64, 0.144, 0.171, 0.29),
        ]:
            w.block(x - sz - r, x + sz + r, 0, d, z, z + h, S)
        fan(w, x, 0.112, 13.045, 0.532, 0.119, n=5)
    else:
        w.block(x - sz, x + sz, -0.075, 0.776, 0.13, 4.905, O, True)
        w.block(x - sz - 0.065, x + sz + 0.065, 0.033, 0.839, 0.02, 0.565, G, True)
        for j in range(10):
            z = 0.58 + j * 0.394
            w.block(x - sz - 0.02, x + sz + 0.02, -0.025, 0.845, z, z + 0.353, O)
        for z, h, f in [
            (4.452, 0.113, 0.098),
            (4.567, 0.205, 0.048),
            (4.77, 0.111, 0.171),
            (4.881, 0.151, 0.142),
        ]:
            w.block(x - sz - f, x + sz + f, 0, 0.84 + f, z, z + h, S)


def balcony(w, x, width, depth, base=4.972):
    for z, b, t, d, m in [
        (base - 0.214, width + 0.117, 0.094, depth - 0.08, O),
        (base - 0.12, width + 0.22, 0.106, depth, S),
        (base - 0.014, width + 0.15, 0.042, depth - 0.013, "Rib"),
        (base + 0.028, width + 0.126, 0.013, depth - 0.018, "Frost"),
    ]:
        w.block(x - b / 2, x + b / 2, 0.006, d, z, z + t, m)
    count = round(width / 1.194)
    for n in range(count):
        place(
            "Filigree",
            w,
            x - width / 2 + (n + 0.5) * width / count,
            depth - 0.07,
            base + 0.051,
            (width / count / 1.194, 1, 1.08),
        )
    for sign in (-1, 1):
        place(
            "Filigree",
            w,
            x + sign * width / 2,
            depth * 0.5,
            base + 0.051,
            (depth / 1.194, 1, 1.08),
            90,
        )
        curl(
            w,
            x + 0.39 * width * sign,
            0.237,
            base - 0.5,
            0.347,
            sign,
            0.33,
            m=O,
            r=0.098,
        )


def cornice_arc(w, x, a, h, z):
    # shallow broken gable bounding a three-dimensional achievement
    solid(
        w,
        [(x + a * cos(i * pi / 32), z + h * sin(i * pi / 32)) for i in range(33)],
        -0.51,
        0.195,
        P,
    )
    for offset, d, span, m in [
        (0, 0.305, 0.15, O),
        (0.155, 0.387, 0.128, S),
        (0.281, 0.466, 0.155, O),
        (0.442, 0.603, 0.121, S),
        (0.567, 0.645, 0.069, "Rib"),
    ]:
        arc(w, x, z, a + offset, h + offset, span, 0.135, d, m, n=40)


def order():
    w = module("Composite")
    p = [
        (0, 0.614),
        (0.105, 0.617),
        (0.124, 0.56),
        (0.212, 0.592),
        (0.251, 0.527),
        (0.274, 0.539),
        (0.313, 0.492),
        (0.402, 0.48),
        (0.457, 0.491),
        (0.50, 0.45),
        (2.32, 0.439),
        (4.68, 0.409),
        (7.126, 0.367),
        (7.196, 0.407),
        (7.26, 0.416),
        (7.32, 0.369),
        (7.721, 0.407),
        (8.05, 0.51),
        (8.17, 0.54),
        (8.233, 0.583),
    ]
    turned(w, 0, 0, p, O, 32)
    for layer in (0, 1):
        for j in range(9):
            u = frame(w, 0, 0, (j + layer * 0.5) * 2 * pi / 9)
            leaf(
                u,
                0,
                0.367 + layer * 0.074,
                7.287 + 0.22 * layer,
                0,
                0.465 + 0.113 * layer,
                0.184,
            )
    for k in range(4):
        u = frame(w, 0, 0, k * pi / 2)
        for s in (-1, 1):
            curl(u, 0.45 * s, 0.471, 8.012, 0.192, s, 1.06, S, 0.051)
            leaf(u, 0.18 * s, 0.476, 7.849, 0.67 * s, 0.315, 0.108)
        for z, r, h in [
            (8.157, 0.565, 0.071),
            (8.228, 0.596, 0.07),
            (8.296, 0.641, 0.095),
        ]:
            u.block(-r, r, r - 0.42, r, z, z + h, S)
    w.block(-0.49, 0.49, -0.49, 0.49, 8.137, 8.388, O)
    w = module("Leader")
    tube(
        w,
        [(0, 0.16, 0.314), (0, 0.14, 13.49), (0, 0.46, 14.031), (0, 0.53, 15.22)],
        0.086,
        "Rib",
        12,
    )
    for j in range(7):
        z = 0.466 + 2.055 * j
        turned(w, 0, 0.149, [(z, 0.094), (z + 0.034, 0.107), (z + 0.088, 0.092)], I, 14)
    turned(
        w,
        0,
        0.534,
        [(14.877, 0.096), (15.102, 0.182), (15.131, 0.217), (15.223, 0.235)],
        "Rib",
        16,
    )


def principal(w):
    g = [
        (
            x,
            "Arch"
            if i == 10
            else "StreetDoor"
            if i in (2, 18)
            else "Pediment"
            if i % 2
            else "Rustic",
        )
        for i, x in enumerate(NEV)
    ]
    band(w, L, -0.31, 5.013, g, True)
    band(
        w,
        L,
        5.013,
        10.96,
        [
            (x, "Axial" if 9 <= i <= 11 else "French" if i in (2, 18) else "Salon")
            for i, x in enumerate(NEV)
        ],
    )
    band(
        w,
        L,
        10.96,
        15.202,
        [(x, "Eye" if 9 <= i <= 11 else "Mezzanine") for i, x in enumerate(NEV)],
    )
    cornice(w, 0, L)
    for x in [0.69, 14.72, L - 14.72, L - 0.69]:
        pilaster(w, x, 0.325)
    for x in [14.2, 27.23, 46.33, L - 14.2, L - 0.218]:
        place("Leader", w, x)
    for j in (2, 18):
        x = NEV[j]
        balcony(w, x, 6.875, 1.064)
        cornice_arc(w, x, 1.802, 1.174, 14.78)
        fan(w, x, 0.172, 14.984, 0.737, 0.247)
        place("Canopy", w, x, 0, 3.575)
    for s in (-1, 1):
        for d in [3.683, 8.861]:
            off = 1.647 if d < 5 else 1.096
            x = C + s * d
            # Clear the 4.20 m opening between the rusticated gate jambs.
            pilaster(w, x, off - 0.09, True)
            for k in [-1.056, 0, 1.056] if d < 5 else [-0.51, 0.51]:
                place("Composite", w, x + k, 0.312, 5.076)
            for z, h, p in [
                (13.45, 0.175, 0.99),
                (13.623, 0.225, 0.924),
                (13.84, 0.723, 0.78),
                (14.56, 0.205, 1.012),
                (14.76, 0.173, 1.132),
                (14.93, 0.208, 1.255),
                (15.136, 0.067, 1.259),
            ]:
                w.block(
                    x - off - 0.112,
                    x + off + 0.112,
                    0.05,
                    p,
                    z,
                    z + h,
                    O if z < 15 else "Rib",
                )
        balcony(w, C + 6.607 * s, 1.942, 0.427)
    balcony(w, C, 4.17, 0.796)
    v = frame(w, C, 0.691)
    cornice_arc(v, 0, 4.82, 2.964, 15.038)
    place("Achievement", v, 0, 0.204, 15.104)
    for sign in (-1, 1):
        w.block(
            C + sign * 2.013 - 0.102,
            C + sign * 2.013 + 0.102,
            -0.701,
            0.234,
            0,
            3.011,
            G,
            True,
        )
    place("Guardian", w, C, 0.18, 4.165)
    place("GateL", w, C - 1.899, 0.115, 0.141, rot=-90)
    place("GateR", w, C + 1.899, 0.115, 0.141, rot=90)
    for s in (-1, 1):
        for y in (0.63, -DEPTH + 0.866):
            place("Bollard", w, C + s * 1.715, y, 0.117)


def river(w):
    for i, sp in enumerate([(-0.32, 5.013), (5.013, 10.96), (10.96, 15.202)]):
        row = []
        for j, x in enumerate(MOI):
            key = [
                "Rustic" if j % 2 == 0 else "Pediment",
                "French" if 6 <= j <= 10 else "RiverSalon",
                "Mezzanine",
            ][i]
            row.append((x, key))
        band(w, M, *sp, row, i == 0)
    cornice(w, 0, M)
    for x in [0.69, 18.384, 32.733, M - 0.611]:
        pilaster(w, x, 0.347)
    for x in [8.35, M - 8.28, 17.92, 33.262]:
        place("Leader", w, x - 0.822)
    for i in [1, 15]:
        x = MOI[i]
        cornice_arc(w, x, 1.641, 1.142, 14.726)
        fan(w, x, 0.165, 14.914, 0.728, 0.159)
    for i in range(6, 10):
        x = 0.5 * (MOI[i] + MOI[i + 1])
        place("Composite", w, x, 0.405, 5.078)
        pilaster(w, x, 0.602, True)
    balcony(w, M * 0.5, 11.114, 1.169)
    w.block(18.47, 32.59, 0.094, 0.712, 13.441, 14.911, O)
    for j in range(22):
        w.block(18.739 + j * 0.629, 18.911 + j * 0.629, 0.691, 0.823, 14.564, 14.851, S)
    x = M / 2
    solid(w, [(x - 7.12, 14.837), (x + 7.12, 14.837), (x, 18.195)], -0.096, 0.613, P)
    for sign in (-1, 1):
        for dz, h, d, m in [
            (0, 0.139, 0.829, S),
            (0.136, 0.212, 0.971, O),
            (0.347, 0.162, 1.076, S),
            (0.51, 0.058, 1.082, Z),
        ]:
            solid(
                w,
                [
                    (x, 17.928 + dz),
                    (x + sign * 7.42, 14.623 + dz),
                    (x + sign * 7.42, 14.623 + dz + h),
                    (x, 17.928 + dz + h),
                ],
                0.23,
                d,
                m,
            )
    place("Achievement", w, x, 0.636, 15.025, (0.986, 1, 0.867))


def interior_wall(w, stations, low=False):
    height = 11.571 if low else 15.202
    band(w, w.length, -0.33, 5.013, stations, True)
    band(
        w,
        w.length,
        5.013,
        11.571 if low else 10.96,
        [(x, "InnerSalon") for x, k in stations],
    )
    if not low:
        band(w, w.length, 10.96, height, [(x, "Attic") for x, k in stations])
    for x, k in stations:
        if k == "Lobby":
            place("Canopy", w, x, 0, 3.664, (0.866, 0.805, 0.875))
    cornice(w, 0, w.length, 3.629 if low else 0)
    if w.length > 10:
        for x in [0.255, w.length - 0.258]:
            place("Leader", w, x, scale=(0.88, 0.84, 0.765 if low else 1))


def court(w):
    # The 18th century exedra had already given way to the enclosed court.
    for a, b, n, door, low in [
        (0, 2, 12, None, False),
        (2, 5, 4, None, True),
        (5, 6, 0, None, True),
        (6, 8, 3, 1, True),
        (8, 9, 0, None, True),
        (9, 11, 3, None, True),
        (11, 14, 2, None, False),
        (14, 15, 0, None, False),
        (15, 17, 9, 5, False),
        (17, 18, 0, None, False),
        (18, 19, 2, None, False),
        (19, 20, 0, None, False),
        (20, 21, 7, 3, False),
        (21, 22, 1, None, False),
        (22, 0, 2, None, False),
    ]:
        u = Wall(w.b, IN[a], IN[b])
        rows = [
            ((j + 0.5) * u.length / n, "Lobby" if j == door else "Court")
            for j in range(n)
        ]
        if a == 0:
            rows = []
            for x in [
                49.451,
                44.71,
                41.53,
                C,
                32.586,
                29.418,
                26.045,
                22.74,
                19.5,
                16.17,
                13.053,
                10.428,
            ]:
                key = "Arch" if x == C else "Lobby" if x in (44.71, 16.17) else "Court"
                rows.append(((x - u.x) / u.c, key))
        if a == 15:
            r = (C - u.x) / u.c
            rows = [
                (
                    (j + 0.5) * (r - 1.773) / 5
                    if j < 5
                    else r
                    if j == 5
                    else r + 1.733 + (j - 5.5) * (u.length - r - 1.733) / 3,
                    "Lobby" if j == 5 else "Court",
                )
                for j in range(9)
            ]
        interior_wall(u, rows, low)
        if a == 0:
            x = (C - u.x) / u.c
            arc(u, x, 3.01, 2.1, 1.049, 0.135, -0.004, 0.145, O)
            for s in (-1, 1):
                pilaster(u, x + 2.613 * s, 0.292)
        if a == 15:
            for k in (-1, 1):
                pilaster(u, r + 1.651 * k, 0.24)
    # Firewalls at the actual neighbouring plot lines. Do not invent windows into E19.
    for j in range(1, 6):
        u = Wall(w.b, OUT[j], OUT[j + 1])
        u.block(0, u.length, -0.64, 0, -0.353, 15.202, "Shade", True)
        u.block(0, u.length, -0.66, 0, 15.201, 15.37, Z)
        u.block(0, u.length, -0.72, 0.005, -0.1, 0.742, G)
    # Interior doors remain independent of shell colliders.


def passage(w):
    v = frame(w, C, 0)
    for s in (-1, 1):
        # axis along depth, local normal pointing into passage
        u = frame(v, 2.1 * s, -6.69, s * pi / 2)
        for a, b in [(-6.659, -0.842), (0.842, 6.659)]:
            u.block(a, b, -0.744, 0, -0.21, 3.035, P, True)
            u.block(a, b, -0.12, 0.06, -0.12, 0.559, G)
            for i in range(6):
                u.block(a, b, -0.021, 0.031, 0.604 + i * 0.406, 0.982 + i * 0.406, O)
        spandrel(u, 0, 0.842, 3.1, 0.541, 4.087, 0)
        place("Lobby", u)
    for i in range(32):
        a, b = [pi * (i + j) / 32 for j in [0, 1]]
        points = [(2.1 * cos(t), 3.01 + 1.049 * sin(t)) for t in (a, b)]
        solid(
            v, points + [(points[1][0], 4.314), (points[0][0], 4.314)], -DEPTH, 0.012, O
        )
    v.block(-2.123, 2.123, -DEPTH, 0.015, 4.228, 4.981, O, True)
    for y in (0.072, -1.12, -4.315, -8.892, -12.201, -DEPTH - 0.037):
        arc(v, 0, 3.01, 1.991, 0.976, 0.14, y - 0.153, y + 0.153, S)
        for s in (-1, 1):
            u = frame(v, 2.01 * s, y)
            u.block(-0.098, 0.098, -0.152, 0.152, 0.108, 3.033, O)
            u.block(-0.149, 0.149, -0.221, 0.219, 2.832, 3.023, S)
    # Route along the approved threshold. City surface starts outside the front.
    v.block(-2.087, 2.087, -DEPTH - 0.161, 0.112, -0.093, 0.12, "Step", True)
    for i in range(22):
        v.block(
            -1.966,
            1.966,
            -0.606 * i - 0.014,
            -0.606 * i + 0.014,
            0.119,
            0.122,
            "Mortar",
        )
    for s in (-1, 1):
        v.block(
            1.38 * s - 0.133, 1.38 * s + 0.133, -DEPTH, 0.028, 0.119, 0.127, "Plinth"
        )
    for y in (-3.042, -10.397):
        place("Lantern", v, 0, y, 3.164)


def pavement():
    # Narrow compound court floor. Tessellate concave survey, never cover the river or street.
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon

    w = shell("Courtyard")
    verts = [Vector((x, y, 0)) for x, y in IN]
    for tri in tessellate_polygon([verts]):
        p, q, r = [IN[i] for i in tri]
        # split each triangle into three convex quads rather than degenerate UCX
        center = tuple(sum(x) / 3 for x in zip(p, q, r))

        def mid(x, y):
            return tuple((a + b) * 0.5 for a, b in zip(x, y))

        for a, b, c in [(p, q, r), (q, r, p), (r, p, q)]:
            vs = [a, mid(a, b), center, mid(a, c)]
            if (b[0] - a[0]) * (c[1] - a[1]) < (b[1] - a[1]) * (c[0] - a[0]):
                vs.reverse()
            from modules import BOX

            pts = [(*v, z) for z in (-0.12, 0.12) for v in vs]
            w.b.add(pts, BOX, "Step")
            w.b.hulls.append(pts)
    for a, b in zip(IN, IN[1:] + IN[:1]):
        u = Wall(w.b, a, b)
        if u.length < 2:
            continue
        for j in range(round(u.length / 0.868)):
            u.block(
                0.868 * j + 0.007,
                min(u.length, 0.868 * (j + 1)),
                0.03,
                1.074,
                0.12,
                0.138,
                G,
            )
    # Garden island, without any municipal streets or paving.
    for y in (-29.45,):
        for z, r, h, m in [(0.119, 1, 0.112, "Step"), (0.23, 0.963, 0.027, "Gravel")]:
            p = [
                (
                    31.932 + r * 12.761 * cos(j * pi / 32),
                    y + r * 6.266 * sin(j * pi / 32),
                    k,
                )
                for k in (z, z + h)
                for j in range(64)
            ]
            w.b.add(
                p,
                [tuple(range(64, 128))]
                + [(i, (i + 1) % 64, (i + 1) % 64 + 64, 64 + i) for i in range(64)],
                m,
            )
        for j in range(64):
            p = [
                (
                    31.932 + 12.761 * r * cos(i * pi / 32),
                    y + 6.266 * r * sin(i * pi / 32),
                    z,
                )
                for z in (0.12, 0.328)
                for r, i in [(0.965, j), (1, j), (1, j + 1), (0.965, j + 1)]
            ]
            w.b.add(p, BOX, G)
            w.b.hulls.append(p)


def make():
    order()
    w = shell("Nevsky")
    principal(w)
    river(Wall(shell("Moika").b, OUT[0], OUT[1]))
    court(shell("Wings"))
    passage(shell("Carriageway"))
    pavement()
