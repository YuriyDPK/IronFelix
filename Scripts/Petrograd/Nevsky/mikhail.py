"""Independent stage C. Match the accepted Nevsky embankments without re-exporting them."""

from math import sin, cos, pi, dist
from modules import Wall, Batch, PLASTER, STONE, SLATE, ROAD, RIVER
from plan_geometry import inside, edges
from mikhail_data import survey, load
from mikhail_landmarks import saviour, palace, pavilion, sacristy
from isaac import building
from isaac_landmarks import order
from east_landmarks import axis
from instances import repeat_mesh
from palace_forms import rod, solid


def fence(w, h=1.1, step=0.47, plinth=True):
    L = w.length
    w.block(0, L, -0.145, 0.145, 0, h, STONE, True, False)
    w.block(0, L, -0.15, 0.15, 0, 0.24 if plinth else 0.13, STONE)
    w.block(0, L, -0.08, 0.08, h - 0.09, h, SLATE)
    n = max(1, round(L / step))
    for i in range(n):
        x = i * L / n
        w.block(x - 0.035, x + 0.035, -0.035, 0.035, 0.095, h, SLATE)


def bank(batch, line, skip=()):
    for i, (p, q) in enumerate(zip(line, line[1:])):
        w = Wall(batch, p, q)
        w.block(-0.018, w.length + 0.018, -0.13, 0.13, -3.68, 0.04, STONE, True)
        if i not in skip:
            fence(w, step=0.82)


def terrain(d, slab):
    a, b = d["left"], d["right"]
    west, east, water = Batch(), Batch(), Batch()
    slab(west, [[(470, a[0][1])] + a + d["west"][1:] + [(470, -666)]], -0.48, 0, ROAD, True)
    slab(east, [b + d["east"][1:] + [(1340, -642), (1340, b[0][1])], d["CPond"][0]], -0.48, 0, ROAD, True)
    slab(water, [a + d["mouth"][1:-1] + b[::-1]], -3.63, -3.45, RIVER, False)
    slab(water, [d["west"][::-1] + d["mouth"][1:-1] + d["east"] + d["far"][::-1]], -3.63, -3.45, RIVER, False)
    bank(west, d["west"])
    bank(east, d["east"])
    # Preserve the reach visible north of the timber bridge on historical views.
    edge, opposite = d["deck"]
    bank(west, [a[1], edge])
    bank(west, a[5:7])
    bank(east, [b[1], b[2], opposite])
    bank(east, b[19:21])
    # Stop at the far bridgehead. The northern district owns the next road.
    far = d["far"][9:14]
    slab(west, [far + [(799, -718), (783, -718)]], -0.48, 0, ROAD, True)
    for p, q in zip([(783, -718), *far], [*far, (799, -718)]):
        if p in far and q in far:
            continue
        fence(Wall(west, p, q))
    fence(Wall(west, (783, -718), (799, -718)))
    return west, east, water


def bridges(d, slab):
    a, b = d["left"], d["right"]
    timber, ital, theatre, stable = [Batch() for _ in range(4)]
    # Wooden footbridge with bollards and transverse beams.
    slab(ital, [[a[0], a[1], b[1], b[0]]], -0.42, 0.05, PLASTER, True)
    for i in (0, 1):
        w = Wall(ital, a[i], b[i])
        fence(w, 1.14, 0.28)
        for k in range(4):
            x = w.length * (k + 0.5) / 4
            w.block(x - 0.13, x + 0.13, -0.17, 0.17, -3.53, -0.25, SLATE)
            for s in (-1, 1):
                rod(w, (x, 0, -2.46), (x + s * 1.98, 0, -0.34), 0.16)
    for line in (a, b):
        for f in (0.06, 0.5, 0.94):
            p, q = line[:2]
            x, y = [u + (v - u) * f for u, v in zip(p, q)]
            axis(ital, x, y).block(-0.15, 0.15, -0.15, 0.15, 0.02, 1.08, STONE, True)
    edge, opposite = d["deck"]
    ring = [edge] + a[2:6] + b[19:2:-1] + [opposite]
    slab(timber, [ring], -0.52, 0.03, PLASTER, True)
    fence(Wall(timber, a[5], b[19]), 1.08, 0.37)
    w = Wall(timber, edge, opposite)
    fence(w, 1.08, 0.37)
    for i in range(5):
        x = w.length * (i + 0.5) / 5
        w.ring(x, 0, -3.6, -0.46, 0.21, 0.21, SLATE)
        for j in (-1, 1):
            rod(w, (x, 0, -2.55), (x + j * 1.52, 0, -0.47), 0.14)
    # Share the mouth edge between the two spans and the granite false arch.
    slab(theatre, [a[6:] + d["mouth"][1:-1] + b[:19:-1]], -0.53, 0.035, STONE, True)
    far = d["far"][9:14]
    slab(stable, [d["mouth"] + far[::-1]], -0.55, 0.035, STONE, True)
    for p, q in [(a[-1], far[0]), (b[-1], far[-1])]:
        w = Wall(stable, p, q)
        fence(w, 1.02, 0.27)
        for i in range(24):
            l, r = i / 24, (i + 1) / 24
            w.block(l * w.length, r * w.length, -0.27, 0.27, -0.55 - 2.85 * (l + r - 1) ** 2, 0.03, SLATE)
        for t in (0, w.length):
            w.block(t - 0.36, t + 0.36, -0.35, 0.35, -3.55, 1.21, STONE, True)
            w.ring(t, 0, 1.19, 3.98, 0.125, 0.09, SLATE)
            w.ring(t, 0, 3.98, 4.52, 0.23, 0.33, PLASTER)
            w.ring(t, 0, 4.52, 4.85, 0.36, 0.04, SLATE)
    fence(Wall(theatre, a[6], b[20]), 1.04, 0.32)
    # Blind return on the west bank at the common bridgehead.
    wall = Wall(theatre, d["west"][4], d["west"][5])
    for i in range(16):
        t = i / 16
        wall.block(12 * t, 12 * (t + 0.0625), -0.37, 0.37, -0.5 - 2.25 * (2 * t - 0.94) ** 2, 0.02, STONE)
    for f in (0.08, 0.92):
        x, y = [u + f * (v - u) for u, v in zip(a[-1], b[-1])]
        axis(theatre, x, y).ring(0, 0, -3.6, -0.47, 0.84, 0.83)
    return timber, ital, theatre, stable


def tree():
    b = Batch()
    q = axis(b, 0, 0)
    q.block(-0.19, 0.19, -0.19, 0.19, 0, 4, STONE, True, False)
    q.ring(0, 0, 0, 5, 0.235, 0.12, SLATE, 8)
    for i in range(4):
        t = i * pi / 2
        p = (cos(t) * 2, sin(t) * 2, 6 + i * 0.67)
        rod(q, (0, 0, 2.4 + i * 0.4), p, 0.115)
        solid(q, *p, 2.24, 2.24, 2.7, PLASTER, 6)
    solid(q, 0, 0, 9.3, 2.77, 2.77, 3.42, PLASTER, 8)
    return b


def lane(b, line, z, width):
    for p, q in zip(line, line[1:]):
        w = Wall(b, p, q)
        w.block(-0.26, w.length + 0.26, -width, width, z - 0.022, z, PLASTER)


def grounds(d, slab):
    green, oval = Batch(), Batch()
    park = d["C03"][0]
    pond = d["CPond"][0]
    slab(green, [park, pond], -0.18, 0.026, SLATE, False)
    slab(green, [pond], -1.6, -0.88, RIVER, False)
    for a, b in edges(pond):
        w = Wall(green, a, b)
        w.block(0, w.length, -0.18, 0.18, -1.05, 0.08, STONE, True)
    # Deck over a narrow arm of the pond, with clear approaches.
    w = Wall(green, *d["footbridge"])
    w.block(0, w.length, -1.9, 1.9, -0.26, 0.15, STONE, True)
    for side in (-1, 1):
        fence(Wall(green, w.at(0, side * 1.87, 0)[:2], w.at(w.length, side * 1.87, 0)[:2]))
    paths = [
        [(1054, -452), (1055, -525), (1049, -578), (1066, -626), (1085, -651)],
        [
            (854, -562),
            (899, -558),
            (927, -530),
            (955, -509),
            (1000, -505),
            (1055, -525),
            (1100, -534),
            (1137, -512),
            (1153, -495),
        ],
        [
            (900, -452),
            (918, -490),
            (927, -530),
            (923, -566),
            (936, -604),
            (974, -634),
            (1022, -639),
            (1066, -626),
            (1114, -627),
            (1151, -604),
            (1176, -564),
            (1137, -512),
            (1124, -466),
            (1112, -443),
        ],
        [(887, -651), (934, -646), (974, -634)],
        [(918, -490), (970, -472), (1054, -452)],
    ]
    for i, path in enumerate(paths):
        lane(green, path, 0.047 + i * 0.002, 2.5 if i == 0 else 1.9)
    for i in range(19, 52):
        if i in (33, 34):
            continue
        w = Wall(green, park[i], park[i + 1])
        fence(w, 2.58, 0.29)
        w.ring(0, 0, 0, 2.94, 0.39, 0.39, STONE)
        w.ring(0, 0, 2.94, 3.42, 0.51, 0.12, SLATE)
        for j in range(max(1, round(w.length / 2.1))):
            x = (j + 0.5) * w.length / max(1, round(w.length / 2.1))
            for s in (-1, 1):
                rod(w, (x, 0, 1.11), (x + s * 0.68, 0, 2.43), 0.053)
    # Two unobstructed axial walks and an oval promenade, without the later statue.
    sq = d["C04"][0]
    slab(oval, [sq], -0.15, 0.05, SLATE, False)
    loop = [(1054 + 80 * cos(i * pi / 40), -245 + 47 * sin(i * pi / 40)) for i in range(81)]
    lane(oval, loop, 0.068, 2.65)
    lane(oval, [(1054, -298), (1054, -191)], 0.071, 4.3)
    lane(oval, [(967, -245), (1142, -245)], 0.074, 3.25)
    for a, b in edges(sq):
        if abs(a[0] - 1054) > 8 and abs(a[1] + 245) > 7:
            w = Wall(oval, a, b)
            w.block(0, w.length, -0.15, 0.15, 0, 0.12, STONE, True)

    def near(p, a, b):
        v = (b[0] - a[0], b[1] - a[1])
        t = max(0, min(1, sum((x - y) * z for x, y, z in zip(p, a, v)) / sum(z * z for z in v)))
        return dist(p, (a[0] + t * v[0], a[1] + t * v[1])) < 5

    garden = []
    for i in range(38):
        for j in range(23):
            p = (852 + i * 11 + sin(j * 3 + i) * 2.5, -659 + j * 11 + cos(i * j + 0.7) * 2)
            if not all(
                inside((p[0] + a, p[1] + b), park) and not inside((p[0] + a, p[1] + b), pond)
                for a in (-5, 5)
                for b in (-5, 5)
            ):
                continue
            if inside(p, pond) or abs(p[0] - 1054) < 10 or dist(p, (1085, -666)) < 22:
                continue
            if any(near(p, a, b) for line in paths for a, b in zip(line, line[1:])):
                continue
            if p[0] > 1143 and abs(p[1] + 495) < 6:
                continue
            garden.append((*p, 0.024, (i * 73 + j * 41) % 360, 0.82 + 0.16 * cos(i * 3 + j)))
    trees = []
    for i in range(44):
        t = i * pi / 22
        for radius in (1, 0.72):
            x, y = 1054 + 73 * radius * cos(t), -245 + 39 * radius * sin(t)
            if abs(x - 1054) > 11 and abs(y + 245) > 6:
                trees.append((x, y, 0.04, i * 83 % 360, 0.79))
    return green, oval, garden, trees


def generate(export, roof, slab, xyz):
    d = survey()
    cfg = load("mikhail.json")
    out = {}

    def put(k, b, p):
        out[k] = export(k, b, p)

    for k, b, p in zip(
        ["CWest", "CEast", "CWater"], terrain(d, slab), [(715, -401), (1060, -442), (806, -440)]
    ):
        put(k, b, p)
    for k, b in zip(["C11", "C12", "C13", "C14"], bridges(d, slab)):
        put(k, b, d[k][0][0])
    put("C01", saviour(), (830, -512))
    put("C02", palace(d["C02"], roof), (1053, -416))
    put("C05", pavilion(), (1085, -666))
    put("C06", sacristy(), (828.5, -607.4))
    park, sq, garden, trees = grounds(d, slab)
    put("C03", park, (1040, -549))
    put("C04", sq, (1054, -245))
    # Reuse one tree mesh for both clusters with an origin in the sector.
    out["CTrees"] = repeat_mesh(export, xyz, "CTrees", tree(), trees + garden)
    court = Batch()
    for a, b in [(998, 1046), (1060, 1108)]:
        w = Wall(court, (a, -324), (b, -324))
        fence(w, 3.95, 0.28)
        for i in range(9):
            x = i * w.length / 8
            w.block(x - 0.33, x + 0.33, -0.36, 0.36, 0, 4.1, STONE, True)
            w.ring(x, 0, 4.1, 4.48, 0.46, 0.32)
        x = w.length if a == 998 else 0
        w.block(x - 0.84, x + 0.84, -0.83, 0.83, 0, 5.08, STONE, True)
        w.ring(x, 0, 5.08, 5.46, 1, 0.91)
        solid(w, x, 0, 5.84, 0.49, 0.49, 0.49)
    put("CCourt", court, (1053, -324))
    boxes = []
    for k in [*cfg, "C01", "C02", "C06"]:
        ring = d[k][0]
        x, y = zip(*ring)
        boxes.append((min(x), max(x), min(y), max(y), ring))
    for k, c in cfg.items():
        batch = building(k, c, d[k], boxes, roof)
        if k == "C08":
            w = axis(batch, 881, -283)
            w.block(-21, 21, -16, 16, 19, 25, PLASTER)
            w.block(-22, 22, -17, 17, 25, 25.58, SLATE)
        if k == "CFw235984453":
            w = axis(batch, 1180, -328)
            for i in range(8):
                order(w, (i - 3.5) * 3.3, 1.82, 0.4, 13, 0.64)
            w.block(-14, 14, 0, 3.23, 13.4, 15.2, STONE)
            w.pediment(0, 15.15, 27, 3, 3.28)
        put(k, batch, d[k][0][0])
    return out
