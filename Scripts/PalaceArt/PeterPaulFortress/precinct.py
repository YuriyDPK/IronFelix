"""Buildings behind the curtains. Courtyard wings have separate convex hulls."""

from parts import *
from random import Random


def face(w, h, n, mat, style, door=False, gap=0, axes=None):
    L = w.w
    w.box(0, L, -0.155, 0.09, 0.04, 0.89, "Quay")
    w.box(-0.07, L + 0.07, -0.201, 0.06, 0.85, 1.04, "Lime")
    for dz, d in [(h - 0.74, 0.19), (h - 0.46, 0.27), (h - 0.22, 0.39)]:
        w.box(-0.06, L + 0.06, -d, 0.09, dz, dz + 0.21, "Chalk")
    count = max(1, round(L / (3.02 if style == "Barred" else 4.12)))
    if axes:
        count = axes
    if door and count % 2 == 0:
        count += 1
    for j in range(n):
        b = j * h / n
        if j:
            w.box(0, L, -0.19, 0.045, b - 0.16, b + 0.12, "Chalk")
        for i in range(count):
            x = L * (i + 0.5) / count
            if abs(x - L * 0.5) < gap:
                continue
            if door and i == count // 2 and not j:
                w.instance("Portal", x, -0.21, 0.2, 1.17, 1, 1.15)
                for dx in (-1.29, 1.29):
                    w.box(x + dx - 0.16, x + dx + 0.16, -0.31, 0, 0.91, 4, "Chalk")
                w.box(x - 1.62, x + 1.62, -0.54, 0.04, 4, 4.24, "Chalk")
            elif L > 2.65:
                key = "Sash" if j and style == "Fan" else style
                w.instance(
                    key,
                    x,
                    0,
                    b + 1.38 if not j else b + 0.81,
                    min(1, L / count * 0.257),
                    1,
                    (h / n - 2.16) / (3.63 if key == "Fan" else 2.85),
                )
    for x in [0.34, L - 0.34]:
        w.box(x - 0.28, x + 0.28, -0.174, 0.02, 0.78, h - 0.41, "Lime")
        if style != "Barred":
            for j in range(2, int(h / 0.49) - 1):
                w.box(
                    x - 0.33,
                    x + 0.33,
                    -0.24,
                    -0.151,
                    j * 0.49,
                    j * 0.49 + 0.45,
                    "Chalk",
                )


def wing(
    g,
    a,
    b,
    c,
    d,
    h,
    n,
    mat,
    style,
    far,
    door=False,
    rise=2.84,
    roof="Slate",
    inside=False,
    gap=0,
):
    p = [a, b, c, d]
    pris(g, p, 0.04, h, mat, not far)
    w = g.wall(a, b)
    if area(p) < 0:
        w = g.wall(b, a)
    # A mitred ridge shared by adjoining wings.
    verts = [(*x, h - 0.02) for x in p] + [
        (*mix(x, y), h + rise) for x, y in [(a, d), (b, c)]
    ]
    fs = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)]
    g.add(verts, fs if area(p) > 0 else [t[::-1] for t in fs], roof)
    if far:
        return
    face(w, h, n, mat, style, door, gap)
    if inside:
        t = g.wall(c, d) if area(p) > 0 else g.wall(d, c)
        face(t, h, n, mat, "Sash")
    if span(a, b) > 19 and style != "Barred":
        for j in range(1, round(span(a, b) / 17) + 1):
            x, y = mix(mix(a, d), mix(b, c), j / (round(span(a, b) / 17) + 1))
            v = facing(g.wall(), x, y)
            v.box(-0.52, 0.52, -0.43, 0.43, h + 0.37, h + rise + 1.25, "Clay")
            v.box(-0.65, 0.65, -0.55, 0.55, h + rise + 1.14, h + rise + 1.43, "Lime")


def house(
    g,
    a,
    b,
    depth,
    h,
    n,
    mat,
    style,
    far,
    door=True,
    rise=2.8,
    roof="Slate",
    gap=0,
    axes=None,
):
    w = g.wall(a, b)
    w.box(0, w.w, 0, depth, 0.02, h, mat, not far)
    hip(w, -0.34, w.w + 0.34, -0.33, depth + 0.33, h, rise, roof, not far)
    if not far:
        for i, (p, q) in enumerate(edges(rect(w, 0, w.w, 0, depth))):
            face(
                g.wall(p, q),
                h,
                n,
                mat,
                style,
                door and i == 0,
                gap if i == 0 else 0,
                axes if i == 0 else None,
            )
    return w


def put(site, key, g, section, ref, far):
    site.put(("Far" if far else "") + key, g, section, ref, far)


def mint(site, far):
    g = Body()
    w = g.wall((158.6, 1311.65), (109.1, 1432.24))
    L = w.w
    for a, b in [(0, L / 2 - 13), (L / 2 + 13, L)]:
        wing(
            g,
            *rect(w, a, b, 0, 13.4),
            10.02,
            2,
            "Ochre",
            "Fan",
            far,
            False,
            3.2,
            inside=True
        )
    v = house(
        g,
        w.p(L / 2 - 13, -4.41, 0)[:2],
        w.p(L / 2 + 13, -4.41, 0)[:2],
        18,
        12.41,
        2,
        "Ochre",
        "Fan",
        far,
        False,
        3.36,
        "Slate",
        10.9,
    )
    if not far:
        mint_letters(v)
        for x in [2, 24]:
            v.box(x - 0.41, x + 0.41, -0.36, 0.06, 1, 11.86, "Chalk")
        for i in range(5):
            x = 5 + i * 4
            v.instance(
                "Portal" if i == 2 else "Fan",
                x,
                -0.035,
                0.25 if i == 2 else 1.21,
                1.34,
                1,
                1.37 if i == 2 else 1.07,
            )
            v.instance("Sash", x, 0, 6.54, 1.22, 1, 1.06)
        v.box(-0.31, 26.31, -0.42, 0.09, 10.96, 11.27, "Chalk")
        v.prism([(-0.24, 12.21), (26.24, 12.21), (13, 15.72)], -0.58, 0.12, "Lime")
        for s in [-1, 1]:
            v.rod(13, 15.84, 13 + s * 13.53, 12.22, -0.76, 0.18, "Chalk", 0.91)
        v.arc(13, 13.74, 0.81, 0.81, 0.21, -0.85, -0.59, "Chalk", 18, 0, 2 * pi)
        for j in range(6):
            v.box(
                9.2,
                16.8,
                -3.21 + j * 0.46,
                0.02,
                0.12,
                0.28 + 0.15 * j,
                "Granite",
                True,
            )
    for x, y in [(156.22, 1304.04), (104.14, 1435.96)]:
        r = 7.1
        t = facing(g.wall(), x, y)
        t.lathe(0, 0, [(0.01, r), (10.7, r), (11.16, r + 0.42)], "Ochre", 24)
        t.lathe(
            0,
            0,
            [
                (11.16, r + 0.41),
                (12.47, r - 0.23),
                (13.48, r - 1.45),
                (14.59, r - 3.51),
                (15.02, 1.12),
            ],
            "Slate",
            24,
        )
        t.lathe(0, 0, [(14.99, 0.65), (23.37, 0.47), (23.66, 0.59)], "Clay", 12)
        if not far:
            for j in range(12):
                u = facing(t, 0, 0, j * pi / 6 + pi / 24)
                u.instance("Fan", 0, -7.07, 2.4, 0.85, 1, 1.29)
                u.box(-1.6, 1.6, -7.13, -6.84, 8.35, 8.73, "Chalk")
                u.box(-1.92, 1.92, -7.37, -6.85, 10.5, 10.92, "Chalk")
            for j in range(3):
                facing(t, 0, 0, j * pi / 3).box(-6, 6, -3.54, 3.54, 0, 10.6, None, True)
    # The two western service yards stop short of the Vasilyevsky exit.
    for a, b, width in [
        ((82, 1280), (153, 1284), 13),
        ((79, 1313), (68, 1341), 13),
        ((58, 1352), (117, 1378), 13),
        ((48, 1372), (101, 1397), 12),
        ((103, 1425), (62, 1406), 11),
        ((121, 1356), (79, 1339), 12),
    ]:
        house(g, a, b, width, 8.99, 2, "Lime", "Sash", far, False, 2.23)
    put(site, "Mint", g, "Mint", "r2071372", far)


def courts(site, far):
    for key, pair, h, rise, mat in [
        (
            "Engineers",
            [(344, 1444), (368, 1396), (421, 1442), (411, 1476)],
            6.12,
            4.9,
            "Ochre",
        ),
        (
            "Commandant",
            [(206, 1368), (220, 1337), (283, 1368), (269, 1398)],
            7.18,
            4.02,
            "Lime",
        ),
    ]:
        g = Body()
        inring = (
            [(362, 1443), (375, 1414), (409, 1443), (403, 1462)]
            if key == "Engineers"
            else [(220, 1363), (227, 1353), (269, 1375), (263, 1385)]
        )
        for i in range(4):
            j = (i + 1) % 4
            a, b, c, d = pair[i], pair[j], inring[j], inring[i]
            if i == 3:
                # Through arch to a walkable courtyard. Split around the passage.
                u = g.wall(a, b)
                l, r = 0.5 - 2.52 / u.w, 0.5 + 2.52 / u.w
                x, y = mix(a, b, l), mix(a, b, r)
                q, p = mix(d, c, 0.5 - 2.65 / span(c, d)), mix(
                    d, c, 0.5 + 2.65 / span(c, d)
                )
                wing(g, a, x, q, d, h, 1, mat, "Fan", far, False, rise, "Green", True)
                wing(g, y, b, c, p, h, 1, mat, "Fan", far, False, rise, "Green", True)
                pris(g, [x, y, p, q], 4.63, h, mat, not far)
                v = g.wall(x, y)
                hip(v, -0.2, 5.25, -0.2, span(x, q), h, rise, "Green", False)
                if not far:
                    v.arc(2.52, 2.16, 2.52, 2.52, 0.32, -0.28, 0.05, "Chalk", 16)
                    for x0 in [-0.25, 5.29]:
                        column(v, x0, -0.17, 0.16, h - 0.24, 0.28)
                    v.prism(
                        [(-0.64, h), (5.68, h), (2.52, h + 1.96)], -0.38, 0.07, "Ochre"
                    )
                    for k in (-1, 1):
                        v.rod(2.52, h + 2.02, 2.52 + k * 3.27, h, -0.51, 0.132, "Chalk")
            else:
                staff = key == "Commandant"
                wing(
                    g,
                    a,
                    b,
                    c,
                    d,
                    9.16 if staff else h,
                    2 if staff else 1,
                    mat,
                    "Fan",
                    far,
                    i == 1,
                    3.04 if staff else rise,
                    "Green",
                    True,
                )
        put(site, key, g, "Court", CITY["lots"]["FExtP" + key]["ref"], far)


def gaol(site, far):
    g = Body()
    a = [(29, 1205), (89, 1225), (91, 1268), (63, 1282), (28, 1267)]
    b = [
        (46.91, 1225.14),
        (76.17, 1235.72),
        (77.05, 1256.14),
        (55.9, 1269.8),
        (41.29, 1256.9),
    ]
    for i in range(5):
        j = (i + 1) % 5
        wing(
            g,
            a[i],
            a[j],
            b[j],
            b[i],
            9.81,
            2,
            "Lime",
            "Barred",
            far,
            i == 2,
            2.63,
            "Slate",
            True,
        )
    put(site, "Gaol", g, "West", "r227969 inner 1 / 1870–72", far)


def boat(site, far):
    g = Body()
    w = house(
        g,
        (163.14, 1457.45),
        (168.89, 1444.38),
        10.22,
        7.53,
        1,
        "Ochre",
        "Sash",
        far,
        False,
        1.88,
        "Green",
        10,
    )
    if not far:
        for i in range(3):
            x = w.w * (i + 0.5) / 3
            w.instance("Sash", x, -0.016, 1.57, 1.23, 1, 1.47)
            w.arc(x, 5.52, 1.46, 1.02, 0.16, -0.29, 0.07, "Chalk")
        for i in range(4):
            x = w.w * i / 3
            w.box(x - 0.26, x + 0.26, -0.33, 0.02, 0.97, 7.16, "Chalk")
        for u in [facing(w, 0, 5.11, -pi / 2), facing(w, w.w, 5.11, pi / 2)]:
            canopy(u, 0, 4.02, 5.31, 0.86, 2.84)
            u.instance("Portal", 0, -0.18, 0.18, 1.16, 1, 1.19)
        w.box(6.43, 7.8, 4.49, 5.75, 9.12, 10.03, "Quay")
        figure(w, 7.12, 5.1, 10.03, 2.19, "Terra")
    put(site, "Boat", g, "Court", "r8857004", far)


def military(site, far):
    for key, p, depth, n, h, section, ref in [
        ("Guard", ((344, 1396), (323, 1385)), 12.22, 2, 9.82, "Court", "w30325199"),
        ("Arsenal", ((332, 1468), (413, 1508)), 9.18, 1, 6.14, "Court", "w30325184"),
        ("Barracks", ((313, 1510), (383, 1542)), 8.48, 2, 9.36, "North", "r3243797"),
        (
            "Treasury",
            ((208.745, 1505.262), (235.266, 1519.836)),
            23.38,
            2,
            10.03,
            "North",
            "w30325187",
        ),
        (
            "Officers",
            ((254.23, 1518.45), (290.3, 1536.39)),
            14.96,
            3,
            13.01,
            "North",
            "w30325189",
        ),
        (
            "Service",
            ((242.423, 1542.09), (254.75, 1548.21)),
            7.98,
            2,
            8.35,
            "North",
            "w30325186",
        ),
        ("Clergy", ((206, 1464), (237, 1478)), 14.73, 2, 9.96, "Court", "r2594686"),
        ("Stock", ((166, 1303), (167, 1290)), 24, 1, 6.31, "South", "r2594688"),
        ("Quarters", ((191, 1348), (175, 1340)), 26, 2, 9.32, "South", "r2594691"),
        ("Workshop", ((220, 1338), (212, 1334)), 53, 1, 5.93, "South", "w30325201"),
        ("Paymaster", ((179, 1374), (153, 1363)), 14, 2, 9.82, "South", "w30325209"),
        (
            "RifleOfficers",
            ((513, 1484), (534, 1448)),
            9.5,
            1,
            5.38,
            "East",
            "RGA VMF 3/l-35-6511",
        ),
        ("Ranks", ((-51, 1396), (-24, 1356)), 8.86, 2, 8.76, "West", "GMIS I-A-3819-i"),
        ("Auxiliary", ((-4, 1233), (-6, 1259)), 14.8, 2, 8.85, "West", "w30325178"),
        ("NorthStore", ((184, 1537), (220, 1553)), 27, 2, 8.89, "North", "r14293056"),
        ("Staff", ((186, 1465), (199, 1473)), 48, 3, 12.21, "Court", "r3257878"),
        ("WestStore", ((-40, 1356), (-82, 1412)), 15.5, 2, 9.36, "West", "r2594683"),
    ]:
        g = Body()
        w = house(
            g,
            *p,
            depth,
            h,
            n,
            "Lime" if key in ["Officers", "Stock", "Quarters", "Arsenal"] else "Ochre",
            "Fan" if key in ["Guard", "Arsenal", "Barracks", "Officers"] else "Sash",
            far,
            key != "Guard",
            3.17 if n > 1 else 2.67,
            "Green" if key in ["Guard", "Arsenal", "Staff"] else "Slate",
            axes=5 if key == "Guard" else None
        )
        if key == "Guard" and not far:
            canopy(w, w.w * 0.5, 5.99, 9.79, 1.98, 3.8)
            w.instance("Portal", w.w * 0.5, -0.35, 0.2, 1.09, 1, 1.14)
        if key == "Barracks":
            house(g, (303, 1556), (291, 1551), 43.1, h, 2, "Ochre", "Fan", far)
            house(g, (318, 1559), (303, 1558), 9, h, 2, "Ochre", "Sash", far)
        if key == "Staff":
            house(g, (197, 1510), (191, 1522), 19, h, 3, "Ochre", "Sash", far)
        put(site, key, g, section, ref, far)
    # The crescent-shaped western service building is not the Trubetskoy prison.
    g = Body()
    a = LOT["Prison"][0]
    for i, j, k, l in [
        (0, 2, 23, 25),
        (2, 3, 21, 23),
        (3, 7, 17, 21),
        (7, 9, 15, 17),
        (9, 11, 12, 15),
    ]:
        wing(
            g,
            a[i],
            a[j],
            a[k],
            a[l],
            9.66,
            2,
            "Lime",
            "Sash",
            far,
            False,
            2.77,
            "Slate",
            True,
        )
    if not far:
        # Kamenev's archive occupies the arc itself. The eastern risalit faces Vasily.
        v = g.wall(a[3], a[7])
        x = v.w * 0.5
        v.box(x - 5.7, x + 5.7, -0.85, 0.06, 0.12, 9.79, "Ochre")
        v.instance("Portal", x, -0.88, 0.18, 1.33, 1.2, 1.35)
        for t in [-4.3, -1.62, 1.62, 4.3]:
            column(v, x + t, -1.02, 0.35, 9.14, 0.36, "Lime")
        v.prism([(x - 6, 9.61), (x + 6, 9.61), (x, 11.49)], -1.6, 0.01, "Lime")
        for t in [-1, 1]:
            v.instance("Sash", x + t * 2.7, -0.89, 5, 1.04, 1, 1.15)
            v.rod(x, 11.56, x + t * 6.19, 9.63, -1.78, 0.16, "Chalk", 1.82)
        for i, j in [(0, 2), (2, 3), (7, 9), (9, 11)]:
            v = g.wall(a[i], a[j])
            for t in [0.18, 0.81]:
                column(v, t * v.w, -0.12, 0.46, 8.85, 0.26)
    put(site, "Archives", g, "West", "w23553390 / RGA VMF 3/l-35-5996", far)


def mint_letters(w):
    # Hand-drawn stroke lettering after the postcard 112520. x,z in a 4 x 6 cell.
    glyph = {
        "М": ["0006224640"],
        "О": ["103041453616050110"],
        "Н": ["0006", "0343", "4046"],
        "Е": ["46060040", "0333"],
        "Т": ["0646", "2620"],
        "Ы": ["06002031322303", "4046"],
        "Й": ["06004640", "172637"],
        "Д": ["001626364000"],
        "В": ["00063645443303", "3342413000"],
        "Р": ["00063645443303"],
        "Ъ": ["0616103041423313"],
    }
    label = "МОНЕТНЫЙ ДВОРЪ"
    for j, k in enumerate(label):
        for run in glyph.get(k, []):
            pts = [
                (
                    13 + (j - (len(label) - 1) / 2) * 1.13 + (int(a) - 2) * 0.154,
                    10.05 + int(b) * 0.129,
                )
                for a, b in zip(run[::2], run[1::2])
            ]
            for a, b in zip(pts, pts[1:]):
                w.rod(*a, *b, -0.51, 0.068, "Black", 0.18)
            if k == "Д":
                for i in [0, 4]:
                    x = 13 + (j - (len(label) - 1) / 2) * 1.13 + (i - 2) * 0.154
                    w.rod(x, 10.07, x, 9.91, -0.51, 0.061, "Black")


def garden(site):
    for seed in range(2):
        rng = Random(1917 + seed)
        g = Body()
        w = g.wall()
        pipe(
            w,
            [
                (0, 0, 0),
                (0.09, 0, 2),
                (0.04, 0.1, 4.23),
                (-0.21, 0.26, 6.53),
                (0.17, 0.18, 9.71),
            ],
            [0.24, 0.17, 0.138, 0.093, 0.027],
            "Bark",
            8,
        )
        for j in range(14):
            a = 2.4 * j
            t = rng.uniform(1.7, 3.66)
            z = 2.3 + j * 0.36
            v = facing(w, 0, 0, a)
            pipe(
                v,
                [
                    (0, 0.13, z),
                    (0.47, 0.08, z + 0.87),
                    (t * 0.72, 0.26, z + 1.55),
                    (t, -0.08, z + 3.46),
                ],
                [0.119, 0.09, 0.062, 0.015],
                "Bark",
                5,
            )
            for i in [-1, 1]:
                pipe(
                    v,
                    [
                        (0.72 * t, 0.26, z + 1.55),
                        (0.78 * t, i * 0.9, z + 2.01),
                        (t * 0.91, i * 1.22, z + rng.uniform(2.6, 4.14)),
                    ],
                    [0.043, 0.028, 0.008],
                    "Bark",
                    4,
                )
                pipe(
                    v,
                    [(0.78 * t, i * 0.9, z + 2.01), (0.69 * t, i * 1.29, z + 2.97)],
                    [0.022, 0.008],
                    "Bark",
                    4,
                )
        site.module("Linden%d" % seed, g)
    rng = Random(1917)
    for j, (a, b, n) in enumerate(
        [
            ((308, 1462), (403, 1501), 11),
            ((315, 1448), (402, 1484), 11),
            ((309, 1380), (302, 1439), 7),
            ((144, 1456), (180, 1382), 10),
            ((130, 1442), (162, 1385), 8),
            ((444, 1573), (481, 1592), 6),
            ((496, 1518), (470, 1511), 4),
            ((488, 1530), (520, 1543), 5),
            ((286, 1619), (376, 1652), 11),
            ((42, 1557), (160, 1644), 15),
            ((-127, 1280), (-48, 1198), 10),
            ((157, 1213), (45, 1190), 12),
            ((266, 1472), (334, 1505), 8),
        ]
    ):
        g = Body()
        w = g.wall(a, b)
        for i in range(n):
            x = w.w * (i + 0.5) / n
            y = rng.uniform(-0.72, 0.72)
            s = rng.uniform(0.78, 1.29)
            w.instance("Linden%d" % (i % 2), x, y, 0.11, s, s, s, rng.uniform(0, 359))
            w.box(x - 0.17, x + 0.17, y - 0.17, y + 0.17, 0.03, 2.6, None, True)
            w.lathe(x, y, [(0.12, 0.91), (0.19, 0.87), (0.21, 0.57)], "Earth", 8)
        site.put("Allee%02d" % j, g, "Trees", "inferred")


def build(site, far):
    for f in (mint, courts, gaol, boat, military):
        f(site, far)
    if not far:
        garden(site)
