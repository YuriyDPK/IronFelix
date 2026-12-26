"""Triumphal arch. Main face proportions from the published 2003 elevation."""

import math
from math import sin, cos, pi, tau
from mathutils import Vector
from kit import (
    Batch,
    Wall,
    models,
    place,
    cornice,
    meander,
    tube,
    S,
    P,
    I,
    Z,
    G,
    R,
)
import reliefs
import triumph


def pair(key, b):
    # Avoid negative instance scale and inverse-culling batches in Unreal.
    models[key + "R"] = b
    mirror = Batch()
    mirror.verts = [(-x, y, z) for x, y, z in b.verts]
    mirror.faces = [tuple(reversed(f)) for f in b.faces]
    mirror.slots = b.slots[:]
    models[key + "L"] = mirror


def decoration():
    models["Chariot"], models["Standard"] = triumph.build_parts()
    for key, fn in [("Genius", reliefs.glory), ("Sentinel", reliefs.guard)]:
        pair(key, fn())
    for key, fn in [
        ("Panoply", reliefs.panoply),
        ("Mask", reliefs.plaque),
        ("Frieze", reliefs.relief_band),
        ("Festoon", reliefs.trophy),
        ("Fasces", reliefs.fasces),
    ]:
        models[key] = fn()


def dial(w):
    # Two-faced projecting electric clock on Bolshaya Morskaya.
    for s in (-1, 1):
        for r, y, m in [
            (0.816, 0.12, I),
            (0.748, 0.144, "Bronze"),
            (0.689, 0.16, "Frame"),
        ]:
            w.plane(
                [
                    (r * cos(i * tau / 48), s * y, r * sin(i * tau / 48) + 6.52)
                    for i in range(-24 * s, 24 * s, s)
                ],
                m,
            )
        for i in range(60):
            a = i * tau / 60
            inner = 0.508 if not i % 5 else 0.617
            tube(
                w,
                [(t * cos(a), s * 0.17, 6.52 + t * sin(a)) for t in (inner, 0.66)],
                0.018 if not i % 5 else 0.008,
                I,
                5,
            )
        for a, l in [(0.63, 0.53), (3.1, 0.4)]:
            tube(
                w,
                [(0, 0.19 * s, 6.52), (l * cos(a), 0.19 * s, 6.52 + l * sin(a))],
                0.031,
                I,
            )
    tube(
        w,
        [
            (0.806 * cos(i * tau / 48), 0, 6.52 + 0.806 * sin(i * tau / 48))
            for i in range(49)
        ],
        0.133,
        I,
    )
    for z in [5.51, 7.53]:
        tube(
            w,
            [(-1.73, 0, z), (0, 0, z), (0, 0, 6.52 + 0.88 * (1 if z > 6 else -1))],
            0.055,
            I,
        )
        tube(
            w,
            [
                (
                    (-1.73, 0, z + 0.7 * cos(j * pi / 10))
                    if j == 0
                    else (-1.73 + j * 0.105, 0, z + 0.7 * (1 - j / 10) ** 2)
                )
                for j in range(11)
            ],
            0.033,
            I,
        )


def face(w, span, front=False, extra=0):
    center = w.length / 2
    radius = span / 2
    spring = 9.4
    lim = 13.87 if front else max(center, radius + 1.32)
    w = Wall(w.b, w.at(center, 0, 0)[:2], w.at(center + 1, 0, 0)[:2])

    def arc(a, r, y):
        return (-r * cos(a), y, spring + r * sin(a))

    for j in range(72):
        t, u = pi * j / 72, pi * (j + 1) / 72
        p, q = arc(t, radius, 0), arc(u, radius, 0)
        w.plane([p, (p[0], 0, 18.55), (q[0], 0, 18.55), q], P)
        for r, s, y, v, m in [
            (0, 0.105, 0.23, 0.23, S),
            (0.105, 0.18, 0.23, 0.14, R),
            (0.18, 0.35, 0.14, 0.121, S),
            (0.35, 0.39, 0.121, 0.198, R),
            (0.39, 0.46, 0.198, 0.21, R),
            (0.46, 0.51, 0.21, 0.062, S),
            (0.51, 0.606, 0.062, 0.105, S),
            (0.606, 0.655, 0.105, 0.153, R),
            (0.655, 0.69, 0.153, 0, S),
        ]:
            w.plane(
                [
                    arc(t, radius + r, y),
                    arc(t, radius + s, v),
                    arc(u, radius + s, v),
                    arc(u, radius + r, y),
                ],
                m,
            )
        w.plane(
            [
                arc(t, radius, 0),
                arc(u, radius, 0),
                arc(u, radius, 0.23),
                arc(t, radius, 0.23),
            ],
            S,
        )
    for side in (-1, 1):
        a, b = sorted([side * radius, side * lim])
        w.block(a, b, -0.72, 0, -0.2, 18.54, P, True)
        w.block(a, b, -0.12, 0.135, -0.18, 2.4, G)
        w.block(a, b, -0.1, 0.19, 2.38, 2.61, S)
        for i in range(12):
            z = 2.61 + i * 0.423
            l, r = sorted([side * radius, side * (radius + 0.85)])
            w.block(l, r, -0.12, 0.104, z, z + 0.391, P)
        meander(w, a, b)
        if front:
            u = 11.58 * side
            suffix = "R" if side == 1 else "L"
            for x in (10.08, 13.16):
                place("Corinthian", w, side * x, 0.422, 8.94)
            for z, t, hw, d, m in [
                (-0.23, 2.42, 1.31, 1.27, G),
                (2.42, 2.6, 1.38, 1.34, G),
                (2.59, 2.91, 1.183, 1.17, G),
                (2.9, 3.54, 1.11, 1.12, "Bronze"),
                (3.53, 3.65, 1.19, 1.2, I),
                (8.88, 9.12, 0.67, 0.91, G),
                (9.1, 9.84, 0.512, 0.788, "Bronze"),
                (9.84, 9.97, 0.63, 0.889, "Bronze"),
            ]:
                w.block(u - hw, u + hw, -0.13, d, z, t, m, z < 3.6)
            for side_lamp in (-1, 1):
                place(
                    "Sconce", w, u + side_lamp * 1.52, 0.022, 4.53, (0.74, 0.81, 0.77)
                )
            w.block(a, b, -0.07, 1.17, 8.699, 8.943, S)
            w.block(a, b, -0.08, 0.85, 8.56, 8.704, S)
            for i in range(-1, 2):
                tube(
                    w,
                    [
                        (
                            u + 0.612 * i + 0.182 * cos(k * tau / 24),
                            1.162,
                            3.246 + 0.172 * sin(k * tau / 24),
                        )
                        for k in range(25)
                    ],
                    0.042,
                    "Patina",
                )
            place("Panoply", w, u, 0.074, 3.59, (0.90, 1, 0.902))
            place("Sentinel" + suffix, w, u, 0.126, 9.98, (0.99, 0.98, 0.982))
            place("Mask", w, u, 0.028, 14.61, (0.885, 0.83, 0.913))
            place("Genius" + suffix, w, 0, 0.074, spring, (1, 0.89, 0.985))
        else:
            place("Mask", w, side * (radius - 0.96), 0.092, 14.83, (1.13, 0.97, 0.92))
    w.block(-lim, lim, -0.6, 0, 18.51, 21.02, P)
    cornice(w, -lim, lim, 0.14)
    n = round(lim / 1.53)
    for j in range(n):
        place(
            "Frieze",
            w,
            lim * (2 * (j + 0.5) / n - 1),
            0.19,
            19.17,
            (lim / n / 1.6, 1, 0.97),
        )
    w.block(-0.356, 0.356, 0, 0.325, 17.78, 18.56, S)
    for i in range(-3, 4):
        tube(
            w,
            [
                (i * 0.078, 0.359, 17.865),
                (i * 0.088, 0.451, 18.06),
                (i * 0.091, 0.37, 18.41),
            ],
            0.038,
            R,
            6,
        )
    if not front:
        return
    for hw, d, z, t, m in [
        (13.91, 0.56, 21.05, 21.31, S),
        (13.54, 0.21, 21.3, 22.26, P),
        (13.61, 0.3, 22.26, 22.44, S),
        (13.5, 0.092, 22.42, 24.02, P),
        (13.74, 0.34, 24.01, 24.16, S),
        (13.92, 0.56, 24.16, 24.35, S),
        (13.73, 0.416, 24.35, 24.47, Z),
        (13.44, -0.018, 24.46, 24.94, P),
        (8.95, -0.036, 24.94, 25.32, G),
        (8.95, 0.002, 25.32, 25.71, G),
        (9.04, 0.15, 25.71, 25.84, Z),
        (8.81, 0.056, 25.83, 26.35, G),
        (8.85, 0.149, 26.35, 26.48, Z),
    ]:
        w.block(-hw, hw, -10.51, d, z, t, m)
    w.block(-9.96, 9.96, 0.078, 0.152, 22.45, 23.77, I)
    for j in range(-5, 6):
        place("Festoon", w, j * 1.759, 0.151, 22.504, (1.759 / 2.7, 0.58, 0.506))
    place("Fasces", w, 5.5 * 1.759, 0.15, 22.504, (1.759 / 2.7, 0.58, 0.506))
    place("Chariot", w, 0, -0.165, 26.48)
    place("Standard", w, 0, -0.165, 26.48)


def barrel(b, a, c, coffers):
    # Loft the passage between plan sections, including the oblique exit.
    left, right = map(Vector, a)
    end_l, end_r = map(Vector, c)

    def coord(theta, d, drop=0):
        p, q = left.lerp(end_l, d), right.lerp(end_r, d)
        radius = (p - q).length / 2
        return (
            *p.lerp(q, 0.5 - 0.5 * cos(theta) * (1 - drop / radius)),
            9.4 + (radius - drop) * sin(theta),
        )

    n = 21
    for j in range(n * 4):
        t, u = pi * j / n / 4, pi * (j + 1) / n / 4
        for f, g, m in [
            (0, 0.026, S),
            (0.026, 0.201, "Patina"),
            (0.201, 0.799, P),
            (0.799, 0.974, "Patina"),
            (0.974, 1, S),
        ]:
            b.face([coord(t, f), coord(u, f), coord(u, g), coord(t, g)], m)
        for d in (0.02, 0.201, 0.799, 0.98):
            b.face(
                [
                    coord(t, d, 0.065),
                    coord(u, d, 0.065),
                    coord(u, d + 0.012, 0.065),
                    coord(t, d + 0.012, 0.065),
                ],
                S,
            )
    if coffers:
        # Embossed strips between the coffer field and the archivolts.
        for strip in (0.11, 0.89):
            for i in range(n):
                t = (i + 0.5) * pi / n

                def cast(x, y, z):
                    return coord(t + x * 0.064, strip + y * 0.056, 0.015 + z)

                for k in range(14):

                    def pt(j, r, h):
                        return cast(r * cos(tau * j / 14), r * sin(tau * j / 14), h)

                    for r, s, h, z in [
                        (1, 0.95, 0, 0.089),
                        (0.95, 0.83, 0.089, 0.092),
                        (0.83, 0.78, 0.092, 0.032),
                        (0.78, 0.32, 0.032, 0.09),
                        (0.32, 0.23, 0.09, 0.158),
                    ]:
                        b.face(
                            [
                                pt(k, r, h),
                                pt(k + 1, r, h),
                                pt(k + 1, s, z),
                                pt(k, s, z),
                            ],
                            "Bronze",
                        )
                    b.face(
                        [pt(k, 0.23, 0.158), pt(k + 1, 0.23, 0.158), cast(0, 0, 0.215)],
                        "Patina",
                    )
                for sign in (-1, 1):
                    for j in range(4):
                        x = (j - 1.5) * 0.49
                        y = sign * (1.17 - 0.22 * abs(x))
                        points = [
                            cast(x - 0.36, y, 0),
                            cast(x, y - 0.22, 0.049),
                            cast(x + 0.36, y, 0),
                            cast(x, y + 0.22, 0.049),
                        ]
                        for h in range(4):
                            b.face(
                                [points[h - 1], points[h], cast(x, y, 0.132)], "Patina"
                            )
        for i in range(n):
            for j in range(3):
                t = (i + 0.5) * pi / n
                k = 0.307 + j * 0.193
                for d0, d1, m in [
                    (0, 0.028, S),
                    (0.028, 0.057, R),
                    (0.057, 0.071, S),
                    (0.071, 0.088, "Patina"),
                ]:

                    def ring(d):
                        f = 0.065 - 0.30 * d
                        g = 0.081 - 0.32 * d
                        return [
                            coord(t + sx * f, k + sy * g, d + 0.019)
                            for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                        ]

                    r, s = ring(d0), ring(d1)
                    for h in range(4):
                        b.face([r[h - 1], r[h], s[h], s[h - 1]], m)
                b.face(ring(0.088), "Patina")
                for petal in range(10):

                    def pt(offset, length, depth):
                        angle = tau * petal / 10 + offset
                        return coord(
                            t + length * 0.036 * cos(angle),
                            k + 0.036 * length * sin(angle),
                            depth,
                        )

                    p, q = pt(0, 0, 0.17), pt(0, 1.13, 0.12)
                    m = pt(0, 0.57, 0.204)
                    sides = [p, pt(-0.34, 0.73, 0.11), q, pt(0.34, 0.73, 0.11)]
                    for h in range(4):
                        b.face([sides[h - 1], sides[h], m], "Bronze")
    for side in (0, 1):
        p, q = (c[side], a[side]) if side == 1 else (a[side], c[side])
        w = Wall(b, p, q)
        w.block(0, w.length, -1.06, 0, -0.21, 21.04, P, True)
        w.block(0, w.length, -0.09, 0.103, -0.24, 2.47, G)
        for j in range(12):
            w.block(0, w.length, -0.12, 0.076, 2.59 + j * 0.423, 2.98 + j * 0.423, P)
        meander(w, 0, w.length)
        for z in (0.6, 1.2, 1.8):
            w.block(0, w.length, -0.01, 0.115, z - 0.012, z + 0.012, I)
        for i in range(1, 7):
            x = w.length * i / 7
            w.block(x - 0.009, x + 0.009, 0.071, 0.122, 0, 2.455, I)
        for x in (1.35, w.length - 1.35):
            place("Sconce", w, x, 0.087, 4.31)
    # Continuous safe overhead hull, leaving the full road beneath.
    h = [(*p, z) for z in (18.36, 20.98) for p in (c[0], c[1], a[1], a[0])]
    b.hulls.append(h)
    b.face(h[4:], Z)


def make(d):
    decoration()
    b = Batch()
    r = d["PArch"][0]
    axis = Wall(b, r[1], r[3])
    mid = axis.length / 2
    w = Wall(b, axis.at(mid, 0, 0)[:2], axis.at(mid + 1, 0, 0)[:2])

    def span(x, y, width):
        return [w.at(x + s * width / 2, y, 0)[:2] for s in (-1, 1)]

    f, g = span(0, 1.17, 17), span(-0.35, -10.1, 17)
    face(Wall(b, *f), 17, True)
    face(Wall(b, *g[::-1]), 17)
    barrel(b, f, g, True)
    for s in (-1, 1):
        l, h = sorted([s * 8.59, s * 13.85])
        w.block(l, h, -0.7, 0.64, -0.22, 21.06, P, True)
        l, h = sorted([s * 9.12, s * 11.06])
        w.block(l, h, -9.6, 0, -0.17, 20.99, P, True)
    rear = d["Rear"][0]
    a, c, e = [rear[7], rear[0]], [rear[6], rear[1]], [rear[4], rear[2]]

    # Preserve the measured bend, widening the masonry inward by the jamb depth.
    def inset(line, d):
        v = (Vector(line[1]) - Vector(line[0])).normalized() * d
        return [tuple(Vector(line[0]) + v), tuple(Vector(line[1]) - v)]

    a, c, e = inset(a, 0.67), inset(c, 0.67), inset(e, 1.43)
    face(Wall(b, *a), math.dist(*a))
    face(Wall(b, *e[::-1]), math.dist(*e))
    barrel(b, a, c, True)
    barrel(b, c, e, False)
    dial(Wall(b, w.at(-6.43, -32.28, 0)[:2], w.at(-5.43, -32.28, 0)[:2]))
    return b
