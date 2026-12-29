"""Only the garden perimeter, sacristy and removable dry test floor."""

from layout import local, survey
from stone import *
from church import door


def garden():
    begin("Winkler")
    # 3.74 x 4 m exposed wrought panel between masonry piers, pitch includes sockets.
    block(0, 0, 0, 4.78, 0.52, 0.49, G)
    block(0, 0, 0.49, 4.78, 0.58, 0.13, M)
    hull(0, 0, 2.29, 4.78, 0.41, 4.58)
    for z in [0.66, 0.89, 3.98, 4.52]:
        box(0, 0, z, 4.0, 0.102, 0.107, I)
    for i in range(-7, 8):
        x = i * 0.249
        rod((x, 0, 0.66), (x, 0, 4.48), 0.032, I, 5)
        rod((x, 0, 4.48), (x, 0, 4.75 + 0.19 * cos(i * 0.9)), 0.08, I, 5, 0.009)
        globe(x, 0, 0.89, 0.071, T, 6)
    for s in S:
        for i in range(3):
            x = s * (0.38 + 0.556 * i)
            z = 2.27 + 0.32 * cos(i * 2)
            for k in S:
                pipe(
                    [
                        (
                            x + s * k * (0.26 + 0.26 * cos(a)),
                            0.044,
                            z + 0.54 * sin(a) + k * 0.57,
                        )
                        for a in [tau * j / 10 for j in range(11)]
                    ],
                    0.033,
                    I,
                    4,
                )
            rod((x, 0.035, z - 0.46), (x, 0.042, z + 0.46), 0.065, T, 6, 0.01)
        pipe(
            [
                (s * 0.14, -0.066, 1.04),
                (s * 0.9, -0.08, 1.45),
                (s * 1.5, -0.05, 2.32),
                (s * 1.68, -0.06, 3.22),
                (s * 1.22, -0.06, 3.93),
                (0, -0.06, 4.32),
            ],
            0.055,
            I,
            6,
        )
    rosette(0, -0.11, 2.49, 0.33)
    begin("Pier")
    spin(
        0,
        0,
        [
            (0, 0.62),
            (0.56, 0.62),
            (0.74, 0.53),
            (1, 0.51),
            (1.2, 0.46),
            (4.34, 0.46),
            (4.51, 0.59),
            (4.72, 0.59),
        ],
        B,
        16,
    )
    for z, r, h in [
        (0, 0.64, 0.59),
        (0.69, 0.57, 0.23),
        (1.17, 0.493, 0.16),
        (3.96, 0.49, 0.15),
        (4.43, 0.57, 0.23),
        (4.69, 0.64, 0.22),
    ]:
        band(z, r, h, G if z == 0 else M, 16)
    for i in range(4):
        band(1.7 + 0.51 * i, 0.479, 0.13, R, 16)
    spin(0, 0, [(4.89, 0.63), (5.07, 0.59), (5.36, 0.32), (5.55, 0.18)], M, 16)
    globe(0, 0, 5.55, 0.16, G)
    hull(0, 0, 2.57, 1.1, 1.1, 5.14, 12)
    begin("LanternGroup")
    for s in [-1, 0, 1]:
        k = 6.9 - 0.51 * abs(s)
        pipe(
            [(0, 0, 5.34), (0, 0, 5.72), (0.67 * s, 0, k - 0.31), (0.67 * s, 0, k)],
            0.074,
            T,
            6,
        )
        spin(0.67 * s, 0, [(k - 0.25, 0.25), (k, 0.32), (k + 0.36, 0.26)], M, 8)
        spin(0.67 * s, 0, [(k + 0.36, 0.4), (k + 0.6, 0.08)], T, 8)
        globe(0.67 * s, 0, k + 0.63, 0.087, D)
    begin("GateLeaf")
    for x in [-0.94, 0.94]:
        box(x, 0, 2.38, 0.115, 0.14, 4.59, T)
    for j in range(-4, 5):
        box(0.21 * j, 0, 2.34, 0.069, 0.083, 4.28, I)
    for z in [0.24, 1.04, 3.75, 4.46]:
        box(0, 0, z, 1.94, 0.13, 0.14, I)
    arch(0, 0, 4.43, 0.88, 0.53, 0.112, 0.16, T, 0.16)
    rosette(0, -0.1, 2.35, 0.61)
    hull(0, 0, 2.32, 1.95, 0.16, 4.56)
    points = list(map(local, survey["C03"]))

    def place(k, x, y, a, zone, sx=1):
        at(k, x, y, 0, a, zone, sx)

    # MP17 owns the inside of the garden. Historical reach v21..51 and two returns.
    for i, (p, q) in enumerate(zip(points, points[1:]), 19):
        zone = "Garden" if 21 <= i < 51 else "ReturnFence"
        a = atan2(q[1] - p[1], q[0] - p[0])
        distance = dist(p, q)

        def pt(t):
            return (p[0] + t * cos(a), p[1] + t * sin(a))

        if i == 33:
            pos = [0, (distance - 4.81) / 2, (distance + 4.81) / 2, distance]
        elif i == 41:
            pos = [0, distance - 2.58]
        elif i == 42:
            pos = [2.58, distance]
        else:
            n = max(1, round(distance / 4.78))
            pos = [j * distance / n for j in range(n + 1)]
        for j, (u, v) in enumerate(zip(pos, pos[1:])):
            place("Pier", *pt(u), a, zone)
            if i == 33 and j == 1:
                for t, s in [(u, 1), (v, -1)]:
                    place("GateLeaf", *pt(t + 0.54 * s), a + s * pi / 2, zone)
            else:
                place("Winkler", *pt((u + v) / 2), a, zone, (v - u) / 4.78)
        if i in (41, 51):
            place("Pier", *pt(pos[-1]), a, zone)
        if i in (41, 42):
            s = 1 if i == 41 else -1
            r = pos[-1] if i == 41 else pos[0]
            place("LanternGroup", *pt(r), a, zone)
            place("GateLeaf", *pt(r + s * 0.63), a + s * pi / 2, zone)


def supports():
    begin("Court")
    # Deliberately separate from CEast, CCourt and water. Never included in handoff transforms.
    for x, y, w, d in [(18, 69, 79.8, 182), (18, -50, 79.8, 56), (-25.5, 0, 7.2, 44)]:
        block(x, y, -0.35, w, d, 0.35, "Flags", True)
    at("Court", zone="Test")


def sacristy():
    begin("Iveron")
    at("Iveron", *local((828.5, -607.4)), zone="C06")
    block(0, 0, 0, 16.22, 16.24, 4.52, B, True)
    block(0, 0, 0, 16.42, 16.42, 1.04, G)
    block(0, 0, 4.36, 16.76, 16.76, 0.42, M)
    spin(0, 0, [(4.72, 12.12), (6.37, 7.56)], T, 4, phase=pi / 4)
    for i in range(4):
        with radial(i, 4, 8.17):
            tooth(0, -0.17, 4.24, 16.43, 43, 0.32)
            for x in [-5.21, 0, 5.21]:
                if i == 3 and x == 0:
                    door(0, -0.11, 0.16, 1.21, 2.38)
                else:
                    fan(x, -0.1, 2.91, 0.81, 0.79, W, sill=1.94)
                    arch(x, -0.09, 2.91, 0.84, 0.83, 0.21, 0.33, G)
                    for k in range(-2, 3):
                        box(x + 0.28 * k, -0.17, 1.96, 0.044, 0.08, 1.93, I)
    band(5.9, 5.12, 5.98, B, 8, pi / 8)
    for i in range(8):
        with radial(i, 8, 4.78, 6.21):
            fan(0, -0.04, 3.54, 0.71, 1.1, W, sill=2.63)
            arch(0, -0.1, 3.54, 0.76, 1.12, 0.34, 0.31, B)
            arch(0, -0.12, 3, 1.65, 2.26, 0.31, 0.52, M)
            shaft(-1.95, -0.03, 0.12, 2.94, 0.27, G)
            fan(0, 0, 5.24, 1.99, 2.36, B, 12, 1)
            arch(0, -0.05, 5.21, 1.97, 2.39, 0.31, 0.53, M, 1, 6)
    spin(0, 0, [(11.51, 5.59), (13.09, 5.45), (15.46, 0.16)], T, 8, phase=pi / 8)
    for a in range(8):
        with radial(a, 8, 5.45, 13, off=0.5):
            rod((0, 0, 0), (0, 5.41, 2.45), 0.048, I)
    globe(0, 0, 15.54, 0.18, D)
    pipe(
        [
            (0.64 * cos(i * pi / 12), 0, 16.32 + 0.67 * sin(i * pi / 12))
            for i in range(25)
        ],
        0.042,
        D,
    )
    rod((0, 0, 15.45), (0, 0, 17), 0.042, D)
    for s in S:
        rod((0.47 * s, 0, 15.93), (-0.47 * s, 0, 16.74), 0.036, D)
    pipe(
        [
            (0, 0, 16.98),
            (0.22, 0, 16.94),
            (0.28, 0, 16.74),
            (0.22, 0, 16.55),
            (0, 0, 16.51),
        ],
        0.032,
        D,
    )
