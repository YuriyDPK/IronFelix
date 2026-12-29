"""Shared positions for gameplay starts, probes and integration metadata. No gameplay logic."""

from institute import *

I = institute(Body())
C = church(Body())


def cm(v, *p):
    return ue(*v.p(*p))


def anchors(level):
    data = {}

    def add(name, v, x, y, z, yaw=0):
        angle = 90 - degrees(atan2(v.s, v.c)) - yaw
        data[name] = dict(
            floor_cm=cm(v, x, y, z),
            location_cm=cm(v, x, y, z + 0.98),
            yaw=(angle + 180) % 360 - 180,
        )

    if level in ["Exterior", "Interior", "Grounds"]:
        add("Guard_GateNorth", I, -3.04, -64, 0.055, 270)
        add("Guard_GateSouth", I, 3.04, -64, 0.055, 270)
        add("Transport_Avenue", I, 0, -103, 0.055, 90)
        add("NPC_Queue", I, 1.9, -17, 0.165, 90)
        add("Guard_Arcade", I, -3.98, -6.22, F1, 270)
        add("NPC_Pilgrim", C, 2.1, -58, 0.165, 90)
        add("NPC_Monastery", C, 2.6, -131, 0.055, 90)
    if level in ["Interior", "Story"]:
        add("Guard_Entrance", I, 2.96, 5, F1, 180)
        add("NPC_Delegate", I, 98.61, 0.12, F2, 270)
        add("Story_Rostrum", I, 98.72, -32.84, F2 + 0.337, 90)
        add("Guard_Reception", I, -94.89, -4, F3, 90)
        add("Guard_Secretary", I, -95.31, -6.06, F3, 90)
        add("NPC_Telegraph", I, -108.16, -28.49, F3)
        add("Story_Chairman", I, -92.31, -36.17, F3)
        add("Story_Reporter", I, -102.8, -13.1, F3, 180)
    if level == "VRC":
        add("Story_Messenger", I, -3.04, 16, F3, 90)
    if level == "Guard":
        add("Guard_Duty", I, 3.06, 17, F1, 90)
    return data


def entry(level):
    v, x, y, z, a = {
        "Exterior": (I, 0, -52, 1.34, 88.6),
        "Interior": (I, 0, 4.96, F1 + 1.23, 88.6),
        "VRC": (I, -3.35, 15, F3 + 1.23, 88.6),
        "Guard": (I, 4.38, 14.7, F1 + 1.23, 88.6),
    }[level]
    return cm(v, x, y, z), a


def sources(level):
    if level == "Interior":
        yield from [
            (x, 12, z + 3.03, 9, 38) for z in [F1, F2, F3] for x in range(-102, 103, 12)
        ]
        yield 0, 5, F1 + 3.06, 9.3, 103
        for z in [F1, F2, F3]:
            yield 0, 19, z + 3.29, 8.9, 68
            for y in range(-36, 10, 9):
                yield -98.02, y, z + 3.07, 6.6, 26
        for x in [89, 98.69, 108]:
            for y in [4, -6, -16, -26, -34]:
                yield x, y, 11.86, 11.5, 238
        for x, ys in [
            (-105, [-34, -28, -22, -16, -11, -4, 1, 7]),
            (-91, [-34, -23, -15, -7, 3]),
        ]:
            for y in ys:
                yield x, y, 14.63, 7.89, 85
        yield -91.08, -34.96, 13.21, 3.5, 14
    if level in ("VRC", "Guard"):
        z = F3 if level == "VRC" else F1
        for x, y in [(-3, 18.5), (4.59, 18.5), (0, 11)]:
            yield x, y, z + 3, 8.3, 97


def checks(level):
    paths, supports = {}, {}

    def path(label, v, a, b, h, clear=True):
        paths[label] = (clear, cm(v, *a, h + 1.19), cm(v, *b, h + 1.19))

    def pad(label, v, x, y, h):
        supports[label] = cm(v, x, y, h)

    if level in ["Exterior", "Interior"]:
        path("entryGate", I, (0, -91), (0, -13), 0.165)
        path("grille", I, (11, -71), (11, -59), 0.165, False)
        path("arcade", I, (0, -8.33), (0, -1.2), F1)
        path("pier", I, (0, -5), (3, -5), F1, False)
        path("northWalk", I, (-74, -46), (-98, -46), 0.165)
        for s, a in [("Gate", -73), ("Walk", -18), ("Side", -46)]:
            pad(s, I, -98 if s == "Side" else 0, a, 0.13)
        for label, x, y in [("Back", -42, 31), ("Forecourt", 0, -32)]:
            pad(label, I, x, y, 0)
    if level == "Exterior":
        path("cathedralAxis", C, (0, -177), (0, -47), 0.165)
        path("monasteryGate", C, (7, -164), (7, -151), 0.165, False)
        path("churchWest", C, (0, -44.12), (0, -42.08), 2.115)
        path("churchPortal", C, (0, -42), (0, -38), 2.115, False)
        path("closed", I, (0, -1.2), (0, 2.6), F1, False)
        for y in [-163, -135, -60, -42]:
            pad(str(y), C, 0, y, 2.115 if y == -42 else 0.117)
    if level == "Interior":
        path("open", I, (0, -8.3), (0, 12.25), F1)
        path("northDoor", I, (-98.3, -40.87), (-98.3, 11.82), F1)
        path("hall", I, (98.7, 12), (98.7, -28.5), F2)
        path("dais", I, (98.68, -31.06), (98.68, -33.5), F2 + 0.337, False)
        path("northOffice", I, (-98.04, 12), (-98.04, -37), F3)
        path("office", I, (-98.04, -34.34), (-92.61, -34.34), F3)
        path("partition", I, (-93.1, -33), (-93.1, -31), F3, False)
        path("reception", I, (-98.04, 3.82), (-91.4, 3.82), F3)
        path("red", I, (-98.04, -13.75), (-102.38, -13.75), F3)
        path("telegraph", I, (-98.04, -28.64), (-104.85, -28.64), F3)
        for i, h in enumerate([F1, F2, F3]):
            path("corridor" + str(i), I, (-102, 12), (102, 12), h)
            pad("mid" + str(i), I, 0, 12, h)
            if i < 2:
                pad("landing" + str(i), I, 0, 21.52, (h + [F2, F3][i]) / 2)
    if level == "VRC":
        path("first", I, (-3.35, 11), (-3.35, 18.56), F3)
        path("second", I, (-3.35, 18.52), (5.5, 18.52), F3)
    if level == "Guard":
        path("room31", I, (-4.48, 11), (-4.48, 17.74), F1)
        path("duty", I, (4.33, 11), (4.33, 14.9), F1)
    for key, r in anchors(level).items():
        supports[key] = r["floor_cm"]
        x, y, z = r["location_cm"]
        paths["space_" + key] = (True, [x, y, z], [x, y, z + 8])
    return paths, supports


def stairpoints(level):
    points = {}

    def add(k, v, x, y, z, h, n, d):
        points[k] = [cm(v, x, y + (i + 0.5) * d, z + h * (i + 1) / n) for i in range(n)]

    if level in ["Exterior", "Interior"]:
        add("Main", I, 0, -12.46, 0.165, F1 - 0.165, 9, 0.41)
        add("North", I, -98.3, -44.45, 0.165, F1 - 0.165, 9, 0.36)
    if level == "Exterior":
        for i, r in [(0, 39.77), (1, 28), (3, 28)]:
            v = facing(C, 0, 0, i * pi / 2)
            add("Church" + str(i), v, 0, -r - 6.18, 0.165, 1.95, 13, 0.37)
    if level == "Interior":
        for j, (z, t) in enumerate([(F1, F2), (F2, F3)]):
            u = facing(I, -102, -34.2, pi / 2)
            for label, v, x, y, d in [
                ("Main", I, -2.86, 14, 0.39),
                ("North", u, -1.54, 0, 0.341),
            ]:
                add(label + str(j) + "A", v, x, y, z, (t - z) / 2, 16, d)
                add(
                    label + str(j) + "B",
                    v.sub(0, -1, y + 16 * d),
                    x,
                    0,
                    (z + t) / 2,
                    (t - z) / 2,
                    16,
                    d,
                )
        add("Rostrum", I.sub(0, -1), -98.8, 29.8, F2, 0.337, 2, 0.5)
    return points
