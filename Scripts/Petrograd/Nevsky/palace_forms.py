"""Palace ensemble. Wall Y points outside the surveyed ring, heights are in metres."""

from math import sin, cos, pi, dist, hypot
from modules import Wall, Batch, PLASTER, STONE, GLASS, SLATE
from east_landmarks import turned, portico


def solid(w, x, y, z, a, b, c, mat=SLATE, n=10):
    pts = [
        w.at(x + a * cos(i * 2 * pi / n) * cos(t), y + b * sin(i * 2 * pi / n) * cos(t), z + c * sin(t))
        for t in (-1.38, -0.72, 0, 0.72, 1.38)
        for i in range(n)
    ]
    faces = [
        (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
        for j in range(4)
        for i in range(n)
    ]
    w.b.add(pts, faces + [tuple(reversed(range(n))), tuple(range(n * 4, n * 5))], mat)


def rod(w, p, q, r, mat=SLATE):
    # Tapered limbs, spars and shafts in a local orthogonal frame.
    def unit(v):
        m = hypot(*v)
        return tuple(a / m for a in v)

    def cross(a, b):
        return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]

    v = unit([b - a for a, b in zip(p, q)])
    u = unit(cross((0, 0, 1) if abs(v[2]) < 0.95 else (1, 0, 0), v))
    t = cross(v, u)
    pts = [
        w.at(*(x + d * (a * cos(i * pi / 4) + b * sin(i * pi / 4)) for x, a, b in zip(o, u, t)))
        for o, d in [(p, r), (q, r * 0.76)]
        for i in range(8)
    ]
    w.b.add(
        pts,
        [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)]
        + [tuple(range(7, -1, -1)), tuple(range(8, 16))],
        mat,
    )


def figure(w, x, y, z, h, pose, mat=SLATE):
    def p(i, j, k):
        return x + i * h, y + j * h, z + k * h

    def line(a, b, r):
        rod(w, p(*a), p(*b), r * h, mat)

    solid(w, *p(0, 0.01, 0.895), h * 0.072, h * 0.076, h * 0.095, mat)
    solid(w, *p(0, 0, 0.636), h * 0.142, h * 0.08, h * 0.19, mat)
    for s in (-1, 1):
        knee = (s * 0.067, 0.04 if s > 0 else -0.027, 0.25)
        line((s * 0.062, 0, 0.5), knee, 0.071)
        line(knee, (s * 0.09, 0.02, 0.025), 0.051)
        elbow = (s * 0.196, 0.012, 0.82 if pose == "atlas" else 0.58)
        line((s * 0.099, 0, 0.735), elbow, 0.045)
        end = (s * 0.11, 0, 1) if pose == "atlas" else (s * 0.255, 0.05, 1.1 if s == 1 else 0.6)
        line(elbow, end, 0.035)
    if pose != "atlas":
        w.ring(x, y, z, z + 0.65 * h, h * 0.184, h * 0.081, mat)
        for s in (-1, 1):
            rod(w, p(s * 0.04, -0.05, 0.63), p(s * 0.362, -0.13, 1.03), h * 0.085, mat)


def column(d):
    b = Batch()
    r = d["PAlexander"][0]
    w = Wall(b, *r[:2])
    x = w.length / 2
    w = Wall(b, w.at(x, -x, 0)[:2], w.at(x + 1, -x, 0)[:2])
    for z, t, l in [
        (0, 0.36, 7),
        (0.36, 0.69, 6.6),
        (0.69, 1.06, 6.15),
        (1.06, 1.95, 5.46),
        (1.95, 2.4, 5.07),
        (2.4, 8.48, 4.52),
        (8.48, 8.93, 4.81),
        (8.93, 9.43, 5.1),
        (9.43, 10.18, 4.34),
    ]:
        w.block(-l, l, -l, l, z, t, STONE if t < 2.5 else SLATE, True)
    turned(w, 0, 0, [(10.18, 3.2), (10.54, 3.2), (10.9, 2.6), (11.3, 2.36), (11.55, 1.83)], STONE, 48)
    turned(w, 0, 0, [(11.55, 1.83), (17.65, 1.773), (36.55, 1.575)], PLASTER, 48)
    turned(w, 0, 0, [(36.55, 1.57), (36.75, 1.8), (37.1, 1.8), (37.5, 2.1), (38.12, 2.36)], SLATE, 40)
    w.block(-2.53, 2.53, -2.53, 2.53, 38.12, 38.8, SLATE)
    turned(
        w,
        0,
        0,
        [(38.8, 1.65), (39.1, 1.7), (39.4, 1.39), (41.1, 1.39), (41.5, 1.58), (41.8, 1.3)],
        SLATE,
        32,
    )
    solid(w, 0, 0, 41.9, 1.28, 1.28, 1.05)
    figure(w, 0, 0, 42.84, 4.05, "angel")
    w.block(-1.16, -1, -0.03, 0.12, 42.4, 47.5, SLATE)
    w.block(-2.06, -0.14, -0.03, 0.12, 46.21, 46.4, SLATE)
    for i in range(4):
        a, bx = [
            w.at(*p, 0)[:2] for p in [(-10, -10), (-10, 10), (10, 10), (10, -10), (-10, -10)][i : i + 2]
        ]
        f = Wall(b, a, bx)
        for j in range(9):
            f.ring(j * 2.5, 0, 0, 1.25, 0.126, 0.086, SLATE)
        for j in range(90):
            f.block(j * 0.221, j * 0.221 + 0.043, -0.021, 0.021, 0, 1.19, SLATE)
        f.block(0, 20, -0.065, 0.065, 1, 1.08, SLATE)
        f.block(0, 20, -0.14, 0.14, 0, 0.17, STONE, True)
        f.block(0, 20, -0.12, 0.12, 0.17, 1.11, STONE, True, False)
        f.block(7, 13, -5.56, -5.31, 3.1, 7.85, STONE)
    return b


def arch_span(w, depth, h, spring, r):
    x = w.length / 2
    assert x > r
    for a, b in [(0, x - r), (x + r, w.length)]:
        w.block(a, b, -depth, 0, 0, h, PLASTER, True)
    w.block(x - r, x + r, -depth, 0, spring + r, h, PLASTER)
    for j in range(28):
        t, u = pi * j / 28, pi * (j + 1) / 28
        a, b = x - r * cos(t), x - r * cos(u)
        l, k = spring + r * sin(t), spring + r * sin(u)
        w.plane([(a, 0, l), (b, 0, k), (b, -depth, k), (a, -depth, l)], STONE)
        for offset in (0, -depth):
            face = [
                (a, offset, l),
                (a, offset, spring + r + 0.03),
                (b, offset, spring + r + 0.03),
                (b, offset, k),
            ]
            w.plane(face if offset == 0 else face[::-1])
        w.plane(
            [
                (a, 0.11, l),
                (x - (r + 0.62) * cos(t), 0.11, spring + (r + 0.62) * sin(t)),
                (x - (r + 0.62) * cos(u), 0.11, spring + (r + 0.62) * sin(u)),
                (b, 0.11, k),
            ],
            STONE,
        )
    w.block(-0.23, w.length + 0.23, -depth, 0.53, h - 0.62, h)
    for i in range(1, 5):
        d = -depth * i / 5
        for j in range(18):

            def arc(t):
                return (x - r * cos(t), d, spring + r * sin(t) - 0.05)

            rod(w, arc(j * pi / 18), arc((j + 1) * pi / 18), 0.17, STONE)


def arch(d):
    b = Batch()
    r = d["PArch"][0]
    w = Wall(b, r[1], r[3])
    arch_span(w, dist(r[3], r[4]), 23.5, 10.75, 8.46)
    x = w.length / 2
    for s in (-1, 1):
        for a in (9.7, 12.25, 15.2, 18.3):
            u = x + s * a
            w.block(u - 1.08, u + 1.08, -1.7, 1.22, 0, 7.52, PLASTER, True)
            w.column(u, 7.52, 20.18, 0.79, 0.53)
        w.block(x + s * 14 - 6, x + s * 14 + 6, -1.7, 1.69, 20.05, 21.2)
        w.block(x + s * 14 - 6, x + s * 14 + 6, -1.7, 1.28, 21.2, 23.5, PLASTER)
        w.block(x + s * 14 - 6, x + s * 14 + 6, -1.7, 1.86, 23.47, 23.95)
    for h, t, dx in [(23.5, 24.3, 12.5), (24.3, 26.8, 11.86), (26.8, 27.23, 12.15), (27.23, 27.6, 12.65)]:
        w.block(x - dx, x + dx, -7, 0.6, h, t, PLASTER if t == 26.8 else STONE)
    for j in range(-9, 10):
        w.block(x + j * 1.17 - 0.38, x + j * 1.17 + 0.38, 0.61, 0.8, 24.71, 26.39)
    # Six horse silhouettes pull the chariot. No individual actors.
    for j in (-3, -2, -1, 1, 2, 3):
        q = x + j * 2.74
        y = -1.5 - abs(j) * 0.35
        solid(w, q, y, 29.03, 0.67, 1.67, 0.76)
        rod(w, (q, y + 0.8, 29.1), (q + 0.47 * j, y + 1.4, 31.12), 0.48)
        solid(w, q + 0.47 * j, y + 1.63, 31.04, 0.42, 0.55, 0.49)
        rod(w, (q + 0.47 * j, y + 1.88, 31.12), (q + 0.68 * j, y + 2.36, 30.68), 0.34)
        for side in (-1, 1):
            w.ring(q + 0.47 * j + side * 0.21, y + 1.57, 31.29, 31.87, 0.12, 0.02, SLATE, 6)
        for s in (-1, 1):
            for f in (-1, 1):
                a = (q + s * 0.37, y + f, 28.96)
                knee = (q + s * 0.43 + 0.13 * j, y + 1.25 * f, 28.21 if f * s < 0 else 28.6)
                rod(w, a, knee, 0.2)
                rod(w, knee, (knee[0] - 0.24 * s, knee[1] - 0.3, 27.6 if f * s < 0 else 27.86), 0.14)
        rod(w, (q, y - 1.22, 29.35), (q, y - 1.87, 28.05), 0.195)
    w.block(x - 1.1, x + 1.1, -3.3, -1.27, 27.6, 29.15, SLATE)
    figure(w, x, -2.12, 28.7, 4.5, "victory")
    rear = d["Rear"][0]
    v = Wall(b, rear[7], rear[0])
    arch_span(v, 8.4, 20.2, 10.2, min(v.length * 0.44, 8.1))
    return b


def spire(w):
    x = w.length / 2
    arch_span(w, 20, 19, 7.25, 5.95)
    for s in (-1, 1):
        for j in range(6):
            w.block(x + s * 10 - 3.85, x + s * 10 + 3.85, 0.02, 0.24, 0.8 + j * 1.1, 1.79 + j * 1.1)
    w.block(0, w.length, -20, 0.12, 19, 21.7)
    w.block(-0.48, w.length + 0.48, -20, 0.68, 21.7, 22.26)
    y = -10
    w.block(x - 8.5, x + 8.5, y - 8.5, y + 8.5, 22.26, 23.9, PLASTER)
    for i in range(4):
        p, q = [
            w.at(x + a, y + b, 0)[:2]
            for a, b in [(-8.1, 8.1), (8.1, 8.1), (8.1, -8.1), (-8.1, -8.1), (-8.1, 8.1)][i : i + 2]
        ]
        f = Wall(w.b, p, q)
        for j in range(7):
            f.column(2.7 * j, 23.86, 33.3, 0.63, 0)
        f.block(0, 16.2, -1.2, 1.12, 33.3, 34.98)
        f.block(0, 16.2, -1.2, 1.36, 34.96, 35.42)
        solid(f, 8.1, 0, 37.45, 1.81, 0.18, 1.81, SLATE, 20)
        rod(f, (8.1, 0.2, 37.45), (8.1, 0.2, 38.95), 0.11, STONE)
        rod(f, (8.1, 0.2, 37.45), (9.2, 0.2, 37.8), 0.11, STONE)
    w.block(x - 6.02, x + 6.02, y - 6.02, y + 6.02, 23.5, 35, PLASTER)
    w.block(x - 8, x + 8, y - 8, y + 8, 35.4, 39.65)
    turned(
        w,
        x,
        y,
        [
            (39.65, 8.31),
            (40.1, 8.31),
            (42.5, 6.86),
            (44, 4.85),
            (44.86, 3.2),
            (45.57, 2.6),
            (46.1, 2.81),
            (46.75, 1.88),
            (68.8, 0.17),
        ],
        SLATE,
        36,
    )
    for j in range(4):
        w.ring(x, y, 46.8 + 0.39 * j, 46.99 + 0.39 * j, 2.03 - 0.07 * j, 2 - 0.07 * j)
    solid(w, x, y, 69.14, 0.55, 0.55, 0.55)
    w.block(x - 0.08, x + 0.08, y - 0.07, y + 0.07, 69.2, 72.5, SLATE)
    w.block(x - 1.38, x + 1.52, y - 0.3, y + 0.3, 69.7, 70.13, SLATE)
    for i in (-1, 0, 1):
        top = 72.42 - abs(i) * 0.57
        w.block(x + i - 0.07, x + i + 0.07, y - 0.06, y + 0.06, 70, top, SLATE)
        w.block(x + i - 0.4, x + i + 0.36, y - 0.15, y + 0.15, 70.36, top - 0.24, SLATE)


def facade(w, c, rich, gate=False):
    style = c["style"]
    levels = c["storeys"]
    h = sum(levels)
    L = w.length
    if L < 2.8:
        w.block(0, L, -0.26, 0, -0.22, h, PLASTER, True)
        return
    n = max(1, round(L / c["spacing"]))
    if gate:
        n = 15
    step = L / n
    ornate = rich and style == "baroque"
    cut = 3 * step / 2 if gate else 0
    for a, b in ([(0, L / 2 - cut), (L / 2 + cut, L)] if gate else [(0, L)]):
        w.block(a, b, -0.32, 0.06, -0.25, 0.25, STONE, True)
        w.block(a, b, -0.27, 0.05, 0.22, h, PLASTER, True, False)
        w.block(a, b, -0.03, 0.18, 0.23, 0.57)
    for i in range(n):
        x = (i + 0.5) * step
        inside_gate = gate and abs(i - 7) < 2
        z = 0
        for j, rise in enumerate(levels):
            top = z + rise
            hole = inside_gate and j == 0
            width = step * 0.83 if hole else min(2.71, step * (0.55 if j == 0 else 0.49))
            bottom = 0 if hole else z + max(0.69, 0.17 * rise)
            t = top - (0.42 if hole else 0.21 * rise)
            arched = hole or (
                rich
                and (
                    style == "baroque"
                    and j != 2
                    or style in ("atlas", "theatre", "pavilion")
                    and j == 0
                    or style == "rossi"
                    and j == 0
                )
            )
            arch_height = min(0.48 * width, (t - bottom) * 0.38) if arched else 0
            l, r = x - width / 2, x + width / 2
            w.panel(i * step, l, z, top)
            w.panel(r, (i + 1) * step, z, top)
            if not hole:
                w.panel(l, r, z, bottom)
            if rich:
                w.opening(x, width, bottom, t, top, arch_height, hole, hole, True)
                if j == 1 and style in ("baroque", "regular", "rossi", "classical", "guard"):
                    if (i % 2 == 0 and style != "rossi") or i % 3 == 0:
                        w.pediment(x, t + 0.13, width + 0.5, 0.55)
                    else:
                        w.block(l - 0.27, r + 0.27, -0.01, 0.36, t + 0.12, t + 0.34)
            else:
                w.panel(l, r, bottom, t, 0, GLASS)
                w.panel(l, r, t, top)
                w.block(x - 0.038, x + 0.038, 0, 0.04, bottom, t)
                w.block(l, r, 0, 0.042, t - 0.73, t - 0.64)
                w.b.apertures += 1
            z = top
        if ornate:
            at = i * step + 0.19
            w.column(at, 5.25, 21.04, 0.42, 0.3)
            if i % 3 == 0 or inside_gate:
                w.column(at + 0.84, 5.25, 21.04, 0.36, 0.25)
            w.block(at - 0.44, at + 0.44, 0, 0.61, 0, 5.29)
            w.block(at - 0.46, at + 0.46, 0, 0.84, 4.84, 5.31)
            w.block(at - 0.36, at + 0.36, -0.28, 0.49, h, h + 1.56)
            if i % 2 == 0:
                turned(
                    w,
                    at,
                    0.13,
                    [(h + 1.52, 0.23), (h + 1.98, 0.42), (h + 2.42, 0.25), (h + 2.66, 0.35)],
                    STONE,
                    8,
                )
            else:
                w.ring(at, 0.1, h + 1.54, h + 3.16, 0.41, 0.26, STONE, 8)
                solid(w, at, 0.1, h + 3.36, 0.213, 0.212, 0.237, STONE, 6)
        if rich and style == "rossi" and L > 3.9:
            w.column(i * step + 0.18, 7.66, h - 1.08, 0.46, 0.39)
        if rich and style in ("guard", "pavilion", "theatre", "atlas"):
            w.column(i * step + 0.12, levels[0], h - 1.1, 0.4, 0.18, style != "theatre")
    if rich:
        w.cornice(h)
        cutz = sum(levels[:2]) if style == "rossi" else levels[0]
        w.block(0, L, -0.07, 0.43, cutz - 0.27, cutz + 0.06)
        if ornate:
            w.block(0, L, -0.17, 0.48, h + 1.16, h + 1.45)
            for i in range(6 * n):
                w.block(i * step / 6, i * step / 6 + 0.113, -0.09, 0.24, h, h + 1.28)
        if style == "rossi":
            for j in range(11):
                w.block(0, L, -0.02, 0.08, 0.56 + j * 0.626, 0.63 + j * 0.626)
        if gate:
            w.block(L / 2 - cut - 0.4, L / 2 + cut + 0.4, -0.01, 0.81, 5.33, 5.69)
            w.balcony(L / 2, 5.78, cut * 2 + 0.96, 1.58)
            w.pediment(L / 2, h + 0.63, cut * 2 + 2, 2.1, 0.68)
    else:
        w.block(0, L, -0.09, 0.19, h - 0.39, h)


def winter_tunnel(b, outer, court):
    # Three independent brick passages link the court to the square.
    x = outer.length / 2
    for sign in (-1, 1):
        for j in (0.5, 1.5):
            p = outer.at(x + sign * j * outer.length / 15, 0, 0)[:2]
            q = court.at(court.length * (0.5 - sign * j / 15), 0, 0)[:2]
            w = Wall(b, p, q)
            w.block(0, w.length, -0.385, 0.385, 0, 5.41, STONE, True)
    depth = dist(outer.at(x, 0, 0), court.at(court.length / 2, 0, 0))
    outer.block(x - 8, x + 8, -depth, 0.01, 5.12, 5.45)
    # Flanking leaves of the grille, with a clear central route.
    for sign in (-1, 1):
        a = x + sign * outer.length / 15
        outer.block(a - 2, a + 2, -1, -0.8, 0, 3.54, SLATE, True, False)
        for i in range(18):
            outer.block(
                a - 2 + 0.231 * i, a - 1.94 + 0.231 * i, -1, -0.9, 0, 3.51 + 0.4 * sin(i * pi / 17), SLATE
            )
        for z in (0.35, 2.82):
            outer.block(a - 2, a + 2, -1, -0.85, z, z + 0.12, SLATE)


def house(k, c, rings, slab):
    b = Batch()
    r = rings[0]
    h = sum(c["storeys"])
    # Combine only facade runs. Preserve the original courtyard and roof rings.
    combine = {
        "PWinter": {44: 48, 35: 39, 53: 57},
        "PAdmiralty": {41: 45, 97: 101, 110: 120, 128: 133, 121: 123},
        "PNew": {7: 16, 3: 6, 17: 20},
        "PGuard": {3: 4},
        "PStaffEast": {31: 33},
        "PStaffReturn": {12: 16},
        "PTheatre": {1: 6},
        "POld": {1: 4},
    }
    for j, loop in enumerate(rings):
        i = 0
        while i < len(loop):
            end = (
                combine.get(k, {}).get(i, i + 1)
                if j == 0
                else 4 if k == "PWinter" and j == 6 and i == 0 else i + 1
            )
            w = Wall(b, loop[i], loop[end % len(loop)])
            gate = k == "PWinter" and ((j == 0 and i == 44) or (j == 6 and i == 0))
            rich = j == 0 and w.length >= 4.2
            if k == "PAdmiralty":
                rich = rich and (i >= 82 or i <= 5)
            if k == "PStaffWest":
                rich = rich and 39 <= i < 47
            if k == "PStaffEast":
                rich = rich and 29 <= i <= 37
            if k == "PStaffReturn":
                rich = rich and i >= 11
            if k == "PWinter":
                rich = (rich and not 67 <= i <= 79) or gate
            if j == 0 and k == "PAdmiralty" and i in (110, 41):
                if i == 110:
                    spire(w)
            else:
                facade(w, c, rich, gate)
            if k == "PAdmiralty" and j == 0 and i in (97, 128, 85, 1):
                portico(w, w.length / 2, w.length - 2.6, 0.24, 14.7, 6, 2.85)
                w.stairs(w.length / 2, w.length, 3, 0.13, 1.29)
                for q in range(6):
                    x = 1.3 + (w.length - 2.6) * q / 5
                    w.block(x - 0.71, x + 0.71, 2.1, 3.57, 0, 14.8, STONE, True, False)
            i = end
    slab(b, rings, h - 0.11, h + 0.14, SLATE, False)
    if k == "PWinter":
        winter_tunnel(b, Wall(b, r[44], r[48]), Wall(b, rings[-1][0], rings[-1][4]))
        for i, j in [(3, 4), (7, 8), (11, 12), (31, 32), (60, 61)]:
            f = Wall(b, r[i], r[j])
            f.block(0, f.length, -14, -0.38, h, h + 1.15, SLATE)
            f.block(1, f.length - 1, -13, -1.4, h + 1.14, h + 2.01, SLATE)
    if k == "PGuard":
        w = Wall(b, r[3], r[4])
        portico(w, w.length * 0.5, 27, 4.8, 14.4, 8, 2.2)
        w.block(w.length / 2 - 14, w.length / 2 + 14, -0.1, 3, 0, 4.82, PLASTER, True)
    if k == "PNew":
        w = Wall(b, r[7], r[16])
        x = w.length / 2
        w.stairs(x, 25, 9, 0.145, 0.83)
        w.block(x - 12, x + 12, -0.2, 7.24, 8.2, 9.78)
        w.block(x - 12.5, x + 12.5, -0.4, 7.68, 9.78, 10.22)
        for i in range(10):
            a = x - 10.75 + 21.5 * i / 9
            w.block(a - 0.7, a + 0.7, 4.84, 6.3, 0, 2.2, SLATE, True)
            w.block(a - 0.61, a + 0.61, 4.97, 6.15, 2.2, 8.2, SLATE, True, False)
            figure(w, a, 5.54, 2.19, 6.05, "atlas")
    if k == "PSmall":
        slab(b, [rings[1][::-1]], 6, 6.4, PLASTER, False)
        for i, j in [(1, 2), (11, 12)]:
            w = Wall(b, r[i], r[j])
            portico(w, w.length * 0.5, 22, 4.8, 12.3, 6, 1.1)
    return b
