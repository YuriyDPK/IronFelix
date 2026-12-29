"""Separate survey shells and instanced architectural orders, in the CI17 city frame."""

from math import pi, dist, atan2, cos, sin, degrees
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from modules import Wall
from kit import (
    module,
    place,
    poses,
    solid,
    rectangle,
    tube,
    turned,
    frame,
    P,
    S,
    O,
    R,
    G,
    I,
    Z,
)
from siteplan import BANK, HOUSE, GUARD, ARC, TURN, ue, along
from details import ornament, sash, B

# Half width, height, surround, material. Z origin at sill.
SPEC = {
    "BankCasement": (0.91, 2.38, "flat", B),
    "BankArched": (0.966, 3.126, "arch", B),
    "BankPediment": (0.87, 2.98, "crown", B),
    "BankSash": (0.973, 3.03, "flat", B),
    "BankSkin": (0.84, 2.018, "flat", "Gneiss"),
    "BankLobby": (1.026, 3.648, "bankdoor", "Gneiss"),
    "Display": (2.011, 3.821, "shop", "Gneiss"),
    "Mullion": (1.996, 2.184, "shop", "Gneiss"),
    "Bay": (1.633, 2.38, "flat", B),
    "StaffLamp": (0.704, 2.219, "flat", S),
    "StaffPiano": (0.776, 2.88, "crown", S),
    "StaffUpper": (0.736, 1.98, "flat", S),
    "StaffBasement": (0.55, 0.817, "flat", "Granite"),
    "StaffEntry": (1.14, 3.832, "bankdoor", "Granite"),
    "StaffRoof": (0.494, 1.454, "flat", S),
    "GuardLower": (0.91, 2.464, "flat", S),
    "GuardSecond": (0.909, 1.897, "flat", S),
    "GuardUpper": (0.996, 3.258, "flat", S),
    "GuardAttic": (0.898, 2.137, "flat", S),
    "GuardDoor": (1.33, 3.26, "door", R),
    "GuardLight": (1.331, 2.22, "flat", R),
    "Service": (0.619, 1.814, "flat", "Weathered"),
}
entries = {}


def run(w, a, b):
    return Wall(w.b, a[:2], b[:2])


def station(w, count, pad=0):
    return [pad + (i + 0.5) * (w.length - 2 * pad) / count for i in range(count)]


def block(w, l, r, z, t, m, rust=0):
    if r <= l + 0.003 or t <= z + 0.003:
        return
    w.block(l, r, -0.671, -0.04 if rust else 0, z, t, m)
    if rust:
        start = int(z // rust)
        for j in range(start, int(t // rust) + 1):
            b = max(z, rust * j + 0.009)
            h = min(t, rust * (j + 1) - 0.009)
            if h > b + 0.003:
                w.block(l, r, -0.059, 0.028 if j % 3 else 0.035, b, h, m)


def band(w, z, t, rows, m, rust=0, depth=0.68):
    edge = -0.032
    for x, name, b, *meta in sorted(rows):
        a, h, style, stone = SPEC[name]
        l, r = x - a, x + a
        assert (
            l >= edge - 0.004
            and r < w.length + 0.05
            and b >= z - 0.001
            and b + h < t + 0.002
        ), (x, name, l, r, edge, w.length, b, h, t)
        block(w, edge, l, z, t, m, rust)
        block(w, l, r, z, b, m, rust)
        block(w, l, r, b + h, t, m, rust)
        if style in ("arch", "bankdoor"):
            for j in range(18):
                p, q = [
                    (x - a * cos(pi * k / 18), b + h - 0.56 + 0.56 * sin(pi * k / 18))
                    for k in (j, j + 1)
                ]
                poly = [p, q, (q[0], b + h + 0.001), (p[0], b + h + 0.001)]
                solid(w, poly, -0.62, 0.007, m)
        door = style in ("bankdoor", "door")
        if t >= 0.16 and z < 2.8:
            w.block(edge, l, -depth, 0, z, t, m, True, False)
            if not door:
                w.block(l, r, -depth, -0.281, z, t, m, True, False)
            elif t > b + h:
                w.block(l, r, -depth, 0, b + h, t, m, True, False)
        place(name, w, x, 0, b)
        if door:
            label = meta[0]
            p = w.at(x, 0, b)
            entries[label] = dict(
                local_m=p,
                ue_cm=ue(*p),
                normal_yaw_deg=degrees(atan2(w.s, w.c)) + 90,
                mesh=name,
            )
        edge = r
    block(w, edge, w.length + 0.032, z, t, m, rust)
    if z < 2.8:
        w.block(edge, w.length + 0.032, -depth, 0, z, t, m, True, False)


def cornice(w, z, m, big=False):
    for dz, depth, h in [
        (-0.933, 0.133, 0.326),
        (-0.604, 0.164, 0.073),
        (-0.522, 0.32, 0.115),
        (-0.406, 0.277, 0.236),
        (-0.173, 0.501, 0.116),
        (-0.058, 0.579, 0.071),
    ]:
        w.block(
            -0.097,
            w.length + 0.097,
            -0.22,
            depth,
            z + dz,
            z + dz + h,
            m if dz < -0.06 else Z,
        )
    if big:
        n = max(1, int(w.length / 0.342))
        for x in station(w, n):
            w.block(x - 0.092, x + 0.092, 0.243, 0.462, z - 0.33, z - 0.157, m)


def divide(w, z, m, depth=0.18):
    for dz, s, h in [(-0.114, 0.74, 0.112), (-0.001, 1, 0.065), (0.066, 1.08, 0.025)]:
        w.block(
            -0.031,
            w.length + 0.031,
            -0.052,
            depth * s,
            z + dz,
            z + dz + h,
            m if dz < 0.05 else Z,
        )


def rails(w, l, r, z, d):
    count = max(1, round(r - l))
    step = (r - l) / count
    for j in range(count):
        place("Rail", w, l + (j + 0.5) * step, d, z, scale=(step, 1, 1))
    w.block(l, r, -0.091, d + 0.061, z - 0.172, z, B)
    for x in [l, r]:
        place("Rail", w, x, d * 0.5, z, rot=90, scale=(d, 1, 1))
        w.block(x - 0.13, x + 0.13, 0, d - 0.031, z - 0.361, z - 0.11, B)


def pipe(w, x, h):
    tube(
        w,
        [
            (x, 0.259, 0.414),
            (x, 0.219, 0.55),
            (x, 0.216, h - 0.624),
            (x, 0.481, h - 0.347),
            (x, 0.481, h - 0.031),
        ],
        [0.153, 0.108, 0.108, 0.148, 0.166],
        Z,
        12,
    )
    for i in range(8):
        z = 0.844 + i * (h - 2) / 7
        w.block(x - 0.055, x + 0.055, 0, 0.172, z - 0.047, z + 0.045, I)
        turned(w, x, 0.214, [(z - 0.041, 0.127), (z + 0.041, 0.127)], I, 12)


def portal(w, x, a, h, m):
    for sign in (-1, 1):
        p = x + sign * (a + 0.369)
        for l, d, z, t in [
            (0.236, 0.36, 0.038, h),
            (0.311, 0.454, 0.012, 0.421),
            (0.291, 0.402, h - 0.405, h - 0.18),
            (0.341, 0.485, h - 0.18, h + 0.018),
        ]:
            w.block(p - l, p + l, 0, d, z, t, m)
        for k in range(-1, 2):
            w.block(
                p + 0.131 * k - 0.03,
                p + 0.131 * k + 0.03,
                0.337,
                0.399,
                0.563,
                h - 0.55,
                m,
            )
    for z, b, t, d in [
        (h, 0.81, 0.328, 0.463),
        (h + 0.328, 0.896, 0.116, 0.536),
        (h + 0.444, 0.968, 0.09, 0.621),
    ]:
        w.block(x - a - b, x + a + b, -0.08, d, z, z + t, m)


def roof(w, outline, z):
    # Concave polygons including the return walls are capped independently.
    verts = [Vector((x, y, z)) for x, y in outline]
    for tri in tessellate_polygon([verts]):
        p, q, r = [verts[i] for i in tri]
        if (q - p).cross(r - p).z < 0:
            q, r = r, q
        w.b.face([tuple(p), tuple(q), tuple(r)], Z)
    for a, b in zip(outline, outline[1:] + outline[:1]):
        v = run(w, a, b)
        v.block(-0.03, v.length + 0.03, -0.321, 0.01, z - 0.36, z + 0.034, Z)


def pitch(w, z, h, d, stacks, return_slope=True):
    # Standing seams, ridge cap, individual stack heads and hipped return.
    l = w.length
    q = min(l * 0.205, 2.6)
    w.plane([(0, 0.04, z), (q, -d, z + h), (l - q, -d, z + h), (l, 0.04, z)], Z)
    low = -d * 1.98 if return_slope else -d
    w.plane([(q, -d, z + h), (0, low, z), (l, low, z), (l - q, -d, z + h)], Z)
    w.plane([(0, 0, z), (0, low, z), (q, -d, z + h)], Z)
    w.plane([(l, 0, z), (l - q, -d, z + h), (l, low, z)], Z)
    tube(w, [(q, -d, z + h), (l - q, -d, z + h)], 0.067, Z)
    for x in station(w, max(3, int(l / 0.715))):
        tube(w, [(x, 0, z), (q + (l - 2 * q) * x / l, -d, z + h)], 0.026, "Ironwork", 5)
    for j, x in enumerate(station(w, stacks, q)):
        place("Stack", w, x, -d, z + h - 0.927, scale=(1, 1, 1 if j % 3 else 1.116))


def service(w, h, mat=P, openings=True):
    if not openings or w.length < 2.4:
        w.block(-0.05, w.length + 0.05, -0.65, 0.002, -0.19, h, mat, True)
        return
    n = max(1, int(w.length / 3.428))
    floors = 4 if h < 21 else 5
    for i in range(floors):
        z = i * h / floors
        band(
            w,
            z - 0.186 if not i else z,
            z + h / floors,
            [(x, "Service", z + 0.771) for x in station(w, n)],
            mat,
        )
    cornice(w, h, mat)
    divide(w, h * 0.491, mat)


def guard(w):
    a = GUARD
    front = run(w, a[3], a[4])
    for j, b in enumerate(a):
        if j == 3:
            continue
        side = run(w, b, a[(j + 1) % len(a)])
        if j in (7, 8):
            continue
        if j == 6:
            side = run(w, a[6], a[9])
        if j in [0, 1, 2, 4, 5, 6, 9, 10]:
            count = {0: 2, 1: 3, 2: 1, 4: 1, 5: 3, 6: 17, 9: 3, 10: 2}[j]
            xs = station(side, count, 0.421)
            for z, t, bottom, key in [
                (-0.212, 4.271, 1.043, "GuardLower"),
                (4.271, 8.231, 5.147, "GuardSecond"),
                (8.231, 13.119, 8.973, "GuardUpper"),
                (13.119, 18.922, 13.934, "GuardAttic"),
            ]:
                band(
                    side, z, t, [(x, key, bottom) for x in xs], P, 0.447 if z < 8 else 0
                )
            side.block(-0.047, side.length + 0.047, -0.209, 0.057, 0.032, 0.805, G)
            divide(side, 8.24, S, 0.386)
            if j in (1, 5, 6):
                for i in range(count + 1):
                    x = 0.42 + i * (side.length - 0.84) / count
                    if j == 6 and 2 < i < count - 2:
                        continue
                    side.block(x - 0.414, x + 0.414, -0.05, 0.259, 8.25, 17.488, O)
                    for z, h in [(8.31, 0.295), (16.89, 0.365), (17.333, 0.14)]:
                        side.block(x - 0.526, x + 0.526, -0.029, 0.347, z, z + h, S)
            cornice(side, 18.92, S, True)
        else:
            service(side, 18.924)
    L = front.length
    xs = station(front, 11, 3.28)
    step = xs[1] - xs[0]
    for z, t, bottom, key in [
        (-0.212, 4.271, 1.043, "GuardLower"),
        (4.271, 8.231, 5.147, "GuardSecond"),
        (8.231, 13.119, 8.973, "GuardUpper"),
        (13.119, 19.561, 13.934, "GuardAttic"),
    ]:
        rows = [(x, key, bottom) for x in xs]
        if z < 8:
            for i, side in ((0, "North"), (-1, "South")):
                rows[i] = (
                    (xs[i], "GuardDoor", 0.165, "Guard" + side)
                    if z < 0
                    else (xs[i], "GuardLight", 4.48)
                )
        band(front, z, t, rows, P, 0.447 if z < 8 else 0)
    for l, r in [
        (0, xs[0] - 1.459),
        (xs[0] + 1.459, xs[-1] - 1.459),
        (xs[-1] + 1.459, L),
    ]:
        front.block(l, r, -0.012, 0.12, 0.026, 0.81, G)
    for i in range(12):
        place("GuardOrder", front, xs[0] - step / 2 + i * step, 0.478, 8.36)
    for x in (xs[0], xs[-1]):
        portal(front, x, 1.344, 7.045, S)
        front.block(x - 1.42, x + 1.42, 0.022, 0.225, 3.531, 4.318, R)
        for k in (-1, 1):
            front.block(
                x + k * 0.513 - 0.075,
                x + k * 0.513 + 0.075,
                0.012,
                0.222,
                4.133,
                6.828,
                R,
            )
    for x in xs[1:-1]:
        place("Trophy", front, x, 0.049, 4.374)
        rectangle(front, x, 4.368, 1.198, 0.476, 0.03, 0.067, S)
    for x in xs[1:-2]:
        place("GuardStandard", front, x + step / 2, 0.063, 1.327)
    for x in (0.752, L - 0.752):
        front.block(x - 0.494, x + 0.494, 0.012, 0.411, 8.231, 17.999, O)
        pipe(front, x, 19.58)
    for z in [8.194, 17.948]:
        front.block(-0.16, L + 0.16, -0.09, 1.128, z - 0.144, z + 0.198, S)
        divide(front, z + 0.218, S, 1.28)
    front.block(-0.08, L + 0.08, -0.034, 0.977, 18.32, 19.026, P)
    cornice(run(w, front.at(0, 0.899, 0), front.at(L, 0.899, 0)), 19.683, S, True)
    for i in range(19):
        x = (i + 0.5) * L / 19
        front.block(x - 0.349, x + 0.349, 0.967, 1.085, 18.398, 18.912, S)
    roof(w, a, 18.906)
    pitch(front, 19.57, 1.363, 7.54, 8)
    pitch(run(w, a[6], a[9]), 18.855, 1.48, 7.155, 7)


def meander(w, z):
    n = max(1, int(w.length / 0.762))
    step = w.length / n
    w.block(0, w.length, 0.002, 0.081, z, z + 0.431, "Granite")
    for j in range(n):
        path = [
            (0, 0.177),
            (0.162, 0.177),
            (0.162, 0.357),
            (0.769, 0.357),
            (0.769, 0.15),
            (0.463, 0.15),
            (0.463, 0.245),
            (0.321, 0.245),
            (0.321, 0.063),
            (0.901, 0.063),
            (0.901, 0.177),
            (1, 0.177),
        ]
        for p, q in zip(path, path[1:]):
            x = step * j
            w.block(
                x + min(p[0], q[0]) * step - 0.017,
                x + max(p[0], q[0]) * step + 0.017,
                0.08,
                0.134,
                z + min(p[1], q[1]) - 0.017,
                z + max(p[1], q[1]) + 0.017,
                S,
            )


def society(w):
    a = HOUSE
    u = along(a[0], a[1], dist(a[0], a[1]) - 0.886)
    v = along(a[3], a[5], 0.841)
    edge = [a[0], u, *TURN, v, a[5]]
    for j, (p, q) in enumerate(zip(edge, edge[1:])):
        side = run(w, p, q)
        L = side.length
        xs = station(side, [4, 1, 1, 1, 10][j])
        door = j == 2
        gate = j == 4
        if gate:
            xs = station(side, 10, 0.39)
            xs[4] -= 0.324
            xs[6] += 0.324
        lower = [(x, "StaffBasement", 0.553) for x in xs]
        mid = [(x, "StaffLamp", 2.773) for x in xs]
        if door or gate:
            i = 0 if door else 5
            x = xs[i]
            rows = [(l, "StaffLamp", 2.773) for k, l in enumerate(xs) if k != i]
            rows.append(
                (x, "StaffEntry", 0.165, "SocietyCorner" if door else "SocietyNevsky")
            )
            band(side, -0.21, 6.127, rows, P, 0.392)
            for k, l in enumerate(xs):
                if k == i:
                    continue
                side.block(l - 1.446, l + 1.446, -0.093, 0.052, 0.03, 2.073, "Granite")
                place("StaffBasement", side, l, 0.391, 0.587)
            portal(side, x, 1.14, 4.981, "Porphyry")
            for l, r in [(0, x - 1.612), (x + 1.612, L)]:
                if r > l + 0.07:
                    sub = run(w, side.at(l, 0, 0), side.at(r, 0, 0))
                    meander(sub, 2.082)
        else:
            band(side, -0.21, 2.18, lower, "Granite")
            meander(side, 2.063)
            band(side, 2.18, 6.127, mid, P, 0.392)
        band(side, 6.127, 11.774, [(x, "StaffPiano", 7.149) for x in xs], P)
        band(side, 11.774, 17.386, [(x, "StaffUpper", 12.628) for x in xs], P)
        for z in [6.051, 6.661, 11.777, 15.383]:
            divide(side, z, S, 0.249)
        side.block(-0.018, L + 0.018, 0.015, 0.117, 6.135, 6.543, S)
        for x in xs:
            place("Trophy", side, x, 0.052, 16.003, scale=(0.744, 0.877, 0.918))
            side.block(x - 1.007, x + 1.007, -0.131, 0.154, 6.785, 7.035, S)
        cornice(side, 17.386, S, True)
        if j == 4:
            # Additional storey on Nevsky only. Set the face behind the main cornice.
            high = run(w, side.at(0.622, -0.718, 0), side.at(L, -0.718, 0))
            band(
                high,
                17.221,
                20.441,
                [(x, "StaffRoof", 17.794) for x in station(high, 14)],
                P,
            )
            cornice(high, 20.662, S)
            pitch(high, 20.58, 1.464, 4.618, 4)
            for x in [1.328, L * 0.422, L - 0.801]:
                pipe(side, x, 17.333)
            for t, sign in [(0.63, -1), (L, 1)]:
                side.block(t - 0.128, t + 0.128, -9.6, -0.696, 17.25, 20.617, P)
                solid(
                    frame(side, t, -0.697, pi / 2),
                    [(-8.953, 20.471), (-4.476, 22.038), (0, 20.471)],
                    -0.164,
                    0.164,
                    P,
                )
        else:
            n = max(3, round(L / 0.327))
            for x in station(side, n):
                turned(
                    side,
                    x,
                    -0.161,
                    [
                        (17.322, 0.097),
                        (17.437, 0.121),
                        (17.561, 0.067),
                        (17.81, 0.088),
                        (17.916, 0.061),
                        (18.015, 0.104),
                    ],
                    S,
                    10,
                )
            side.block(-0.042, L + 0.042, -0.312, 0.023, 17.993, 18.127, S)
            if j == 0:
                pipe(side, L - 0.275, 17.356)
                pitch(side, 17.361, 1.877, 7.484, 2)
    for i in range(5, len(a)):
        side = run(w, a[i], a[(i + 1) % len(a)])
        service(side, 17.37, openings=i in (6, 7, 13, 14, 15, 16))
    roof(w, edge + a[6:], 17.375)


def bank(w):
    a = BANK

    # Deep stone piers and plate glass at the base. Rotunda piers follow the chord by pairs.
    def lower(f, groups, entry=False):
        widths = station(f, groups)
        sub = []
        for i, x in enumerate(widths):
            if entry and i == 1:
                sub.append((x, "BankLobby", 0.165, "BankNevsky"))
                portal(f, x, 0.992, 4.172, "Gneiss")
                place("KeyStone", f, x, 0.085, 3.911)
            else:
                sub.append((x, "Display", 0.438))
                for u in (-2.137, 2.137):
                    f.block(
                        x + u - 0.137,
                        x + u + 0.137,
                        0.038,
                        0.303,
                        0.041,
                        7.851,
                        "Gneiss",
                    )
                for u in (-1.22, 0, 1.22):
                    f.block(
                        x + u - 0.046,
                        x + u + 0.046,
                        -0.307,
                        -0.135,
                        0.431,
                        4.364,
                        "Bronze",
                    )
            f.block(x - 2.172, x + 2.172, 0.019, 0.189, 4.362, 4.702, "Gneiss")
        band(f, -0.2, 4.741, sub, "Gneiss", 0.482)
        band(f, 4.741, 7.961, [(x, "Mullion", 5.034) for x in widths], "Gneiss", 0.466)
        divide(f, 7.961, B, 0.34)

    for j in (0, 2):
        f = run(w, a[j], a[j + 1])
        L = f.length
        n = 8 if not j else 10
        lower(f, n // 2, j == 0)
        xs = station(f, n, 0.398)
        band(f, 7.961, 12.284, [(x, "BankSkin", 8.825) for x in xs], "Gneiss", 0.453)
        band(
            f,
            12.284,
            16.896,
            [
                (
                    x,
                    "BankPediment" if (k < 4 if not j else k >= 6) else "BankSash",
                    12.763,
                )
                for k, x in enumerate(xs)
            ],
            "Sandstone",
        )
        band(
            f,
            16.896,
            21.786,
            [
                (x, "Bay" if k == (3 if not j else 6) else "BankCasement", 17.435)
                for k, x in enumerate(xs)
            ],
            "Sandstone",
        )
        for z in [12.236, 16.82, 20.518]:
            divide(f, z, B, 0.344)
        for k in range(n + 1):
            x = 0.398 + k * (L - 0.796) / n
            if k in (0, 3, 4, n):
                f.block(x - 0.292, x + 0.292, 0, 0.224, 12.238, 20.644, B)
                f.block(x - 0.366, x + 0.366, 0, 0.378, 20.11, 20.555, B)
                place("KeyStone", f, x, 0.29, 20.19)
        x = xs[3 if not j else 6]
        rails(f, x - 2.19, x + 2.19, 12.391, 1.171)
        for sign in (-1, 1):
            for m in range(4):
                xc = x + sign * 1.61
                f.block(
                    xc - 0.124,
                    xc + 0.124,
                    0,
                    1.057 - m * 0.257,
                    12.104 - m * 0.142,
                    12.247 - m * 0.142,
                    B,
                )
        for l, r in [(0, x - 2.192), (x + 2.192, L)]:
            if r > l:
                rails(f, l, r, 12.382, 0.385)
        cornice(f, 21.794, B, True)
        pitch(f, 21.776, 3.132, 5.884, 5)
        for k, x in enumerate(xs):
            place("Dormer", f, x, -0.458, 21.742)
            f.block(x - 0.048, x + 0.048, 0.044, 0.126, 21.804, 22.59, I)
        rails(f, 0, L, 21.786, 0.126)
        for x in [0.388, L - 0.378, L * 0.593]:
            pipe(f, x, 21.802)
    for j in range(6):
        f = run(w, ARC[j], ARC[j + 1])
        x = f.length / 2
        lower(f, 1)
        band(f, 7.961, 12.284, [(x, "BankSkin", 8.84)], "Gneiss", 0.438)
        band(f, 12.284, 16.884, [(x, "BankArched", 12.806)], "Sandstone")
        band(f, 16.884, 21.794, [(x, "BankCasement", 17.408)], "Sandstone")
        place("BankOrder", f, 0, 0.288, 12.528)
        if j == 0:
            place("BankOrder", f, 1.212, 0.305, 12.528)
        if j == 5:
            place("BankOrder", f, f.length - 1.212, 0.305, 12.528)
            place("BankOrder", f, f.length, 0.288, 12.528)
        f.block(-0.09, f.length + 0.091, 0.006, 0.681, 20.378, 20.847, B)
        cornice(f, 21.796, B, True)
        rails(f, -0.058, f.length + 0.058, 12.359, 0.944)
        for k in (-0.122, 0.885):
            f.block(k - 0.146, k + 0.146, 0.021, 0.703, 11.819, 12.243, B)
        f.block(-0.039, f.length + 0.034, -0.131, 0.194, 21.786, 22.797, "Sandstone")
        divide(f, 22.872, B, 0.321)
        if j in (0, 5):
            p = 0.51 if j == 0 else f.length - 0.51
            f.block(p - 0.427, p + 0.427, -0.324, 0.402, 21.567, 23.342, B)
            turned(
                f,
                p,
                0.024,
                [
                    (23.318, 0.46),
                    (23.462, 0.396),
                    (23.597, 0.283),
                    (23.88, 0.361),
                    (24.021, 0.308),
                    (24.229, 0.128),
                    (24.431, 0.034),
                ],
                B,
                22,
            )
    for i in range(3, len(a)):
        service(
            run(w, a[i], a[(i + 1) % len(a)]),
            21.776 if i > 6 else 19.874,
            "Sandstone",
            i in (3, 5, 6, 7),
        )
    roof(w, [a[0], *ARC, *a[3:]], 21.745)
    # Continuous sheet-metal cap behind the curved parapet.
    hub = run(w, a[1], a[2]).at(dist(a[1], a[2]) * 0.5, -12.1, 24.836)
    for p, q in zip(ARC, ARC[1:]):
        w.b.face([(*q, 22.754), (*p, 22.754), hub], Z)
        tube(w, [(*p, 22.754), hub], 0.043, Z, 6)
    for end in (a[1], a[2]):
        w.b.face([hub, (*end, 22.754), (*end, 21.742), (hub[0], hub[1], 21.742)], Z)
    # Closed service range along the south-western property.
    for j in (3, 4, 5, 6):
        side = run(w, a[j], a[j + 1])
        side.block(-0.039, side.length + 0.039, -0.441, 0, 19.843, 21.752, "Sandstone")
        cornice(side, 21.757, B)
    pitch(run(w, a[3], a[4]), 21.74, 2.612, 5.837, 3)


def build(lots):
    ornament()
    for name, args in SPEC.items():
        sash(name, *args)
    for key, method, poly in [
        ("Bank", bank, BANK),
        ("Society", society, HOUSE),
        ("Guard", guard, GUARD),
    ]:
        name = "Shell" + key
        w = module(name)
        method(w)
        # Rebase shell vertices and UCX to the original NEV pivot, leaving instances in world metres.
        x, y = poly[3 if key=="Society" else 0]

        def rebase(ps):
            return [(u - x, v - y, z) for u, v, z in ps]

        w.b.verts = rebase(w.b.verts)
        w.b.hulls = [rebase(h) for h in w.b.hulls]
        poses[name] = [(x, y, 0, 0, 1, 1, 1)]
    lots["entries"] = entries
