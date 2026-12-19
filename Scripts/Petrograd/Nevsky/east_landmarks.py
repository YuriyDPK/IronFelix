"""Street-scale forms. All lengths are in the common survey plane, in metres."""

from math import sin, cos, pi, atan2, degrees
from modules import Wall, Batch, PLASTER, SLATE, GLASS, STONE, BOX
from architecture import structure


def axis(batch, x, y):
    return Wall(batch, (x, y), (x + 1, y))


def turned(w, x, y, profile, mat, n=24):
    for (z, r), (top, s) in zip(profile, profile[1:]):
        w.ring(x, y, z, top, max(0.012, r), max(0.012, s), mat, n)


def crown(b, x, y, z, r, h, cross=True):
    w = axis(b, x, y)
    turned(
        w,
        0,
        0,
        [
            (z, r),
            (z + 0.18 * h, 0.99 * r),
            (z + 0.42 * h, 0.88 * r),
            (z + 0.69 * h, 0.66 * r),
            (z + 0.87 * h, 0.4 * r),
            (z + h, 0.12 * r),
        ],
        SLATE,
        32,
    )
    for i in range(16):
        a = i * pi / 8
        rib = Wall(b, (x, y), (x + cos(a), y + sin(a)))
        for (u, p), (v, q) in zip(
            [(0, 1), (0.18, 0.99), (0.42, 0.88), (0.69, 0.66), (0.87, 0.4)],
            [(0.18, 0.99), (0.42, 0.88), (0.69, 0.66), (0.87, 0.4), (1, 0.12)],
        ):
            rib.b.add(
                [
                    rib.at(rad * r + e, t, z + f * h)
                    for f, rad in [(u, p), (v, q)]
                    for e, t in [(-0.03, -0.065), (0.1, -0.065), (0.1, 0.065), (-0.03, 0.065)]
                ],
                BOX,
                STONE,
            )
    if cross:
        turned(w, 0, 0, [(z + h, r * 0.13), (z + 1.11 * h, r * 0.085), (z + 1.16 * h, r * 0.04)], STONE)
        w.block(-0.115, 0.115, -0.115, 0.115, z + 1.16 * h, z + 1.34 * h, SLATE)
        w.block(-0.07 * h, 0.07 * h, -0.11, 0.11, z + 1.26 * h, z + 1.26 * h + 0.19, SLATE)


def drum(b, x, y, z, r, h, n):
    w = axis(b, x, y)
    w.ring(0, 0, z, z + h, r, r, PLASTER, n * 2)
    for i in range(n):
        a = 2 * pi * i / n
        pos = (x + (r + 0.035) * cos(a), y + (r + 0.035) * sin(a))
        s = Wall(b, pos, (pos[0] + sin(a), pos[1] - cos(a)))
        width = pi * r / n
        s.panel(-width * 0.54, width * 0.54, h * 0.18 + z, h * 0.83 + z, 0.015, GLASS)
        s.block(-0.04, 0.04, 0, 0.15, h * 0.18 + z, h * 0.83 + z)
        s.column(-width, h * 0.12 + z, h * 0.91 + z, min(0.38, width * 0.23), -0.03)
    for top in [z, z + h * 0.90, z + h]:
        w.ring(0, 0, top, top + 0.38, r + 0.46, r + 0.52, STONE, 32)


def portico(w, center, width, z, h, count, depth=2):
    a = center - width / 2
    for j in range(count):
        x = a + j * width / (count - 1)
        w.column(x, z, z + h, min(0.92, width / (count * 4.8)), depth)
    w.block(a - 1, a + width + 1, -0.1, depth + 1, z + h, z + h + 1.5)
    w.pediment(center, z + h + 1.45, width + 2.6, width * 0.18, depth + 1.15)


def enrich(k, cfg, rings, roof):
    b = structure(k, cfg, rings, roof)
    a, d = [rings[0][i] for i in cfg["front"]]
    w = Wall(b, a, d)
    mid = w.length * 0.5
    h = sum(cfg["storeys"]) + 0.12
    if k == "E17":
        for s in [w, Wall(b, rings[0][0], rings[0][1])]:
            for u in (0.12, 0.5, 0.88):
                for i in [-1, 1]:
                    for off in (2.9, 4.0):
                        s.column(s.length * u + i * off, 4.45, h - 0.7, 0.47, 0.29)
                s.pediment(s.length * u, h, 10.0, 1.7)
    if k == "E23":
        w.balcony(mid, 8.45, w.length * 0.94, 0.95)
    if k in ("E20", "E30", "E44", "EArmenian", "EPeter", "ECatholic", "E48"):
        width = {
            "E20": 16,
            "E30": 21,
            "E44": 19,
            "EArmenian": 14,
            "EPeter": 17,
            "ECatholic": 13,
            "E48": 15,
        }[k]
        portico(w, mid, width, 4.25, h - 5.0, 4 if width < 18 else 6, 0.55)
    if k in ("E20", "EArmenian", "ECatholic", "E36"):
        x, y = w.at(
            mid if k != "E36" else w.length - 4,
            -{"E20": 11, "EArmenian": 8, "ECatholic": 36, "E36": 4}[k],
            0,
        )[:2]
        r = {"E20": 8, "EArmenian": 5.2, "ECatholic": 8, "E36": 3.75}[k]
        drum(b, x, y, h, r, 5, 12)
        crown(b, x, y, h + 5.4, r + 0.5, r, k in ("EArmenian", "ECatholic"))
    if k == "EPeter":
        for p in (3, w.length - 3):
            w.block(p - 2.85, p + 2.85, -5.7, 0.1, h, h + 10, PLASTER)
            for s in (-1, 1):
                w.panel(p + s * 0.95 - 0.48, p + s * 0.95 + 0.48, h + 2, h + 8, 0.12, GLASS)
            w.block(p - 3.1, p + 3.1, -6, 0.36, h + 9.75, h + 10.3)
    if k == "E33":
        for level, z in enumerate([h, 25, 30, 36]):
            cap = [25, 30, 36, 39][level]
            t = axis(b, 1008, 57.8)
            t.ring(0, 0, z, cap, 5 - level * 0.35, 4.85 - level * 0.35, PLASTER, 6)
            t.ring(0, 0, cap - 0.32, cap, 5.25 - level * 0.35, 5.35 - level * 0.35, STONE, 6)
            if level < 3:
                for j in range(6):
                    a = j * pi / 3
                    p = (1008 + 4.4 * cos(a), 57.8 + 4.4 * sin(a))
                    s = Wall(b, p, (p[0] + sin(a), p[1] - cos(a)))
                    if level == 2:
                        s.b.add(
                            [
                                s.at(1.38 * cos(q * pi / 12), 0.11, 33 + 1.38 * sin(q * pi / 12))
                                for q in range(24)
                            ],
                            [tuple(reversed(range(24)))],
                            GLASS,
                        )
                        for q in range(12):
                            s.block(
                                1.12 * cos(q * pi / 6) - 0.07,
                                1.12 * cos(q * pi / 6) + 0.07,
                                0.11,
                                0.14,
                                32.89 + 1.12 * sin(q * pi / 6),
                                33.11 + 1.12 * sin(q * pi / 6),
                            )
                        s.block(0, 0.84, 0.12, 0.17, 33, 33.11)
                        s.block(-0.05, 0.05, 0.12, 0.17, 32.97, 34)
                    else:
                        s.panel(-0.75, 0.75, z + 0.62, cap - 0.7, 0, GLASS)
        turned(t, 0, 0, [(39, 4.4), (42, 0.82), (46, 0.45), (48, 0.07)], SLATE, 6)
    return b


def singer(cfg, rings, roof):
    b = structure("E28", cfg, rings, roof)
    h = sum(cfg["storeys"]) + 0.12
    for a, d, n in ((2, 5, 7), (9, 11, 11)):
        w = Wall(b, rings[0][a], rings[0][d])
        for i in range(n):
            x = (i + 0.5) * w.length / n
            w.block(x - 0.94, x + 0.94, -1.7, 0.15, h - 0.2, h + 1.7, SLATE)
            w.panel(x - 0.70, x + 0.70, h + 0.1, h + 1.5, 0.18, GLASS)
            w.pediment(x, h + 1.64, 2.1, 0.68)
            if i in (0, n - 1):
                w.balcony(x, 8.6, 3.8, 0.85)
    x, y = 789.3, 3.4
    t = axis(b, x, y)
    for z in [4.5, 8.4, 12.3, 16.1, 19.7, 22.95]:
        t.ring(0, 0, z - 0.21, z + 0.1, 4.68, 4.7, STONE, 32)
    for i in range(8):
        a = i * pi / 14
        s = Wall(
            b,
            (x + 4.54 * cos(a), y + 4.54 * sin(a)),
            (x + 4.54 * cos(a) + sin(a), y + 4.54 * sin(a) - cos(a)),
        )
        s.panel(-0.53, 0.53, 0.2, h, 0, GLASS)
        s.block(-0.54, -0.43, 0, 0.16, 0.15, h, SLATE)
    turned(
        t,
        0,
        0,
        [(h, 4.7), (24, 4.6), (26, 3.8), (28, 3.36), (29, 3.35), (31, 2.55), (32, 1.56)],
        GLASS,
        32,
    )
    for j in range(12):
        a = j * pi / 6
        s = Wall(b, (x, y), (x + cos(a), y + sin(a)))
        for (z, r), (end, rad) in zip(
            [(h, 4.7), (26, 3.8), (29, 3.35), (31, 2.55)], [(26, 3.8), (29, 3.35), (31, 2.55), (32, 1.56)]
        ):
            b.add(
                [
                    s.at(m + u, v, p)
                    for m, p in [(r, z), (rad, end)]
                    for u, v in [(-0.1, -0.095), (0.15, -0.095), (0.15, 0.095), (-0.1, 0.095)]
                ],
                BOX,
                STONE,
            )
    for z, r in [(24, 4.8), (28, 3.65), (31, 2.79), (32, 1.78)]:
        t.ring(0, 0, z, z + 0.23, r, r, STONE, 32)
    turned(t, 0, 0, [(32.23, 1.5), (33, 0.74), (33.3, 0.96)], SLATE)
    turned(
        t, 0, 0, [(34.5 - 1.4 * cos(j * pi / 16), 1.4 * sin(j * pi / 16)) for j in range(17)], PLASTER, 28
    )
    for j in (-1, 0, 1):
        t.ring(
            0,
            0,
            34.49 + 0.59 * j,
            34.55 + 0.59 * j,
            1.43 - 0.12 * abs(j),
            1.43 - 0.12 * abs(j),
            SLATE,
            32,
        )
    return b


def cathedral(data, slab):
    b = Batch()
    r = data["EKazan"][0]
    # Remove the two colonnade footprints from the solid nave.
    body = r[:28] + [r[60], r[61], r[64], r[65]] + r[93:]
    slab(b, [body], 21.8, 22, SLATE, False)
    for a, d in zip(body, body[1:] + body[:1]):
        w = Wall(b, a, d)
        w.block(0, w.length, -0.39, 0, -0.3, 22, PLASTER, True)
        if w.length > 4:
            w.cornice(22)
            for j in range(max(1, int(w.length / 5))):
                p = (j + 0.5) * w.length / max(1, int(w.length / 5))
                w.panel(p - 1, p + 1, 7, 15, 0.04, GLASS)
                w.block(p - 1.3, p + 1.3, 0, 0.38, 6.8, 7.1)
    wall = Wall(b, r[61], r[64])
    portico(wall, wall.length / 2, 24, 1, 16.7, 6, 3.1)
    wall.stairs(wall.length / 2, 29, 7, 0.145, 0.43)
    wall.block(0, wall.length, 0, 3.1, 0, 0.9, STONE, True)
    for j in (2, 6, 10, 14, 18, 22, 26):
        wall.block(0.1, wall.length, (27 - j) * 0.12, (31 - j) * 0.12, 0, j * 0.033, STONE, True, False)
    for a, d in [(99, 101), (3, 2)]:
        w = Wall(b, r[a], r[d])
        portico(w, w.length * 0.5, w.length * 0.8, 0.3, 17.4, 6, 1.6)
    x, y = [sum(q) / len(q) for q in zip(*data["Drum"][0])]
    t = axis(b, x, y)
    turned(t, 0, 0, [(22, 17.3), (25, 16.6), (29, 12.5), (32, 12.1)], SLATE, 40)
    drum(b, x, y, 32, 11.35, 15, 16)
    turned(t, 0, 0, [(47.3, 12.1), (48.6, 12.1), (49.2, 11.6)], STONE, 40)
    crown(b, x, y, 49.2, 11.6, (71.5 - 49.2) / 1.34)
    # Front and rear surveyed edges run in opposite directions.
    instances = []
    for front, rear in [(r[66:80], r[84:94][::-1]), (r[60:43:-1], r[38:26:-1][::-1])]:

        def interp(row, t):
            s = t * (len(row) - 1)
            i = min(int(s), len(row) - 2)
            return tuple(row[i][j] + (s - i) * (row[i + 1][j] - row[i][j]) for j in (0, 1))

        def point(t, k):
            return tuple(a + (d - a) * k for a, d in zip(interp(front, t), interp(rear, t)))

        for i in range(12):
            for j in range(4):
                x, y = point((i + 0.5) / 12, 0.1 + 0.8 * j / 3)
                instances.append((x, y, 0, 0, 1))
        for i in range(24):
            for lo, hi, z, h, mat in [
                (0, 1, 0, 0.17, STONE),
                (-0.03, 1.03, 13.17, 13.68, STONE),
                (0, 1, 13.68, 15.3, PLASTER),
                (-0.04, 1.04, 15.3, 15.82, STONE),
                (0, 0.055, 15.82, 16.74, PLASTER),
            ]:
                q = [
                    point(t, k)
                    for t, k in [(i / 24, lo), ((i + 1) / 24, lo), ((i + 1) / 24, hi), (i / 24, hi)]
                ]
                if (q[1][0] - q[0][0]) * (q[3][1] - q[0][1]) < (q[1][1] - q[0][1]) * (q[3][0] - q[0][0]):
                    q = q[::-1]
                b.add([(*a, s) for s in (z, h) for a in q], BOX, mat)
    for a, d, depth in [(r[79], r[81], 26), (r[41], r[43], 28)]:
        w = Wall(b, a, d)
        w.block(-0.2, w.length + 0.2, -depth, 0, 13.1, 16.9)
        for i in [0, w.length - 2.35]:
            w.block(i, i + 2.35, -depth, 0, 0, 13.1, PLASTER, True)
            w.block(i - 0.22, i + 2.57, -depth, 0.31, 0, 1.1)
        w.block(-0.5, w.length + 0.5, -depth - 0.4, 0.4, 16.9, 17.4)
        w.block(0, w.length, -depth, 0, 17.4, 19.2, PLASTER)
        w.block(-0.2, w.length + 0.2, -depth - 0.15, 0.19, 19.2, 19.5)
    col = Batch()
    w = axis(col, 0, 0)
    w.column(0, 0.17, 13.17, 0.73, 0)
    turned(w, 0, 0, [(11.7, 0.66), (12.4, 0.85), (12.98, 1.01)], STONE, 16)
    w.block(-0.66, 0.66, -0.66, 0.66, 0, 13, STONE, True, False)
    return b, col, instances


def market(data, slab):
    b = Batch()
    r = data["E35"][0]
    core = data["Core"]
    slab(b, core, 11, 11.8, SLATE, False)
    for loop in core:
        for a, d in zip(loop, loop[1:] + loop[:1]):
            w = Wall(b, a, d)
            w.block(0, w.length, -0.23, 0, -0.25, 11.8, PLASTER, True)
            n = int(w.length / 5.3)
            for i in range(n):
                x = (i + 0.5) * w.length / n
                for z in [0, 6.1]:
                    w.panel(x - 1.42, x + 1.42, z + 0.2, z + 4.4, 0.05, GLASS)
                    w.block(x - 0.055, x + 0.055, 0, 0.13, z + 0.2, z + 4.4)
    # Continuous gallery floor and roof, open to the street.
    for z in (5.82, 11.63):
        slab(b, data["Gallery"], z, z + 0.25, STONE, False)
    for a, d in zip(r, r[1:] + r[:1]):
        w = Wall(b, a, d)
        w.block(0, w.length, -0.42, 0.27, 11.72, 12.15)
    inst = []
    for i, j, n in [(46, 3, 53), (6, 8, 17), (14, 24, 67), (30, 41, 40)]:
        w = Wall(b, r[i], r[j])
        for ix in range(n):
            x, y, z = w.at((ix + 0.5) * w.length / n, 0, 0)
            inst.append((x, y, z, degrees(atan2(w.s, w.c)), w.length / n / 5.3))
    for i, j in [(3, 6), (8, 14), (24, 30), (41, 46)]:
        for q in range(i, j, 2):
            w = Wall(b, r[q], r[min(q + 2, j)])
            w.block(0, 0.82, -0.7, 0.1, 0, 11.7, PLASTER, True)
            w.block(0, w.length, -0.6, 0.18, 4.7, 6)
            w.block(0, w.length, -0.6, 0.18, 10.4, 11.8)
    w = Wall(b, r[35], r[39])
    mid = w.length / 2
    for i in range(4):
        w.column(mid - 8 + i * 16 / 3, 0.16, 12.16, 0.65, 0.68)
    w.block(-1, w.length + 1, -5.7, 1.64, 11.92, 13.2)
    w.block(-0.4, w.length + 0.4, -5.7, 1.2, 13.2, 14.3, PLASTER)
    for i in range(17):
        w.block(
            -0.25 + i * 0.38,
            w.length + 0.25 - i * 0.38,
            -5 + i * 0.15,
            1.14 - i * 0.14,
            14.3 + i * 0.205,
            14.51 + i * 0.205,
            SLATE,
        )
    w.ring(mid, -2, 17.4, 22.2, 0.09, 0.07, SLATE)
    # A single 5.3 m unit is instanced along each surveyed straight.
    bay = Batch()
    w = axis(bay, 0, 0)
    for z, h in [(0, 6.1), (6.1, 5.65)]:
        w.block(-2.65, -2.16, -0.87, 0.05, z, z + h, PLASTER, z == 0)
        w.block(2.16, 2.65, -0.87, 0.05, z, z + h, PLASTER, z == 0)
        w.opening(0, 4.32, z + 0.02, z + h - 0.66, z + h, 1.89, True, True)
        w.block(-2.65, 2.65, -0.65, 0.23, z + h - 0.3, z + h)
        if z:
            w.block(-2.25, 2.25, -0.26, 0.02, z, z + 0.43)
            w.block(-2.25, 2.25, -0.26, 0.02, z + 1, z + 1.13)
            for i in range(11):
                w.block(i * 0.41 - 2.12, i * 0.41 - 2, -0.18, 0.01, z + 0.42, z + 1)
    return b, bay, inst


def rows(data):
    b = Batch()
    a, d = data["Portico"][0][1:3]
    w = Wall(b, a, d)
    # A short reconstructed portion of the historical Perinnaya line.
    w.block(0, w.length, -53, 18, 0, 8.7, PLASTER, True)
    portico(w, w.length / 2, w.length - 0.9, 0.2, 8.1, 6, 21)
    for side in [0, w.length]:
        for i in range(13):
            y = 15 - i * 5.25
            f = Wall(b, w.at(side, y, 0)[:2], w.at(side, y + (1 if side == 0 else -1), 0)[:2])
            f.panel(-1.6, 1.6, 0.25, 5.65, 0.05, GLASS)
            f.block(-2.2, -1.7, -0.02, 0.52, 0, 7.85)
            f.block(-2.65, 2.65, 0, 0.52, 7.85, 8.8)
    x, y = w.at(w.length / 2, 30, 0)[:2]
    w.block(w.length / 2 - 3.85, w.length / 2 + 3.85, 26, 34, 0, 7.6, PLASTER, True)
    w.panel(w.length / 2 - 1, w.length / 2 + 1, 0, 4.7, 34.02, GLASS)
    t = axis(b, x, y)
    turned(t, 0, 0, [(7.6, 5.6), (12, 1.2), (13, 1.05), (14, 1.44), (15, 0.2), (16.65, 0.08)], SLATE, 8)
    t.block(-0.6, 0.6, -0.08, 0.08, 16, 16.14, SLATE)
    return b
