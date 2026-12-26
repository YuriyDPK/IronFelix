"""I01 upper works. Metres in local survey axes. See NotesDomes.md for evidence."""

from math import cos, sin, pi, tau, hypot, radians, sqrt
from modules import Batch, Wall


def frame(batch, angle=0, radius=0):
    a = radians(angle)
    x, y = -radius * sin(a), radius * cos(a)
    return Wall(batch, (x, y), (x + cos(a), y + sin(a)))


def turn(w, profile, mat, n=48, x=0, y=0, wave=0):
    """Turn a bottom-to-top (z,r) meridian, closing both ends."""
    pts = []
    for z, r in profile:
        for i in range(n):
            a = tau * i / n
            radius = r * (1 + wave * cos(a * 12))
            pts.append(w.at(x + radius * cos(a), y + radius * sin(a), z))
    faces = [
        (j + i, j + (i + 1) % n, j + n + (i + 1) % n, j + n + i)
        for j in range(0, len(pts) - n, n)
        for i in range(n)
    ]
    faces.extend([tuple(reversed(range(n))), tuple(range(len(pts) - n, len(pts)))])
    w.b.add(pts, faces, mat)


def ribbon(w, pts, d0, d1, mat, closed=False):
    """Extrude a profiled strip between the paired x,z contours."""
    verts = [w.at(x, y, z) for pair in pts for y in (d0, d1) for x, z in pair]
    faces = [] if closed else [(0, 2, 3, 1)]
    for j in range(0, len(verts) - 4, 4):
        faces.extend(
            tuple(j + k for k in f)
            for f in ((0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6))
        )
    if closed:
        for i in [0, 1, 3, 2]:
            k = (1, 3, 0, 2)[i]
            faces.append((len(verts) - 4 + i, len(verts) - 4 + k, k, i))
    else:
        faces.append(tuple((len(verts) - 4) + k for k in (0, 1, 3, 2)))
    # Clockwise and anticlockwise runs are both possible.
    (a, b), (c, d) = pts[0]
    (e, f), _ = pts[1]
    if (c - a) * (f - b) - (d - b) * (e - a) < 0:
        faces = [f[::-1] for f in faces]
    w.b.add(verts, faces, mat)


def lintel(w, x1, z1, x2, z2, width, d0, d1, mat):
    k = width / (2 * hypot(z2 - z1, x2 - x1))
    u, v = (z2 - z1) * k, (x1 - x2) * k
    ribbon(
        w,
        [((x - u, z - v), (x + u, z + v)) for x, z in ((x1, z1), (x2, z2))],
        d0,
        d1,
        mat,
    )


def arched(w, r, b, s, top, half, t, screen=True):
    """True through arch or recessed curved light. Outer depth 0, interior -t."""
    for side in (-1, 1):
        a, c = sorted([side * r, side * half])
        w.block(a, c, -t, 0, b, top, "Marble")
        if screen:
            xx = side * (r + 0.09)
            w.block(xx - 0.12, xx + 0.12, -0.06, 0.15, b - 0.05, s, "Stone")
            w.block(xx - 0.17, xx + 0.17, -0.09, 0.24, s - 0.14, s + 0.05, "Stone")
    arc = [(r * cos(a * pi / 20), s + r * sin(a * pi / 20)) for a in range(21)]
    ribbon(w, [((x, z), (x, top)) for x, z in arc], -t, 0, "Marble")
    for offset, wid, d in [(0, 0.18, 0.13), (0.15, 0.09, 0.19)]:
        ribbon(
            w,
            [
                tuple(
                    (rr * cos(a * pi / 20), s + rr * sin(a * pi / 20))
                    for rr in (r + offset, r + offset + wid)
                )
                for a in range(21)
            ],
            -0.04,
            d,
            "Stone",
        )
    if not screen:
        return
    depth = -t + 0.04
    ribbon(w, [((x, b), (x, z)) for x, z in arc], depth - 0.05, depth, "Glass")
    w.block(-r - 0.25, r + 0.25, -t, 0.23, b - 0.17, b + 0.04, "Stone")
    bars = 4 if r > 1 else 2
    for i in range(1, bars):
        x = r * (2 * i / bars - 1)
        w.block(x - 0.038, x + 0.038, depth - 0.02, depth + 0.08, b, s, "Bronze")
    for i in range(1, bars + 1):
        z = b + i * (s - b) / bars
        w.block(-r, r, depth - 0.03, depth + 0.075, z - 0.04, z + 0.05, "Bronze")
    for i in range(1, 2 * bars):
        a = pi * i / (2 * bars)
        lintel(
            w,
            0,
            s,
            r * cos(a),
            s + r * sin(a),
            0.045,
            depth - 0.02,
            depth + 0.09,
            "Bronze",
        )


# ESBE gives 42 Russian feet for the granite monolith.
SHAFT_SCALE = 42 * 0.3048 / 17
ORDER_BASE = 58.12 - 19 * SHAFT_SCALE


def drum():
    b = Batch()
    w = frame(b)
    turn(
        w,
        [
            (35, 20.4),
            (35.45, 20.4),
            (35.62, 20.18),
            (35.84, 20.18),
            (35.97, 19.74),
            (40.7, 19.74),
            (40.8, 19.85),
            (41.1, 19.85),
            (41.26, 20.02),
            (41.37, 20.02),
            (41.48, 20.46),
            (41.88, 20.46),
            (41.96, 20.12),
            (42.14, 20.12),
            (42.24, 19.98),
            (42.95, 19.98),
            (43, 20.08),
        ],
        "Marble",
        144,
    )
    turn(
        w,
        [
            (43, 20.0),
            (43.16, 20.0),
            (43.24, 19.93),
            (ORDER_BASE - 0.1, 19.93),
            (ORDER_BASE, 20.0),
        ],
        "Stone",
        144,
    )
    turn(
        w,
        [
            (ORDER_BASE, 14.6),
            (44.16, 14.4),
            (44.24, 14.68),
            (44.48, 14.68),
            (44.52, 14.4),
            (45, 14.4),
        ],
        "Marble",
        120,
    )
    turn(w, [(44.86, 12.6), (58.28, 12.6)], "Shadow", 96)
    turn(
        w,
        [
            (58.12, 19.96),
            (58.39, 19.96),
            (58.44, 20.04),
            (58.56, 20.04),
            (58.64, 20.17),
            (58.76, 20.17),
            (58.89, 19.82),
            (60.02, 19.82),
            (60.08, 20.07),
            (60.24, 20.07),
            (60.33, 20.22),
            (60.58, 20.22),
            (60.68, 20.63),
            (60.94, 20.63),
            (61.02, 20.81),
            (61.18, 20.81),
        ],
        "Marble",
        144,
    )
    turn(w, [(58.89, 19.86), (60.02, 19.86)], "Granite", 144)
    turn(
        w,
        [
            (61.18, 14.86),
            (61.5, 14.86),
            (61.66, 14.5),
            (62.2, 14.5),
            (62.43, 14.27),
            (64.64, 14.27),
            (64.73, 14.44),
            (64.94, 14.44),
        ],
        "Marble",
        120,
    )
    turn(w, [(64.8, 13.4), (69.44, 13.4)], "Shadow", 96)
    turn(
        w,
        [
            (69.26, 14.36),
            (69.36, 14.61),
            (69.59, 14.61),
            (69.74, 14.95),
            (69.96, 14.95),
            (70.07, 15.1),
            (70.35, 15.1),
        ],
        "Stone",
        120,
    )
    turn(
        w, [(70.35, 14.88), (70.47, 14.88), (70.54, 14.13), (70.69, 14.13)], "Gold", 144
    )
    # Eight half-round ventilation lights at roof level, behind a metal arch.
    for i in range(8):
        v = frame(b, i * 45 + 22.5, 19.74)
        arc = [pi * j / 20 for j in range(21)]
        ribbon(
            v,
            [
                ((1.2 * cos(a), 37.42), (1.2 * cos(a), 37.47 + 1.2 * sin(a)))
                for a in arc
            ],
            -0.11,
            0.035,
            "Glass",
        )
        ribbon(
            v,
            [
                tuple((r * cos(a), 37.47 + r * sin(a)) for r in (1.19, 1.35))
                for a in arc
            ],
            -0.11,
            0.16,
            "Roof",
        )
        v.block(-1.35, 1.35, -0.12, 0.18, 37.34, 37.48, "Roof")
        for j in range(1, 5):
            z = 37.49 + 0.228 * j
            edge = sqrt(1.44 - (z - 37.47) ** 2)
            v.block(-edge, edge, 0.03, 0.099, z, z + 0.057, "Iron")
        for j in [-1, 0, 1]:
            x = 0.5 * j
            v.block(
                x - 0.039,
                x + 0.039,
                0.02,
                0.114,
                37.45,
                37.5 + sqrt(1.44 - x * x),
                "Iron",
            )
    return b


def drum_bay(upper=False):
    b = Batch()
    w = frame(b)
    if upper:
        for side in (-1, 1):
            lo, hi = sorted([0.815 * side, 14.15 * 0.1316525 * side])
            w.block(lo, hi, -0.53, 0, 0, 4.4, "Marble")
        w.block(-0.815, 0.815, -0.53, 0, 3.37, 4.4, "Marble")
        w.block(-0.84, 0.84, -0.51, -0.47, 0, 3.4, "Glass")
        w.block(-0.04, 0.04, -0.48, -0.41, 0, 3.4, "Bronze")
        w.block(-0.82, 0.82, -0.48, -0.41, 2.22, 2.3, "Bronze")
        w.block(-1.88, 1.88, -0.22, 0.1, -0.28, 0.03, "Stone")
    else:
        arched(w, 1.778, 0, 8.49, 13.21, 13.92 * 0.2679492, 0.77)
        for side in [-1, 1]:
            x = 3.12 * side
            w.block(x - 0.42, x + 0.42, -0.19, 0.25, 0, 13.25, "Marble")
            w.block(x - 0.54, x + 0.54, -0.22, 0.38, 12.51, 13.24, "Stone")
            w.block(x - 0.54, x + 0.54, -0.22, 0.38, 0, 0.62, "Stone")
    return b


def parapet():
    b = Batch()
    w = frame(b)
    for z1, z2, h, d in [
        (0, 0.25, 0.79, 0.79),
        (0.25, 0.36, 0.83, 0.83),
        (0.36, 0.47, 0.69, 0.69),
        (0.47, 1.86, 0.64, 0.64),
        (1.86, 1.97, 0.7, 0.7),
        (1.97, 2.12, 0.75, 0.75),
    ]:
        w.block(-h, h, -d, d, z1, z2, "Bronze")
    w.block(-0.49, 0.49, 0.63, 0.675, 0.64, 1.68, "Patina")
    # Chord to next post. The handrail follows the circle without a seam.
    for sign in (-1, 1):
        angle = 7.5 * sign
        a = radians(angle)
        d = 18.7 * cos(a)
        u = Wall(
            b,
            (-d * sin(a), d * cos(a) - 18.7),
            (-d * sin(a) + cos(a), d * cos(a) - 18.7 + sin(a)),
        )
        p, q = sorted([0, 1.85 * sign])
        for z1, z2, h in [
            (0, 0.21, 0.31),
            (0.21, 0.32, 0.24),
            (1.63, 1.71, 0.22),
            (1.71, 1.88, 0.29),
        ]:
            u.block(p, q, -h, h, z1, z2, "Bronze")
        for i in range(4):
            turn(
                u,
                [
                    (0.32, 0.19),
                    (0.4, 0.19),
                    (0.47, 0.13),
                    (0.65, 0.17),
                    (0.76, 0.19),
                    (0.82, 0.18),
                    (1.30, 0.079),
                    (1.42, 0.09),
                    (1.54, 0.18),
                    (1.63, 0.18),
                ],
                "Bronze",
                10,
                x=(0.256 + 0.512 * i) * sign,
            )
    # Pilaster on the attic behind the balustrade.
    for lo, hi, h, d in [
        (1.2, 1.56, 0.54, 0.42),
        (1.56, 7.48, 0.42, 0.3),
        (7.48, 7.83, 0.48, 0.46),
        (7.83, 8.16, 0.55, 0.57),
    ]:
        w.block(-h, h, -4.88, -4.54 + d, lo, hi, "Marble")
    for i in range(-4, 5):
        a = radians(i * 1.67)
        pos = 20.22
        bracket = Wall(
            b,
            (-pos * sin(a), pos * cos(a) - 18.7),
            (-pos * sin(a) + cos(a), pos * cos(a) - 18.7 + sin(a)),
        )
        bracket.block(-0.16, 0.16, -0.19, 0.26, -0.77, -0.44, "Stone")
    return b


def gilded_cap(w, base, radius, rise, n, cut=0.23, detail=24):
    """Elliptical skin; each folded meridional reinforcement has a rolled end."""

    def sample(t):
        return base + rise * sin(t), radius * cos(t)

    pitch = 0.5 * pi / detail
    count = int((0.5 * pi - cut) / pitch)
    turn(
        w,
        [sample(i * pitch) for i in range(count + 1)] + [sample(pi * 0.5 - cut)],
        "Gold",
        n * 6,
    )
    for k in range(n):
        v = frame(w.b, k * 360 / n)
        for width, relief, start in [(0.033, 0.014, 0.024), (0.026, 0.023, 0.038)]:
            rings = 12 if detail > 15 else 8
            points = []
            angles = [start, start + 0.008, start + 0.018] + [
                (pi * 0.5 - cut - start) * (j / (count + 1)) + start
                for j in range(1, count + 2)
            ]
            for j, t in enumerate(angles):
                z, r = sample(t)
                half = (
                    radius
                    * width
                    * (0.31 + 0.69 * cos(t))
                    * (0.18 if j == 0 else 0.7 if j == 1 else 0.94 if j == 2 else 1)
                )
                lift = radius * relief
                for i in range(rings):
                    a = tau * i / rings
                    h = lift * sin(a)
                    points.append(v.at(half * cos(a), r + cos(t) * h, z + sin(t) * h))
            faces = [
                (j + i, j + (i + 1) % rings, j + rings + (i + 1) % rings, j + rings + i)
                for j in range(0, len(points) - rings, rings)
                for i in range(rings)
            ]
            faces.extend(
                (
                    tuple(reversed(range(rings))),
                    tuple(range(len(points) - rings, len(points))),
                )
            )
            v.b.add(points, faces, "Gold")


def crown():
    b = Batch()
    w = frame(b)
    gilded_cap(w, 70.69, 13.512, 14.22, 24, cut=0.20, detail=28)
    turn(
        w,
        [
            (84.37, 3.04),
            (84.6, 3.04),
            (84.8, 3.25),
            (85.03, 3.25),
            (85.16, 2.9),
            (85.86, 2.9),
            (85.95, 3.08),
            (86.13, 3.08),
            (86.19, 2.74),
            (86.29, 2.74),
        ],
        "Gold",
        72,
    )
    turn(w, [(86.29, 1.98), (91.24, 1.98)], "Glass", 48)
    for i in range(8):
        v = frame(b, 22.5 + 45 * i, 2.42)
        small_column(v, 0, 86.29, 4.95, True)
        v.block(-0.19, 0.19, -0.7, -0.18, 86.26, 91.25, "Gold")
        u = frame(b, 45 * i, 2)
        u.block(-0.028, 0.028, -0.08, 0.04, 86.28, 91.25, "Bronze")
        for z in [87.52, 88.78, 90.01]:
            u.block(-0.82, 0.82, -0.14, 0.02, z, z + 0.07, "Bronze")
        for s in (-1, 1):
            u.block(s * 0.65 - 0.07, s * 0.65 + 0.07, -0.2, 0.05, 86.29, 90.45, "Gold")
        ribbon(
            u,
            [
                tuple(
                    (r * cos(a * pi / 12), 90.44 + r * sin(a * pi / 12))
                    for r in (0.59, 0.72)
                )
                for a in range(13)
            ],
            -0.23,
            0.07,
            "Gold",
        )
    turn(
        w,
        [
            (91.20, 2.91),
            (91.39, 2.91),
            (91.46, 2.75),
            (92.00, 2.75),
            (92.1, 2.89),
            (92.19, 2.89),
            (92.29, 3.04),
            (92.45, 3.04),
        ],
        "Gold",
        64,
    )
    gilded_cap(w, 92.45, 2.72, 2.57, 8, cut=0.21, detail=12)
    turn(
        w,
        [(94.91, 0.73), (95.08, 0.73), (95.2, 0.55), (95.38, 0.55), (95.43, 0.44)],
        "Gold",
        32,
    )
    return b


def cross():
    b = Batch()
    w = frame(b)
    turn(
        w,
        [
            (0, 0.34),
            (0.08, 0.47),
            (0.20, 0.47),
            (0.25, 0.33),
            (0.37, 0.33),
            (0.43, 0.42),
        ],
        "Gold",
        32,
    )
    turn(
        w,
        [
            (0.96 + 0.69 * sin(t * pi / 20), 0.69 * cos(t * pi / 20))
            for t in range(-9, 10)
        ],
        "Gold",
        32,
    )
    turn(
        w,
        [(1.48, 0.23), (1.6, 0.33), (1.71, 0.33), (1.8, 0.21), (1.91, 0.21)],
        "Gold",
        24,
    )
    curve = []
    for i in range(-12, 13):
        a = i * pi / 24
        curve.append(
            (
                (1.04 * sin(a), 2.52 - 0.82 * cos(a)),
                (1.0 * sin(a), 2.52 - 0.55 * cos(a)),
            )
        )
    ribbon(w, curve, -0.084, 0.084, "Gold")
    for s in (-1, 1):
        w.block(0.13 * s - 0.045, 0.13 * s + 0.045, -0.089, 0.089, 1.7, 5.83, "Gold")
        w.block(
            -1.36,
            1.36,
            -0.086,
            0.086,
            4.52 + s * 0.13 - 0.045,
            4.52 + s * 0.13 + 0.045,
            "Gold",
        )
    w.block(-0.048, 0.048, -0.054, 0.054, 1.58, 5.91, "Gold")
    w.block(-1.4, 1.4, -0.052, 0.052, 4.47, 4.57, "Gold")
    for i in range(4):
        a = i * pi / 2

        def tip(x, z):
            return x * cos(a) - z * sin(a), 4.52 + x * sin(a) + z * cos(a)

        if i != 2:
            for x0, z0, r in [
                (0, 1.41, 0.14),
                (-0.17, 1.28, 0.115),
                (0.17, 1.28, 0.115),
            ]:
                ribbon(
                    w,
                    [
                        tuple(
                            tip(x0 + rad * cos(j * pi / 8), z0 + rad * sin(j * pi / 8))
                            for rad in (0.025, r)
                        )
                        for j in range(16)
                    ],
                    -0.129,
                    0.129,
                    "Gold",
                    closed=True,
                )
        for j in range(3):
            phi = (1 + j) * pi / 8
            ray = 0.78 if j == 1 else 0.58
            lintel(
                w,
                *tip(0.16, 0.16),
                *tip(ray * cos(phi), ray * sin(phi)),
                0.056,
                -0.06,
                0.06,
                "Gold",
            )
    return b


def small_column(w, x, b, h, gold=False):
    """Reduced Corinthian order on the campanili and on the lantern."""
    r = 0.051 * h
    base = "Gold" if gold else "Bronze"
    shaft = "Gold" if gold else "Column"

    def profile(p, mat, n=20, wave=0):
        turn(w, [(b + dz * h, r * a) for dz, a in p], mat, n, x=x, wave=wave)

    for d, t, size in [(0, 0.031, 1.46), (0.959, 0.99, 1.47), (0.99, 1, 1.51)]:
        w.block(
            x - r * size, x + r * size, -r * size, r * size, b + d * h, b + t * h, base
        )
    profile(
        [
            (0.031, 1.22),
            (0.038, 1.35),
            (0.054, 1.35),
            (0.059, 1.17),
            (0.069, 1.02),
            (0.076, 1.16),
            (0.087, 1.04),
        ],
        base,
    )
    profile([(0.087, 1), (0.26, 0.99), (0.57, 0.936), (0.84, 0.84)], shaft, 24)
    profile(
        [
            (0.84, 0.96),
            (0.851, 0.98),
            (0.857, 0.88),
            (0.878, 0.95),
            (0.901, 1.21),
            (0.912, 1.07),
            (0.947, 1.36),
            (0.959, 1.31),
        ],
        base,
        36,
        0.091,
    )
    for k in range(8):
        a = (k + 0.5) * pi / 4
        turn(
            w,
            [
                (b + h * lo, r * t)
                for lo, t in [(0.925, 0.13), (0.94, 0.28), (0.952, 0.29), (0.961, 0.13)]
            ],
            base,
            8,
            x=x + r * 1.14 * cos(a),
            y=r * 1.14 * sin(a),
        )


def campanile():
    b = Batch()
    w = frame(b)
    for lo, hi, h in [
        (0, 0.25, 5.8),
        (0.25, 0.36, 5.6),
        (0.36, 0.62, 5.45),
        (0.62, 0.85, 5.22),
        (9.94, 10.26, 4.35),
        (10.26, 10.37, 4.48),
        (10.37, 10.97, 4.24),
        (10.97, 11.19, 4.55),
    ]:
        w.block(-h, h, -h, h, lo, hi, "Marble")
    for x in (-1, 1):
        for y in (-1, 1):
            w.block(
                x * 2.7 - 0.81,
                x * 2.7 + 0.81,
                y * 2.7 - 0.81,
                y * 2.7 + 0.81,
                0.85,
                9.95,
                "Marble",
            )
    for i in range(4):
        wall = frame(b, i * 90, 3.54)
        arched(wall, 2.01, 0.85, 6.3, 9.95, 3.54, 1.27, False)
        outer = frame(b, i * 90, 4.48)
        for side in (-1, 1):
            x = 2.80035 * side
            small_column(outer, x, 0.85, 9.14)
            outer.block(x - 0.68, x + 0.68, -1.30, -0.80, 0.85, 9.96, "Stone")
            for z, h in [(1.2, 0.19), (6.16, 0.22), (8.88, 0.18), (9.72, 0.23)]:
                outer.block(x - 0.75, x + 0.75, -1.4, -0.74, z, z + h, "Stone")
        for lo, hi, half, d, mat in [
            (9.99, 10.24, 3.55, 0.61, "Stone"),
            (10.24, 10.39, 3.68, 0.73, "Stone"),
            (10.39, 11.03, 3.55, 0.61, "Column"),
            (11.03, 11.22, 3.74, 0.81, "Stone"),
            (11.22, 11.44, 3.95, 0.99, "Stone"),
        ]:
            outer.block(-half, half, -1.06, d, lo, hi, mat)
        # Recessed marble tympanum and raking cornice.
        tri = [(-3.82, 11.41), (3.82, 11.41), (0, 13.34)]
        b.add(
            [outer.at(x, y, z) for y in (-1.28, 0.68) for x, z in tri],
            [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)],
            "Marble",
        )
        for side in (-1, 1):
            for dz, thick, d in [
                (-0.22, 0.13, 0.84),
                (0, 0.2, 1.02),
                (0.12, 0.07, 1.07),
            ]:
                lintel(
                    outer, 0, 13.34 + dz, side * 4, 11.32 + dz, thick, -1.3, d, "Stone"
                )
        for j in range(17):
            x = (j - 8) * 0.421
            outer.block(x - 0.106, x + 0.106, 0.56, 0.81, 10.91, 11.06, "Stone")
        # Forged balustrade in the opening, provisional pattern.
        wall.block(-2.04, 2.04, -0.48, -0.29, 1.95, 2.05, "Iron")
        wall.block(-2.04, 2.04, -0.48, -0.29, 1.03, 1.12, "Iron")
        for j in range(15):
            x = (j - 7) * 0.268
            wall.block(x - 0.035, x + 0.035, -0.44, -0.34, 0.83, 2, "Iron")
    for angle in (0, 90):
        v = frame(b, angle)
        v.block(-3.4, 3.4, -0.15, 0.15, 6.61, 7.15, "Iron")
        for z in [6.61, 7.09]:
            v.block(-3.4, 3.4, -0.26, 0.26, z, z + 0.07, "Iron")
        for j in range(-9, 10):
            x = 0.245 * j
            v.block(x - 0.018, x + 0.018, -0.19, 0.19, 6.66, 7.12, "Iron")
            for z in (6.75, 7.01):
                v.block(x - 0.04, x + 0.04, -0.209, 0.209, z, z + 0.065, "Iron")
    turn(
        w,
        [
            (11.19, 3.93),
            (11.56, 3.93),
            (11.79, 3.81),
            (12.47, 3.81),
            (12.56, 3.95),
            (12.66, 3.95),
            (12.83, 4.12),
            (13.02, 4.12),
        ],
        "Marble",
    )
    turn(w, [(13.02, 4.02), (13.14, 4.02), (13.29, 3.72)], "Gold")
    gilded_cap(w, 13.29, 3.72, 3.46, 12, cut=0.18, detail=14)
    turn(
        w,
        [
            (16.66, 0.92),
            (16.78, 0.92),
            (16.86, 0.75),
            (17.2, 0.67),
            (17.23, 0.75),
            (17.32, 0.75),
            (17.41, 0.63),
            (17.68, 0.44),
            (17.79, 0.24),
            (17.86, 0.22),
        ],
        "Gold",
        32,
    )
    return b


def bell():
    """Reference bell of diameter 1 m, pivot at the suspension point."""
    b = Batch()
    w = frame(b)
    # Interior and exterior follow the cast lips, hollow below the crown.
    profile = [
        (-0.30, 0.08),
        (-0.32, 0.19),
        (-0.36, 0.23),
        (-0.4, 0.24),
        (-0.59, 0.26),
        (-0.70, 0.29),
        (-0.78, 0.33),
        (-0.84, 0.38),
        (-0.895, 0.45),
        (-0.9, 0.49),
        (-0.87, 0.50),
        (-0.862, 0.48),
        (-0.824, 0.454),
        (-0.811, 0.465),
        (-0.785, 0.447),
        (-0.777, 0.43),
        (-0.743, 0.40),
        (-0.642, 0.352),
        (-0.54, 0.324),
        (-0.456, 0.316),
        (-0.44, 0.327),
        (-0.425, 0.318),
        (-0.40, 0.318),
        (-0.387, 0.328),
        (-0.376, 0.318),
        (-0.309, 0.309),
        (-0.268, 0.294),
        (-0.237, 0.262),
        (-0.224, 0.229),
        (-0.21, 0.135),
        (-0.181, 0.119),
        (-0.18, 0.075),
    ]
    turn(w, profile, "Bronze", 32)
    turn(
        w,
        [
            (-0.968, 0.031),
            (-0.927, 0.037),
            (-0.891, 0.068),
            (-0.833, 0.087),
            (-0.778, 0.073),
            (-0.731, 0.035),
            (-0.26, 0.022),
        ],
        "Iron",
        16,
    )
    for a in (0, 90):
        v = frame(b, a)
        ribbon(
            v,
            [
                tuple(
                    (r * cos(i * pi / 12), -0.19 + r * sin(i * pi / 12))
                    for r in (0.135, 0.205)
                )
                for i in range(13)
            ],
            -0.03,
            0.03,
            "Bronze",
        )
    return b


def build():
    from order import upper_column

    models = {
        "Drum": drum(),
        "DrumLight": drum_bay(),
        "AtticLight": drum_bay(True),
        "DrumOrder": upper_column(),
        "DomeRail": parapet(),
        "Cupola": crown(),
        "Campanile": campanile(),
        "Bell": bell(),
        "CrownCross": cross(),
    }
    poses = {name: [] for name in models}

    def add(name, x=0, y=0, z=0, a=0, s=1, h=None):
        poses[name].append((x, y, z, a, s, s, h if h is not None else s))

    def radial(name, r, z, count, offset=0, s=1, h=None):
        for i in range(count):
            a = 360 * i / count + offset
            add(name, -r * sin(radians(a)), r * cos(radians(a)), z, a, s, h)

    add("Drum")
    add("Cupola")
    add("CrownCross", z=95.43, a=90)
    radial("DrumLight", 13.92, 45, 12)
    radial("AtticLight", 14.15, 64.94, 24)
    radial("DrumOrder", 18.70, ORDER_BASE, 24, 7.5, 0.833, SHAFT_SCALE)
    radial("DomeRail", 18.70, 61.18, 24, 7.5)
    arshin = 0.7112
    for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        x, y = sx * 18, sy * 23.5
        add("Campanile", x, y, 35)
        add("CrownCross", x, y, 52.86, 90, 2.667 / 6.07)
        if (sx, sy) == (-1, 1):
            # Eight bells in the remaining campanile. Intermediate sizes approximate.
            for i, diam in enumerate(
                [2.9375, 1.87, 1.38, 1.08, 0.96, 0.84, 0.74, 0.65625]
            ):
                dx, dy = [
                    (-1.04, 0),
                    (1.05, 0),
                    (0, 1.40),
                    (0, -1.42),
                    (-2.28, 0),
                    (2.28, 0),
                    (0, 2.40),
                    (0, -2.36),
                ][i]
                add("Bell", x + dx, y + dy, 41.61, 0, arshin * diam)
        else:
            diam = {(-1, -1): 4 + 11 / 16, (1, -1): 4, (1, 1): 3 + 10.5 / 16}[sx, sy]
            add("Bell", x, y, 41.61, 0, arshin * diam)
    return models, poses
