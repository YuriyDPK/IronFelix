"""Lot-driven street ranges. Wall sections are in metres, +Y faces the street."""

from math import cos, sin, pi, dist, ceil
from kit import (
    Batch,
    Wall,
    module,
    place,
    turned,
    tube,
    sash,
    balusters,
    roof,
    corinthian,
    S,
    G,
    I,
    O,
    P,
    Z,
)
from district_data import point, xyz
from infill_plan import mouth
from plan_geometry import edges, inside


def run(w, x, y=0):
    return point(*w.at(x, y, 0)[:2])


def moulding(w, l, r, z, d=0):
    for a, b, y, m in [
        (-0.58, -0.48, 0.18, S),
        (-0.49, -0.26, 0.115, S),
        (-0.26, -0.19, 0.24, O),
        (-0.19, -0.1, 0.31, S),
        (-0.1, 0.01, 0.46, O),
        (0.01, 0.062, 0.5, Z),
    ]:
        w.block(l - 0.05, r + 0.05, d - 0.17, d + y, z + a, z + b, m)


def fittings():
    corinthian()
    for kind in (
        "Sash",
        "Yard",
        "Round",
        "Palace",
        "Balcony",
        "Segment",
        "Gable",
        "Portal",
        "Blind",
        "Pair",
        "Thermal",
    ):
        w = module(kind)
        if kind == "Blind":
            for s in (-1, 1):
                w.block(s * 0.8 - 0.08, s * 0.8 + 0.08, -0.42, 0.02, 0, 2.4, "Smoke")
            w.block(-0.87, 0.87, -0.42, 0.12, -0.1, 0.02, "Smoke")
            w.block(-0.87, 0.87, -0.42, 0.04, 2.35, 2.5, "Smoke")
            continue
        if kind == "Portal":
            w.block(-0.83, 0.83, -0.27, -0.223, 0, 2.4, "Oak")
            for s in (-1, 1):
                w.block(0.83 * s - 0.081, 0.83 * s + 0.081, -0.3, 0.102, 0, 2.51, S)
                for z, h in ((0.09, 0.38), (0.54, 1.19), (1.8, 0.47)):
                    w.block(
                        0.405 * s - 0.322,
                        0.405 * s + 0.322,
                        -0.236,
                        -0.188,
                        z,
                        z + h,
                        "Frame",
                    )
                    w.block(
                        0.405 * s - 0.3,
                        0.405 * s + 0.3,
                        -0.195,
                        -0.16,
                        z + 0.021,
                        z + h - 0.021,
                        "Oak",
                    )
                tube(
                    w,
                    [
                        (s * 0.095, -0.16, 0.85),
                        (s * 0.095, -0.068, 0.9),
                        (s * 0.095, -0.068, 1.08),
                        (s * 0.095, -0.16, 1.12),
                    ],
                    0.02,
                    "Bronze",
                )
            w.block(-0.93, 0.93, -0.3, 0.16, 2.385, 2.53, S)
            w.block(-1, 1, -0.28, 0.32, 0, 0.136, G)
            continue
        if kind == "Pair":
            for x in (-0.424, 0.424):
                sash(Wall(w.b, (x, 0), (x + 1, 0)), 0, 2.4, 0.756, 2, True)
            continue
        arched = kind in ("Round", "Palace", "Thermal")
        sash(w, 0, 2.4, 1.6, 3 if kind != "Yard" else 2, arched)
        if kind in ("Palace", "Round", "Thermal"):
            for i in range(-2, 3):
                a = pi * 0.2 * i
                tube(
                    w,
                    [(0, -0.175, 1.6), (0.78 * sin(a), -0.175, 1.6 + 0.78 * cos(a))],
                    0.018,
                    "Frame",
                    5,
                )
            w.block(-0.112, 0.112, 0.02, 0.165, 2.31, 2.58, S)
        if kind in ("Gable", "Balcony", "Segment", "Palace"):
            for s in (-1, 1):
                x = s * 0.94
                w.block(
                    x - 0.086,
                    x + 0.086,
                    -0.04,
                    0.101,
                    -0.08,
                    1.61 if arched else 2.45,
                    S,
                )
                if kind == "Palace":
                    turned(
                        w,
                        x,
                        0.093,
                        [
                            (0, 0.127),
                            (0.13, 0.135),
                            (0.18, 0.09),
                            (1.43, 0.082),
                            (1.5, 0.117),
                            (1.57, 0.14),
                        ],
                        O,
                        12,
                    )
            if not arched:
                w.block(-1.04, 1.04, -0.03, 0.185, 2.41, 2.57, S)
                w.block(-1.11, 1.11, -0.03, 0.27, 2.56, 2.64, O)
            if kind == "Segment":
                tube(
                    w,
                    [
                        (1.11 * cos(a * pi / 20), 0.153, 2.61 + 0.28 * sin(a * pi / 20))
                        for a in range(21)
                    ],
                    0.091,
                    O,
                )
            if kind == "Gable":
                w.pediment(0, 2.62, 2.19, 0.344, 0.19)
            if kind == "Balcony":
                w.block(-1.15, 1.15, -0.08, 0.72, -0.216, -0.04, S)
                for x in (-0.99, 0.99):
                    tube(
                        w,
                        [
                            (x, 0, -0.643),
                            (x, 0.16, -0.451),
                            (x, 0.47, -0.311),
                            (x, 0.56, -0.14),
                        ],
                        0.104,
                        S,
                    )
                    w.block(x - 0.046, x + 0.046, 0.05, 0.64, 0.59, 0.63, I)
                for i in range(-7, 8):
                    x = i * 0.144
                    w.block(x - 0.014, x + 0.014, 0.594, 0.627, -0.042, 0.6, I)
                w.block(-1.1, 1.1, 0.56, 0.67, 0.58, 0.64, I)
    w = module("Chimney")
    w.block(-0.53, 0.53, -0.34, 0.34, -1.7, 1.31, "Ivory")
    for z in (1, 1.28):
        w.block(-0.61, 0.61, -0.41, 0.41, z, z + 0.104, S)
    for x in (-0.34, 0, 0.34):
        w.ring(x, 0, 1.39, 1.66, 0.137, 0.121, "Clay")
    w = module("Rail")
    w.block(-1.7, 1.7, -0.15, 0.15, 0, 0.17, S)
    balusters(w, 0, 0, 0.17, 3.4, 10)
    for x in (-1.6, 1.6):
        w.block(x - 0.13, x + 0.13, -0.17, 0.17, 0, 0.84, O)
    w = module("Garland")
    for i in range(2):
        tube(
            w,
            [
                (0.73 * cos(a * pi / 24), 0.03 + i * 0.086, 0.63 * sin(a * pi / 24))
                for a in range(49)
            ],
            0.096,
            S,
        )
    for s in (-1, 1):
        for j in range(12):
            t = j / 12
            x = s * (0.87 + t * 3.377)
            z = 0.156 * cos(t * pi * 3.4)
            for side in (-1, 1):
                tube(
                    w,
                    [
                        (x, 0.031, z),
                        (x + s * 0.23, 0.136, z + 0.233 * side),
                        (x + s * 0.53, 0.051, z + side * 0.36),
                    ],
                    0.084 + 0.031 * cos(t * pi),
                    S,
                    6,
                )
    w = module("Leader")
    w.ring(0, 0.224, 0.47, 1, 0.072, 0.072, Z, 10)
    for z in (0.47, 0.73, 0.92):
        w.ring(0, 0.224, z, z + 0.005, 0.095, 0.095, Z, 10)


def gate_plan(v, all_data):
    rr = v["rings_en"]
    pairs = list(v["gates"])
    # Secondary access is only inferred across a solid range with two opposing faces.
    for j, loop in enumerate(rr[1:], 1):
        if any(mouth(q, p, rr)[0] == j or mouth(p, q, rr)[0] == j for p, q in pairs):
            continue
        options = []
        for i, (a, b) in enumerate(edges(rr[0])):
            if i == v.get("front") or dist(a, b) < 8:
                continue
            for c, d in edges(loop):
                q = tuple((u + y) / 2 for u, y in zip(c, d))
                t = sum((u - y) * (z - y) for u, y, z in zip(q, a, b)) / dist(a, b) ** 2
                if not 0 < t < 1:
                    continue
                p = tuple(y + (z - y) * t for y, z in zip(a, b))
                if not (4 < dist(p, q) < 30 and mouth(p, q, rr) and mouth(q, p, rr)):
                    continue
                if any(dist(p, e) < 5 for pair in pairs for e in pair):
                    continue
                if not all(
                    sum(
                        inside(tuple(u + (y - u) * t for u, y in zip(p, q)), r)
                        for r in rr
                    )
                    == 1
                    for t in (0.05, 0.35, 0.62, 0.94)
                ):
                    continue

                # Neither a neighbouring firewall nor a service wing may obstruct the approach.
                def clear():
                    tangent = tuple((u - y) / dist(p, q) for u, y in zip(p, q))
                    for step in (0.24, 1.1, 2.4, 3.8):
                        for offset in (-1.6, 0, 1.6):
                            for side, r in ((1, p), (-1, q)):
                                test = tuple(
                                    u + side * step * f + offset * n
                                    for u, f, n in zip(
                                        r, tangent, (-tangent[1], tangent[0])
                                    )
                                )
                                if any(
                                    "rings_en" in lot
                                    and sum(inside(test, h) for h in lot["rings_en"])
                                    % 2
                                    for lot in all_data.values()
                                ):
                                    return False
                    return True

                if clear():
                    options.append((dist(p, q), p, q))
        if options:
            pairs.append(min(options)[1:])
    return pairs


def tunnel(b, v, p, q):
    rr = v["rings_en"]
    m, n = mouth(p, q, rr), mouth(q, p, rr)

    def face(m):
        j, i, x = m
        a, c = list(edges(rr[j]))[i]
        return Wall(b, point(*a), point(*c))

    u, w = face(m), face(n)
    profile = (
        [(-1.78, -0.2)]
        + [
            (-1.78 * cos(t * pi / 16), 2.52 + 1.48 * sin(t * pi / 16))
            for t in range(17)
        ]
        + [(1.78, -0.2)]
    )
    for idx, (x, z) in enumerate(profile[1:]):
        x0, z0 = profile[idx]
        a, c = u.at(m[2] + x0, 0, z0), u.at(m[2] + x, 0, z)
        d, e = w.at(n[2] - x0, 0, z0), w.at(n[2] - x, 0, z)
        b.face([a, c, e, d], S)
        if idx not in (0, 17):
            for ww, (left, right) in [(u, (a, c)), (w, (e, d))]:
                b.face(
                    [left, (*left[:2], 4.15), (*right[:2], 4.15), right], v["finish"]
                )
    for ww, t in ((u, m[2]), (w, n[2])):
        tube(ww, [(t + x, 0.015, z) for x, z in profile], 0.112, S)
        ww.block(t - 0.158, t + 0.158, 0, 0.219, 3.81, 4.27, S)
    for s in (-1, 1):
        a, c = u.at(m[2] + s * 1.78, 0, 0), w.at(n[2] - s * 1.78, 0, 0)
        side = Wall(b, a[:2], c[:2])
        side.block(
            0,
            side.length,
            min(0, s * 0.23),
            max(0, s * 0.23),
            -0.16,
            4.1,
            S,
            True,
            False,
        )
    axis = Wall(b, point(*p), point(*q))
    axis.block(0, axis.length, -1.76, 1.76, 3.83, 4.18, S, True, False)
    return [m, n]


def bay(w, l, r, b, t, kind, mat, wide=None):
    x = (l + r) / 2
    door = kind == "Portal"
    width = wide or min((r - l) * 0.59, 2.37 if door else 1.77)
    h = (t - b) * (0.787 if door else 0.621)
    z = b + 0.015 if door else b + (t - b - h) * 0.43
    if kind in ("Round", "Palace", "Pair"):
        h *= 1.11
    if kind == "Balcony":
        z = b + 0.47
    if kind == "Thermal":
        h = t - b
        z = b
    a, c = x - width / 2, x + width / 2
    w.panel(l, a, b, t, 0, mat)
    w.panel(c, r, b, t, 0, mat)
    w.panel(a, c, b, z, 0, mat)
    w.panel(a, c, z + h, t, 0, mat)
    if kind in ("Round", "Palace", "Pair", "Thermal"):
        for u in [x - width * 0.265, x + width * 0.265] if kind == "Pair" else [x]:
            radius = width * (0.235 if kind == "Pair" else 0.5)
            head = radius * h / width * 1.6 / 2.4
            for j in range(16):

                def arc(i):
                    return (
                        u - radius * cos(i * pi / 16),
                        0,
                        z + h - head * (1 - sin(i * pi / 16)),
                    )

                p, q = arc(j), arc(j + 1)
                w.plane([p, (p[0], 0, z + h), (q[0], 0, z + h), q], mat)
        if kind == "Pair":
            w.panel(x - 0.04 * width, x + 0.04 * width, z, z + h, 0, mat)
    place(kind, w, x, 0, z, (width / 1.6, 1, h / 2.4))
    if b < 0.01 and not door:
        for i in range(1, 8):
            y = b + i * 0.482
            if y > t - 0.15:
                break
            for v, k in [(l, r)] if y < z or y > z + h else [(l, a), (c, r)]:
                w.block(v, k, -0.01, 0.028, y - 0.023, y, mat)
    return x


def row(k, v, w, l, r, b, t, f, front, court, door, blank=False):
    mat = v["finish"] if not court else "Ivory"
    length = r - l
    if blank or length < 2.22:
        w.panel(l, r, b, t, 0, mat)
        return
    n = max(1, round(length / (4.7 if court else v["spacing"])))
    if front:
        n = {
            "FExtASenate": 15,
            "FExtASynod": 15,
            "FExtBDuke": 9,
            "FExtBLandBank": 24,
            "FBlockr3084756": 11,
            "FBlockr2385722": 13,
        }.get(k, n)
    centers = []
    for i in range(n):
        d = length / n
        a = l + d * i
        kind = "Yard" if court else "Sash"
        if front and k.startswith("FExtA"):
            kind = ("Sash", "Gable", "Sash")[f]
        elif front and k == "FExtBDuke":
            kind = ("Round", "Palace", "Pair")[f]
        elif front and k == "FExtBLandBank":
            kind = ("Sash", "Sash", "Segment", "Sash")[f]
        elif front and k == "FBlockr3084756":
            kind = ("Round", "Gable", "Pair", "Sash")[f]
        elif f == 0 and not court and (i % 3 == 0 or front):
            kind = "Round"
        elif f == 1 and not court and d >= 3:
            kind = ("Segment", "Gable", "Balcony", "Gable")[i % 4]
        if k == "FBlockw33112674":
            kind = "Blind"
        elif f == 0 and door and i in ([5, 18] if k == "FExtBLandBank" else [n // 2]):
            kind = "Portal"
        x = bay(w, a, a + d, b, t, kind, mat, 2.35 if kind == "Palace" else None)
        centers.append((round(x, 3), kind))
        if kind == "Portal":
            v["entrances"].append(
                dict(en=run(w, x), ue_cm=xyz(run(w, x)), state="closed", confidence="C")
            )
    v["rows"].append(
        dict(start=run(w, 0), end=run(w, w.length), floor=f, centers=centers)
    )


def range_wall(k, v, w, j, i, openings, door, blind=False):
    levels = v["levels"]
    h = sum(levels)
    front = j == 0 and i == v.get("front")
    L = w.length
    mat = v["finish"]
    cuts = sorted(openings)
    spans = list(zip([0] + [x + 1.78 for x in cuts], [x - 1.78 for x in cuts] + [L]))
    for l, r in spans:
        w.block(l, r, -0.396, 0.026, -0.23, h, mat, True, False)
        w.block(l, r, -0.326, 0.083, -0.22, 0.55, G)
        row(
            k,
            v,
            w,
            l,
            r,
            0,
            levels[0],
            0,
            front and not cuts,
            j,
            door and not cuts,
            blind,
        )
    for x in cuts:
        w.block(x - 1.78, x + 1.78, -0.39, 0.01, 4.15, h, mat, True, False)
        w.panel(x - 1.78, x + 1.78, 4.15, levels[0], 0, mat)
    z = levels[0]
    for f, height in enumerate(levels[1:], 1):
        row(k, v, w, 0, L, z, z + height, f, front, j, False, blind)
        if f == 1 or not j:
            w.block(0, L, -0.064, 0.23 if f == 1 else 0.126, z - 0.145, z + 0.046, S)
            w.block(0, L, -0.07, 0.116, z - 0.247, z - 0.137, S)
        z += height
    if mat == "Smoke":
        for n in range(ceil(L / 1.1)):
            a = n * 1.1
            w.block(
                a,
                min(L, a + 1.1),
                -0.42,
                0.04,
                h - 0.2,
                h + 0.2 + 0.31 * sin(n * 14.64),
                "Smoke",
            )
        # Rear face of the unroofed, burnt shell.
        for f in range(len(levels)):
            b = sum(levels[:f])
            t = b + levels[f]
            n = max(1, round(L / v["spacing"]))
            for y in range(n):
                x = (y + 0.5) * L / n
                w.block(
                    x - 0.5 * L / n,
                    x + 0.5 * L / n,
                    -0.401,
                    -0.035,
                    b,
                    b + 0.163 * (t - b),
                    mat,
                )
                w.block(
                    x - 0.5 * L / n,
                    x + 0.5 * L / n,
                    -0.401,
                    -0.035,
                    b + 0.782 * (t - b),
                    t,
                    mat,
                )
                for s in (-1, 1):
                    w.block(
                        x + s * L / n * 0.392 - 0.108 * L / n,
                        x + s * L / n * 0.392 + 0.108 * L / n,
                        -0.401,
                        -0.04,
                        b,
                        t,
                        mat,
                    )
        return
    moulding(w, 0, L, h)
    if not j and L > 12 and not blind:
        for x in (0.37, L - 0.37):
            place("Leader", w, x, 0.016, -h * 0.853, (1, 1, h * 1.85))
        if L > 18:
            for n in range(int(L / 15)):
                place("Chimney", w, (n + 0.5) * L / int(L / 15), -3.1, h + 1.11)
    if j or blind:
        return
    if k in ("FExtASenate", "FExtASynod"):
        curve = k == "FExtASenate" and 19 <= i <= 23
        if front or curve or (4.4 < L < 5.4 and (i < 2 or i > 10)):
            xs = [L / 2 + (n - 3.5) * L / 15 for n in range(8)] if front else [L / 2]
            projection = 2.61 if front else 1.83
            a = xs[0] - 1.51 if front else -0.35
            c = xs[-1] + 1.51 if front else L + 0.35
            w.block(a, c, -0.15, projection, 5.64, 6.12, S)
            w.block(a, c, -0.15, projection, 15.82, 16.56, O)
            moulding(w, a, c, 17, projection - 0.23)
            w.block(a, c, -0.06, projection - 0.23, 16.44, 17.04, S)
            if front:
                w.block(a, c, -0.29, projection - 0.371, 16.91, 18.897, P)
                moulding(w, a, c, 19.03, projection - 0.391)
                for dx in (-5.6, 5.6):
                    w.block(
                        L / 2 + dx - 0.62,
                        L / 2 + dx + 0.62,
                        -0.04,
                        projection - 0.05,
                        16.96,
                        19.085,
                        O,
                    )
                place("Garland", w, L / 2, projection - 0.357, 17.796)
                for dy in range(3):
                    w.block(
                        L / 2 - 2.61,
                        L / 2 + 2.61,
                        -0.12,
                        0.39 + 0.459 * dy,
                        -0.065,
                        0.51 - 0.149 * dy,
                        G,
                        True,
                    )
            for x in xs:
                place("Corinthian", w, x, projection - 0.88, 6.1, (1.13, 1.13, 1.021))
            for x, y in zip(xs, xs[1:]):
                place(
                    "Rail",
                    w,
                    (x + y) / 2,
                    projection - 0.28,
                    6.126,
                    ((y - x) / 3.4, 1, 1.22),
                )
    if front and k in ("FExtBDuke", "FExtBLandBank", "FBlockr3084756"):
        duke = k == "FExtBDuke"
        bank = k == "FExtBLandBank"
        n = 9 if duke else 24 if bank else 11
        spacing = L / n
        for i in range(n + 1):
            x = spacing * i
            a = sum(levels[:2]) if bank else levels[0]
            w.block(x - 0.24, x + 0.24, -0.05, 0.26, a, h - 0.42, O)
            w.block(x - 0.325, x + 0.325, -0.05, 0.391, h - 1.14, h - 0.77, S)
            if i < n:
                if duke:
                    place("Rail", w, x + spacing / 2, 0.01, h, (spacing / 3.4, 1, 1.27))
                for j in range(4):
                    w.block(
                        x + (j + 0.35) * spacing / 4,
                        x + (j + 0.65) * spacing / 4,
                        0.04,
                        0.45,
                        h - 0.717,
                        h - 0.352,
                        S,
                    )
        for entry in [5, 18] if bank else [n // 2]:
            z = sum(levels[:2]) if bank else levels[0]
            x = (entry + 0.5) * spacing
            w.block(
                x - 1.48 * spacing,
                x + 1.48 * spacing,
                -0.04,
                1.135,
                z - 0.25,
                z + 0.02,
                S,
            )
            for p in (-1, 0, 1):
                place("Rail", w, x + p * spacing, 1, z + 0.02, (spacing / 3.4, 1, 1.22))
            for p in (-1.27, -0.47, 0.47, 1.27):
                a = x + p * spacing
                tube(
                    w,
                    [
                        (a, 0.036, z - 1.37),
                        (a, 0.26, z - 0.81),
                        (a, 0.68, z - 0.47),
                        (a, 0.94, z - 0.23),
                    ],
                    0.198,
                    O,
                )
    if front and k == "FExtBLandBank":
        d = L / 24
        for i in range(25):
            x = d * i
            for j in range(14):
                za = 0.58 + j * 0.629
                w.block(x - 0.431, x + 0.431, -0.047, 0.138, za, za + 0.57, "Bank")
            for j in range(4):
                x0 = x + (j - 1.5) * 0.11
                w.block(x0 - 0.037, x0 + 0.037, 0.251, 0.341, 10.05, h - 1.14, "Stone")
            for z in (0.58, 4.423, 4.61, 8.981, 9.273):
                w.block(x - 0.523, x + 0.523, -0.05, 0.23, z, z + 0.146, "Stone")
            if i == 24:
                continue
            x += d * 0.5
            for j in range(3):
                w.block(
                    x - 0.851 + j * 0.611,
                    x - 0.371 + j * 0.611,
                    -0.034,
                    0.095,
                    0.64,
                    0.994,
                    G,
                )
            for z in (4.031, 8.54):
                w.block(x - 0.19, x + 0.19, -0.04, 0.201, z - 0.283, z + 0.24, "Stone")
                tube(
                    w,
                    [
                        (x - 0.24, 0.126, z + 0.04),
                        (x, 0.309, z - 0.14),
                        (x + 0.24, 0.126, z + 0.04),
                    ],
                    0.071,
                    O,
                )
            w.block(x - 1.026, x + 1.026, -0.07, 0.15, 9.712, 9.871, O)
        for x in (d * 5.5, d * 18.5):
            for j in (-1, 1):
                w.block(
                    x + 1.409 * j - 0.213,
                    x + 1.409 * j + 0.213,
                    -0.026,
                    0.336,
                    0.15,
                    4.672,
                    "Stone",
                )
            w.pediment(x, 4.283, 3.38, 0.569, 0.49)
    if front and k == "FBlockr3084756":
        for i in (0, 8):
            w.pediment((i + 1.5) * L / 11, h, 3 * L / 11, 1.49)


def own(k, v, all_data):
    rr = v["rings_en"]
    loops = [[point(*p) for p in r] for r in rr]
    b = Batch()
    pairs = gate_plan(v, all_data)
    v["passages"] = []
    cuts = {}
    for p, q in pairs:
        v["passages"].append(
            dict(
                en=[p, q],
                ue_cm=[xyz(p, 0.055), xyz(q, 0.055)],
                origin="project" if (p, q) in v["gates"] else "estimated",
                width=3.56,
            )
        )
        for j, i, x in tunnel(b, v, p, q):
            cuts.setdefault((j, i), []).append(x)
    h = sum(v["levels"])

    def party(p):
        return any(
            other != k and "rings_en" in lot and inside(p, lot["rings_en"][0])
            for other, lot in all_data.items()
        )

    walls = []
    for j, r in enumerate(loops):
        for i, (p, q) in enumerate(edges(r)):
            w = Wall(b, p, q)
            blind = not j and all(
                party(run(w, t * w.length, 0.29)) for t in (0.15, 0.45, 0.82)
            )
            if not j and (
                k == "FExtASenate" and 4 <= i <= 9 or k == "FExtASynod" and 0 <= i <= 5
            ):
                # Side niches and glazed axes are built with the arch.
                w.block(0, w.length, -0.41, -0.003, -0.2, h, v["finish"], True)
                continue
            walls.append((w, j, i, blind))
    entry = v["front"]
    if entry is None:
        entry = max(
            (
                (w.length, i)
                for w, j, i, blind in walls
                if not j and not blind and (j, i) not in cuts
            ),
            default=(0, -1),
        )[1]
    for w, j, i, blind in walls:
        range_wall(k, v, w, j, i, cuts.get((j, i), []), not j and i == entry, blind)
    if k != "FBlockw33112674":
        roof(b, loops, h + 0.041, v["rise"])
    if k == "FExtBDuke":
        w = Wall(b, *list(edges(loops[0]))[11])
        c = w.length / 2
        for x in (-5.64, 5.64):
            w.block(c + x - 0.16, c + x + 0.16, -10.65, -7.41, h + 1.24, h + 4.01, Z)
        w.block(c - 5.7, c + 5.7, -10.8, -7.32, h + 1.72, h + 3.46, "Glazing")
        for i in range(-10, 11):
            w.block(
                c + i * 0.56 - 0.047,
                c + i * 0.56 + 0.047,
                -10.91,
                -7.26,
                h + 1.8,
                h + 3.53,
                I,
            )
        w.block(c - 5.94, c + 5.94, -10.89, -7.14, h + 3.52, h + 3.74, Z)
    if k == "FExtBLandBank":
        a, c = list(edges(rr[0]))[4]
        p = tuple(x + (y - x) * 0.584 for x, y in zip(a, c))
        other = all_data["FBlockr3084756"]["rings_en"][0]
        q = tuple(x + (y - x) * 0.426 for x, y in zip(other[5], other[6]))
        v["link_en"] = [p, q]
        w = Wall(b, point(*p), point(*q))
        L = w.length
        w.block(-0.49, L + 0.49, -1.89, 1.89, 5, 8.94, "Bank", True)
        w.block(-0.52, L + 0.52, -2.14, 2.14, 8.94, 9.12, Z)
        w.block(-0.5, L + 0.5, -2, 2, 4.79, 5.13, O)
        for s in (-1, 1):
            for j in range(3):
                place(
                    "Sash",
                    w,
                    L * (j + 0.5) / 3,
                    2.148 * s,
                    5.8,
                    (1, 1, 0.95),
                    90 - 90 * s,
                )
    return b
