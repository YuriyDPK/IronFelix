"""Cross-engine probes in survey metres. Capsule radius .42, half-height .90."""

from base import *


def checks():
    paths = {}

    def path(key, pts):
        for j, (a, b) in enumerate(zip(pts, pts[1:])):
            paths[key + str(j)] = [True, ue(*a, 1.205), ue(*b, 1.205)]

    for k in GATES:
        w, L = gateframe(Body(), k)
        for i in [-1, 0, 1]:
            path(k + str(i) + "_", [w.p(i, -4.5, 0)[:2], w.p(i, L + 4.5, 0)[:2]])
        for s in [-1, 1]:
            paths[k + "Wall" + str(s)] = [
                False,
                ue(*w.p(0, L * 0.5, 1.17)),
                ue(*w.p(s * 3, L * 0.5, 1.17)),
            ]
    a, b = PLAN["BRIDGES"]["John"][1:3]
    path("Bridge", [b, a, (530.19, 1555.41), (522, 1536), (451.11, 1506.61)])
    path(
        "PeterAlley",
        [
            (430.17, 1500.43),
            (406, 1494),
            (310, 1454),
            (273, 1432),
            (211, 1402),
            (189, 1419),
            (172, 1428),
            (147, 1395),
        ],
    )
    path("NevaAlley", [(310, 1454), (310, 1404), (314, 1379), (331.12, 1347.2)])
    path("Commandant", [(231, 1391), (237.5, 1383), (245, 1369)])
    path("Engineers", [(375, 1467), (377.5, 1460), (382.5, 1452), (385, 1440)])
    path("KronverkExit", [(270, 1589), (270, 1636)])
    path("VasilyExit", [(30, 1329), (-3, 1316)])
    path("NicholasExit", [(94.55, 1484.11), (63, 1513)])
    supports = {}
    for name, (expected, a, b) in paths.items():
        if expected:
            for j in range(1 + math.ceil(math.dist(a, b) / 500)):
                x, y, _ = mix(a, b, j / math.ceil(math.dist(a, b) / 500))
                supports[name + "_" + str(j)] = [x, y, 13.5]
    return paths, supports


def stairpoints():
    result = {}
    for k, i, j in [("Nevskaya", 80, "Neva"), ("Kronverkskaya", 5, "Kronverk")]:
        g = Body()
        v, L = gateframe(g, j)
        w = g.wall(CITY["walls"]["Fort"][2][i], v.p(3.59, L, 0)[:2])
        result[k] = [
            ue(*w.p(w.w - 21 + 0.36 * (n + 0.5), -1.6, 0.165 + (0.1611) * (n + 1)))
            for n in range(50)
        ]
    v, _ = gateframe(Body(), "Neva")
    result["Landing"] = [
        ue(*v.p(0, -9.6 - 0.43 * (j + 0.5), 0.18 - (j + 1) * 0.172)) for j in range(15)
    ]
    return result


def review_limits():
    """Only for the standalone walk. No adjoining city terrain or water in this scene."""
    shore = CITY["land"][2]
    v, _ = gateframe(Body(), "Neva")

    def pier(x, y):
        return v.p(x, y, 0)[:2]

    deck = Body().wall(*PLAN["BRIDGES"]["John"][1:3])

    def edge(y):
        return deck.p(deck.w + 1, y, 0)[:2]

    def y_of(p):
        return (p[1] - deck.y) * deck.c - (p[0] - deck.x) * deck.s

    a, b = shore[60], shore[61]

    def crossing(y):
        return mix(a, b, (y - y_of(a)) / (y_of(b) - y_of(a)))

    ring = (
        shore[:47]
        + [
            pier(-5.3, -6.4),
            pier(-5.3, -16.2),
            pier(-7.23, -16.2),
            pier(-7.23, -18.95),
            pier(7.23, -18.95),
            pier(7.23, -16.2),
            pier(5.3, -16.2),
            pier(5.3, -6.3),
        ]
        + shore[50:61]
        + [crossing(-4.91), edge(-4.91), edge(4.91), crossing(4.91)]
        + shore[61:]
    )
    for a, b in edges(ring):
        yield ue(*mix(a, b), 0.25), span(a, b) + 0.16, math.degrees(
            math.atan2(b[0] - a[0], b[1] - a[1])
        )
