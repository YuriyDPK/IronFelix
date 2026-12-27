"""Falconet study. Rock stations and the rearing pose are estimated from profile views."""

from math import sin, cos, pi
from kit import Batch, Wall, models, place, tube
from district_data import PETER, point
from casting import Cast, head
from equestrian import sweep, wire, horse, arm, EDGE, leaf, Y


def rider():
    b = Cast()
    horse(b, 2)

    def pose(x, y, z):
        a = 0.54
        # The hind cannons remain below the hock as the croup rotates.
        t = max(0, 1 - z / 1.76) if y < -1.42 else 0
        return (
            x,
            cos(a) * (y + 2.35) - sin(a) * (z - 1.6) + 2.05 - 0.837 * t,
            (sin(a) * (y + 2.35) + cos(a) * (z - 1.6) + 1.55) * (1 - t) + z * t,
        )

    b.verts = [pose(*p) for p in b.verts]
    for j in range(-6, 7):
        x = j * 0.039
        sweep(
            b,
            [
                (x * 0.49, 1.37, 2.053, 0.091),
                (x * 0.81, 1.145, 1.94, 0.087),
                (x, 0.9, 1.48, 0.093),
                (x + 0.053 * sin(j), 0.55, 0.93, 0.078),
                (x, 0.051, 0.23, 0.086),
                (x * 1.25, -0.61, -0.16, 0.072),
                (x * 1.44, -1.01 + 0.028 * j, -0.193, 0.012),
            ],
            8,
        )
    # Serpent at the third support.
    sweep(
        b,
        [
            (0.851, 1.31, 0.045, 0.009),
            (0.626, 1.86, 0.064, 0.043),
            (0.32, 1.95, 0.072, 0.062),
            (-0.137, 1.44, 0.076, 0.081),
            (-0.62, 1.14, 0.074, 0.089),
            (-0.708, 0.547, 0.038, 0.094),
            (-0.41, 0.148, 0.056, 0.091),
            (0.071, 0.251, 0.18, 0.093),
            (0.361, 0.554, 0.123, 0.082),
            (0.615, 0.572, 0.098, 0.064),
            (0.93, 0.367, 0.213, 0.082),
            (1.046, 0.243, 0.291, 0.122, 0.082),
            (1.128, 0.146, 0.271, 0.022, 0.04),
        ],
        12,
        EDGE,
    )
    # Saddle pelt, gathered tunic and boots.
    sweep(
        b,
        [
            (0, 1.237, 2.208, 0.09, 0.062),
            (0, 1.673, 2.28, 0.506, 0.214),
            (0, 2.13, 2.566, 0.552, 0.28),
            (0, 2.479, 2.77, 0.473, 0.123),
            (0, 2.71, 2.886, 0.235, 0.047),
        ],
        20,
        EDGE,
        sculpt=lambda a, t: 1 + 0.052 * cos(a * 13 + t),
    )
    for s in (-1, 1):
        sweep(
            b,
            [
                (s * 0.133, 2.134, 2.722, 0.186),
                (s * 0.325, 2.337, 2.638, 0.231),
                (s * 0.515, 2.589, 2.497, 0.193),
                (s * 0.582, 2.767, 2.363, 0.144),
                (s * 0.595, 2.712, 2.159, 0.146),
                (s * 0.613, 2.665, 1.951, 0.11),
                (s * 0.618, 2.709, 1.744, 0.078),
                (s * 0.625, 2.791, 1.689, 0.087),
                (s * 0.635, 2.998, 1.662, 0.074, 0.058),
                (s * 0.633, 3.051, 1.695, 0.012),
            ],
            14,
        )
        for j in range(5):
            z = 1.81 + j * 0.076
            wire(
                b,
                [
                    (
                        s * 0.597,
                        2.673 + 0.133 * cos(i * pi / 10),
                        z + 0.025 * sin(i * 0.79),
                    )
                    for i in range(21)
                ],
                0.018,
                EDGE,
            )
        for j in range(8):
            y = 2.017 + j * 0.076
            sweep(
                b,
                [
                    (s * 0.214, y, 2.922, 0.054),
                    (s * 0.402, y + 0.089, 2.732, 0.064),
                    (s * 0.542, y + 0.204, 2.565, 0.067),
                    (s * 0.566, y + 0.236, 2.41 - 0.079 * cos(j), 0.037),
                ],
                7,
            )
    sweep(
        b,
        [
            (0, 2.128, 2.627, 0.239, 0.221),
            (0, 2.211, 2.853, 0.31, 0.267),
            (0, 2.214, 3.104, 0.263, 0.236),
            (0, 2.172, 3.351, 0.366, 0.244),
            (0, 2.139, 3.532, 0.391, 0.253),
            (0, 2.142, 3.656, 0.326, 0.177),
            (0, 2.122, 3.764, 0.125, 0.129),
            (0, 2.125, 3.918, 0.108, 0.107),
        ],
        24,
        sculpt=lambda a, t: 1 + 0.067 * sin(13 * a + t * 7),
    )
    # Wind-blown folds connected to both shoulders.
    for j in range(-7, 8):
        x = j * 0.055
        h = 0.098 * sin(j * 1.516)
        sweep(
            b,
            [
                (x * 0.92, 2.09, 3.542 + 0.087 * cos(j * 0.391), 0.069),
                (x * 1.14, 1.896, 3.398 + h, 0.089),
                (x * 1.13, 1.725, 2.972, 0.101),
                (x * 1.12, 1.444 + h, 2.617, 0.102),
                (x * 1.29, 1.046, 2.182 + h, 0.102),
                (x * 1.51, 0.737 + h, 1.924, 0.068),
                (x * 1.19, 0.535, 1.639 + h, 0.018),
            ],
            8,
        )
    b.stamp(
        head(False, True),
        (0, 2.197, 3.959),
        (0.956, 0.934, 0.94),
        turn=0.46,
        pitch=0.126,
    )
    for s in (-1, 1):
        for j in range(8):
            a = -1.38 + j * 0.313
            leaf(
                b,
                (s * 0.19 * cos(a), 2.153 + 0.174 * sin(a), 4.058),
                (
                    s * 0.219 * cos(a + 0.549),
                    2.156 + 0.194 * sin(a + 0.549),
                    4.129 + 0.03 * sin(a),
                ),
                0.044,
                0.023,
                Y,
                EDGE,
            )
        wire(
            b,
            [
                (s * 0.178, 3.921, 3.938),
                (s * 0.376, 3.696, 3.574),
                (s * 0.56, 3.23, 3.283),
                (0.523, 2.879, 3.195),
            ],
            0.025,
            EDGE,
        )
    arm(b, (0.337, 2.139, 3.529), (0.594, 2.397, 3.218), (0.529, 2.92, 3.196), 1)
    arm(b, (-0.337, 2.142, 3.543), (-0.87, 2.563, 3.586), (-1.34, 2.986, 3.461), -1)
    for j in range(5):
        x = -1.342 - 0.026 * j
        wire(
            b,
            [
                (x, 2.929 + 0.027 * j, 3.48),
                (x - 0.109, 2.992 + 0.03 * j, 3.454),
                (x - 0.155, 3.052 + 0.024 * j, 3.439),
            ],
            0.016,
            EDGE,
            6,
        )
    # Flying folds bridging the shoulder clasp and the pelt.
    for s in (-1, 1):
        wire(
            b,
            [
                (0.334, 2.304, 3.614),
                (0.188, 2.433, 3.411),
                (-0.058, 2.482, 3.326),
                (-0.304, 2.313, 3.127),
            ],
            0.024 + s * 0.003,
            EDGE,
        )
    lower = min(p[2] for p in b.verts if p[1] > 1.4)
    top = max(p[2] for p in b.verts)
    scale = 5.35 / (top - lower)
    b.verts = [
        (x * scale, (y - 2) * scale + 2.314, (z - lower) * scale + 4.994)
        for x, y, z in b.verts
    ]
    return b


# Original cap strokes on a 3 x 5 grid. No system font or external type asset.
STROKES = dict(
    A="042044 1333",
    B="04003041322202 22434404",
    C="40000103041444",
    D="04003041433404",
    E="40000444 0222",
    H="0004 4044 0242",
    I="0040 2024 0444",
    M="0400224044",
    N="04004440",
    O="103041433414030110",
    P="04003041423202",
    R="04003041423202 2244",
    S="4000010222434404",
    T="0040 2024",
    U="000314344340",
    X="0044 0440",
    L="000444",
    V="002440",
    П="04004044",
    У="0022 4004",
    В="04003041322202 22434404",
    М="0400224044",
    Я="44401001021242 2204",
    Ь="000444433202",
    Ѣ="101444433212 0131",
    **{
        "1": "012024 0444",
        "7": "004014",
        "8": "103041320110 12433414031232",
        "2": "003041420444",
    },
)


def inscription(w, s):
    for j, line in enumerate(
        (
            ["ПЕТРУ ПЕРЬВОМУ", "ЕКАТЕРИНА ВТОРАЯ", "ЛѢТА 1782"]
            if s > 0
            else ["PETRO PRIMO", "CATHARINA SECUNDA", "MDCCLXXXII"]
        )
    ):
        for i, ch in enumerate(line.translate(str.maketrans("ЕТРОКАНЛ", "ETPOKAHL"))):
            if ch == " ":
                continue
            for path in STROKES.get(
                ch,
                {"K": "0004 400244", "Н": "0004 4044 0242", "И": "00044044"}.get(
                    ch, ""
                ),
            ).split():
                tube(
                    w,
                    [
                        (
                            s * 2.26,
                            1.89 - s * ((i - len(line) / 2) * 0.223 + int(a) * 0.039),
                            4.296 - j * 0.277 - int(b) * 0.049,
                        )
                        for a, b in zip(path[::2], path[1::2])
                    ],
                    0.017,
                    "Ironwork",
                    6,
                )


def make(v):
    b = Batch()
    a = point(*PETER)
    c = point(PETER[0] - 0.813, PETER[1] - 0.582)
    w = Wall(b, a, c)
    # Longitudinal stations, undercut nose and fractured lower stone.
    w.block(-4.25, 4.25, -7.25, 7.25, -0.09, 0.284, "Plinth", True)
    sections = [
        (-7.12, 0.8, 0.34),
        (-6.48, 1.91, 0.427),
        (-5.131, 2.771, 0.914),
        (-4.005, 3.036, 1.313),
        (-2.482, 3.441, 2.86),
        (-1.211, 3.575, 3.937),
        (-0.461, 3.605, 4.652),
        (0, 3.531, 4.821),
        (1, 3.44, 4.988),
        (2, 3.37, 5.008),
        (3, 3.191, 5.027),
        (4, 2.976, 5.092),
        (5, 2.767, 5.1),
        (5.539, 2.18, 4.978),
    ]
    rows = []
    for j, (y, width, h) in enumerate(sections):
        half = []
        for s in (-1, 1):
            pts = []
            for n, (x, f) in enumerate(
                (
                    (0.86, 0),
                    (0.993, 0.18),
                    (0.903, 0.42),
                    (0.806, 0.517),
                    (0.742, 0.627),
                    (0.76, 0.694),
                    (0.72, 0.879),
                    (0.635, 0.939),
                    (0.446, 0.996),
                    (0, 1),
                )
            ):
                z = 0.26 + f * (h - 0.26)
                X = s * width * x * (1 + 0.051 * sin(n * 16 + j * 1.716 + s))
                if 6 <= j <= 12 and n in (4, 5, 6):
                    X = 2.244 * s
                Y = (
                    y
                    + (0.089 * sin(4 * n + s * 2 * j) if x else 0)
                    + max(0, y - 3.8) * (-0.781 * (1 - f) + 0.223 * cos(7 * f))
                )
                pts.append((X, Y, z))
            half.append(pts)
        rows.append(half[0][:-1] + half[1][::-1])
    # Subdivide and weather the granite surface while retaining the two inscription faces.
    from mathutils import Vector

    def interpolate(p, q, r, s, f):
        return 0.5 * (
            2 * q
            + (-p + r) * f
            + (2 * p - 5 * q + 4 * r - s) * f * f
            + (-p + 3 * q - 3 * r + s) * f**3
        )

    grid = []
    for j in range(len(rows) - 1):
        for k in range(6):
            row = [
                interpolate(
                    *(
                        Vector(rows[min(len(rows) - 1, max(0, t))][i])
                        for t in (j - 1, j, j + 1, j + 2)
                    ),
                    k / 6,
                )
                for i in range(len(rows[0]))
            ]
            pts = []
            for i in range(len(row) - 1):
                for l in range(5):
                    p = interpolate(
                        *(
                            row[max(0, min(t, len(row) - 1))]
                            for t in (i - 1, i, i + 1, i + 2)
                        ),
                        l / 5,
                    )
                    x, y, z = p
                    if 3.34 < z < 4.386 and 6.01 < j + k / 6 < 11.95 and abs(x) > 1.88:
                        p.x = 2.244 if x > 0 else -2.244
                    elif z < 4.63:
                        a = (
                            0.026 * sin(51.7 * x + 1.04 * y)
                            + 0.027 * sin(z * 31.12 + y * 9)
                            + 0.035 * sin(0.64 * y + 5.73 * z)
                        )
                        p += Vector((a, 0.23 * a, 0.39 * a))
                    pts.append(tuple(p))
            pts.append(tuple(row[-1]))
            grid.append([w.at(*p) for p in pts])
    for row, nxt in zip(grid, grid[1:]):
        for i in range(1, len(row)):
            b.face([row[i - 1], row[i], nxt[i], nxt[i - 1]], "Thunder")
    b.face(grid[0][::-1], "Thunder")
    b.face(grid[-1], "Thunder")
    for j in range(1, len(sections)):
        y, width, h = sections[j]
        yy, ww, hh = sections[j - 1]
        w.block(
            -0.936 * ww,
            0.936 * ww,
            yy,
            y,
            0.22,
            max(0.37, (h + hh) * 0.5),
            "Plinth",
            True,
            False,
        )
    for s in (-1, 1):
        inscription(w, s)
    models["Horseman"] = rider()
    place("Horseman", w)
    v["direction_en"] = [-0.582, 0.813]
    return b
