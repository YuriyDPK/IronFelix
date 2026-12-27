"""Shore, overland routes, John Bridge, Commandant's landing. No river mesh."""

from base import *
from collections import defaultdict


def cut(p, axis, value, sign):
    result = []
    for a, b in edges(p):
        left = (a[axis] - value) * sign >= 0
        right = (b[axis] - value) * sign >= 0
        if left:
            result.append(a)
        if left != right:
            result.append(mix(a, b, (value - a[axis]) / (b[axis] - a[axis])))
    return [b for a, b in edges(result) if span(a, b) > 0.002]


def ground(site):
    island = bench(site, False)
    total = 0
    for i in range(-2, 5):
        for j in range(9, 14):
            p = island
            for axis, k in enumerate([i, j]):
                p = cut(cut(p, axis, k * 128, 1), axis, (k + 1) * 128, -1)
            if not p:
                continue
            total += area(p)
            g = Body()
            pris(g, p, -4.1, 0.135, "Earth", True)
            site.put("Hare%02d_%02d" % (i + 2, j), g, "Ground", "r1576188")
    assert abs(total - area(island)) < 0.1, total
    banks = defaultdict(Body)
    for j, (a, b) in enumerate(edges(island)):
        if j == 60 or j == 61 or slope(j) or slope((j + 1) % len(island)):
            continue
        g = banks[round(a[0] / 144)]
        w = g.wall(a, b)
        if 43 <= j <= 55:
            w.box(-0.05, w.w + 0.05, -0.09, 0.45, -4.2, 0.184, "Quay", True)
            w.box(0, w.w, -0.14, 0.6, -0.21, 0.185, "Granite")
        else:
            # Sloped soil apron confined to the existing island.
            u = min(3, w.w * 0.28)
            w.box(
                -0.03,
                w.w + 0.03,
                -0.01,
                u,
                -4.17,
                0.146,
                "RoseDark" if j >= 55 else "Earth",
            )
            if 21 <= j <= 42:
                w.box(0, w.w, 0.06, 5.25, 0.134, 0.144, "Path")
    for i, g in banks.items():
        site.put("Shore%d" % (i + 2), g, "Ground", "r1576188")
    for i, (name, points, width) in enumerate(PLAN["ROADS"][-4:]):
        g = Body()
        for j, (a, b) in enumerate(zip(points, points[1:])):
            w = g.wall(a, b)
            z = 0.15 + 0.002 * i + 0.0005 * (j % 2)
            w.box(-0.41, w.w + 0.44, -width * 0.5, width * 0.5, 0.1, z, "Path")
            for s in (-1, 1):
                y = s * width * 0.5
                w.box(
                    -0.18, w.w + 0.22, y - 0.16, y + 0.16, 0.125, z + 0.022, "Granite"
                )
        site.put("Avenue" + str(i), g, "Ground", name)
    g = Body()
    for a, b, h in [
        ((128, 1365), (200, 1398), 13),
        ((191, 1397), (162, 1464), 18),
        ((172, 1415), (203, 1428), 9),
        ((217, 1400), (310, 1446), 8),
        ((315, 1433), (333, 1395), 6),
        ((118, 1457), (158, 1370), 7),
        ((285, 1497), (310, 1454), 8),
        ((92, 1421), (113, 1432), 6),
        ((40, 1332), (54, 1339), 4),
        ((103, 1474), (145, 1431), 5),
    ]:
        w = g.wall(a, b)
        w.box(0, w.w, -h / 2, h / 2, 0.11, 0.159 + (a[0] % 7) * 0.0004, "Cobbles")
    site.put("Square", g, "Ground", "Cathedral forecourt")


def bridge(site, far):
    g = Body()
    name, a, b, width = PLAN["BRIDGES"]["John"]
    w = g.wall(a, b)
    n = width / 2
    w.box(-1.3, w.w + 1.5, -n, n, -0.49, 0.18, "Deck", not far)
    for j in range(11):
        x = j * w.w / 10
        abut = j <= 3 or j >= 9
        if abut:
            w.box(x - 0.93, x + 0.93, -n + 0.35, n - 0.35, -4.4, -0.48, "Quay")
            if j < 3 or j == 9:
                for s in [-1, 1]:
                    y = s * (n - 0.53)
                    w.arc(
                        x + w.w / 20,
                        -3.49,
                        w.w / 20 - 0.78,
                        2.52,
                        0.55,
                        y - 0.22,
                        y + 0.22,
                        "Lime",
                        14 if not far else 7,
                    )
        else:
            w.box(x - 0.36, x + 0.36, -n, n, -1.05, -0.45, "Wood")
            for y in range(-4, 5, 2):
                w.box(x - 0.16, x + 0.16, y - 0.15, y + 0.15, -4.4, -0.84, "Wood")
            if not far:
                for s in [-1, 1]:
                    for d in [-1, 1]:
                        w.rod(x, -2.61, x + d * 3.47, -0.5, s * 4, 0.14, "Wood")
    if not far:
        for s in (-1, 1):
            w.box(
                0.12,
                w.w - 0.06,
                min(s * 3.1, s * n),
                max(s * 3.1, s * n),
                0.17,
                0.264,
                "Wood",
                True,
            )
            w.box(
                0.12, w.w - 0.06, 3.04 * s - 0.06, 3.04 * s + 0.06, 0.17, 0.285, "Wood"
            )
            for j in range(4, 9):
                x = j * w.w / 10
                w.rod(x - 1.43, -0.47, x, -3.17, s * 4.77, 0.16, "Wood")
            y = s * (n - 0.22)
            w.box(-0.4, w.w + 0.2, y - 0.13, y + 0.13, 0.14, 1.31, None, True)
            w.box(0, w.w, y - 0.1, y + 0.1, 0.11, 0.46, "Wood")
            for i in range(60):
                w.instance("Fence", (i + 0.5) * w.w / 60, y, 0.34, w.w / 150, 1, 1)
            for i in range(7):
                x = w.w * i / 6
                w.lathe(
                    x,
                    y,
                    [
                        (0.18, 0.19),
                        (0.99, 0.16),
                        (1.2, 0.085),
                        (3.3, 0.056),
                        (3.5, 0.18),
                    ],
                    "Black",
                )
                w.lathe(x, y, [(3.5, 0.23), (4.08, 0.32)], "Glass", 6)
                w.lathe(x, y, [(4.08, 0.42), (4.41, 0.06)], "Black", 6)
    site.put("FarBridge" if far else "JohnBridge", g, "Bridge", "FExtPBridgeJohn", far)
    g = Body()
    v, L = gateframe(g, "Neva")
    v.box(-5.3, 5.3, -9.6, 0, -3.8, 0.181, "Granite", not far)
    for i in range(15):
        y = -9.6 - i * 0.43
        v.box(-5.25, 5.25, y - 0.431, y, -3.92, 0.18 - (i + 1) * 0.172, "Quay", not far)
    v.box(-7.3, 7.3, -19.05, -16.03, -4, -2.4, "Granite", not far)
    for s in [-1, 1]:
        x = s * 5.49
        v.box(x - 0.47, x + 0.47, -16.35, -1, -4, 0.59, "RoseGrey", not far)
        for y in [-7, -9.59, -15.86]:
            v.box(x - 0.57, x + 0.57, y - 0.52, y + 0.52, 0.42, 1.06, "Quay")
    site.put("FarLanding" if far else "Landing", g, "South", "Commander pier", far)


def slope(j):
    # Radial sections preserve every outline vertex. End at the retaining quay.
    return (
        0.073 * min(1, max(0, (39 - j) / 9))
        if j <= 39
        else 0 if j <= 61 else 0.073 * min(1, (j - 61) / 7)
    )


def bench(site, far):
    shore = CITY["land"][2]
    p = [
        mix(
            a,
            (
                a[0] + (205 - a[0]) * min(1, max(0, (22 - i) / 9)) if i < 40 else 205,
                1400,
            ),
            slope(i),
        )
        for i, a in enumerate(shore)
    ]
    groups = defaultdict(Body)
    measured = 0
    for i, (a, b) in enumerate(edges(shore)):
        j = (i + 1) % len(shore)
        if not (slope(i) or slope(j)):
            continue
        g = groups[round(a[0] / 155)]
        h = lambda k: 0.135 - 2.85 * min(1, slope(k) / 0.062)
        outline = [(*a, h(i)), (*b, h(j)), (*p[j], 0.135), (*p[i], 0.135)]
        for idx in ((0, 1, 2), (0, 2, 3)):
            top = [outline[k] for k in idx]
            ar = area([q[:2] for q in top])
            if abs(ar) < 1.0e-6:
                continue
            assert ar > 0, (i, ar)
            measured += ar
            prism = [(x, y, -4.1) for x, y, z in top] + top
            g.add(
                prism,
                [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)],
                "Path" if i < 39 else "Earth",
            )
            if not far:
                g.hulls.append(prism)
    assert abs(area(shore) - area(p) - measured) < 0.05
    for i, g in groups.items():
        site.put(
            ("Far" if far else "") + "Bank%d" % (i + 2), g, "Ground", "r1576188", far
        )
    return p
