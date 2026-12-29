"""Individual elevations sewn to the same footprint and parcel joints as the 1917 pilot."""

from math import cos, sin, pi, atan2, dist, degrees, ceil, floor
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from modules import Wall
from kit import place, poses, module, models, solid, arc, tube, turned, Z, S
import fittings
from stone import ornaments
from architecture import PASSAGES
from siteplan import KEYS, RINGS, COATS, CONFIG, ue, spans, pivot


def run(w, a, b):
    return Wall(w.b, a[:2], b[:2])


def stations(w, n, pad=0):
    return [pad + (i + 0.5) * (w.length - 2 * pad) / n for i in range(n)]


def ledge(w, z, stone, d=0.216):
    for dz, u, h in [(-0.129, 0.66, 0.109), (-0.019, 1, 0.057), (0.039, 1.08, 0.036)]:
        w.block(-0.018, w.length + 0.018, -0.065, d * u, z + dz, z + dz + h, stone)


def cornice(w, z, m, big=True):
    for dz, d, h in [
        (-0.916, 0.129, 0.15),
        (-0.766, 0.164, 0.083),
        (-0.678, 0.14, 0.338),
        (-0.339, 0.355, 0.069),
        (-0.268, 0.294, 0.092),
        (-0.174, 0.473, 0.101),
        (-0.069, 0.576, 0.117),
    ]:
        w.block(
            -0.068,
            w.length + 0.068,
            -0.117,
            d,
            z + dz,
            z + dz + h,
            Z if dz > -0.07 else m,
        )
    if big:
        for x in stations(w, max(1, round(w.length / 0.432))):
            w.block(x - 0.101, x + 0.101, 0.127, 0.326, z - 0.512, z - 0.339, m)


def pier(w, l, r, z, t, m, step=0):
    if r < l + 0.003 or t < z + 0.003:
        return
    # Jointed bed courses, deeper and more irregular on the Wawelberg granite.
    if not step:
        w.block(l, r, -0.633, 0, z, t, m)
        return
    w.block(l, r, -0.643, -0.04, z, t, m)
    for i in range(floor(z / step), ceil(t / step)):
        bot, top = max(z, i * step + 0.011), min(t, (i + 1) * step - 0.011)
        n = max(1, round((r - l) / 1.21)) if m in ("Rock", "Rustic") else 1
        for j in range(n):
            x = l + (r - l) * j / n
            depth = (
                0.037 + 0.012 * ((i * 17 + j * 7) % 4)
                if m in ("Rock", "Rustic")
                else 0.024
            )
            w.block(x + 0.007, x + (r - l) / n - 0.007, -0.052, depth, bot, top, m)
            if m == "Rustic":
                w.block(
                    x + 0.051,
                    x + (r - l) / n - 0.051,
                    depth - 0.011,
                    depth + 0.025,
                    bot + 0.043,
                    top - 0.036,
                    m,
                )


def spandrels(w, x, z, a, cap, stone, depth=-0.636):
    for j in range(18):
        p, q = [
            (x - a * cos(k * pi / 18), z + cap * sin(k * pi / 18)) for k in (j, j + 1)
        ]
        solid(
            w,
            [p, q, (q[0], z + cap + 0.006), (p[0], z + cap + 0.006)],
            depth,
            0.009,
            stone,
        )


# Dimensions of each locally drawn aperture. Opening width and height are also used by UCX.
SIZES = {
    "Window": (0.7, 2.1, 0),
    "Crown": (0.7, 2.1, 0),
    "Round": (0.7, 2.1, 0.56),
    "Door": (0.855, 3.54, 0.56),
    "Portal": (0.855, 3.54, 0),
    "Service": (0.61, 1.752, 0),
    "GraniteLight": (0.75, 2.1, 0),
    "ArchedGranite": (0.5, 2, 0.56),
    "CurvedCase": (1, 3.506, 0.619),
    "Double": (1, 3.506, 0.619),
    "Case": (1, 3.506, 0),
    "Tall": (1, 3.506, 0),
    "WA": (1.71, 5.041, 1.71),
    "WB": (0.776, 3.743, 0.776),
    "WC": (0.637, 2.349, 0.637),
    "Passage": (1.16, 4.0, 0.571),
}


def band(w, k, lots, z, t, rows, m, rust=0):
    edge = -0.032
    for x, name, a, b, h in sorted(rows):
        l, r = x - a, x + a
        assert (
            l >= edge - 0.003
            and r <= w.length + 0.032
            and b >= z - 0.001
            and b + h < t + 0.008
        ), (k, l, r, name, z, b, h, t, edge, w.length)
        bw, bh, cap = SIZES[name]
        cap *= h / bh
        pier(w, edge, l, z, t, m, rust)
        pier(w, l, r, z, b, m, rust)
        pier(w, l, r, b + h, t, m, rust)
        if cap:
            spandrels(w, x, b + h - cap, a, cap, m)
        isdoor = name in ("Door", "Portal")
        if z < 2.8:
            w.block(edge, l, -0.669, 0, z, t, m, True, False)
            if name == "Passage" or isdoor:
                w.block(l, r, -0.67, 0, b + h - cap, t, m, True, False)
            else:
                w.block(l, r, -0.64, -0.26, z, t, m, True, False)
        if name != "Passage":
            place(name, w, x, 0, b, scale=(a / bw, 1, h / bh))
        if isdoor:
            p = w.at(x, 0, b)
            label = k + "_" + str(len(lots["entries"]))
            lots["entries"][label] = dict(
                address=k,
                local_m=p,
                ue_cm=ue(*p),
                normal_yaw_deg=degrees(atan2(w.s, w.c)) + 90,
                mesh=name,
            )
            for s in (-1, 1):
                u = x + s * (a + 0.212)
                w.block(
                    u - 0.089,
                    u + 0.089,
                    -0.045,
                    0.18,
                    0.022,
                    b + h + 0.114,
                    "Polish" if k == "12" else "Band",
                )
                w.block(u - 0.142, u + 0.142, -0.031, 0.247, 0.037, 0.441, "Plinth")
            place("Lamp", w, x, 0.278, b + h + 0.121, scale=(0.84, 0.84, 0.84))
        edge = r
    pier(w, edge, w.length + 0.032, z, t, m, rust)
    if z < 2.8:
        w.block(edge, w.length + 0.032, -0.671, 0, z, t, m, True, False)


def plinth(w, openings):
    a = 0
    for x, name, u, _, _ in sorted(openings):
        if name in ("Door", "Portal", "Passage"):
            w.block(a, x - u, -0.041, 0.103, 0.015, 0.313, "Plinth")
            a = x + u
    w.block(a, w.length, -0.041, 0.103, 0.015, 0.313, "Plinth")


def arch_stones(w, x, z, a, r, depth, m, n):
    for j in range(n):
        p = -pi / 2 + pi * j / n + 0.004
        q = p + pi / n - 0.008
        d = 0.077 if j == n // 2 else 0.021 * (j % 3)
        solid(
            w,
            [
                (x + u * sin(v), z + u * cos(v))
                for u, v in ((a, p), (a + r + d, p), (a + r + d, q), (a, q))
            ],
            -0.022,
            depth + d,
            m,
        )


def arcade(name):
    w = module(name)
    a, h, cap = SIZES[name]
    top = h - cap
    m = "Rock"
    w.block(-a, a, -0.587, -0.414, 0, top, "Glazing")
    solid(
        w,
        [(a * cos(j * pi / 20), top + cap * sin(j * pi / 20)) for j in range(21)],
        -0.477,
        -0.413,
        "Transom",
    )
    for x in (-a, 0, a):
        w.block(x - 0.048, x + 0.048, -0.45, -0.245, 0, top, "Oak")
    for z in (0.17, top * 0.682, top):
        w.block(-a, a, -0.488, -0.247, z - 0.041, z + 0.043, "Bronze")
    for j in range(1, 6 if name == "WA" else 4):
        t = pi * j / (6 if name == "WA" else 4)
        tube(
            w,
            [(0, -0.344, top), (a * cos(t), -0.344, top + cap * sin(t))],
            0.025,
            "Frame",
            6,
        )
    arc(w, 0, top, a - 0.066, cap - 0.066, 0.069, -0.444, -0.21, "Oak")
    thick = 0.251 if name == "WA" else 0.123
    arch_stones(w, 0, top, a, thick, 0.175, m, 17 if name == "WA" else 11)
    for sign in (-1, 1):
        x = sign * (a + 0.057)
        if name == "WA":
            w.block(x - 0.164, x + 0.164, -0.214, 0.172, 0, top, m)
            for z, d, r in [
                (0.01, 0.288, 0.286),
                (0.37, 0.21, 0.103),
                (top - 0.324, 0.191, 0.144),
                (top - 0.174, 0.297, 0.176),
            ]:
                w.block(x - d, x + d, -0.23, d + 0.053, z, z + r, m)
        else:
            w.block(x - 0.091, x + 0.091, -0.216, 0.099, 0, top, m)
    w.block(-a - 0.125, a + 0.125, -0.381, 0.196, -0.099, 0.062, "Rustic")


def wawelberg(w, lots, j):
    k = "07-09"
    L = w.length
    if j < 2:
        n = 13 if not j else 5
        xs = stations(w, n)
        pitch = L / n
        if not j:
            rows = [(x, "WA", min(pitch * 0.391, 1.722), 0.354, 5.041) for x in xs]
            band(w, k, lots, -0.212, 5.844, rows, "Rustic", 0.476)
            for i, x in enumerate(xs):
                place("Masque", w, x, 0.221, 5.477)
                if i < n - 1:
                    u = x + pitch * 0.5
                    w.block(u - 0.161, u + 0.161, 0.036, 0.379, 0.25, 3.28, "Rock")
            rows = [(x, "WB", pitch * 0.167, 6.124, 3.774) for x in stations(w, n * 2)]
            band(w, k, lots, 5.844, 10.531, rows, "Rock", 0.367)
            for i in range(n * 2 - 1):
                place(
                    "WCapital",
                    w,
                    (i + 1) * pitch / 2,
                    0.132,
                    6.067,
                    scale=(1, 1, 1.318),
                )
            for z in (5.836, 10.557):
                ledge(w, z, "Rock", 0.458)
        else:
            rows = [
                (
                    x,
                    "Door" if i == 2 else "WC",
                    1.299 if i == 2 else 0.681,
                    0.165 if i == 2 else 1.036,
                    3.591 if i == 2 else 2.826,
                )
                for i, x in enumerate(xs)
            ]
            band(w, k, lots, -0.212, 4.255, rows, "Rustic", 0.447)
            band(
                w,
                k,
                lots,
                4.255,
                10.531,
                [(x, "WC", 0.79, 4.963, 2.791) for x in xs],
                "Rustic",
                0.447,
            )
            for x in (xs[0], xs[2], xs[4]):
                arc(w, x, 4.833, 1.59, 1.62, 0.293, 0.059, 0.342, "Rock", n=18)
                arch_stones(w, x, 4.833, 1.801, 0.261, 0.37, "Rock", 13)
            for s in (-1, 1):
                for f in (1.93, 2.517):
                    x = L * 0.5 + s * f
                    turned(
                        w,
                        x,
                        0.197,
                        [
                            (0.023, 0.402),
                            (0.387, 0.418),
                            (0.522, 0.325),
                            (4.604, 0.277),
                            (4.782, 0.407),
                            (5.07, 0.408),
                        ],
                        "Rock",
                        18,
                    )
            fittings.balcony(w, L * 0.5, 1.694, 4.291)
            ledge(w, 10.58, "Rock", 0.516)
        band(
            w,
            k,
            lots,
            10.531,
            14.797,
            [(x, "WC", 0.676, 11.027, 2.952) for x in xs],
            "Rock",
            0.403,
        )
        twin = [x + s * min(0.73, pitch * 0.173) for x in xs for s in (-1, 1)]
        band(
            w,
            k,
            lots,
            14.797,
            18.918,
            [(x, "WC", 0.493, 15.291, 2.051) for x in twin],
            "Rock",
            0.403,
        )
        band(
            w,
            k,
            lots,
            18.918,
            22.058,
            [(x, "WC", 0.496, 19.176, 1.849) for x in twin],
            "Rock",
        )
        if not j:
            arc(w, L * 0.5, 15.353, 1.921, 2.702, 0.304, 0.062, 0.36, "Rock")
            for s in (-1, 1):
                place(
                    "Masque",
                    w,
                    L * 0.5 + s * 2.849,
                    0.21,
                    16.827,
                    scale=(1.61, 1.433, 1.664),
                )
        else:
            arc(w, L * 0.5, 12.568, 2.277, 3.421, 0.328, 0.069, 0.349, "Rock")
            for s in (-1, 1):
                place(
                    "Masque",
                    w,
                    L * 0.5 + s * 2.752,
                    0.26,
                    15.21,
                    scale=(1.716, 1.44, 1.712),
                )
                place(
                    "FanWindow",
                    w,
                    L * 0.5 + s * 2.017,
                    0.094,
                    19.993,
                    scale=(0.65, 0.71, 0.65),
                )
                for u in (3.104, 3.994):
                    x = L * 0.5 + s * u
                    w.block(x - 0.285, x + 0.285, 0, 0.321, 10.58, 18.59, "Rock")
                place(
                    "Pipe",
                    w,
                    0.335 if s < 0 else L - 0.335,
                    0.093,
                    0,
                    scale=(1, 1, 1.287),
                )
        for z in (14.33, 18.438):
            ledge(w, z, "Rock", 0.339)
        cornice(w, 22.079, "Rock")
        if j:
            # The pre-war view shows a recessed balustrade and an open iron
            # frame above the portal. The lettering cannot be read with certainty.
            balustrade(w, 0, L, 22.23, "Rock")
            for x in (0.32, L - 0.32, L / 2 - 4.1, L / 2 + 4.1):
                w.block(x - 0.183, x + 0.183, -0.396, 0.149, 22.17, 23.28, "Rock")
                w.block(x - 0.238, x + 0.238, -0.455, 0.216, 23.25, 23.37, "Rock")
            # Keep each light iron bay below the simplification threshold.
            # Otherwise reduction of the entire stone shell floats the top rail.
            rail = module("IronBay")
            for h in (0.156, 1.446):
                rail.block(-0.49, 0.49, -0.029, 0.029, h, h + 0.055, "Ironwork")
            for x in (-0.505, 0.505):
                rail.block(x - 0.015, x + 0.015, -0.034, 0.034, 0, 1.501, "Ironwork")
            tube(rail, [(-0.493, 0, 0.196), (0.493, 0, 1.466)], 0.020, "Ironwork", 6)
            for i in range(-4, 4):
                place("IronBay", w, L * 0.5 + (i + 0.5) * 1.04, -0.105, 23.074)
            # Deep rustication and the staggered return at the cut corner.
            for s in (-1, 1):
                for i in range(22):
                    x = 0 if s < 0 else L
                    y = 0.533 + i * 0.444
                    a = 0.81 if i % 2 else 1.24
                    l, r = sorted((x, x - s * a))
                    w.block(l, r, 0.009, 0.219, y, y + 0.416, "Rock")
                for i in range(9):
                    x = L * 0.5 + s * 2.186
                    z = 0.64 + i * 0.412
                    w.block(x - 0.651, x + 0.651, -0.089, 0.601, z, z + 0.286, "Rock")
                    w.block(
                        x - 0.62, x + 0.62, 0.571, 0.639, z + 0.024, z + 0.251, "Rustic"
                    )
            for delta in (-0.03, 0.187):
                arc(
                    w,
                    L / 2,
                    4.768,
                    2.127 + delta,
                    2.312 + delta,
                    0.132,
                    0.307,
                    0.519,
                    "Rock",
                    n=23,
                )
            arch_stones(w, L / 2, 4.768, 2.363, 0.247, 0.552, "Rock", 19)
        return
    elevations(w, k, j, 11, lots)


def balustrade(w, a, b, z, material="Band"):
    n = ceil((b - a) / 0.318)
    for i in range(n):
        place("Baluster", w, a + (i + 0.5) * (b - a) / n, -0.125, z)
    for t in (0, 0.809):
        w.block(a, b, -0.31, 0.062, z + t, z + t + 0.112, material)


def junker(w, lots):
    k = "12"
    L = w.length
    xs = stations(w, 7)
    step = L / 7
    rows = [
        (
            x,
            "Portal" if i in (0, 6) else "Tall",
            1.34 if i in (0, 6) else 1.774,
            0.165 if i in (0, 6) else 0.415,
            3.996,
        )
        for i, x in enumerate(xs)
    ]
    band(w, k, lots, -0.203, 5.102, rows, "Polish", 0.849)
    plinth(w, rows)
    for i, (z, t) in enumerate([(5.102, 9.361), (9.361, 13.711), (13.711, 17.582)]):
        band(
            w,
            k,
            lots,
            z,
            t,
            [(x, "Tall", 1.691, z + 0.662, t - z - 1.715) for x in xs],
            "Rapakiwi",
            0.706,
        )
        for x in xs:
            for s in (-1, 1):
                u = x + s * 0.556
                w.block(
                    u - 0.072,
                    u + 0.072,
                    -0.364,
                    0.086,
                    z + 0.647,
                    t - 1.016,
                    "Rapakiwi",
                )
            w.block(x - 1.714, x + 1.714, -0.036, 0.189, z + 0.481, z + 0.642, "Polish")
    band(
        w,
        k,
        lots,
        17.582,
        21.008,
        [
            (x + s * 1.173, "ArchedGranite", 0.454, 17.916, 2.017)
            for x in xs
            for s in (-1, 0, 1)
        ],
        "Rapakiwi",
    )
    for i in range(4):
        x = step * (i + 2)
        w.block(x - 0.521, x + 0.521, -0.087, 0.604, 4.922, 5.672, "Polish")
        place("JunkerShaft", w, x, 0.264, 5.661)
        w.block(x - 0.574, x + 0.574, -0.082, 0.705, 16.52, 17.566, "Rapakiwi")
        place("Muse" + str(i), w, x, 0.327, 17.638, scale=(1.128, 1.128, 1.047))
    for x in [step, 6 * step]:
        w.block(x - 0.36, x + 0.36, -0.036, 0.25, 0.038, 20.56, "Rapakiwi")
        for j in range(24):
            w.block(
                x - 0.345,
                x + 0.345,
                0.242,
                0.303,
                j * 0.837,
                j * 0.837 + 0.806,
                "Polish",
            )
    for x in xs[1:-1]:
        w.block(x - 2.067, x + 2.067, -0.033, 0.329, 5.064, 5.361, "Polish")
    for z in (4.883, 16.483):
        ledge(w, z, "Rapakiwi", 0.364)
    cornice(w, 21.025, "Rapakiwi")
    for x in [0.269, L - 0.269]:
        place("Pipe", w, x, 0, 0, scale=(1, 1, 1.21))


def elevations(w, k, j, n, lots):
    p = CONFIG[k]
    L = w.length
    xs = stations(w, n)
    step = L / n
    mat = COATS[k]
    tone = "Rock" if k == "07-09" else S
    a = min(p["width"] * 0.5, 0.312 * step)
    axis = (
        p["gate"] - 1
        if not j
        else (0 if n == 1 and k in ("13", "15", "16") else n // 2 if n > 7 else -1)
    )
    if k == "18" and j == 0:
        # Keep the infilled nineteenth-century loggias. No restored corner porticoes.
        axis = 14
    z = 0.0
    for level, rise in enumerate(p["storeys"]):
        t = z + rise
        last = level == len(p["storeys"]) - 1
        rows = []
        for i, x in enumerate(xs):
            at_gate = i == axis
            if level == 0:
                u = min(step * 0.357, 1.547)
                typ = "CurvedCase" if k in ("05", "13", "15") else "Case"
                if k in ("03", "04"):
                    typ, u = "Window", min(a, 0.738)
                if k == "04" and i > 6:
                    typ, u = "Case", min(step * 0.353, 1.21)
                if k == "10":
                    typ = "Case"
                if k == "07-09":
                    typ = "WC"
                b = 0.389
                if at_gate:
                    if not j and k in PASSAGES:
                        typ, u = "Passage", 1.149
                    else:
                        typ, u = (
                            ("Door" if k not in ("11", "16") else "Portal"),
                            min(1.206, step * 0.339),
                        )
                    b = 0.165
                h = rise - b - (0.565 if typ == "Passage" else 0.737)
            else:
                typ, u = "Window", a
                b = z + (0.654 if not last else 0.564)
                h = rise - (1.48 if not last else 1.637)
                if k == "03" and last:
                    h = 1.293
                if k == "04" and i < 6 and level == 1:
                    typ = "Crown"
                if k == "05":
                    if level == 1 and abs(i - n // 2) > 2:
                        typ = "Window"
                    if level == 2:
                        typ = "Crown" if abs(i - n // 2) < 2 else "Window"
                if k == "06" and level == 2 and i % 2 == 1:
                    typ = "Crown"
                if k == "07-09":
                    typ = "WC"
                if k == "11" and level == 1 and (j != 0 or 2 < i < n - 3):
                    typ, u, b, h = "Case", step * 0.371, z + 0.227, rise - 0.624
                if k == "11" and (
                    level == 2
                    and (j or i < 4 or i >= n - 4)
                    or level == 4
                    and not j
                    and 3 <= i < n - 3
                ):
                    typ = "Round"
                if (
                    k == "13"
                    and level == 2
                    and (i + 1 in (3, n - 2, n // 2 + 1) or i % 3 == 0)
                ):
                    typ = "Crown"
                if k == "15":
                    if level == 1 and (n < 3 or i in (0, n - 1)):
                        typ = "Round"
                    if n < 3:
                        u = min(step * 0.28, 1.135)
                if k == "16" and level in (1, 2):
                    typ = "Crown" if level == 2 and (i < 2 or i >= n - 2) else "Round"
                if k == "18":
                    if level == 3:
                        b, h = z + 0.335, 1.184
                    if level == 2:
                        typ = "Crown" if (i % 5 == 1 or i == axis) else "Window"
                if k == "10" and level == 1 and i == 5:
                    typ = "Round"
            rows.append((x, typ, u, b, h))
        color = mat
        if k == "04" and not j:
            # Distinct former holdings, a shared cornice.
            color = mat
            split = step * 6

        if not level and k in ("11", "16"):
            color = "Band"
        if k == "07-09":
            color = "Rock"
        rust = (
            0.446
            if (
                level == 0
                or level == 1
                and k in ("13", "05", "15", "16")
                or k == "07-09"
            )
            else 0
        )
        fz = z if level else -0.194
        if k == "04" and not j:
            for start, end, idx, coat in [
                (0, split, slice(0, 6), "Honey"),
                (split, L, slice(6, None), color),
            ]:
                sub = run(w, w.at(start, 0, 0), w.at(end, 0, 0))
                band(
                    sub,
                    k,
                    lots,
                    fz,
                    t,
                    [(x - start, *rest) for x, *rest in rows[idx]],
                    coat,
                    rust,
                )
        else:
            band(w, k, lots, fz, t, rows, color, rust)
        if level == 0:
            plinth(w, rows)
            if not j and k in PASSAGES:
                x, _, rad, b, h = rows[axis]
                top = b + h
                cap = 0.571 * h / 4
                for s in (-1, 1):
                    q = x + s * (rad + 0.071)
                    w.block(q - 0.079, q + 0.079, -0.364, 0.177, 0.04, top - cap, S)
                arc(w, x, top - cap, rad, cap, 0.144, -0.633, 0.203, S, n=22)
                w.block(
                    x - 0.152, x + 0.152, 0.043, 0.258, top - 0.132, top + 0.168, "Band"
                )
                lots["passages"][k] = dict(
                    center=x,
                    radius=rad,
                    soffit_m=top - cap,
                    cap_m=cap,
                    street=w.at(x, 0, 0),
                )
            if not j and k not in ("03", "04", "07-09"):
                for ix in range(1, n - 1, 4):
                    if ix != axis:
                        place(
                            "Hood",
                            w,
                            xs[ix],
                            0.179,
                            rise - 0.775,
                            scale=(min(1.394, step * 0.39), 0.72, 0.75),
                        )
        if level == 1 and k in ("08", "06", "13", "18"):
            for i, x in enumerate(xs):
                if i % 2 == 0 or k == "08":
                    place(
                        "Festoons",
                        w,
                        x,
                        0,
                        z + rise - 0.752,
                        scale=(a * 0.944, 1, 0.778),
                    )
        if level == 2:
            for i, (x, name, u, b, h) in enumerate(rows):
                if name == "Window" and k not in ("03", "10", "15"):
                    w.block(
                        x - u - 0.258,
                        x + u + 0.258,
                        0.026,
                        0.267,
                        b + h + 0.195,
                        b + h + 0.313,
                        tone,
                    )
                if k in ("05", "16"):
                    place("Festoons", w, x, 0.045, b - 0.485, scale=(a, 1, 0.944))
        if k == "15" and level == 1:
            for x in xs:
                if n > 2:
                    place(
                        "FanWindow", w, x, 0.085, t + 0.021, scale=(0.639, 0.668, 0.639)
                    )
        if not last:
            if k != "15" or level != 1:
                ledge(w, t, tone, 0.326 if level == 0 else 0.164)
            if k in ("03", "04", "05", "06", "08", "10") and level == 1:
                ledge(w, t + 0.323, tone, 0.099)
        z = t
    cornice(w, z, tone)
    if n >= 4:
        for i in [0, n]:
            x = 0.253 if i == 0 else L - 0.253
            if k == "03":
                # Narrow terminal risalits.
                l, r = (0, step) if not i else (L - step, L)
                for q in (l + 0.167, r - 0.167):
                    w.block(q - 0.134, q + 0.134, -0.027, 0.149, 0.124, z - 0.232, mat)
                for h in (4.5, 8.5, 12.6, z - 0.087):
                    w.block(l, r, 0, 0.273, h - 0.138, h, tone)
            if k in ("05", "11", "13", "15", "16", "18"):
                w.block(x - 0.19, x + 0.19, -0.146, 0.193, 0.068, z - 0.51, mat)
                for a1 in range(1, 17):
                    y = 0.18 + 0.467 * a1
                    w.block(x - 0.208, x + 0.208, 0.165, 0.242, y, y + 0.421, mat)
        pipes = [0.35, L - 0.313]
        if k == "03":
            pipes = [step, L - step]
        elif n >= 11 and (j or k not in fittings.SIGNS):
            pipes.insert(1, step * (n // 2))
        elif k == "06":
            pipes.insert(1, step * (n // 2))
        for x in pipes:
            place("Pipe", w, x, 0.085, 0, scale=(1, 1, z / 17))
    if k == "03":
        place("Bay", w, xs[-1], 0, 4.522)
        fittings.balcony(w, xs[-1], 1.008, 8.416)
    if k == "05":
        fittings.pediment(w, L * 0.5, 3.813, z - 0.044, 1.017, tone)
        for i in (0, 1, 7, 8, 11, 12, n - 1, n):
            place(
                "Pilaster",
                w,
                step * i if i not in (0, n) else 0.34 if not i else L - 0.34,
                0.06,
                8.56,
                scale=(0.87, 1, 0.934),
            )
    if k in ("11", "16", "15"):
        for i in range(1, n):
            if k == "15":
                if j == 0 and i in p["piers"] or j in (1, 5) and 2 <= i <= n - 2:
                    place("ChicherinIon", w, i * step, 0.295, 5.179)
            elif (j == 0 and i in p["piers"]) or (j > 0 and 1 < i < n - 1):
                place("Pilaster", w, i * step, 0.023, 8.543, scale=(0.97, 1, 0.982))
        if k == "15" and n < 3:
            for x in (0.46, L - 0.46):
                place("ChicherinIon", w, x, 0.312, 5.178)
            balustrade(w, 0, L, z)
        if k == "16":
            for i, x in enumerate(xs):
                if i % 3 == 1 or n == 1:
                    arc(w, x, z - 0.447, 0.953, 0.575, 0.144, 0.247, 0.611, tone)
                    place("Festoons", w, x, 0.278, z - 0.394, scale=(0.75, 0.74, 0.831))
    if k == "13" and n >= 10:
        fittings.pediment(w, L * 0.5, step * 2.995, z - 0.207, 2.127, tone)
        for x in (xs[2], xs[n // 2], xs[-3]):
            fittings.balcony(w, x, 1.527, 8.852)
    elif k == "13" and n == 1:
        for h in (4.742, 8.792):
            fittings.balcony(w, L / 2, min(L * 0.44, 1.34), h)
    elif not j and k not in ("03", "07-09"):
        for i in p.get("balconies", []):
            fittings.balcony(
                w, xs[i - 1], min(1.93, step * 0.625), sum(p["storeys"][:2]) + 0.137
            )
    if k == "15" and 0 < j < 6 and n <= 2:
        fittings.balcony(w, L * 0.5, L * 0.487, 5.176)
    if not j:
        fittings.lettering(w, k, lots, p["storeys"][0] - 0.328)


def rear(w, k, h, court=False):
    L = w.length
    if L < 0.004:
        return
    m = "Render"
    w.block(-0.058, L + 0.058, -0.394, 0.006, -0.212, h, m, True)
    if L > 1.18:
        w.block(-0.03, L + 0.03, -0.104, 0.094, 0, 0.717, "Plinth")
        ledge(w, h - 0.116, "Band", 0.232)
    if L < 3.36 or not court:
        return
    n = max(1, int(L / 3.237))
    z = 0
    for rise in CONFIG[k]["storeys"]:
        for x in stations(w, n):
            place(
                "Service",
                w,
                x,
                0.418,
                z + 0.864,
                scale=(0.97, 0.997, min(1.153, (rise - 1.312) / 1.752)),
            )
        z += rise
    if L > 6:
        place("Pipe", w, 0.241, 0.077, 0.031, scale=(0.913, 0.914, h / 17))


def tunnel(front, w, k, h, lots):
    # Preserve both pilot carriage axes. The walking surface stays with the city.
    rec = lots["passages"][k]
    x, a, z, cap = (rec[q] for q in ("center", "radius", "soffit_m", "cap_m"))
    P, Q = [front.at(x + s * a, 0, 0) for s in (-1, 1)]
    l, r = sorted([(q[0] - w.x) * w.c + (q[1] - w.y) * w.s for q in (P, Q)])
    assert 0 < l < r < w.length
    rec["court"] = w.at((l + r) * 0.5, 0, 0)
    rec["length_m"] = dist(rec["court"], rec["street"])
    rec["width_m"] = r - l
    for c, d in ((0, l), (r, w.length)):
        rear(run(w, w.at(c, 0, 0), w.at(d, 0, 0)), k, h, True)
    pier(w, l, r, z + cap, h, "Render")
    spandrels(w, (l + r) * 0.5, z, (r - l) * 0.5, cap, "Render")
    arc(w, (l + r) * 0.5, z, (r - l) * 0.5, cap, 0.151, -0.401, 0.126, "Band")
    w.block(l, r, -0.54, 0.013, z + cap, h, "Render", True, False)
    for i, (p, b) in enumerate(((P, r), (Q, l))):
        side = run(w, p, w.at(b, 0, 0))
        left, right = (-0.181, 0) if not i else (0, 0.181)
        side.block(0, side.length, left, right, -0.212, z, "Render", True)
        for t in (0, side.length * 0.33, side.length * 0.66, side.length - 0.253):
            side.block(t, t + 0.253, left - 0.044, right + 0.044, 0.013, z, "Band")

    def curve(f, i):
        t = i * pi / 24
        c = x if f == front else (r + l) / 2
        radius = a if f == front else -(r - l) / 2
        return f.at(c - radius * cos(t), 0, z + cap * sin(t))

    for j in range(24):
        w.b.face(
            [curve(front, j), curve(front, j + 1), curve(w, j + 1), curve(w, j)],
            "Render",
        )
    for pos in (0.16, 0.5, 0.844):
        arc(
            front,
            x,
            z,
            a - 0.083,
            cap - 0.089,
            0.118,
            -rec["length_m"] * pos - 0.119,
            -rec["length_m"] * pos + 0.119,
            "Band",
        )
    front.block(
        x - a, x + a, -rec["length_m"], 0, z + cap, z + cap + 0.217, Z, True, False
    )


def roof(w, rings, h, rise):
    # Constrained roof triangles, including the holes for courts. Height by the closest eave.
    poly = []
    pts = []
    for ring in rings:
        n = len(pts)
        pts.extend(map(Vector, ring))
        poly.append(list(range(n, len(pts))))
    edges = [(a, b) for row in poly for a, b in zip(row, row[1:] + row[:1])]
    segments = [(pts[a], pts[b]) for a, b in edges]

    def distance(v):
        return min(
            (
                v
                - a
                - (b - a)
                * max(
                    0, min(1, (v - a).dot(b - a) / max(1e-10, (b - a).length_squared))
                )
            ).length
            for a, b in segments
        )

    def inside(x, y):
        return (
            sum(
                (a.y > y) != (b.y > y)
                and x < (b.x - a.x) * (y - a.y) / (b.y - a.y) + a.x
                for a, b in segments
            )
            % 2
        )

    xs, ys = zip(*rings[0])
    for x in range(floor(min(xs)), ceil(max(xs)), 3):
        for y in range(floor(min(ys)), ceil(max(ys)), 3):
            p = Vector((x + 0.317, y + 0.51))
            if inside(*p) and distance(p) > 0.27:
                pts.append(p)
    verts, _, faces, *_ = delaunay_2d_cdt(pts, edges, [], 1, 0.0004, False)
    heights = [h + rise * min(1, distance(v) / 6.36) for v in verts]
    area = 0
    for face in faces:
        a, b, c = (verts[j] for j in face)
        if not inside(*((a + b + c) / 3)):
            continue
        cross = (b - a).cross(c - a)
        if abs(cross) < 0.000001:
            continue
        area += abs(cross) * 0.5
        w.b.face(
            [(*verts[j], heights[j]) for j in (face if cross > 0 else reversed(face))],
            Z,
        )

    def size(r):
        return 0.5 * abs(
            sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(r, r[1:] + r[:1]))
        )

    goal = size(rings[0]) - sum(size(r) for r in rings[1:])
    assert abs(area - goal) < 0.09, (area, goal)
    for a, b in segments:
        f = run(w, a, b)
        f.block(-0.017, f.length + 0.017, -0.176, 0.025, h - 0.228, h + 0.006, Z)
    for x in stations(w, max(2, int(w.length / 8.6)), 1.18):
        p = w.at(x, -5.671, 0)
        if inside(*p[:2]):
            place(
                "Pot",
                w,
                x,
                -5.671,
                h + rise * min(1, distance(Vector(p[:2])) / 6.36) - 0.601,
            )
    return area


def house(k, lots):
    name = "Shell" + k.replace("-", "")
    f = module(name)
    h = sum(CONFIG[k]["storeys"])
    rings = RINGS[k]
    front = None
    covered = set()
    starts = set()
    for j, (a, b, n) in enumerate(spans(k)):
        row = rings[0]
        w = run(f, row[a], row[b])
        if j == 0:
            front = w
        starts.add(a)
        for u in range(a, b if b > a else b + len(row)):
            assert u % len(row) not in covered
            covered.add(u % len(row))
        lots["fronts"].append(
            dict(address=k, index=j, start=row[a], end=row[b], axes=n)
        )
        if k == "07-09":
            wawelberg(w, lots, j)
        elif k == "12":
            junker(w, lots)
        else:
            elevations(w, k, j, n, lots)
    outline = []
    for j, row in enumerate(rings):
        current = []
        for i, p in enumerate(row):
            if not j and i in covered:
                if i in starts:
                    current.append(p)
                continue
            if j == 1 and k in PASSAGES:
                a, b = PASSAGES[k]
                if a <= i < b:
                    if i == a:
                        tunnel(front, run(f, p, row[b]), k, h, lots)
                        current.append(p)
                    continue
            current.append(p)
            q = row[(i + 1) % len(row)]
            if dist(p, q) > 0.004:
                rear(run(f, p, q), k, h, j or (k == "18" and i in (12, 13, 16, 19, 21)))
        outline.append(current)
    lots["survey"][k]["roof_plan_area_m2"] = roof(front, outline, h, CONFIG[k]["roof"])
    x, y = pivot(k)

    def rebase(ps):
        return [(u - x, v - y, z) for u, v, z in ps]

    f.b.verts = rebase(f.b.verts)
    f.b.hulls = [rebase(b) for b in f.b.hulls]
    poses[name] = [(x, y, 0, 0, 1, 1, 1)]
    lots["survey"][k]["shell"] = name


def build(lots):
    ornaments()
    fittings.register()
    for name in ("WA", "WB", "WC"):
        arcade(name)
    for k in KEYS:
        house(k, lots)
    # Omit unused catalogue variants in this revision of the block.
    for name in set(models) - set(poses):
        del models[name]
