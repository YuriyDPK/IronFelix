"""Elevations, orders and roofs. Levels after Sinyaver, tables 1–3."""

from math import sin, cos, pi
from atelier import (
    kit,
    frame,
    along,
    turn,
    tube,
    wreath,
    slab,
    prof,
    string,
    panels,
    sash,
    rail,
    arch,
    obstacle,
    counts,
)
from portal import order, trophies, dolphins, river_gate, triumph

HALF = 405.95 / 2
SIDE = HALF - 2.4
RIVER = HALF - 27.475
SOUTH = 8.0
END = -152.55


def kits():
    w = kit("Doric")
    w.block(-0.795, 0.795, -0.795, 0.795, 4.59, 4.99, "Granite")
    turn(
        w,
        0,
        0,
        [
            (4.98, 0.735),
            (5.07, 0.75),
            (5.13, 0.718),
            (5.16, 0.65),
            (5.22, 0.658),
            (5.27, 0.68),
            (5.31, 0.642),
        ],
        "Granite",
        28,
    )
    turn(
        w,
        0,
        0,
        [
            (5.30, 0.64),
            (5.39, 0.64),
            (5.47, 0.615),
            (7.02, 0.614),
            (9, 0.594),
            (11, 0.562),
            (13.28, 0.512),
            (13.31, 0.541),
            (13.38, 0.543),
            (13.4, 0.513),
            (13.59, 0.52),
            (13.61, 0.564),
            (13.65, 0.564),
            (13.68, 0.59),
            (13.71, 0.59),
            (13.75, 0.639),
            (13.82, 0.686),
            (13.91, 0.713),
            (13.96, 0.713),
        ],
        "Lime",
        32,
    )
    w.block(-0.763, 0.763, -0.763, 0.763, 13.95, 14.13, "Lime")
    w.block(-0.819, 0.819, -0.819, 0.819, 14.13, 14.19, "Lime")
    w = kit("BaseLight")
    sash(w, 0, 1.50, 3.30, 1.10, 3)
    w = kit("Casement")
    sash(w, 0, 6.30, 9.20, 1.40, 4)
    sash(w, 0, 12, 13.52, 1.10, 2)
    w.block(-0.70, 0.70, -0.06, 0.104, 11.86, 12, "Lime")
    for s in (-1, 1):
        w.block(s * 0.5 - 0.073, s * 0.5 + 0.073, -0.03, 0.095, 11.70, 11.90, "Lime")
    w = kit("Surround")
    for s in (-1, 1):
        a, b = sorted([0.70 * s, 1.42 * s])
        for i in range(9):
            w.block(a, b, -0.042, 0.125, 6.30 + i * 0.3222, 6.60 + i * 0.3222, "Ochre")
    for i in range(-2, 3):
        q = i * 0.56
        slab(
            w,
            [
                (i * 0.28 - 0.13, 9.2),
                (i * 0.28 + 0.13, 9.2),
                (q + 0.268, 10.07),
                (q - 0.268, 10.07),
            ],
            -0.033,
            0.16,
            "Ochre",
        )
    slab(
        w,
        [(-0.20, 9.18), (0.20, 9.18), (0.377, 10.13), (-0.377, 10.13)],
        0.09,
        0.24,
        "Lime",
    )
    prof(
        w,
        -1.69,
        1.69,
        0,
        [
            (-0.054, 10.07),
            (0.16, 10.07),
            (0.25, 10.21),
            (0.46, 10.24),
            (0.48, 10.37),
            (-0.054, 10.37),
        ],
    )
    for i in range(-10, 11):
        w.block(i * 0.15 - 0.047, i * 0.15 + 0.047, 0.10, 0.26, 10.03, 10.15, "Lime")
    rail(w, -0.715, 0.715, 0.041, 5.555, 7)
    w.block(-1.41, 1.41, -0.04, 0.22, 6.21, 6.32, "Lime")
    w = kit("Keystone")
    slab(
        w,
        [(-0.26, 3.31), (0.26, 3.31), (0.49, 4.31), (-0.49, 4.31)],
        -0.068,
        0.164,
        "Lime",
    )
    w = kit("Fanlight")
    for s in (-1, 1):
        x = s * 0.48
        for z, h in ((0.42, 1.17), (1.8, 1.47)):
            w.block(x - 0.365, x + 0.365, -0.23, -0.183, z, z + h, "Frame")
            w.block(
                x - 0.31, x + 0.31, -0.191, -0.151, z + 0.062, z + h - 0.062, "Wood"
            )
        w.block(s * 1.12 - 0.13, s * 1.12 + 0.13, -0.08, 0.182, 0.12, 3.59, "Granite")
        for q in range(3):
            w.block(
                s * 1.12 - 0.19,
                s * 1.12 + 0.19,
                0.02,
                0.23 + 0.126 * q,
                3.08 + 0.132 * q,
                3.22 + 0.132 * q,
                "Granite",
            )
    w.block(-0.048, 0.048, -0.22, -0.13, 0.18, 3.54, "Frame")
    w.block(-1.56, 1.56, -0.11, 0.63, 3.49, 3.74, "Granite")
    slab(w, [(-1.64, 3.74), (0, 4.206), (1.64, 3.74)], -0.12, 0.53, "Granite")
    slab(w, [(-1.26, 3.794), (0, 4.109), (1.26, 3.794)], 0.511, 0.549, "Shadow")
    w.block(-1.43, 1.43, -0.17, 0.53, -0.17, 0.18, "Granite")
    w = kit("Workshop")
    for b in (1.13, 5.53, 9.93):
        sash(w, 0, b, b + 2.35, 1.34, 3)
        w.block(-0.91, 0.91, -0.012, 0.12, b + 2.35, b + 2.508, "Lime")
    w = kit("BrickWindow")
    for b in (1.13, 5.53, 9.93):
        sash(w, 0, b, b + 2.35, 1.34, 3)
        for i in range(13):
            x = (i - 6) * 0.142
            h = 0.30 * (1 - (x / 0.9) ** 2)
            w.block(
                x - 0.067, x + 0.067, -0.01, 0.102, b + 2.36 + h, b + 2.585 + h, "Brick"
            )
    w = kit("Downpipe")
    turn(
        w,
        0,
        0.25,
        [(0.19, 0.137), (0.36, 0.111), (14.17, 0.111), (14.36, 0.205), (14.56, 0.228)],
        "Slate",
        10,
    )
    for i in range(7):
        w.block(-0.067, 0.067, -0.056, 0.25, 1.39 + 2 * i, 1.45 + 2 * i, "Iron")
        w.ring(0, 0.25, 1.37 + 2 * i, 1.49 + 2 * i, 0.13, 0.13, "Iron", 10)
    w = kit("Arms")
    trophies(w, 0, 0, 0, 0.85, False)
    wreath(w, 0, 0.35, 0, 0.61)
    w = kit("Stack")
    w.block(-0.63, 0.63, -0.433, 0.433, 0, 3.29, "Ochre")
    w.block(-0.725, 0.725, -0.48, 0.48, 3.25, 3.48, "Lime")
    for s in (-1, 1):
        turn(
            w,
            0.321 * s,
            0,
            [(3.46, 0.176), (3.83, 0.176), (3.87, 0.211), (3.99, 0.211)],
            "Slate",
            9,
        )
    dolphins()


def joints(w, a, b, xs):
    # Staggered split rustication stops at the reveals.
    for j in range(11):
        z = 0.71 + j * 0.33
        l = a
        edges = [a + i * 0.81 + 0.405 * (j % 2) for i in range(int((b - a) / 0.81) + 1)]
        for r in edges + [b]:
            r = min(r, b)
            intervals = [(l, r)]
            for x in xs:
                if x + 0.55 <= l or x - 0.55 >= r:
                    continue
                if z < 3.30 and z + 0.309 > 1.5:
                    for low, high in ((z, 1.50), (3.30, z + 0.309)):
                        if z <= low < high <= z + 0.309:
                            w.block(
                                max(l, x - 0.55),
                                min(r - 0.021, x + 0.55),
                                -0.006,
                                0.048,
                                low,
                                high,
                                "Ochre",
                            )
                    intervals = [
                        (u, v)
                        for i, k in intervals
                        for u, v in [(i, min(k, x - 0.55)), (max(i, x + 0.55), k)]
                        if v > u
                    ]
            for i, k in intervals:
                w.block(i, k - 0.017, -0.008, 0.048, z, z + 0.312, "Ochre")
            l = r


def plinth(w, a, b, holes, stone=True):
    w.block(a, b, -0.31, 0.075, -0.31, 0.70, "Granite")
    w.block(a, b, -0.29, 0.125, 0.60, 0.71, "Granite")
    panels(w, a, b, 0.69, 4.61, [(x, 1.5, 3.30, 1.10, "Glass") for x in holes])
    for x in holes:
        along("BaseLight", w, x)
    if stone:
        joints(w, a, b, holes)
    string(w, a, b)


def lights(w, a, b, xs, rich=False, top=16.48):
    for h, t, width, low, high in [
        (6.3, 9.2, 1.4, 4.59, 11),
        (12, 13.52, 1.10, 11, top),
    ]:
        panels(w, a, b, low, high, [(x, h, t, width, "Glass") for x in xs])
    for j, x in enumerate(xs):
        along("Casement", w, x)
        if rich:
            along("Surround", w, x)
            along("Mask" + str(2 + j % 2), w, x, 0.236, 9.303, 0, 1.55, 1.22, 1.57)
    if top > 15:
        prof(
            w,
            a,
            b,
            0,
            [
                (-0.11, 14.33),
                (0.165, 14.33),
                (0.173, 14.51),
                (0.38, 14.65),
                (0.49, 14.68),
                (0.49, 14.84),
                (-0.11, 14.84),
            ],
        )
        w.block(a, b, -0.22, 0.106, 16.268, 16.46, "Lime")


def link(w, a, b, n, rich, pitch):
    xs = [(a + b) / 2 + pitch * (j - (n - 1) / 2) for j in range(n)]
    plinth(w, a, b, xs)
    lights(w, a, b, xs, rich)
    if rich:
        for i, x in enumerate(xs):
            along("Keystone", w, x)
            along("Mask" + str(i % 2), w, x, 0.167, 3.548, 0, 1.39, 1.2, 1.42)
    w.block(a, b, -0.045, 0.085, 5.43, 5.55, "Lime")
    for i in range(0, n + 1, 4):
        along("Downpipe", w, max(a + 0.47, min(b - 0.47, xs[0] + (i - 0.5) * pitch)))


def pediment(w, h, d, key):
    apex = 21.63
    slab(w, [(-h, 16.5), (0, apex), (h, 16.5)], -7.33, d, "Ochre")
    # Hipped valley to the main ridge behind the gable.
    for sign in (-1, 1):
        p = [
            (sign * (h + 0.59), -7.34, 17.14),
            (0, -7.34, apex + 0.83),
            (0, -16, 19.65),
        ]
        w.plane(p if sign > 0 else p[::-1], "Slate")
        p = [
            (sign * (h + 0.59), -7.34, 17.14),
            (0, -16, 19.65),
            (sign * (h + 0.59), -16, 16.33),
        ]
        w.plane(p if sign > 0 else p[::-1], "Slate")
        tube(w, [(sign * (h + 0.59), -7.34, 17.14), (0, -16, 19.65)], 0.068, "Slate")
    for s in (-1, 1):
        for z, y, b, m in [
            (0, 0.02, 0.57, "Lime"),
            (0.32, 0.33, 0.23, "Lime"),
            (0.55, 0.35, 0.095, "Slate"),
        ]:
            slab(
                w,
                [
                    (0, apex + z),
                    (s * (h + 0.54), 16.38 + z),
                    (s * (h + 0.54), 16.38 + z + b),
                    (0, apex + z + b),
                ],
                d - 0.86,
                d + y + 0.41,
                m,
            )
        roof = [(s * (h + 0.59), 16.98), (0, apex + 0.67)]
        slab(
            w,
            roof + [(x, y + 0.16) for x, y in reversed(roof)],
            -7.34,
            d + 0.98,
            "Slate",
        )
        for i in range(31):
            x = (i + 0.45) * 0.571
            z = apex - 5.18 * x / h
            w.block(
                s * x - 0.116,
                s * x + 0.116,
                d - 0.1,
                d + 0.32,
                z - 0.157,
                z + 0.027,
                "Lime",
            )
    along(key, w, 0, d + 0.014, 16.69, 0, 0.94, 1, 0.954)


def portico(w, x, n, width, depth, kind=""):
    f = frame(w, x, depth)
    h = width / 2
    pitch = 3.15
    post = [(i - (n - 1) * 0.5) * pitch for i in range(n)]
    row = (
        [(i - ((n - 3) - 1) * 0.5) * pitch for i in range(n - 3)]
        if n != 5
        else [-3.15, 0, 3.15]
    )
    counts["Doric" + str(n)] = counts.get("Doric" + str(n), 0) + 1
    if n == 12 and kind != "Palace":
        doors = [-6.25, 0, 6.25] if kind == "Garden" else [-6.25, 6.25]
        if kind == "Senate":
            doorwall(f, -h, -2.14, doors[:1])
            doorwall(f, 2.14, h, doors[1:])
            # Segmental rear exit continues through the west range.
            f.block(-2.14, 2.14, -22.55, 0, 4.21, 4.6, "Ochre", True)
            for s in (-1, 1):
                f.block(
                    2.14 * s - 0.071,
                    2.14 * s + 0.071,
                    -22.65,
                    0.0,
                    -0.18,
                    4.22,
                    "Ochre",
                )
                slab(
                    f,
                    [(s * 2.15, 3.43), (s * 2.15, 4.236), (0, 4.236), (s * 1.34, 4.05)],
                    -0.42,
                    0.15,
                    "Lime",
                )
        else:
            doorwall(f, -h, h, doors)
    else:
        plinth(f, -h, h, [-3.14, 0, 3.14], False)
    if kind == "Senate":
        for s in (-1, 1):
            a, b = sorted([s * h, s * 2.14])
            obstacle(f, a, b, -depth - 0.15, 0, -0.32, 14.3)
    else:
        obstacle(f, -h, h, -depth - 0.1, 0, -0.32, 4.64)
    f.block(-h, h, -depth - 0.03, 0.02, 4.60, 4.72, "Granite")
    f.block(-h, h, -depth - 0.055, 0.02, 14.18, 16.5, "Lime")
    for s in (-1, 1):
        if n != 12:
            f.block(
                s * h - 0.105,
                s * h + 0.105,
                -depth - 0.082,
                -0.98,
                4.71,
                14.26,
                "Ochre",
            )
        a, b = sorted([s * h, s * (h - 0.97)])
        if n == 12:
            f.block(a, b, -1.685, -0.78, 4.64, 14.26, "Ochre")
        else:
            f.block(a, b, -depth + 0.004, -0.78, 4.64, 14.26, "Ochre")
        # Solid returns behind the two outermost shafts, with recessed trophy panels.
        a, b = sorted([s * (h - 0.52), s * (h - pitch - 1.10)])
        f.block(a, b, -1.32, -0.899, 4.67, 14.22, "Ochre")
        # End returns have a window on the projecting 12-column porticoes.
        if n == 12:
            v = frame(f, s * (h + 0.11), 0, -90 * s)
            a, b = sorted([s * 1.64, s * depth])
            lights(v, a, b, [(a + b) / 2], False, 14.22)
            v.panel(min(0, s * 1.65), max(0, s * 1.65), 4.62, 14.22, -0.027, "Ochre")
        f.block(
            s * h - 0.128, s * h + 0.128, -depth - 0.034, 0.015, -0.26, 4.65, "Ochre"
        )
        along("Arms", f, s * (h - 2.45), -0.893, 12.69)
    for u in post:
        along("Doric", f, u, -0.735)
    for a, b in zip(post, post[1:]):
        rail(f, a + 0.58, b - 0.58, -0.77, 4.709, 8)
    lights(w, x - h, x + h, [x + i for i in row], True, 14.185)
    order(f, -h, h, 0, 2 * n - 1)
    if n == 12:
        pediment(
            f,
            h,
            0.018,
            ("Navigation" if x < 0 else "Industry")
            if kind == "Garden"
            else ("Science" if kind == "Senate" else "Trophies"),
        )
    else:
        f.block(-h, h, -depth - 0.2, 0.16, 16.5, 17.41, "Ochre")
        # Stagger the corner copings where the two perpendicular rows meet.
        cap = 17.50 if kind in ("Palace", "Senate") else 17.53
        f.block(-h - 0.12, h + 0.12, -depth - 0.2, 0.24, 17.39, cap, "Lime")


def doorwall(f, a, b, doors):
    panels(f, a, b, -0.2, 4.613, [(x, 0.18, 3.51, 1.96, "Wood") for x in doors])
    for x in doors:
        along("Fanlight", f, x)
    last = a
    for x in doors + [b + 1.07]:
        f.block(last, x - 1.07, -0.24, 0.099, -0.22, 0.72, "Granite")
        last = x + 1.07
    string(f, a, b)


def roofs(w, a, b, d0, d1, height, slope=0.356, endcut=0):
    # Long hip roof. Ridge covers the meeting of the two standing seam slopes.
    d = (d0 + d1) / 2
    t = height + (d1 - d0) * 0.5 * slope
    for lo, hi in [(d0, d), (d1, d)]:
        points = [
            (a, lo, height),
            (b, lo, height),
            (b - endcut, hi, t),
            (a + endcut, hi, t),
        ]
        w.plane(points if lo < hi else points[::-1], "Slate")
    for x, dx in [(a, endcut), (b, -endcut)]:
        if dx:
            p = [(x, d0, height), (x, d1, height), (x + dx, d, t)]
            w.plane(p if dx < 0 else p[::-1], "Slate")
        else:
            slab(
                frame(w, x, d, 90),
                [(d0 - d, height - 0.12), (0, t), (d1 - d, height - 0.12)],
                -0.08,
                0.08,
                "Slate",
            )
    # Raised seams, folded ridge and hips.
    for i in range(1, int((b - a) / 0.76)):
        x = a + i * 0.76
        run = min(1.0, (x - a) / max(0.001, endcut), (b - x) / max(0.001, endcut))
        for y in (d0, d1):
            tube(
                w,
                [
                    (x, y, height + 0.014),
                    (x, y + (d - y) * run, height + (t - height) * run + 0.014),
                ],
                0.026,
                "Slate",
                4,
            )
    for x, dx in [(a, endcut), (b, -endcut)]:
        if dx:
            for y in (d0, d1):
                tube(
                    w, [(x, y, height + 0.063), (x + dx, d, t + 0.063)], 0.086, "Slate"
                )
    w.block(a + endcut, b - endcut, d - 0.104, d + 0.104, t - 0.069, t + 0.071, "Slate")
    w.block(a, b, d0, d1, height - 0.201, height, "Slate")
    for y in [d0, d1]:
        w.block(a, b, y - 0.07, y + 0.07, height - 0.278, height + 0.026, "Slate")
    for i in range(int((b - a - 8) / 12.1)):
        along("Stack", w, a + 9 + i * 12.1, d + (-1) ** i * 2.7, t - 1.905)


def court(w, a, b, brick=False, height=16.34, doors=False):
    if b - a < 2.1:
        w.panel(a, b, -0.29, height, 0, "Brick" if brick else "Ochre")
        return
    n = max(1, round((b - a) / (3.71 if brick else 4.12)))
    xs = [a + (b - a) * (i + 0.5) / n for i in range(n)]
    mat = "Brick" if brick else "Ochre"
    for k in range(3):
        t = 1.13 + k * 4.4
        low = 0.65 if k == 0 else k * 4.4
        panels(
            w,
            a,
            b,
            low,
            4.4 * (k + 1),
            [(x, t, t + 2.35, 1.34, "Glass") for x in xs],
            mat,
        )
    for i, x in enumerate(xs):
        along("BrickWindow" if brick else "Workshop", w, x)
        if i % 5 == 1:
            along(
                "Downpipe",
                w,
                x - (b - a) / n * 0.42,
                0,
                0,
                0,
                1,
                1,
                0.977 if brick else 1.112,
            )
        if brick and i % 3 == 0:
            w.block(
                x - 0.50 * (b - a) / n - 0.14,
                x - 0.50 * (b - a) / n + 0.14,
                -0.094,
                0.088,
                0.54,
                height - 0.24,
                "Brick",
            )
    w.panel(a, b, 13.2, height, 0, mat)
    w.block(a, b, -0.31, 0.1, -0.28, 0.67, "Granite")
    for z in [4.25, 8.65, height - 0.53]:
        w.block(a, b, -0.095, 0.12, z, z + 0.147, mat if brick else "Lime")
    w.block(a, b, -0.24, 0.36, height - 0.26, height, "Lime" if not brick else "Brick")
    if doors and n >= 6:
        x = xs[n // 2]
        v = frame(w, x, 0.13)
        v.block(-1.14, 1.14, -0.26, -0.103, -0.2, 3.68, "Wood")
        along("Fanlight", v, 0, 0.133)


def frontage(w, s):
    edge = 14.315
    # The 10 mm remainder of the published half-length is at the outer return.
    for length, n in [
        (78.3, 11),
        (17.35, 6),
        (19.70, 7),
        (36.25, 12),
        (19.70, 7),
        (17.36, 6),
    ]:
        a, b = sorted([s * edge, s * (edge + length)])
        if n in [6, 12]:
            portico(w, (a + b) / 2, n, length, 2.4 if n == 6 else 7.1, "Garden")
        else:
            link(w, a, b, n, n == 11, 7.10 if n == 11 else 2.91)
        edge += length
    assert abs(edge - HALF) < 0.00001
    a, b = sorted([s * 14.315, s * 185.0])
    court(frame(w, 0, -18, 180), -b, -a, False, 16.4, True)
    obstacle(w, a, b, -18, 0, -0.31, 16.39)
    a, b = sorted([s * 14.26, s * SIDE])
    roofs(w, a, b, -18.04, 0.15, 16.40)
    v = frame(w, s * SIDE, 2.4, -90 * s)
    edge = 0
    for length, n in [(17.35, 6), (46, 9), (36.25, 12), (46, 9), (17.35, 6)]:
        a, b = sorted([s * edge, s * (edge + length)])
        if n in (6, 12):
            portico(
                v,
                (a + b) / 2,
                n,
                length,
                2.4 if n == 6 else 7.10,
                "Palace" if s > 0 else "Senate",
            )
        else:
            link(v, a, b, n, True, 4.81)
        edge += length
    assert abs(10.4 - edge - END) < 0.001
    inner = frame(v, 0, -(SIDE - 185), 180)
    a, b = sorted([-s * 20.4, -s * 143.95])
    gap = 81.475
    if s < 0:
        court(inner, a, gap - 2.14, False, 16.4, True)
        court(inner, gap + 2.14, b, False, 16.4, True)
        inner.panel(gap - 2.14, gap + 2.14, 4.2, 16.40, 0, "Ochre")
        for i, j in [(a, gap - 2.14), (gap + 2.14, b)]:
            obstacle(inner, i, j, 185 - SIDE, 0, -0.27, 16.39)
        obstacle(inner, gap - 2.14, gap + 2.14, 185 - SIDE, 0, 4.19, 16.39)
    else:
        court(inner, a, b, False, 16.4, True)
        obstacle(inner, a, b, 185 - SIDE, 0, -0.29, 16.39)
    a, b = sorted([s * 2.4, s * 162.95])
    roofs(v, a, b, 185 - SIDE - 0.13, 0.12, 16.40, endcut=7.8)
    # Continuous eave at the return, closed behind the paired projecting loggias.
    v.block(a, b, 185 - SIDE, 0.0, 16.10, 16.35, "Ochre")
    a, b = sorted([s * HALF, s * 185])
    obstacle(w, a, b, -18, 0, -0.31, 16.39)


def workshop_return(w, s):
    # The two L-shaped shop ranges are separated by an axial passage.
    l, r = sorted([s * 4.55, s * 169.5])
    front = frame(w, 0, -24.85)
    back = frame(w, 0, -48.55, 180)
    q = frame(w, s * 4.55, 0, s * 90)
    a, b = sorted([s * -24.85, s * -48.55])
    court(q, a, b, True, 14.4)
    for i, j in [(4.55, 169.5)] if s > 0 else [(-169.5, -117.4), (-112.6, -4.55)]:
        court(front, i, j, True, 14.4, True)
        obstacle(w, i, j, -48.55, -24.85, -0.26, 14.4)
        i, j = max(i, -150.5), min(j, 150.5)
        intervals = (
            [(4.55, 56.7), (94.4, 150.5)] if s > 0 else [(-150.5, -133), (-59.5, -4.55)]
        )
        for u, v in intervals:
            if min(j, v) > max(i, u):
                court(back, -min(j, v), -max(i, u), True, 14.4)
    if s < 0:
        vi = frame(front, -115, 0)
        arch(vi, 2.58, 2.4, 2.65, 36, 14.4)
    roofs(w, l, r, -48.57, -24.75, 14.39, 0.31, 5.5)
    outside = frame(w, s * 169.5, 0, -90 * s)
    a, b = sorted([24.85 * s, 133.95 * s])
    court(outside, a, b, True, 14.4, True)
    inner = frame(w, s * 150.5, 0, 90 * s)
    a, b = sorted([-48.55 * s, -133.95 * s])
    court(inner, a, b, True, 14.4, True)
    l, r = sorted([s * 150.5, s * 169.5])
    obstacle(w, l, r, -133.95, -48.55, -0.26, 14.4)
    roofs(frame(w, s * 160, 0, 90), -134, -37, -9.54, 9.54, 14.41, 0.365, 8.5)
    for x1, x2, dep in (
        [(56.7, 94.4, 8.15)] if s > 0 else [(-133, -97.7, 12.3), (-97.7, -59.5, 9.45)]
    ):
        v = frame(w, 0, -48.55 - dep, 180)
        chunks = [(x1, -117.4), (-112.6, x2)] if x1 < -115 < x2 else [(x1, x2)]
        for a, b in chunks:
            court(v, -b, -a, True, 14.39, True)
            obstacle(w, a, b, -48.55 - dep, -48.55, -0.2, 14.4)
        for x, t in [(x1, 1), (x2, -1)]:
            p = frame(w, x, -48.55, t * 90)
            court(p, min(-dep * t, 0), max(-dep * t, 0), True, 14.39)

        roofs(w, x1, x2, -48.55 - dep, -43.1, 14.38, endcut=4.2)
    if s > 0:
        # The upper-storey connection appears in the 1910 view from the spire.
        for j in [-1, 1]:
            f = frame(w, 0, -82.4 + j * 2.85, 90 - 90 * j)
            for i in range(7):
                x = j * (170.57 + i * 2.215)
                f.block(x - 0.96, x + 0.96, -0.065, 0.032, 5.81, 8.15, "Glass")
                sash(f, x, 5.84, 8.12, 1.92, 3, 0.076)
        w.block(169.5, 185, -85.17, -79.63, 5.35, 8.84, "Ochre", True)
        roofs(w, 169.2, 185.2, -85.48, -79.32, 8.76)


def river(w, s):
    # 296 m clear between the inner extremities of the two Neva pavilions.
    f = frame(w, s * RIVER, END - 2.4, 180)
    river_gate(f)
    for d in (-1, 1):
        a, b = sorted([11.7 * d, 27.475 * d])
        portico(frame(f, 0, -4.8), (a + b) / 2, 5, b - a, 2.4)
        obstacle(f, a, b, -21, -2.4, -0.23, 16.35)
        roofs(f, a, b, -21.45, -4.65, 16.39, 0.288, 4.23)
        # Rear and end facades. The outer return joins the 6-column corner.
        g = frame(f, 0, -21, 180)
        if d == s:
            court(g, -b, -a, False, 16.36)
            v = frame(f, d * 27.475, 0, -90 * d)
            k, l = sorted([d * 2.41, d * 21])
            court(v, k, l, False, 16.36)
        else:
            g.panel(-b, -a, -0.25, 16.4, 0.0, "Ochre")
            f.block(a, b, -21, -19.9, 0, 16.4, "Ochre")
    # Masonry shoulders meet the narrower courtyard street.
    for sign in (-1, 1):
        a, b = sorted([sign * 5.5, sign * 11.7])
        f.block(a, b, -21.04, -20.8, -0.25, 16.31, "Ochre")
        for z in [0.45, 4.64, 14.34]:
            f.block(a, b, -21.18, -21, z, z + 0.185, "Lime")
    f.block(-11.39, 11.39, -20.74, -0.32, 19.92, 20.25, "Slate")
    # Iron gallery below the stepped circular roof.
    for rotation in (0, 90, 180, 270):
        a = frame(f, 0, -10.5, rotation)
        d = 9.95
        for z in (20.36, 21.21):
            a.block(-d, d, d - 0.033, d + 0.033, z, z + 0.047, "Iron")
        for i in range(93):
            x = -d + i * 2 * d / 92
            a.block(x - 0.02, x + 0.02, d - 0.02, d + 0.02, 20.22, 21.23, "Iron")
    for sgn in (-1, 1):
        cx = sgn * 8.15
        for h, z, t in (
            (1.96, -0.24, 0.2),
            (1.72, 0.2, 0.47),
            (1.55, 0.47, 0.8),
            (1.22, 0.8, 4.25),
            (1.36, 4.25, 4.50),
            (1.45, 4.50, 4.66),
        ):
            f.block(cx - h, cx + h, 0, 0.73 + 1.3 * h, z, t, "Granite", True)


def church(w):
    # Archival south-west church doors, the panels are deliberately unpainted.
    from atelier import archivolt

    for s in (-1, 1):
        v = frame(w, 3.126 * s, 0)
        archivolt(v, 0.715, 0.86, 2.7, 0.0, 0.144, "Granite", 21)
        for i in range(19):
            a = i * pi / 19
            b = (i + 1) * pi / 19
            slab(
                v,
                [
                    (0, 2.70),
                    (0.714 * cos(a), 2.70 + 0.714 * sin(a)),
                    (0.714 * cos(b), 2.70 + 0.714 * sin(b)),
                ],
                0.012,
                0.042,
                "Wood",
            )
            tube(
                v,
                [(0, 0.068, 2.7), (0.7 * cos(a), 0.068, 2.70 + 0.7 * sin(a))],
                0.012,
                "Bronze",
                5,
            )
        v.block(-0.696, 0.696, 0.001, 0.038, 1.06, 2.706, "Wood")
        for x in (-0.726, 0.726):
            v.block(x - 0.067, x + 0.067, -0.02, 0.105, 1.06, 2.77, "Lime")
        v.block(-0.89, 0.89, -0.026, 0.156, 1.04, 1.16, "Lime")
        v.block(-0.754, 0.754, 0.04, 0.113, 2.63, 2.72, "Lime")
        turn(
            w,
            1.465 * s,
            2.113,
            [
                (0, 0.138),
                (0.22, 0.123),
                (0.38, 0.063),
                (2.93, 0.048),
                (3.25, 0.134),
                (3.48, 0.134),
            ],
            "Bronze",
            12,
        )
        slab(
            w,
            [(s * 1.83, 3.63), (0, 4.243), (0, 4.37), (s * 1.83, 3.76)],
            0,
            2.43,
            "Slate",
        )
        tube(
            w,
            [(1.46 * s, 2.1, 2.8), (0.98 * s, 2.1, 3.41), (0, 2.1, 3.82)],
            0.046,
            "Bronze",
        )
    w.block(-0.042, 0.042, 2.3, 2.39, 4.25, 4.99, "Bronze")
    w.block(-0.23, 0.23, 2.3, 2.39, 4.66, 4.746, "Bronze")
    turn(
        w,
        0,
        1.92,
        [(3.12, 0.031), (3.18, 0.142), (3.46, 0.154), (3.58, 0.04), (3.88, 0.026)],
        "Bronze",
        8,
    )
    for s in (-1, 1):
        for i in range(10):
            x = s * (0.096 + i * 0.165)
            z = 4.01 - abs(x) * 0.34
            tube(
                w,
                [
                    (x + 0.085 * cos(j * pi / 7), 2.365, z + 0.084 * sin(j * pi / 7))
                    for j in range(15)
                ],
                0.016,
                "Bronze",
                5,
            )


def build():
    kits()
    w = kit("Shell")
    triumph(w)
    for s in (-1, 1):
        frontage(frame(w, 0, SOUTH), s)
        workshop_return(w, s)
        river(w, s)
    church(frame(w, -147.79, 15.10))
