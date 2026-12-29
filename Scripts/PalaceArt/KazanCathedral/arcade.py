"""Two concentric galleries. Open end passages and contiguous granite walking decks."""

from math import sin, cos, pi, atan2, asin, degrees
from kit import place, module, turned, corinthian, G, S, P, O, Z
from modules import BOX
from cathedral import part, frame, BASE, HEAD

C = 4.2
CY = 72


def point(s, r, t):
    a = asin((14 - C) / r) * (1 - t) + pi * 0.5 * t
    return (s * (C + r * sin(a)), CY - r * cos(a))


def ribbon(w, s, r0, r1, z, h, m, collision=False):
    for j in range(32):
        q = [
            point(s, r, t / 32) for r, t in ((r0, j), (r1, j), (r1, j + 1), (r0, j + 1))
        ]
        if (q[1][0] - q[0][0]) * (q[3][1] - q[0][1]) < (q[3][0] - q[0][0]) * (
            q[1][1] - q[0][1]
        ):
            q.reverse()
        pts = [(*p, v) for v in (z, h) for p in q]
        w.b.add(pts, BOX, m)
        if collision:
            w.b.hulls.append(pts)


def fittings():
    w = module("Coffer")
    for r, z, d, m in [
        (0.995, -0.12, 0.01, S),
        (0.87, -0.16, -0.075, O),
        (0.8, -0.109, -0.01, P),
    ]:
        for i in range(4):
            u = frame(w.b, 0, 0, i * pi / 2)
            u.block(-r, r, r - 0.087, r, z, d, m)
    for i in range(8):
        t = frame(w.b, 0, 0, i * pi / 4)
        t.ring(0.19, 0, -0.091, 0.02, 0.094, 0.073, S, 6)
    w.ring(0, 0, -0.14, 0.01, 0.134, 0.18, S, 12)
    w = module("Baluster")
    turned(
        w,
        0,
        0,
        [
            (0, 0.13),
            (0.092, 0.13),
            (0.13, 0.095),
            (0.21, 0.105),
            (0.4, 0.155),
            (0.52, 0.158),
            (0.58, 0.13),
            (0.8, 0.061),
            (0.91, 0.068),
            (0.99, 0.1),
            (1.05, 0.094),
            (1.11, 0.145),
            (1.18, 0.145),
        ],
        O,
        12,
    )


def col(w, s, x, y, rot=0):
    place("Corinthian", w, s * x, y, BASE, rot=s * rot)


def gate(w, s):
    x = s * 48.92
    for px in (s * 42.1, s * 55.55):
        # the opening is open across the full depth
        for py in (53.5, 76.94):
            if abs(px) < 44 and py < 60:
                continue
            for a, b, r, d, m in [
                (-0.12, 1.22, 1.44, 1.8, G),
                (1.22, 1.7, 1.4, 1.68, O),
                (1.7, 13.43, 1.19, 1.47, P),
                (13.43, 13.88, 1.29, 1.59, S),
                (13.88, HEAD, 1.46, 1.81, O),
            ]:
                w.block(px - r, px + r, py - d, py + d, a, b, m, True)
            for i in range(-4, 5):
                w.block(
                    px + i * 0.25 - 0.041,
                    px + i * 0.25 + 0.041,
                    py + 1.463,
                    py + 1.49,
                    2,
                    13.4,
                    "Watermark",
                )
    # three pairs on the outer gallery of each terminal
    for y in [57.87, 64.9, 71.96]:
        for px in (54.11, 56.35):
            col(w, s, px, y)
    w.block(
        x + s * 6.28 - 2.27, x + s * 6.28 + 2.27, 51.25, 79, -0.08, BASE, "Step", True
    )
    w.block(s * 42.17 - 2.46, s * 42.17 + 2.46, 71.985, 79, -0.08, BASE, "Step", True)
    for px in (s * 42.17, s * 55.22):
        for j in range(7):
            z = BASE - 0.15 * (j + 1)
            w.block(
                px - 2.44,
                px + 2.44,
                79 + j * 0.36,
                79 + (j + 1) * 0.36,
                -0.09,
                z,
                "Step",
                True,
            )
    # entablature, two-faced attic and sculpture
    for a, b, d, m in [
        (HEAD, 14.93, -0.33, O),
        (14.93, 15.25, -0.17, S),
        (15.25, 15.47, 0, O),
        (15.47, 16.54, -0.22, P),
        (16.54, 16.89, 0.08, S),
        (16.89, 17.33, 0.33, O),
        (17.33, 17.57, 0.48, S),
        (17.57, 17.64, 0.52, "Frost"),
        (17.64, 18.3, 0.04, O),
        (18.3, 20.18, -0.21, P),
        (20.18, 20.47, 0.06, S),
        (20.47, 20.65, 0.3, O),
        (20.65, 20.75, 0.34, Z),
    ]:
        w.block(x - 8.28 - d, x + 8.28 + d, 51.42 - d, 79 + d, a, b, m)
    for face in (-1, 1):
        u = frame(w.b, x, 78.79 if face == 1 else 51.63, 0 if face == 1 else pi)
        for sign in (-1, 1):
            u.block(7.67 * sign - 0.15, 7.67 * sign + 0.15, 0, 0.2, 18.27, 20.17, O)
        u.block(-7.49, 7.49, 0, 0.045, 18.49, 19.91, "Watermark")
        place("Moses" + str(s + 1 + (1 - face) // 2), u, 0, 0.04, 18.49)
        if face == 1:
            place("Frieze" + ("Water" if s < 0 else "Serpent"), u, 0, 0, 16.02)
        for i in range(-14, 15):
            u.block(0.545 * i - 0.126, 0.545 * i + 0.126, -0.08, 0.26, 16.4, 16.71, S)
    for i in range(7):
        for j in range(12):
            place("Coffer", w, x + (i - 3) * 2.21, 52.74 + j * 2.18, HEAD)


def make():
    corinthian()
    fittings()
    w = part("ShellArcade")
    for s in (-1, 1):
        # two long ranks and two short ranks with a wider central aisle
        for r, count, end in [
            (36.43, 11, 1.57),
            (39.04, 11, 1.57),
            (48.67, 7, 1.064),
            (51.27, 7, 1.064),
        ]:
            for j in range(count):
                a = asin((16.82 - C) / r) + (end - asin((16.82 - C) / r)) * j / (
                    count - 1
                )
                col(w, s, C + r * sin(a), CY - r * cos(a), degrees(a))

        # deck going to the opening, kept clear across the axis of the cross passage
        def strip(a, b, z, t, m, coll=False):
            ribbon(w, s, a, b, z, t, m, coll)

        # Monotone slices keep each UCX a convex prism up to the lateral stair.
        for lo, hi, count, limit in [
            (14, 39.24, 52, 72),
            (39.24, 44.58, 4, 72),
            (44.58, 51.47, 6, 49.34),
        ]:
            for j in range(count):
                q = []
                for k in (j, j + 1):
                    x = lo + (hi - lo) * k / count
                    a = CY - (52.66**2 - (x - C) ** 2) ** 0.5
                    b = limit - (max(0, 35.04**2 - (x - C) ** 2)) ** 0.5
                    q.extend([(s * x, a), (s * x, b)])
                q = [q[k] for k in (0, 2, 3, 1)][::s]
                pts = [(*p, z) for z in (-0.18, BASE) for p in q]
                w.b.add(pts, BOX, "Step")
                w.b.hulls.append(pts)
        for j in range(7):
            w.block(
                s * (44.77 + j * 0.38) - 0.19,
                s * (44.77 + j * 0.38) + 0.19,
                53.42,
                59.42,
                -0.1,
                1.05 - 0.15 * j,
                "Step",
                True,
            )
            w.block(
                48.025 * s - 3.445,
                48.025 * s + 3.445,
                49.34 + j * 0.38,
                49.34 + (j + 1) * 0.38,
                -0.1,
                1.05 - 0.15 * j,
                "Step",
                True,
            )
            strip(
                35.04 - 0.364 * (j + 1),
                35.04 - 0.364 * j,
                -0.12,
                1.05 - 0.15 * j,
                "Step",
                True,
            )
            strip(
                35.04 - 0.364 * (j + 1),
                35.04 - 0.364 * j - 0.26,
                0.97 - 0.15 * j,
                1.035 - 0.15 * j,
                G,
            )
        for a, b, k, m in [
            (HEAD, 14.78, 0, O),
            (14.78, 15.01, 0.07, S),
            (15.01, 15.25, 0.25, O),
            (15.25, 15.44, 0.38, S),
            (15.44, 16.56, 0.25, P),
            (16.56, 16.8, 0.46, S),
            (16.8, 17.19, 0.68, O),
            (17.19, 17.51, 0.85, S),
            (17.51, 17.58, 0.86, "Frost"),
            (17.58, 17.69, 0.13, Z),
        ]:
            strip(35.25 - k, 52.42 + k, a, b, m)
        for r in (35.55, 51.98):
            for a, b, h, m in [
                (17.69, 18.21, 0.46, P),
                (18.21, 18.38, 0.51, S),
                (19.56, 19.84, 0.49, O),
                (19.84, 19.92, 0.52, "Frost"),
            ]:
                strip(r - h, r + h, a, b, m)
            for j in range(88):
                x, y = point(s, r, j / 88)
                if j % 11 == 0:
                    v = frame(w.b, x, y, atan2(s * (abs(x) - C), CY - y))
                    v.block(-0.54, 0.54, -0.47, 0.47, 18.38, 19.57, P)
                else:
                    place("Baluster", w, x, y, 18.38)
            for j in range(96):
                x, y = point(s, r + (-0.61 if r < 40 else 0.61), j / 96)
                v = frame(w.b, x, y, atan2(s * (abs(x) - C), CY - y))
                v.block(-0.13, 0.13, -0.39, 0.39, 16.44, 16.82, S)
        for i in range(7):
            r = 36.65 + i * 2.36
            for j in range(24):
                x, y = point(s, r, (j + 0.5) / 24)
                place(
                    "Coffer", w, x, y, HEAD, rot=s * degrees(atan2(abs(x) - C, CY - y))
                )
        gate(w, s)
