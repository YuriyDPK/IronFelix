"""Quarenghi riding hall and Jensen-era terracotta studies."""

from kit import Batch, Wall, place, models, tube, O, S, G, Z
from streets import bay, moulding, run
from district_data import point, xyz
from casting import figure, horse, Cast, relief


def riders():
    for j in (0, 1):
        group = Cast()
        for s in (-1, 1):
            for i, x in enumerate((2.61, 6.23, 9.21)):
                h = (2.18, 1.58, 1.03)[i]
                animal = horse()
                relief(
                    group,
                    animal,
                    s * x,
                    h,
                    0.13,
                    width=s * (1 if i != 1 else -1),
                    depth=0.438,
                    lean=0.047 * (j - i),
                )
                hero = figure(
                    (-0.63, 0.44, 2.21 + j * 0.72),
                    (0.72, 0.38, 3.05 - i * 0.24),
                    beard=i % 2 == 1,
                    yaw=s * 0.64,
                    kneel=(i + j) % 3 == 0,
                )
                relief(
                    group,
                    hero,
                    s * (x - 1.09),
                    h * 0.91,
                    h * 0.318,
                    depth=0.413,
                    back=0.009,
                    lean=0.26 * s,
                )
        center = figure(
            (-0.98, 0.3, 3.05),
            (0.95, 0.3, 3.38),
            beard=j == 0,
            detail=True,
            yaw=0.32 - 0.64 * j,
        )
        relief(group, center, 0, 3.17, 0.052, depth=0.5)
        group.slots = ["Clay"] * len(group.slots)
        models["Trial" + str(j)] = group
    for i in range(3):
        b = Cast()
        f = figure(
            (-0.92, 0.334, 2.58 + 0.42 * i),
            (0.71, 0.34, 3.12 - 0.31 * i),
            beard=i == 2,
            yaw=(i - 1) * 0.54,
            detail=True,
        )
        relief(b, f, 0, 2.42, 0.022, depth=0.69)
        b.slots = ["Ivory"] * len(b.slots)
        models["Acroterion" + str(i)] = b


def make(v):
    riders()
    b = Batch()
    a, c, d, e = [point(*p) for p in v["rings_en"][0]]
    # Long ranges terminate at the back wall of the recessed portico.
    front = Wall(b, c, d)
    L = front.length
    p = front.at(0, -6.27, 0)[:2]
    q = front.at(L, -6.27, 0)[:2]
    for w in (Wall(b, a, p), Wall(b, q, e)):
        n = 27
        step = w.length / n
        w.block(0, w.length, -0.43, 0.07, -0.2, 1.14, G)
        w.block(0, w.length, -0.513, 0, -0.2, 13.43, S, True, False)
        for i in range(n):
            x = step * i
            w.panel(x, x + step, 1.12, 2.63, 0, "Manege")
            w.panel(x, x + step, 10.48, 13.42, 0, "Manege")
            bay(w, x, x + step, 2.63, 10.48, "Thermal", "Manege", 2.08)
            for j in range(12):
                l = x + step / 2
                z = 1.36 + j * 0.864
                for m, h in [(x, l - 1.06), (l + 1.06, x + step)]:
                    w.block(m, h, -0.024, 0.032, z, z + 0.034, S)
            w.block(
                x + step / 2 - 0.186, x + step / 2 + 0.186, -0.02, 0.16, 10.27, 10.95, S
            )
            if i in (0, 3, 12, 15, 24, 26):
                w.block(x - 0.42, x + 0.48, -0.063, 0.31, 1.132, 12.43, "Manege")
                w.block(x - 0.591, x + 0.622, -0.06, 0.43, 11.84, 12.39, O)
        w.block(0, w.length, -0.14, 0.28, 1.06, 1.245, S)
        moulding(w, 0, w.length, 13.42)
        w.block(0, w.length, -0.13, 0.205, 12.077, 12.331, S)
    for w, sign in ((Wall(b, p, q), 1), (Wall(b, e, a), -1)):
        l = w.length
        w.block(0, l, -0.48, 0.01, -0.21, 13.43, S, True, False)
        w.block(0, l, -0.34, 0.08, -0.2, 0.89, G)
        for i in range(7):
            x = l * i / 7
            if i in (1, 3, 5):
                w.panel(x, x + l / 7, 0.89, 1, 0, "Manege")
                place(
                    "Portal", w, x + l / 14, 0.023, 1, (2 if i == 3 else 1.53, 1, 2.295)
                )
                for s in (-1, 1):
                    d = 1.6 if i == 3 else 1.224
                    u = x + l / 14
                    w.panel(
                        x if s < 0 else u + d,
                        u - d if s < 0 else x + l / 7,
                        1,
                        6.512,
                        0,
                        "Manege",
                    )
                w.panel(x, x + l / 7, 6.512, 13.46, 0, "Manege")
                v["entrances"].append(
                    dict(
                        en=run(w, u),
                        ue_cm=xyz(run(w, u), 1),
                        state="closed",
                        confidence="C",
                    )
                )
            else:
                w.panel(x, x + l / 7, 0.89, 13.46, 0, "Manege")
        moulding(w, 0, l, 13.42)
    front.block(-0.49, L + 0.49, -6.38, 1.157, -0.2, 1.055, G, True)
    for j in range(6):
        front.block(
            -0.47,
            L + 0.47,
            1.147 + j * 0.434,
            1.581 + j * 0.434,
            -0.09,
            0.907 - 0.145 * j,
            G,
            True,
        )
    for i in range(8):
        x = 1.108 + i * (L - 2.216) / 7
        place("Tuscan", front, x, 0, 1.05, (1.59, 1.59, 1.069))
        front.block(x - 0.762, x + 0.762, -0.762, 0.762, 1.048, 11.26, S, True, False)
    for x in (0, L):
        front.block(x - 0.35, x + 0.35, -6.4, -5.75, 1, 11.45, S, True)
    front.block(-0.3, L + 0.3, -6.47, 1.096, 11.217, 13.412, "Manege", True)
    for z in (11.26, 11.64, 12.82):
        front.block(-0.34, L + 0.34, -6.341, 1.332, z, z + 0.168, O)
    for i, w in enumerate((front, Wall(b, e, a))):
        l = w.length
        y = 1.05 if not i else 0.1
        moulding(w, 0, l, 13.441, y)
        w.plane(
            [(-0.35, y, 13.419), (l / 2, y, 17.249), (l + 0.35, y, 13.419)], "Manege"
        )
        place("Trial" + str(i), w, l / 2, y + 0.02, 13.53)
        for dy, size in ((0, 0.17), (0.21, 0.105), (0.39, 0.074)):
            tube(
                w,
                [
                    (-0.371, y + dy, 13.46 + dy),
                    (l / 2, y + dy, 17.261 + dy),
                    (l + 0.371, y + dy, 13.46 + dy),
                ],
                size,
                S,
                8,
            )
        if i == 0:
            for j, x in enumerate((0.466, l * 0.5, l - 0.466)):
                z = 17.61 if j == 1 else 13.99
                w.block(x - 0.64, x + 0.64, -0.91, 0.54, z - 0.18, z + 0.19, S)
                place("Acroterion" + str(j), w, x, 0.09, z + 0.19)
    left = front.at(0, 1.05, 13.46)
    right = front.at(L, 1.05, 13.46)
    rear = Wall(b, e, a)
    l = rear.length
    for i in range(2):
        pts = [
            front.at(i * L / 2, 1.05, 13.445 + i * 3.84),
            front.at((i + 1) * L / 2, 1.05, 13.445 + (1 - i) * 3.84),
            rear.at((1 - i) * l / 2, 0.1, 13.445 + (1 - i) * 3.84),
            rear.at((2 - i) * l / 2, 0.1, 13.445 + i * 3.84),
        ]
        b.face(pts[::-1], Z)
        for j in range(1, 24):
            t = j / 24
            line = [
                tuple(x + (y - x) * t for x, y in zip(p, q))
                for p, q in ((pts[0], pts[1]), (pts[3], pts[2]))
            ]
            tube(Wall(b, (0, 0), (1, 0)), line, 0.034, Z, 5)
    # Close the triangular eaves alongside the recessed portico.
    for u, t in ((left, p), (right, q)):
        w = Wall(b, u[:2], t)
        w.block(0, w.length, -0.13, 0.13, 11.215, 13.459, "Manege")
    return b
