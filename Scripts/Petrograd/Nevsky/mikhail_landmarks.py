"""Sector C silhouettes and orders. All dimensions in metres. See Mikhail_1917.md."""

from math import sin, cos, pi
from modules import Wall, Batch, STONE, GLASS, PLASTER, SLATE
from east_landmarks import axis, turned
from isaac_landmarks import oriented, order, cross
from palace_forms import rod


def scallop(w, x, y, z, r, depth=0.22):
    # Recessed semicircle with a double stone archivolt.
    for i in range(12):
        a, b = i * pi / 12, (i + 1) * pi / 12

        def at(t, s, d):
            return x + cos(t) * s, y + d, z + sin(t) * s

        w.plane([(x, y, z), at(a, r, 0), at(b, r, 0)], SLATE)
        for k, t in ((0.8, 0.06), (1, 0.11)):
            w.plane(
                [
                    at(a, r * k, depth),
                    at(a, r * (k + t), depth),
                    at(b, r * (k + t), depth),
                    at(b, r * k, depth),
                ],
                STONE,
            )
            w.plane(
                [
                    at(a, r * (k + t), depth),
                    at(a, r * (k + t), -0.05),
                    at(b, r * (k + t), -0.05),
                    at(b, r * (k + t), depth),
                ],
                PLASTER,
            )
    w.block(x - r * 1.14, x + r * 1.14, y - 0.21, y + depth + 0.05, z - 0.21, z + 0.05)


def onion(w, x, y, z, r, h, spiral=0):
    profile = [
        (0, 0.70),
        (0.07, 0.84),
        (0.2, 0.98),
        (0.33, 1),
        (0.48, 0.91),
        (0.61, 0.70),
        (0.77, 0.37),
        (0.88, 0.16),
        (1, 0.061),
    ]
    turned(w, x, y, [(z + t * h, s * r) for t, s in profile], PLASTER, 32)
    # Twisted ribs are geometric, no painted patterns or normal maps.
    for i in range(12):

        def at(t, s, k):
            a = pi * i / 6 + spiral * t + k
            return (x + cos(a) * s * r * 1.025, y + sin(a) * s * r * 1.025, z + t * h)

        for (t, s), (v, q) in zip(profile, profile[1:]):
            w.plane(
                [at(t, s, -0.048), at(t, s, 0.048), at(v, q, 0.048), at(v, q, -0.048)],
                SLATE if spiral else STONE,
            )
    cross(w, x, y, z + h, h * 0.32)


def tower(batch, x, y, z, r, h, count):
    w = axis(batch, x, y)
    turned(
        w,
        0,
        0,
        [
            (z, r * 1.18),
            (z + 0.55, r * 1.16),
            (z + 0.8, r),
            (z + h - 0.68, r),
            (z + h - 0.4, r * 1.1),
            (z + h, r * 1.1),
        ],
        STONE,
        24,
    )
    for i in range(count):
        q = oriented(batch, (x, y), 2 * pi * i / count - pi / 2)
        half = r * sin(pi / count) * 0.56
        q.block(-half, half, r - 0.25, r + 0.07, z + 1, z + h - 2, GLASS)
        scallop(q, 0, r + 0.11, z + h - 2, half, 0.08)
        q.column(half * 1.43, z + 0.6, z + h - 0.58, min(0.19, half * 0.36), r - 0.05)
    return w


def saviour():
    b = Batch()
    w = axis(b, 830, -512)
    w.block(-16, 15, -14.35, 14.35, -0.2, 25, PLASTER, True)
    w.block(-17, 16, -14.9, 14.9, 0, 2.1, SLATE, True)
    w.block(-17, 16, -14.75, 14.75, 24, 26, STONE)
    w.block(-15.9, 14.9, -14.1, 14.1, 26, 27, SLATE)
    for side in (-1, 1):
        q = oriented(b, (830, -512), 0 if side == 1 else pi)
        q.block(-8.1, 8.1, 13.7, 15.2, 1.8, 24.5, STONE, True)
        scallop(q, 0, 15.28, 24.35, 7.3, 0.52)
        for x in (-12, -8, -4, 0, 4, 8, 12):
            d = 15.23 if abs(x) <= 8 else 14.45
            for z, t in [(3.2, 9.3), (13, 20.8)]:
                q.block(x - 1.11, x + 1.11, d - 0.29, d + 0.09, z, t, GLASS)
                q.block(x - 0.06, x + 0.06, d, d + 0.17, z, t)
                scallop(q, x, d + 0.15, t, 1.16)
                for k in (-1, 1):
                    q.column(x + k * 1.36, z - 0.25, t + 0.07, 0.18, d + 0.08)
            for z in (2.5, 11, 11.6, 22.55):
                q.block(x - 2, x + 2, d - 0.35, d + 0.46, z, z + 0.26)
            if abs(x) > 8:
                scallop(q, x, d, 25.9, 2.42)
        for i in range(15):
            q.block(i * 2 - 14.4, i * 2 - 13.6, 14, 15.68, 11.8, 12.5, SLATE)
    # Three projecting eastern apses, each with a smaller head.
    for i in (-1, 0, 1):
        x, y = 844 if i else 847, -512 + i * 9.1
        radius = 5 if i else 6
        q = axis(b, x, y)
        top = 20 if i else 24
        q.ring(0, 0, 0, top, radius, radius, PLASTER, 24)
        q.block(-0.75, radius - 0.42, -radius * 0.8, radius * 0.8, 0, top, STONE, True, False)
        turned(q, 0, 0, [(top - 0.44, radius + 0.24), (top, radius + 0.37), (top + 2.6, 1.1)], SLATE)
        for j in range(-2, 3):
            f = oriented(b, (x, y), j * pi / 6 - pi / 2)
            f.block(-0.7, 0.7, radius - 0.22, radius + 0.07, 7, 15, GLASS)
            scallop(f, 0, radius + 0.08, 15, 0.88)
            f.column(1.11, 1.4, top - 0.4, 0.16, radius)
        tower(b, x, y, top + 1, 1.5, 5, 8)
        onion(q, 0, 0, top + 6, 1.96, 4.7)
    for i, (dx, dy) in enumerate([(-9, -9), (9, -9), (9, 9), (-9, 9)]):
        x, y = 830 + dx, -512 + dy
        q = tower(b, x, y, 26, 3.8, 11, 10)
        onion(q, 0, 0, 37, 5.08, 10.5, (-1 if i % 2 else 1) * 1.03)
    # Eight-sided tent, stepped kokoshniks and axial lantern.
    q = axis(b, 830, -512)
    turned(
        q,
        0,
        0,
        [(25, 11.7), (32, 11.7), (33, 11.97), (35, 10.8), (43, 10.8), (44, 11.25), (46, 10.2), (65, 3.05)],
        STONE,
        8,
    )
    for i in range(8):
        a = i * pi / 4
        r = oriented(b, (830, -512), a - 3 * pi / 8)
        for z, d, size in [(31, 11.1, 4.05), (43, 10.42, 3.94), (48, 8.93, 2.88)]:
            scallop(r, 0, d, z, size, 0.27)
        r.block(-1.38, 1.38, 9.8, 10.17, 36, 41, GLASS)
        scallop(r, 0, 10.21, 41, 1.6)
        rod(q, (10.19 * cos(a), 10.19 * sin(a), 46), (3.1 * cos(a), 3.1 * sin(a), 65), 0.23, PLASTER)
    tower(b, 830, -512, 63.7, 2.65, 6, 8)
    onion(q, 0, 0, 69.7, 3.74, (81 - 69.7) / 1.32, 1.4)
    # Canal-side belfry and twin entrance porches.
    q = axis(b, 810, -512)
    q.block(-7.3, 6.1, -8.5, 8.5, 0, 30, PLASTER, True)
    for i in range(4):
        r = oriented(b, (810, -512), i * pi / 2)
        for z in [2, 12, 22, 28.5]:
            r.block(-7.6, 7.6, 5.9, 8.84, z, z + 0.55)
        for x in (-4.65, 0, 4.65):
            r.block(x - 1.52, x + 1.52, 5.9, 8.62, 13, 20, SLATE)
            scallop(r, x, 8.64, 20, 1.64)
            scallop(r, x, 8.64, 28, 2.18)
    tower(b, 810, -512, 29, 6.85, 10, 12)
    tower(b, 810, -512, 39, 5.35, 10, 14)
    onion(q, 0, 0, 49, 6.23, 14 / 1.32)
    for side in (-1, 1):
        q = oriented(b, (810, -512 + side * 15), 0 if side == 1 else pi)
        q.block(-4.75, 4.75, -7, 4.7, 0, 10.5, STONE, True)
        q.block(-2.2, 2.2, 4.6, 4.84, 0, 5.8, GLASS)
        scallop(q, 0, 4.88, 5.8, 2.25)
        scallop(q, 0, 4.9, 10, 4.51)
        q.ring(0, 0, 10.4, 19, 6.1, 0.42, SLATE, 8)
        cross(q, 0, 0, 19, 2)
    return b


def palace(rings, roof):
    b = Batch()
    r = rings[0]
    for i, p in enumerate(r):
        q = Wall(b, p, r[(i + 1) % len(r)])
        L = q.length
        q.block(0, L, -0.62, -0.36, 0, 18.5, PLASTER, True)
        n = max(1, round(L / 4.55))
        if L < 3.2:
            q.block(0, L, -0.6, 0, 0, 18.5, PLASTER)
        else:
            for j in range(n):
                x = (j + 0.5) * L / n
                half = min(L / n * 0.31, 1.37)
                q.panel(j * L / n, x - half, 0, 18.5)
                q.panel(x + half, (j + 1) * L / n, 0, 18.5)
                q.panel(x - half, x + half, 0, 0.7)
                q.opening(x, half * 2, 0.7, 5.7, 7, arch=half)
                q.panel(x - half, x + half, 7, 8)
                q.opening(x, half * 1.75, 8, 14.5, 17.3)
                for side in [-1, 1]:
                    l = x + side * half * 0.93
                    q.block(l - half * 0.06, l + half * 0.06, -0.12, 0.03, 8, 17.4, PLASTER)
                q.panel(x - half, x + half, 17.3, 18.5)
                q.pediment(x, 14.94, half * 2.15, 0.66)
        for z in (1, 6.7, 16.9, 18.1):
            q.block(0, L, -0.25, 0.42, z, z + 0.38)
        q.cornice(18.5)
    roof(b, rings, 18.5, 3.7, False)
    for sign, n, width in [(1, 8, 31), (-1, 12, 49)]:
        q = oriented(b, (1053, -386 if sign == 1 else -446), 0 if sign == 1 else pi)
        q.block(-width / 2, width / 2, -0.4, 4.7, 0, 6.8, PLASTER, True, False)
        q.block(-width / 2, width / 2, -0.8, 4.9, 6.3, 7.1, STONE)
        step = (width - 2) / (n - 1)
        for i in range(n):
            x = (i - (n - 1) / 2) * step
            order(q, x, 3.67, 7, 10.35, 0.58)
            q.block(x - 0.82, x + 0.82, -0.6, 4.61, 0.12, 6.4, PLASTER)
            if i < n - 1:
                q.arcade_band(x + step / 2, step - 1.58, 0.22, 6.12, 1.17)
                for j in range(12):
                    a, c = pi * j / 12, pi * (j + 1) / 12
                    q.plane(
                        [
                            (x + step / 2 + (step / 2 - 0.78) * cos(t), d, 4.95 + 1.17 * sin(t))
                            for t, d in [(a, 0.04), (a, 4.6), (c, 4.6), (c, 0.04)]
                        ],
                        STONE,
                    )
                scallop(q, x + step / 2, 4.62, 4.95, step / 2 - 0.78)
        q.block(-width / 2 - 0.5, width / 2 + 0.5, -1, 5, 17.28, 19.5, STONE)
        if sign > 0:
            q.pediment(0, 19.5, width + 1, 5, 5)
            q.stairs(0, width + 1, 6, 0.13, 0.69)
            for side in (-1, 1):
                for i in range(6):
                    order(q, side * (16.2 + i * 3.77), -6.75, 7, 10.1, 0.51)
        else:
            q.block(-24, 24, -0.3, 4.62, 19.5, 21.4, PLASTER)
    return b


def pavilion():
    b = Batch()
    q = axis(b, 1085, -666)
    for x in [-9.2, 9.2]:
        q.block(x - 3.1, x + 3.1, -4, 2.7, 0.1, 6.35, PLASTER, True)
        q.block(x - 1.1, x + 1.1, 2.6, 2.8, 0.24, 4.8, GLASS)
        q.pediment(x, 6.4, 6.6, 1.33, 3)
    q.block(-12.5, 12.5, -4.5, 3, 6.03, 6.45, STONE)
    q.block(-12.5, 12.5, -5, 3, 0, 0.42, STONE, True)
    q.ring(0, 0, 0, 0.37, 8.36, 8.36, STONE, 32)
    q.ring(0, 0, 6.25, 7.1, 7.35, 7.35, PLASTER, 32)
    for i in range(8):
        a = pi * i / 7
        order(q, 6.54 * cos(a), 6.54 * sin(a), 0.34, 6, 0.32)
    q.stairs(0, 12, 3, 0.13, 0.55)
    return b


def sacristy():
    b = Batch()
    q = axis(b, 828.5, -607.4)
    q.block(-7.5, 7.5, -8, 8, 0, 7.7, PLASTER, True)
    for i in range(4):
        r = oriented(b, (828.5, -607.4), i * pi / 2)
        for x in (-4, 0, 4):
            r.block(x - 1.2, x + 1.2, 7.41, 8.08, 0.67, 4.5, SLATE)
            scallop(r, x, 8.12, 4.5, 1.3)
            scallop(r, x, 8.05, 7.47, 2.06)
    turned(q, 0, 0, [(7.6, 10.4), (12, 3.7), (13, 3.6)], SLATE, 8)
    onion(q, 0, 0, 13, 2.7, 5.8)
    return b
