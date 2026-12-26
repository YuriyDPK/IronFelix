"""Millionnaya entrance, paired approaches, lateral stair flights and paving."""

from math import sin, cos, pi
from modules import BOX
from atelier import (
    kit,
    frame,
    place,
    along,
    turn,
    skin,
    prof,
    tube,
    wreath,
    panels,
    obstacle,
    sash,
)
from orders import row, lip, mould, spiral

DECK = 2.10
PIER = 9.51
LINE = 5.94
EDGE = 10.14
BEAM = DECK + 6.50
SOLE = BEAM - 5.26


def fittings():
    w = kit("Crown")
    wreath(w, 0, 0.044, 0.33, 0.238, "Terra")
    for s in (-1, 1):
        tube(
            w,
            [
                (0, 0.066, 0.519),
                (0.097 * s, 0.127, 0.567),
                (0.134 * s, 0.093, 0.642),
                (0.03 * s, 0.102, 0.626),
                (0.001, 0.08, 0.546),
            ],
            0.022,
            "Terra",
        )
    w = kit("Base")
    for z, t, h in [
        (0, 0.13, 0.648),
        (0.13, 0.185, 0.593),
        (0.18, 0.28, 0.552),
        (0.279, 1.057, 0.509),
        (1.05, 1.12, 0.546),
        (1.12, 1.186, 0.622),
        (1.18, 1.24, 0.583),
    ]:
        w.block(-0.747, 0.747, -h, h, z, t, "Rapakivi" if z < 1.12 else "GraniteDark")
    w = kit("Rose")
    for i in range(12):
        t = i * pi / 6
        skin(
            w,
            [
                [
                    (
                        cos(t) * x - sin(t) * r * cos(a * pi / 4),
                        sin(t) * x + cos(t) * r * cos(a * pi / 4),
                        z + r * 0.64 * sin(a * pi / 4),
                    )
                    for a in range(8)
                ]
                for x, r, z in [
                    (0.071, 0.032, 0.01),
                    (0.261, 0.065, -0.047),
                    (0.391, 0.071, -0.059),
                    (0.418, 0.009, -0.092),
                ]
            ],
            "Brass",
            caps=True,
        )
    turn(
        w,
        0,
        0,
        [(-0.162, 0.041), (-0.122, 0.086), (-0.057, 0.113), (0.026, 0.085)],
        "Brass",
        20,
    )


def atlas(w, k, x, y, yaw):
    # Contact plane is the underside of the narrow bearing, fingers along its edge.
    place("Base", x, y, DECK, yaw)
    place(f"Atlas{k:02}", x, y, SOLE, yaw)
    obstacle(frame(w, x, y, yaw), -0.712, 0.712, -0.468, 0.794, DECK, BEAM)


def pier(w, x, y, h):
    w.block(x - h, x + h, y - 0.483, y + 0.483, DECK, BEAM, "Lime", True)
    for z, t, d in [
        (2.10, 2.25, 0.126),
        (2.25, 2.37, 0.077),
        (2.36, 2.514, 0.039),
        (8.061, 8.125, 0.053),
        (8.285, 8.423, 0.072),
        (8.421, 8.6, 0.128),
    ]:
        w.block(x - h - d, x + h + d, y - 0.481 - d, y + 0.481 + d, z, t, "Lime")
    for s in (-1, 1):
        q = x + s * (h - 0.128)
        w.block(q - 0.085, q + 0.085, y + 0.47, y + 0.523, 2.511, 8.258, "Lime")
    if h > 1:
        w.block(x - 0.018, x + 0.018, y + 0.482, y + 0.485, 2.515, 8.062, "Recess")


def fascia(w, l, r, n):
    w.block(l, r, -0.39, 0.39, BEAM, 8.916, "Lime")
    prof(
        w,
        l,
        r,
        0,
        [
            (-0.63, 8.90),
            (0.457, 8.90),
            (0.495, 9.034),
            (0.555, 9.064),
            (0.56, 9.133),
            (0.486, 9.159),
            (0.486, 9.734),
            (0.569, 9.753),
            (0.603, 9.829),
            (0.601, 9.865),
            (0.699, 9.911),
            (0.729, 10.031),
            (0.763, 10.058),
            (0.78, 10.176),
            (-0.63, 10.176),
        ],
        "Lime",
    )
    w.block(l, r, -0.65, 0.795, 10.161, 10.215, "Copper")
    for x in row(l, r, n):
        along("Crown", w, x, 0.49, 9.112)
    for x in row(l, r, round((r - l) / 0.126)):
        w.block(x - 0.037, x + 0.037, 0.55, 0.609, 9.798, 9.882, "Lime")
    for x in row(l, r, round(r - l)):
        along("Balcony", w, x, 0.389, 10.2, 0, (r - l) / round(r - l), 1, 1.123)
    for i in range(n // 2 + 1):
        if n == 4 and abs(l + ((r - l) * i / 2)) > 6:
            continue
        x = l + 0.36 + (r - l - 0.72) * 2 * i / n
        for z, t, h in [
            (10.203, 11.233, 0.251),
            (10.217, 10.305, 0.31),
            (11.181, 11.299, 0.288),
            (11.296, 11.344, 0.319),
        ]:
            w.block(
                x - h,
                x + h,
                0.365 - h,
                0.365 + h,
                z,
                t,
                "Lime" if z < 11.29 else "Copper",
            )


def doorway(w, x, b, t, width=2.48):
    h = width / 2
    for s in (-1, 1):
        q = x + h * 0.5 * s
        for z, v in [(b + 0.241, b + 1.01), (b + 1.223, t - 0.371)]:
            d = h * 0.385
            w.block(q - d, q + d, -0.244, -0.149, z, v, "Door")
            for f in (-1, 1):
                u = q + d * f
                w.block(u - 0.027, u + 0.027, -0.182, -0.132, z, v, "Brass")
            for u in (z, v):
                w.block(q - d, q + d, -0.184, -0.131, u - 0.025, u + 0.025, "Brass")
        u = x + s * 0.135
        tube(
            w,
            [
                (u, -0.238, b + 0.883),
                (u, -0.064, b + 0.902),
                (u, -0.064, b + 1.24),
                (u, -0.238, b + 1.26),
            ],
            0.026,
            "Brass",
            9,
        )
    w.block(x - 0.038, x + 0.038, -0.243, -0.103, b, t, "Door")
    mould(w, x, b, t, width)
    lip(w, x, h + 0.477, t + 0.27, False)


def entrance(w):
    fittings()
    w.block(-EDGE, EDGE, -0.1, 6.69, -0.216, DECK - 0.082, "Rapakivi")
    w.block(-EDGE - 0.065, EDGE + 0.065, 0, 6.767, DECK - 0.163, DECK, "Granite")
    obstacle(w, -EDGE, EDGE, -0.1, 6.767, -0.216, DECK)
    panels(
        w,
        -10.51,
        10.51,
        1.42,
        9.94,
        [
            (x, DECK + 0.746 if x else DECK, 6.851, 2.61, "Glass" if x else "Door")
            for x in (-6.14, 0, 6.14)
        ],
        "Lime",
    )
    for x in (-6.14, 0, 6.14):
        if x:
            sash(w, x, DECK + 0.746, 6.851, 2.61)
            mould(w, x, DECK + 0.746, 6.851, 2.61)
            lip(w, x, 1.782, 7.121, False)
        else:
            doorway(w, x, DECK, 6.851, 2.61)
        for q in (x - 2.117, x + 2.117):
            pier(w, q, 0.194, 0.277)
    for x, h in [(-PIER, 0.459), (-3.5, 1.055), (3.5, 1.055), (PIER, 0.459)]:
        pier(w, x, LINE, h)
    for i, x in enumerate((-8.579, -5.035, -1.965, 1.965, 5.035, 8.579)):
        atlas(w, i + 1, x, LINE, -90 if i % 2 == 0 else 90)
    for i, s in enumerate((-1, 1)):
        x = s * PIER
        pier(w, x, 0.135, 0.459)
        atlas(w, 7 + i * 2, x, LINE - 0.965, 180)
        atlas(w, 8 + i * 2, x, 1.1, 0)
        # Along the return, from the rear pier to the front corner.
        fascia(frame(w, x, 0, -s * 90), *sorted((0, -s * 6.43)), 4)
        along("Spout", w, s * 10.016, 6.327, 0, 0, 0.893, 0.893, 0.519)
    fascia(frame(w, 0, LINE), -EDGE, EDGE, 12)
    w.block(-9.13, 9.13, 0, 5.55, 9.121, 10.191, "Coffers", True)
    w.block(-9.157, 9.157, 0, 5.572, 10.181, 10.206, "Slate")
    for i in range(7):
        x = i * 3.017 - 9.051
        w.block(x - 0.135, x + 0.135, 0, 5.63, 8.86, 9.15, "Lime")
    for i in range(3):
        y = i * 2.664 + 0.15
        w.block(-9.071, 9.071, y - 0.121, y + 0.121, 8.864, 9.151, "Lime")
    for x in row(-9.051, 9.051, 6):
        for y in row(0.15, 5.478, 2):
            for z, h in [(9.005, 1.351), (9.061, 1.138)]:
                for s in (-1, 1):
                    q = x + s * h
                    w.block(
                        q - 0.045,
                        q + 0.045,
                        y - h + 0.115,
                        y + h - 0.115,
                        z,
                        9.14,
                        "Carving",
                    )
                    q = y + s * (h - 0.159)
                    w.block(
                        x - h + 0.045,
                        x + h - 0.045,
                        q - 0.044,
                        q + 0.044,
                        z,
                        9.14,
                        "Carving",
                    )
            place("Rose", x, y, 9.101)
    steps(w)


def incline(w, a, b, ya, yb, depth, za, zb, thick, mat, collision=True):
    pts = [
        w.at(x, y + d, (z if top else z - thick if thick else -0.134))
        for top in (0, 1)
        for x, y, z, d in [
            (a, ya, za, 0),
            (b, yb, zb, 0),
            (b, yb, zb, depth),
            (a, ya, za, depth),
        ]
    ]
    if b < a:
        pts = [pts[i] for i in [1, 0, 3, 2, 5, 4, 7, 6]]
    w.b.add(pts, BOX, mat)
    if collision:
        w.b.hulls.append(pts)


def steps(w):
    w.block(-2.33, 2.33, 6.767, 9.445, -0.134, DECK, "Granite", True)
    w.block(-2.33, 2.33, 9.426, 9.619, 0.132, 0.512, "Granite")
    w.block(-2.33, 2.33, 8.921, 9.548, -0.123, 2.685, "Rapakivi", True)
    for x in (-1.543, -0.763, 0.003, 0.765, 1.533):
        w.block(x - 0.008, x + 0.008, 9.546, 9.554, 0.256, 2.619, "Recess")
    w.block(-2.39, 2.39, 8.88, 9.587, 2.624, 2.795, "Granite")
    for s in (-1, 1):
        for j in range(12):
            x = s * (2.33 + 0.379 * j)
            l, r = sorted((x, x + s * 0.379))
            z = DECK - j * (DECK - 0.152) / 12
            w.block(l, r, 6.767, 8.933, -0.124, z - 0.026, "Granite")
            obstacle(w, l, r, 6.767, 8.933, -0.124, z)
            w.block(
                min(x, x + s * 0.395),
                max(x, x + s * 0.395),
                6.767,
                8.951,
                z - 0.047,
                z,
                "Granite",
            )
        incline(
            w, 2.33 * s, 6.89 * s, 8.921, 8.921, 0.627, 2.683, 0.602, None, "Rapakivi"
        )
        incline(
            w,
            2.33 * s,
            6.89 * s,
            8.879,
            8.879,
            0.707,
            2.795,
            0.714,
            0.165,
            "Granite",
            False,
        )
        turn(
            w,
            6.87 * s,
            9.21,
            [(0.083, 0.326), (0.589, 0.328), (0.591, 0.371), (0.72, 0.36)],
            "Granite",
            18,
        )
        for j in range(6):
            q = s * (2.92 + j * 1.243)
            w.block(q - 0.011, q + 0.011, 6.68, 6.703, 0.18, 1.923, "Recess")
        # Slab joints follow the fall of the red granite flank.
        for j in range(13):
            f = (j + 0.5) / 13
            q = s * (EDGE + 18.28 * f)
            d = 6.623 + 3.526 * f
            w.block(
                q - 0.009,
                q + 0.009,
                d - 0.013,
                d + 0.009,
                0.148,
                1.928 - 1.865 * f,
                "Recess",
            )
        x = EDGE * s
        toe = (EDGE + 18.28) * s
        incline(w, x, toe, 0.014, 3.54, 6.609, DECK, 0.152, None, "Rapakivi")
        for d in (0, 6.31):
            incline(w, x, toe, d, d + 3.53, 0.353, 2.301, 0.312, 0.35, "Granite")
            incline(
                w,
                x,
                toe,
                d - 0.028,
                d + 3.502,
                0.41,
                2.362,
                0.373,
                0.083,
                "Path",
                False,
            )
            turn(
                w,
                toe,
                d + 3.695,
                [(0.124, 0.197), (0.282, 0.201), (0.319, 0.224), (0.373, 0.214)],
                "Granite",
            )


def street(w):
    # Removable surface, no replacement of the city road or its underlying physics.
    w.block(-54.76, 53.66, 3.073, 12.41, -0.119, 0.141, "Path", True)
    w.block(-31.62, 31.62, 0, 3.073, -0.104, 0.141, "Path", True)
    w.block(31.62, 53.66, 2.966, 3.073, -0.104, 0.141, "Path", True)
    w.block(-54.76, 53.66, 12.41, 12.78, -0.083, 0.162, "Granite", True)
    w.block(-54.76, 53.66, 12.78, 22.50, -0.071, 0.019, "Setts")
    w.block(-54.76, 53.66, 12.78, 13.16, 0.015, 0.025, "Basalt")
    for x in row(-54.76, 53.66, 83):
        w.block(x - 0.007, x + 0.007, 3.115, 12.411, 0.135, 0.142, "Basalt")
        w.block(x - 0.009, x + 0.009, 12.41, 12.782, 0.021, 0.163, "Basalt")
    for y in row(3.08, 12.41, 8):
        w.block(-54.76, 53.66, y - 0.009, y + 0.009, 0.135, 0.142, "Basalt")
    # Progressive octagonal base, fluted iron post, braces, chimney and lantern hood.
    q = kit("StreetLantern")
    turn(
        q,
        0,
        0,
        [
            (0, 0.384),
            (0.133, 0.384),
            (0.142, 0.313),
            (0.226, 0.289),
            (0.33, 0.246),
            (0.941, 0.201),
            (1.05, 0.23),
            (1.12, 0.217),
            (1.23, 0.154),
            (1.27, 0.146),
            (1.501, 0.106),
            (4.015, 0.079),
            (4.16, 0.127),
            (4.235, 0.133),
            (4.263, 0.29),
        ],
        "Iron",
        16,
    )
    for i in range(12):
        t = i * pi / 6
        turn(
            q,
            0.193 * cos(t),
            0.193 * sin(t),
            [(0.314, 0.038), (0.941, 0.021)],
            "Iron",
            6,
        )
    for x in (0, -1, 1):
        a, b = x * 0.814, 4.23 - 0.887 * abs(x)
        if x:
            tube(
                q,
                [
                    (0, 0, 2.542),
                    (0.208 * x, 0, 2.856),
                    (0.571 * x, 0, 3.152),
                    (a, 0, b),
                ],
                0.044,
                "Iron",
            )
            spiral(q, 0.47 * x, 0, 3.243, 0.149, x, "Iron")
        turn(q, a, 0, [(b - 0.052, 0.068), (b, 0.202), (b + 0.06, 0.167)], "Iron", 6)
        turn(q, a, 0, [(b + 0.055, 0.16), (b + 0.688, 0.307)], "LampGlass", 6)
        for i in range(6):
            t = i * pi / 3
            skin(
                q,
                [
                    [
                        (
                            a + r * cos(t) + 0.018 * cos(j * pi / 2),
                            r * sin(t) + 0.018 * sin(j * pi / 2),
                            b + h,
                        )
                        for j in range(4)
                    ]
                    for h, r in [(0.049, 0.164), (0.697, 0.307)]
                ],
                "Iron",
                caps=True,
            )
        turn(
            q,
            a,
            0,
            [
                (b + 0.681, 0.342),
                (b + 0.73, 0.351),
                (b + 0.843, 0.113),
                (b + 0.966, 0.073),
                (b + 1.013, 0.11),
                (b + 1.148, 0.019),
            ],
            "Iron",
            6,
        )
    q = kit("Bollard")
    turn(
        q,
        0,
        0,
        [
            (0, 0.195),
            (0.071, 0.207),
            (0.116, 0.177),
            (0.331, 0.167),
            (0.389, 0.209),
            (0.44, 0.182),
            (0.478, 0.093),
        ],
        "Granite",
        12,
    )
    for x in (-51.6, 50.5):
        place("StreetLantern", x, 11.876, 0.141)
        obstacle(w, x - 0.272, x + 0.272, 11.58, 12.17, 0.142, 4.14)
    for x in (-44, -32, -24, -14, -7, 7, 14, 24, 32, 44):
        place("Bollard", x, 12.024, 0.141)
        obstacle(w, x - 0.17, x + 0.17, 11.85, 12.2, 0.142, 0.598)
