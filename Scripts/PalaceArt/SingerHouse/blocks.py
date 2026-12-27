"""Plan of 1904, street control from east_data, assembly and gameplay interfaces."""

import json
from pathlib import Path
from fabric import span, edges, area
from site28 import transform
from lantern import *

data = json.loads(Path(__file__).with_name("survey.json").read_text())
ring = data["ring"]
WIDTH = 5.22
CX = ring[5][0]
CY = ring[9][1]
# Develop a 90 degree bend in the last bay, with two short straight returns.
RADIUS = 2.05
END = pi / 4 * RADIUS
EXTRA = WIDTH / 2 - END


def bend(x, y, z):
    a = pi / 4 + max(-END, min(END, x)) / RADIUS
    px = CX + (ring[9][0] - CX - y) * cos(a)
    py = CY + (-CY - y) * sin(a)
    if x > END:
        px -= x - END
    if x < -END:
        py += x + END
        px += (x + END) * 0.0428
    return (px, py, z)


def curl(source):
    g = Body()

    # Split wide faces before bending them so the archivolts keep a cylindrical reveal.
    def clipped(poly, bound, side):
        if not poly:
            return []
        pts = []
        for a, b in edges(poly):
            if side * (a[0] - bound) >= 0:
                pts.append(a)
            if (a[0] - bound) * (b[0] - bound) < 0:
                u = (bound - a[0]) / (b[0] - a[0])
                pts.append(tuple(x + u * (y - x) for x, y in zip(a, b)))
        return pts

    for face, m in zip(source.f, source.slots):
        pts = [source.v[i] for i in face]
        x = [p[0] for p in pts]
        planes = (
            [b for b in row(-END, END, 16) if min(x) + 0.0001 < b < max(x) - 0.0001]
            if max(x) - min(x) > 0.3
            else []
        )
        for b in planes + [None]:
            cut = clipped(pts, b, -1) if b is not None else pts
            if len(cut) > 2:
                g.add([bend(*p) for p in cut], [list(range(len(cut)))], m)
            if b is not None:
                pts = clipped(pts, b, 1)
    return g


def inscribe(w, txt, x, y, z, width, height, m):
    lettering(w.sub(x, x + 1), txt, width, height, y, z, m)


def portals(w, mode, r, rows, models):
    # The three entrances have independent pivots, geometry and blocking volumes.
    gate = mode == "Passage"
    corner = mode == "Corner"
    depth = 9.14 if gate else 3.48
    top = 4 if gate else 3.23
    for j in [-1, 1]:
        a, b = sorted([j * r, j * (r + 0.196)])
        w.box(a, b, 0.146, depth, 0, top, G, True)
        a, b = sorted([j * (r - 0.014), j * (r + 0.031)])
        w.box(a, b, 0.178, depth, 0, 0.681, R)
        if gate:
            wall = w.g.wall(
                w.p(j * r, 0.26 if j < 0 else depth, 0)[:2],
                w.p(j * r, depth if j < 0 else 0.26, 0)[:2],
            )
            wall.box(0, wall.w, -0.031, 0.02, 0.66, 3.98, "Ivory")
            for z, h, m in [
                (0.666, 0.129, P),
                (0.817, 0.064, "Claret"),
                (3.21, 0.056, "Claret"),
                (3.28, 0.115, "Jade"),
                (3.402, 0.38, "Ivory"),
                (3.786, 0.099, P),
            ]:
                wall.box(0, wall.w, -0.053, -0.028, z, z + h, m)
            for x in row(0.192, wall.w - 0.192, 16):
                wall.prism(
                    [(x - 0.215, 3.585), (x, 3.422), (x + 0.215, 3.585), (x, 3.764)],
                    -0.072,
                    -0.046,
                    "Jade",
                )
            for i in range(3):
                x = (i + 0.5) * wall.w / 3
                wall.box(x - 1.228, x + 1.228, -0.051, -0.028, 1.016, 3.106, "Jade")
                wall.box(x - 1.156, x + 1.156, -0.063, -0.051, 1.082, 3.036, "Ivory")
                if i == 1:
                    inscribe(
                        wall,
                        "1902" if j > 0 else "1904",
                        x,
                        -0.071,
                        2.091,
                        1.322,
                        0.554,
                        "Claret",
                    )
                else:
                    for side in (-1, 1):
                        leaf(
                            wall,
                            (x, -0.079, 1.342),
                            (x + side * 0.488, -0.077, 2.799),
                            0.123,
                            "Jade",
                        )
                    blossom(wall, x, -0.093, 2.07, 0.256)
        if corner and j == 1:
            continue
        origin = w.p(j * (r - 0.087 if gate else r), 0.191, 0.0)
        q = mode + ("L" if j == -1 else "R")
        door = Body()
        leafdoor(
            door.wall(),
            -j,
            r * 2 - 0.006 if corner else r - (0.131 if gate else 0.006),
            gate,
        )

        # Leave clearance below each leaf for the 16.5 cm pavement and granite sill.
        def fit(a):
            x, y, z = a
            lift = 0.151 if gate else 0.236
            return (x, y, z + lift * (1 - z / top))

        door.v = list(map(fit, door.v))
        door.hulls = [list(map(fit, h)) for h in door.hulls]
        models[q] = door
        rows[q] = dict(
            pivot_cm=transform(data["row"], origin),
            yaw=data["row"]["yaw"] + degrees(atan2(w.s, w.c)) - 90 * j * int(gate),
            mode="candidate",
            model=q,
            groups={},
            hinge_local_m=origin,
            default_angle_deg=-90 * j * int(gate),
        )
    w.box(-r, r, 0.123, depth, top, top + 0.338, R, True)
    w.box(
        -r,
        r,
        0.129,
        depth,
        -0.151,
        0.182 if gate else 0.274,
        "Sets" if gate else "Marble",
        True,
    )
    if not gate:
        w.box(-r, r, depth - 0.12, depth, 0, top, O, True)
        for i in row(-r + 0.126, r - 0.126, 3):
            w.box(i - 0.094, i + 0.094, 0.219, depth - 0.122, 2.974, 3.152, B)
    else:
        inscribe(w, "Компания Зингер", 0, -0.077, 4.323, 2.61, 0.241, M)


def street(shell, w, kind, num, models, rows):
    # The frame runs east to west on Nevsky and north to south on the canal.
    nev = kind == "Nevsky"
    grand = num == 3
    mode = "Bank" if nev and grand else "Passage" if not nev and num == 10 else "Shop"
    gate = mode == "Passage"
    scale = w.w / WIDTH
    center = w.w / 2
    slot = w.sub(center, center + 1)
    for name in (mode, "Crown" if grand else "Upper"):
        slot.instance(name, 0, 0, 0, scale, 1, 1)
    slot.instance(
        "DormerLarge" if grand or gate else "Dormer", 0, -0.015, 0, min(1, scale), 1, 1
    )
    slot.instance("Mask", 0, -0.261, 8.008, 0.77 * scale, 0.77, 0.77)
    if grand:
        slot.instance("Balcony", 0, 0, 16.01, scale, 1, 1)
        for j in (-1, 1):
            slot.instance(
                "Navigation" if j < 0 else "Industry",
                j * 2.114 * scale,
                -0.504,
                17.093,
                1.37,
                1.37,
                1.37,
            )
    if gate or grand:
        for j in (-1, 1):
            slot.instance("Lantern", j * 2.084 * scale, -0.156, 3.417)
    if (nev and num in [1, 3, 5]) or (not nev and num in [3, 10]):
        slot.instance("Corbel", 0, 0, 8.398, scale)
    if mode == "Shop":
        w.box(0.008, w.w - 0.008, -0.049, 1.439, -0.203, 4.139, None, True)
        if scale > 0.7:
            for i in [-1, 0, 1] if nev or num % 2 else [0]:
                slot.instance(
                    "Machine",
                    i * 1.043 * scale,
                    0.662,
                    1.071 if i else 1.397,
                    0.986,
                    0.989,
                    0.99,
                )
        slot.instance("Pane", 0, 0, 0, scale, 1, 1)
    else:
        r = (1.625 if gate else 1.09) * scale
        for a, b in [(0, center - r), (center + r, w.w)]:
            w.box(a, b, -0.083, 1.421, -0.182, 4.124, None, True)
        portals(slot, mode, r, rows, models)
        if not gate:
            slot.instance("Mask", 0, -0.238, 3.588, 1.08 * scale, 1.02, 1.02)
            slot.instance("Company", 0, 0, 0, scale, 1, 1)
    # Continuous structural support above the recessed facade.
    w.box(0, w.w, 0.49, 1.581, 4.093, 23.124, "Brick", True)
    w.box(0, w.w, 0.336, 1.263, 20.331, 22.823, L)
    if grand or gate:
        w.lathe(
            0.306,
            -0.412,
            [(22.827, 0.064), (27.254, 0.034), (27.329, 0.064), (27.415, 0.02)],
            H,
        )
    return dict(
        axis=num,
        kind=mode,
        center_cm=transform(data["row"], slot.p(0, 0, 0)),
        width_m=w.w,
    )


def courtwall(w, bottom=0):
    w.box(0, w.w, 0, 0.431, bottom, 23.127, "Ivory", True)
    for z in [0, 4.32, 8.4, 12.195, 15.92, 19.877, 22.794]:
        if z + 0.2 < bottom:
            continue
        for v, h, d, m in [
            (0.012, 0.092, -0.041, "Jade"),
            (0.115, 0.073, -0.064, "Claret"),
            (0.19, 0.168, -0.046, "Ivory"),
        ]:
            w.box(0, w.w, d, 0.052, z + v, z + v + h, m)
        if z > 22:
            continue
        n = round(w.w / 2.746)
        for i in range(n):
            x = (i + 0.5) * w.w / n
            w.instance("CourtWindow", x, 0, z, 1, 1, 0.696 if z > 19 else 1)
            w.box(
                x - 0.947,
                x - 0.884,
                -0.046,
                0,
                z + 0.322,
                z + (2.901 if z > 19 else 3.786),
                "Jade",
            )
    w.box(0, w.w, -0.19, 0.483, 23.111, 23.413, F)
    if bottom < 0.1:
        w.box(0, w.w, -0.081, 0.411, 0, 0.64, R)


def courtmodule(w):
    f = w.sub(0, 1, -0.314)
    sash(f, 0.713, 0.817, 2.963, 0.262, A, 2)
    fan(f, 0.714, 2.962, 0.363, 0.262)
    f.arc(0, 2.962, 0.714, 0.361, 0.089, 0.129, 0.309, "Ivory", 14)
    for j in (-1, 1):
        a, b = sorted([0.711 * j, 0.831 * j])
        f.box(a, b, 0.174, 0.315, 0.746, 2.994, "Ivory")
    f.box(-0.824, 0.825, 0.075, 0.335, 0.687, 0.83, G)


def courts(g):
    w = g.wall()
    # Street entry band, transversal tract, west and east ranges. Open court to the north.
    for a, b in [(17.69, 33.053), (40.812, 53.302)]:
        l = 7.21
        r = 18.566
        if a < 20:
            courtwall(g.wall((r, -a), (r, -b)), 8.38)
            courtwall(g.wall((r, -b), (l, -b)), 8.38)
        else:
            courtwall(g.wall((r, -a), (r, -b)), 4.27)
            for d, e in [(40.812, 46.012), (49.87, 53.302)]:
                courtwall(g.wall((r, -d), (r, -e)))
            w.box(l, r, -b, -a, -0.27, 0.179, "Sets", True)
            w.box(r - 0.4, r + 0.546, -49.87, -46.012, -0.222, 0.176, "Sets", True)
        courtwall(g.wall((l, -b), (l, -a)), 8.38 if a < 20 else 0)
        courtwall(g.wall((l, -a), (r, -a)), 8.38 if a < 20 else 0)
    for side, z, label in [
        (-17.69, 15.863, "Kompaniya"),
        (-33.053, 15.863, "Monogram"),
    ]:
        w.instance(label, 12.888, side, z, turn=0 if side > -25 else 180)
    # Two independent projecting bays on the west wall of the service court.
    for y, levels in [
        (-49.82, [8.4, 12.195, 15.92, 19.877]),
        (-43.75, [12.195, 15.92]),
    ]:
        f = g.wall((8.231, y), (8.231, y + 1))
        z0 = levels[0]
        top = 22.891 if len(levels) == 4 else 19.866
        f.box(-1.264, 1.264, 0.011, 1.14, z0, top, "Ivory")
        f.box(-1.339, 1.339, -0.152, 1.18, z0 - 0.167, z0 + 0.053, G)
        for z in levels:
            f.instance("CourtWindow", 0, 0, z, 1.44, 1, 0.696 if z > 19 else 1)
            for x in [-1.171, 1.171]:
                f.box(
                    x - 0.078, x + 0.078, -0.162, 0.184, z, min(top, z + 3.68), "Cobalt"
                )
        if len(levels) == 4:
            f.arc(0, top, 1.113, 1.11, 0.175, -0.123, 1.17, "Jade", 22)
            fan(f, 1.113, top, 1.107, 0.197, True)
        else:
            grille(f, -0.118, top, 1.255)
            f.box(-1.374, 1.374, -0.27, 1.185, top - 0.097, top + 0.036, F)
    # Glazed roof over the banking hall, not the later full-height courtyard enclosure.
    w.box(6.964, 18.671, -33.112, -17.463, 7.99, 8.494, "Zinc", True)
    for j in (-1, 1):
        for i in range(6):
            a = 12.893 + j * i * 0.963
            b = a + j * 0.963
            z = 10.724 - i * 0.368
            t = z - 0.368
            for k in range(13):
                y = -32.986 + k * 1.17
                p = [(a, y, z), (b, y, t), (b, y + 1.169, t), (a, y + 1.169, z)]
                g.add(
                    p,
                    [(0, 1, 2, 3) if j == 1 else (3, 2, 1, 0)],
                    "Bottle" if k % 4 else A,
                )
                pipe(w, [(a, y, z), (b, y, t)], 0.038, P)
            pipe(w, [(a, -33, z), (a, -17.68, z)], 0.042, B)
    # Tie wings around the two courtyards, leaving the gate clear.
    for l, r, b, t in [
        (-0.12, 7.34, -53.182, -0.22),
        (6.828, 19.211, -40.859, -32.937),
        (6.888, 19.15, -17.792, -0.297),
        (18.536, 27.283, -53.378, -0.226),
    ]:
        w.box(l, r, b, t, 22.842, 23.122, "Zinc", True)
    gable(g.wall((3.452, -53.302), (3.452, -6.58)))
    gable(g.wall((6.901, -36.817), (21.201, -36.817)))
    gable(g.wall((6.65, -13.864), (21.624, -13.864)), 1.461)
    for x, y, z in [
        (3.2, -46, 25.521),
        (3.46, -34, 25.424),
        (11.69, -36.856, 25.177),
        (25.7, -48.3, 27.473),
        (25.9, -26, 27.469),
        (25.8, -19, 27.127),
        (7.94, -4.76, 27.51),
        (18.3, -4.30, 27.451),
    ]:
        w.instance("Stacks", x, y, z)


def assemble(g, models, rows):
    w = g.wall()
    west = ring[2]
    nev = g.wall((CX - EXTRA, 0), west)
    canal = g.wall(ring[11], bend(-WIDTH / 2, 0, 0)[:2])
    reg = []
    for name, f in [("Nevsky", nev), ("Canal", canal)]:
        widths = (
            [f.w / 5] * 5
            if name == "Nevsky"
            else [2.77, 5.896, 2.77] + [(f.w - 11.436) / 8] * 8
        )
        pos = 0
        for i, d in enumerate(widths):
            reg.append(
                street(
                    g,
                    f.sub(pos, pos + d),
                    name,
                    (i + 1 if name == "Nevsky" else len(widths) - i),
                    models,
                    rows,
                )
            )
            reg[-1]["facade"] = name
            pos += d
        mansard(f)
        if name == "Canal":
            for mid in [10.5, 23.51, 36.73]:
                f.instance("Skylight", mid, 4.522, 27.395)
        for i in range(round(f.w / 1.76)):
            f.instance(
                "Scales",
                (i + 0.5) * f.w / round(f.w / 1.76),
                0,
                0,
                f.w / round(f.w / 1.76) / 1.76,
            )

        f.box(0, f.w, 1.386, 6.124, 22.735, 23.025, "Zinc")
    for a, b in zip(ring[11:] + ring[:2], ring[12:] + ring[:3]):
        f = g.wall(b, a)
        if a == ring[11]:
            # North end of the U. This court has no transverse wing here.
            x1 = (7.21 - f.x) / f.c
            x2 = (18.566 - f.x) / f.c
            for u, v in [(0, x1), (x2, f.w)]:
                f.box(u, v, 0, 0.399, -0.22, 23.246, "Brick", True)
                f.box(u, v, -0.033, 0.44, 23.22, 23.436, G)
                f.box(u, v, 0.0, 1.4, 22.961, 23.182, "Zinc")
            for x in [x1, x2]:
                f.box(x - 0.04, x + 0.04, 0, 0.872, -0.209, 23.24, "Brick", True)
            continue
        f.box(0.0, f.w, 0, 0.361, -0.22, 23.246, "Brick", True)
        f.box(0, f.w, -0.029, 0.401, 23.184, 23.428, F)
        f.box(0, f.w, 0, 1.729, 22.917, 23.176, "Zinc")
    courts(g)
    roundfront = Body()
    lower(roundfront.wall(), "Corner")
    upper(roundfront.wall(), True)
    models["Bend"] = curl(roundfront)
    w.instance("Bend", 0, 0, 0)
    for j in (-1, 1):
        for a, b in zip([0.878, 1.471, 2.004], [1.471, 2.004, 2.61]):
            f = g.wall(
                bend(min(a * j, b * j), 0, 0)[:2], bend(max(a * j, b * j), 0, 0)[:2]
            )
            f.box(0, f.w, -0.064, 0.375, -0.178, 4.086, None, True)
        for z, y, loc, label, sz in [
            (3.417, -0.155, 2.071, "Lantern", 1),
            (17.093, -0.438, 2.121, ("Navigation" if j == -1 else "Industry"), 1.37),
        ]:
            w.instance(
                label,
                *bend(loc * j, y, z),
                sz,
                sz,
                sz,
                turn=90 + degrees(pi / 4 + max(-END, min(END, loc * j)) / RADIUS)
            )
    for a, b in zip(row(-2.61, 2.61, 12), row(-2.61, 2.61, 12)[1:]):
        f = g.wall(bend(a, 0.416, 0)[:2], bend(b, 0.416, 0)[:2])
        f.box(-0.036, f.w + 0.038, -0.045, 0.662, 4.09, 23.008, L, True)
    corner = g.wall(bend(-0.887, 0, 0)[:2], bend(0.887, 0, 0)[:2])
    f = corner.sub(corner.w / 2, corner.w)
    portals(f, "Corner", corner.w / 2, rows, models)
    f.instance("Balcony", 0, -0.224, 16.01)
    f.instance("Mask", 0, -0.343, 8.002, 0.86, 0.86, 0.86)
    f.instance("Mask", 0, -0.354, 3.58, 0.961, 0.95, 0.95)
    f.instance("Company", 0, -0.226, 0, 0.866, 1, 1)
    f.instance("Eagle", 0, -0.164, 25.762, 1.166, 1.166, 1.166)
    w.instance("Bell", 25.836, -3.812, 0, turn=135)
    w.instance("Crystal", 25.836, -3.812, 0, turn=135)
    for x, y, turn in [(22.85, -0.057, 180), (29.128, -8.041, 87.545)]:
        w.lathe(
            x,
            y,
            [(22.827, 0.073), (27.277, 0.037), (27.362, 0.063), (27.447, 0.018)],
            H,
        )

    return reg


def generate():
    models = {}

    def new(k):
        models[k] = Body()
        return models[k].wall()

    for k in ["Shop", "Bank", "Passage"]:
        lower(new(k), k)
    for k in ["Upper", "Crown"]:
        upper(new(k), k == "Crown")
    for k, fn in [
        ("Stacks", chimney),
        ("Mask", mask),
        ("Machine", machine),
        ("Eagle", eagle),
        ("Bell", tower),
        ("Balcony", balcony),
        ("Lantern", lamp),
        ("CourtWindow", courtmodule),
    ]:
        fn(new(k))
    for j in (-1, 1):
        figure(new("Industry" if j > 0 else "Navigation"), j)
    for k in ["Dormer", "DormerLarge"]:
        dormer(new(k), k == "DormerLarge")
    lettering(new("Company"), "Компанiя Зингеръ", 2.739, 0.258, -0.069, 4.334, "Claret")
    window = new("Pane")
    window.g.add(
        [
            (-1.723, 0.054, 0.336),
            (1.723, 0.054, 0.336),
            (1.723, 0.054, 3.449),
            (-1.723, 0.054, 3.449),
        ],
        [(0, 1, 2, 3)],
        "ShowGlass",
    )
    g = Body()
    for key, label, width in [
        ("Kompaniya", "К. Зингер", 3.529),
        ("Monogram", "КЗ", 1.01),
    ]:
        plaque = new(key)
        plaque.box(-width * 0.55, width * 0.55, -0.214, 0, -0.331, 0.373, "Ivory")
        for z in [-0.301, 0.334]:
            plaque.box(
                -width * 0.55, width * 0.55, -0.237, -0.212, z, z + 0.034, "Cobalt"
            )
        lettering(plaque, label, width, 0.413, -0.231, 0, "Jade")
    f = new("Corbel")
    for j in [-1, 1]:
        f.prism(
            [(j * 1.656, 0), (j * 1.788, -0.712), (j * 2.013, -0.814), (j * 2.122, 0)],
            -0.46,
            0.041,
            G,
        )
        coil(f, j * 1.894, -0.478, -0.204, j * 0.157, 0.238, 0.047, P)
        pipe(
            f,
            [
                (j * 1.974, -0.061, -0.834),
                (j * 1.827, -0.554, -0.212),
                (j * 1.72, -0.901, 0.108),
            ],
            [0.137, 0.095, 0.082],
            B,
        )
    f.box(-2.01, 2.01, -0.977, 0.056, 0.104, 0.284, G)
    f.box(-2.076, 2.076, -1.045, 0.093, 0.239, 0.361, F)
    grille(f, -0.982, 0.336, 1.921)
    for j in [-1, 1]:
        f.box(j * 1.797 - 0.133, j * 1.797 + 0.133, -1.078, -0.812, 0.336, 1.391, F)
        f.box(j * 1.798 - 0.082, j * 1.798 + 0.082, -0.914, -0.109, 1.251, 1.372, G)
        for t in range(5):
            f.box(
                j * 1.801 - 0.022,
                j * 1.801 + 0.022,
                -0.851 + t * 0.138,
                -0.806 + t * 0.138,
                0.33,
                1.253,
                B,
            )
    skylight(new("Skylight"))
    scales(new("Scales"))
    crystal = new("Crystal")
    oval(crystal, 0, 0, 37.739, 1.40, 1.4, 1.40, "ShowGlass", 40, 20)
    models["Shell"] = g
    rows = {}
    axes = assemble(g, models, rows)
    rows["E28"] = dict(
        **data["row"],
        model="Shell",
        groups=g.groups,
        NEV_ID="E28",
        mode="candidate",
        axes=axes
    )
    return rows, models
