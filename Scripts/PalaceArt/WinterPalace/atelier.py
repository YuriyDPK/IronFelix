"""Parametric plasterwork. Local X runs along the elevation, Y faces the square, Z is up."""

from math import cos, sin, pi, hypot, exp, sqrt
from modules import Batch, Wall

PL = "Plaster"
TR = "Stucco"
MET = "Ironwork"
PAT = "Patina"
FR = "Frame"
G = "Glazing"
STONE = "Plinth"
FOIL = "Relief"
models = {}
poses = {}


def model(name):
    global b, w
    b = models[name] = Batch()
    w = Wall(b, (0, 0), (1, 0))
    poses[name] = []


def put(name, x, y, z, yaw=0, scale=1):
    poses[name].append((x, y, z, yaw, scale))


def block(x, y, z, W, D, H, mat=TR):
    w.block(x - W / 2, x + W / 2, y - D / 2, y + D / 2, z, z + H, mat)


def surface(rows, mat, loop=False, ends=False):
    n = len(rows[0])
    faces = []
    for i in range(len(rows) - 1):
        for j in range(n if loop else n - 1):
            a = i * n + j
            c = i * n + (j + 1) % n
            faces.append((a, c, c + n, a + n))
    if ends:
        faces += [
            tuple(reversed(range(n))),
            tuple(range((len(rows) - 1) * n, len(rows) * n)),
        ]
    b.add([p for row in rows for p in row], faces, mat)


def lathe(x, y, z, profile, m=TR, n=24, lobes=0):
    def at(h, r, i):
        t = i * 2 * pi / n
        k = r * (1 + 0.066 * cos(lobes * t)) if lobes else r
        return x + k * cos(t), y + k * sin(t), z + h

    surface([[at(h, r, i) for i in range(n)] for h, r in profile], m, True, True)


def bez(p, n=10):
    a, d, e, f = p
    return [
        tuple(
            (1 - t) ** 3 * u
            + 3 * t * (1 - t) ** 2 * v
            + 3 * t * t * (1 - t) * j
            + t**3 * k
            for u, v, j, k in zip(a, d, e, f)
        )
        for t in (i / n for i in range(n + 1))
    ]


def arc(x, z, rx, rz, a=0, c=pi, n=20):
    return [
        (x + rx * cos(a + (c - a) * i / n), z + rz * sin(a + (c - a) * i / n))
        for i in range(n + 1)
    ]


def molding(path, y, profile, m=TR):
    rows = []
    for i, (x, z) in enumerate(path):
        l = path[max(0, i - 1)]
        r = path[min(len(path) - 1, i + 1)]
        dx, dz = r[0] - l[0], r[1] - l[1]
        k = hypot(dx, dz)
        assert k > 1e-6
        rows.append([(x - dz * u / k, y + v, z + dx * u / k) for u, v in profile])
    surface(rows, m, True, True)


def line(path, y, r, m=TR, n=6):
    molding(
        path,
        y,
        [(r * cos(2 * pi * j / n), -r * sin(2 * pi * j / n)) for j in range(n)],
        m,
    )


def volute(x, y, z, s, r, m=TR, angle=0, turns=1.28, n=24):
    pts = []
    for i in range(n + 1):
        a = angle + turns * 2 * pi * i / n
        k = r * (1 - 0.89 * i / n)
        pts.append((x + s * k * cos(a), z + k * sin(a)))
    line(pts, y, r * 0.115, m)
    return pts[0]


def leaf(x, y, z, dx, dz, width, lift, m=FOIL, angle=0, segments=12):
    # Acanthus blade with recurved tip, five cusps, midrib and folded margins.
    length = hypot(dx, dz)
    rows = []
    for i in range(segments + 1):
        t = (i + 0.13) / (segments + 0.26)
        k = width * (sin(pi * t) ** 0.65) * (0.81 - 0.19 * cos(t * 10 * pi))
        row = []
        for j in (-1, -0.60, -0.18, 0, 0.18, 0.60, 1):
            p = t - 0.12 * abs(j) * sin(pi * t)
            u = p * dx - j * k * dz / length
            v = lift * (t * t * 1.35 + 0.32 * sin(pi * t) - 0.56 * t**9) + k * (
                0.42 * exp(-16 * j * j) + 0.28 * j * j
            )
            row.append(
                (
                    x + u * cos(angle) - v * sin(angle),
                    y + v * cos(angle) + u * sin(angle),
                    z + dz * p + j * k * dx / length,
                )
            )
        rows.append(row)
    # Crosswise derivative runs towards -X for an upright blade. Expose the +Y face.
    surface(rows, m)
    if m == MET:
        # The reverse is seen from the passages. Give wrought leaves a return.
        back = [[(xx, yy - 0.008, zz) for xx, yy, zz in row] for row in rows]
        surface([row[::-1] for row in back], m)
        for side in [0, -1]:
            surface(
                [
                    [r[side], v[side]][:: (1 if side == 0 else -1)]
                    for r, v in zip(rows, back)
                ],
                m,
            )


def shell(x, y, z, r, m=FOIL):
    rows = []
    for j in range(8):
        t = 0.04 + 0.96 * j / 7
        row = []
        for i in range(45):
            a = (i / 44 - 0.5) * 2.65
            f = cos(i * pi / 2)
            v = t * r * (0.975 + 0.025 * f)
            row.append(
                (
                    x + v * sin(a),
                    y + r * (0.08 + 0.24 * sin(t * pi) + 0.052 * t * f),
                    z + v * cos(a),
                )
            )
        rows.append(row)
    surface([row[::-1] for row in rows], m)
    line(arc(x, z, r, r, 0.26, pi - 0.26), y + 0.08 * r, 0.035 * r, m)
    for s in (-1, 1):
        volute(x + s * 0.72 * r, y + 0.085, z + 0.15 * r, s, 0.26 * r, m, 1.3)


def mask(x, y, z, r, m=FOIL):
    # Continuous facial relief sculpted as a height field, chisel ridges around eyes, cheeks and lips.
    def g(u, v, a, b, p, q):
        return exp(-(((u - a) / p) ** 2) - ((v - b) / q) ** 2)

    rows = []
    for j in range(37):
        v = j / 18 - 1
        row = []
        for i in range(37):
            u = i / 18 - 1
            a = abs(u)
            h = 0.06 + 0.48 * sqrt(max(0, (1 - u * u) * (1 - v * v)))
            h += 0.17 * g(a, v, 0.35, 0.32 - 0.17 * a, 0.29, 0.12) - 0.13 * g(
                a, v, 0.35, 0.07, 0.22, 0.115
            )
            h += (
                0.105 * g(a, v, 0.37, 0.075, 0.16, 0.065)
                + 0.22 * g(a, v, 0.0, 0.0, 0.12, 0.43)
                + 0.28 * g(a, v, 0.0, -0.17, 0.19, 0.14)
            )
            h += 0.12 * g(a, v, 0.48, -0.17, 0.23, 0.22) + 0.12 * g(
                a, v, 0.07, -0.76, 0.32, 0.13
            )
            h += (
                0.11 * g(a, v, 0.1, -0.41, 0.2, 0.05)
                + 0.10 * g(a, v, 0.05, -0.56, 0.23, 0.05)
                - 0.15 * g(a, v, 0.1, -0.48, 0.21, 0.057)
            )
            outline = (0.682 + 0.115 * v) * sqrt(1 - 0.914 * v * v)
            h += 0.069 * g(a, v, 0.203, -0.19, 0.079, 0.077) - 0.074 * g(
                a, v, 0.138, -0.239, 0.057, 0.044
            )
            h += 0.087 * g(a, v, 0.42, 0.093 - 0.44 * (a - 0.351) ** 2, 0.16, 0.041)
            h -= 0.052 * g(a, v, 0.353, 0.039, 0.059, 0.046)
            row.append((x + r * u * outline, y + r * h, z + r * v))
        rows.append(row)
    surface([row[::-1] for row in rows], m)
    for s in (-1, 1):
        if r > 0.29:
            for j in range(5):
                tt = j / 5
                curl = bez(
                    [
                        (x + s * (0.037 + tt * 0.4) * r, z + (0.68 - tt * 0.14) * r),
                        (x + s * (0.395 + 0.5 * tt) * r, z + (0.88 - tt * 0.36) * r),
                        (x + s * (0.66 + tt * 0.35) * r, z + (0.51 - 0.8 * tt) * r),
                        (
                            x + s * (0.637 + 0.386 * tt) * r,
                            z + (0.294 - tt * 0.891) * r,
                        ),
                    ],
                    12,
                )
                line(curl, y + (0.44 - 0.133 * tt) * r, r * 0.092, m, 7)
                volute(
                    curl[-1][0],
                    y + (0.46 - 0.133 * tt) * r,
                    curl[-1][1],
                    s,
                    0.147 * r,
                    m,
                    1.66,
                    1.3,
                    18,
                )
            for i in range(3):
                leaf(
                    x + s * (0.243 + i * 0.146) * r,
                    y + 0.25 * r,
                    z - 0.61 * r,
                    s * (0.29 + i * 0.133) * r,
                    (-0.57 + 0.177 * i) * r,
                    0.115 * r,
                    0.135 * r,
                    m,
                )
        for j in range(5):
            a = -0.84 + j * 0.55
            xx = x + s * 0.70 * r * cos(a)
            zz = z + r * sin(a)
            leaf(
                xx,
                y + 0.19 * r,
                zz,
                s * r * (0.32 + 0.14 * cos(a)),
                r * (0.45 * sin(a) - 0.17),
                r * 0.17,
                0.25 * r,
                m,
            )
            volute(xx, y + 0.32 * r, zz, s, 0.19 * r, m, a, 1.14, 12)


def capital():
    model("Composite")
    lathe(
        0,
        0,
        0,
        [
            (0, 0.39),
            (0.035, 0.43),
            (0.09, 0.43),
            (0.13, 0.38),
            (0.44, 0.401),
            (0.68, 0.525),
            (0.729, 0.56),
            (0.79, 0.54),
            (0.87, 0.64),
        ],
        FOIL,
        32,
    )
    for h, count, offset in [(0.09, 10, 0), (0.28, 10, 0.5)]:
        for i in range(count):
            a = 2 * pi * (i + offset) / count
            for sign in (-1, 1):
                leaf(
                    -sin(a) * 0.38,
                    cos(a) * 0.38,
                    h,
                    sign * 0.096,
                    0.34,
                    0.084,
                    0.173,
                    FOIL,
                    a,
                    9,
                )
            leaf(-sin(a) * 0.38, cos(a) * 0.38, h, 0, 0.435, 0.099, 0.197, FOIL, a, 10)
    for i in range(4):
        a = i * pi / 2
        for sign in (-1, 1):
            pts = []
            for j in range(29):
                t = j / 28
                k = 0.19 - 0.175 * t
                u = sign * (0.483 + k * cos(t * 8.6 + pi))
                v = 0.494 + k * 0.23 + 0.042 * sin(t * 3)
                pts.append(
                    (
                        u * cos(a) - v * sin(a),
                        u * sin(a) + v * cos(a),
                        0.705 + k * sin(t * 8.6 + pi),
                    )
                )
            rows = []
            for j, p in enumerate(pts):
                d = pts[min(j + 1, 28)]
                e = pts[max(0, j - 1)]
                du = (d[0] - e[0]) * cos(a) + (d[1] - e[1]) * sin(a)
                dz = d[2] - e[2]
                size = 0.052 - 0.029 * j / 28
                row = []
                for l in range(8):
                    q = l * pi / 4
                    h = size * cos(q) / hypot(du, dz)
                    v = size * sin(q)
                    row.append(
                        (
                            p[0] - h * dz * cos(a) - v * sin(a),
                            p[1] - h * dz * sin(a) + v * cos(a),
                            p[2] + du * h,
                        )
                    )
                rows.append(row)
            surface(rows, FOIL, True, True)
        for t in (-0.22, 0, 0.22):
            leaf(-sin(a) * 0.51, cos(a) * 0.51, 0.64, t, 0.225, 0.083, 0.15, FOIL, a)
    # Concave abacus, curved separately on each side.
    rows = []
    for h, s in [(0.84, 0.9), (0.879, 1), (0.92, 0.97), (0.957, 1.06)]:
        row = []
        for i in range(4):
            a = i * pi / 2
            for j in range(9):
                u = 0.64 * (1 - 2 * j / 9)
                v = 0.49 + 0.15 * (u / 0.64) ** 2
                row.append(
                    ((u * cos(a) - v * sin(a)) * s, (u * sin(a) + v * cos(a)) * s, h)
                )
        rows.append(row)
    surface(rows, FOIL, True, True)


def profile(k=1):
    return [
        (a * k, b * k)
        for a, b in [
            (-0.13, -0.04),
            (-0.13, 0.098),
            (-0.099, 0.123),
            (-0.069, 0.124),
            (-0.052, 0.08),
            (0.008, 0.066),
            (0.033, 0.115),
            (0.053, 0.133),
            (0.062, 0.166),
            (0.101, 0.166),
            (0.105, -0.04),
        ]
    ]


def columns():
    capital()
    for name, height, r in [("Lower", 7.54, 0.48), ("Giant", 9.87, 0.493)]:
        model(name)
        lathe(
            0,
            0,
            0,
            [
                (0, r + 0.119),
                (0.16, r + 0.119),
                (0.18, r + 0.073),
                (0.219, r + 0.103),
                (0.26, r + 0.102),
                (0.29, r + 0.02),
                (0.34, r),
                (0.376, r + 0.06),
                (0.42, r + 0.061),
                (0.448, r),
                (0.57, r - 0.027),
                (height * 0.33, r - 0.021),
                (height - 0.16, r - 0.092),
                (height - 0.12, r - 0.06),
                (height - 0.059, r - 0.056),
                (height, r - 0.099),
            ],
            TR,
            36,
        )
    model("Baluster")
    lathe(
        0,
        0,
        0,
        [
            (0, 0.115),
            (0.08, 0.115),
            (0.12, 0.079),
            (0.175, 0.082),
            (0.28, 0.136),
            (0.39, 0.129),
            (0.54, 0.075),
            (0.63, 0.056),
            (0.65, 0.097),
            (0.7, 0.097),
            (0.80, 0.08),
            (0.84, 0.121),
            (0.91, 0.121),
        ],
        TR,
        12,
    )


def windows():
    for name, r, h, rise in [
        ("Street", 0.85, 3.55, 0.88),
        ("Piano", 0.927, 3.36, 0.91),
        ("Attic", 0.855, 1.475, 0.72),
        ("Rect", 0.87, 3.99, 0),
        ("Segmental", 0.87, 3.99, 0),
    ]:
        model(name)
        # Recessed sash with two construction planes, a heavy transom and narrow putty lines.
        path = (
            [(-r, 0), (-r, h)]
            + (arc(0, h, r, rise, pi, 0)[1:] if rise else [(r, h)])
            + [(r, 0)]
        )
        molding(path, 0, profile(0.98))
        molding(path, -0.245, profile(0.65), FR)
        for i in [-1, 1]:
            block(i * r, -0.14, 0, 0.066, 0.24, h, TR)
        block(0, -0.18, 0, 0.075, 0.088, h + rise, FR)
        block(0, -0.195, 0, 2 * r, 0.11, 0.08, FR)
        block(0, -0.19, h - 0.064, 2 * r, 0.11, 0.115, FR)
        if name == "Attic":
            # The arched head has a second half-ring and four short radial bars.
            line(arc(0, h, r * 0.526, rise * 0.56), -0.164, 0.022, FR)
            for j in (1, 2, 4, 5):
                a = pi * j / 6
                line(
                    [
                        (r * cos(a) * k, h + rise * sin(a) * t)
                        for k, t in ((0.526, 0.56), (1, 1))
                    ],
                    -0.164,
                    0.017,
                    FR,
                )
            for j in [-1, 1]:
                block(j * r / 2, -0.196, 0, 0.032, 0.066, h, FR)
            for k in (1, 2):
                block(0, -0.19, h * k / 3, 2 * r, 0.07, 0.032, FR)
        if name == "Street":
            # Lower sash type visible in archive 146007. The exact axes are unknown.
            for k in (1, 2):
                block(0, -0.19, h * k / 3, 2 * r, 0.079, 0.043, FR)
        if not rise:
            block(0, -0.18, h * 0.68, 2 * r, 0.09, 0.069, FR)
        molding([(-r - 0.25, -0.11), (r + 0.25, -0.11)], 0, profile(1.28))
        block(0, 0.122, -0.056, 2 * r + 0.55, 0.4, 0.06, PAT)
        if not rise:
            path = (
                [(-1.22, h + 0.45), (0, h + 1.24), (1.22, h + 0.45)]
                if name == "Rect"
                else arc(0, h - 0.883, 1.694, 1.888, 2.374, 0.768, 28)
            )
            molding(path, 0.09, profile(1.27))
            molding([(-1.26, h + 0.423), (1.26, h + 0.423)], 0.09, profile())
            shell(0, 0.158, h + 0.03, 0.54)
            for s in (-1, 1):
                leaf(0.33 * s, 0.141, h + 0.235, s * 0.49, -0.23, 0.114, 0.128)
                volute(0.76 * s, 0.13, h + 0.118, s, 0.139, FOIL)
        else:
            top = h + rise
            z = top + 0.32
            if name == "Attic":
                z = top - 0.04
            if name == "Street":
                z = top + 0.295
            path = (
                [(-1.37, z)]
                + arc(0, z, 1.04, 0.78 if name != "Attic" else 0.51, pi, 0)
                + [(1.37, z)]
            )
            molding(path, 0.062, profile(1.1))
            for s in (-1, 1):
                line(
                    bez(
                        [
                            (s * 0.97, h),
                            (s * 1.35, h + 0.64),
                            (s * 0.8, z - 0.6),
                            (s * 1.12, z),
                        ]
                    ),
                    0.137,
                    0.052,
                )
                volute(s * 1.01, 0.19, h + 0.045, s, 0.114, TR, pi)
                block(s * 1.076, 0.084, z - 0.15, 0.37, 0.295, 0.12)
                for j in (-1, 0, 1):
                    block(
                        s * 1.076 + j * 0.087,
                        0.134,
                        z - 0.314,
                        0.052,
                        0.09,
                        0.159,
                        FOIL,
                    )
            if name != "Attic":
                mask(0, 0.125, top + 0.474, 0.372)
                for s in (-1, 1):
                    volute(s * 0.54, 0.167, top + 0.484, s, 0.223, FOIL, 0.91)
                    leaf(s * 0.4, 0.116, top + 0.39, s * 0.42, -0.57, 0.14, 0.132)
                    leaf(s * 0.14, 0.143, top + 0.58, s * 0.45, 0.195, 0.112, 0.115)
            else:
                # Raised keystone with two curling outer fronds on each side.
                shell(0, 0.176, top - 0.073, 0.471)
                for s in (-1, 1):
                    volute(0.394 * s, 0.237, top + 0.175, s, 0.153, FOIL, 1.16)
                    leaf(0.218 * s, 0.209, top + 0.421, 0.61 * s, -0.59, 0.148, 0.112)
                    leaf(0.29 * s, 0.179, top + 0.167, 0.288 * s, -0.357, 0.098, 0.159)
        if name in ("Street", "Attic"):
            block(0, 0.026, -0.323, 1.814, 0.122, 0.21)
            for sign in (-1, 1):
                leaf(0.382 * sign, 0.122, -0.423, 0.38 * sign, 0.194, 0.075, 0.089)
                volute(0.567 * sign, 0.126, -0.28, sign, 0.129, FOIL, pi * 0.22)
            for s in (-1, 1):
                molding(
                    bez(
                        [
                            (s * 0.22, -0.373),
                            (s * 0.27, -0.84),
                            (s * 0.78, -0.67),
                            (s * 0.804, -0.157),
                        ]
                    ),
                    0.042,
                    profile(0.605),
                )
                volute(s * 0.29, 0.14, -0.47, s, 0.147)
            shell(0, 0.135, -0.54, 0.431)
    model("Sock")
    molding(arc(0, 0, 0.83, 0.69), 0.04, profile(0.8))
    for j in range(-4, 5):
        block(j * 0.161, -0.11, 0, 0.028, 0.052, 0.65 * sqrt(1 - (j / 5) ** 2), MET)
    block(0, -0.112, 0.294, 1.42, 0.051, 0.041, MET)


def ironwork():
    model("Railing")
    for s in (-1, 1):
        block(0.45 * s, 0, 0, 0.036, 0.066, 0.87, MET)
    for z in (0.018, 0.105, 0.795, 0.87):
        block(0, 0, z, 0.923, 0.071, 0.036, MET)
    for j in range(-2, 3):
        x = j * 0.175
        line(arc(x, 0.45, 0.078, 0.31, 0, 2 * pi, 16), 0, 0.014, MET, 5)
        for s in (-1, 1):
            volute(x, 0.03, 0.45 + s * 0.173, s, 0.071, MET, s * 0.8, 1.05, 9)
    model("Grille")
    # Two dormant side grilles. Frame and central staff branch out into mirrored wrought scrolls.
    for i in range(-9, 10):
        x = i * 0.165
        block(x, -0.025, 0.07, 0.039, 0.067, 3.08, MET)
        if i % 2:
            line(arc(x, 1.65, 0.134, 0.528, 0, 2 * pi, 22), 0.045, 0.019, MET)
    for h in (0.09, 0.28, 2.52, 3.07):
        block(0, 0.024, h, 3.29, 0.112, 0.066, MET)
    for s in (-1, 1):
        block(s * 1.61, 0, 0, 0.099, 0.156, 5.47, MET)
        line(
            bez([(0, 4.84), (0.55 * s, 4.46), (1.16 * s, 4.3), (1.62 * s, 5.52)], 20),
            0.035,
            0.069,
            MET,
            8,
        )
        line(
            bez([(0, 4.61), (0.55 * s, 4.24), (1.16 * s, 4.08), (1.62 * s, 5.3)], 20),
            0.043,
            0.032,
            MET,
        )
        for j in range(5):
            z = 0.51 + j * 0.447
            volute(s * 1.365, 0.08, z, -s, 0.208, MET, 0, 1.36, 20)
            line(
                bez(
                    [
                        (s * 1.36, z + 0.23),
                        (s * 0.29, z + 0.36),
                        (s * 0.54, z - 0.37),
                        (s * 0.105, z - 0.194),
                    ]
                ),
                0.089,
                0.027,
                MET,
            )
        line(arc(s * 0.794, 3.61, 0.457, 0.63, 0, 2 * pi, 30), 0.107, 0.046, MET)
        for sign in (-1, 1):
            volute(0.78 * s, 0.122, 3.61 + 0.28 * sign, sign, 0.27, MET, 0, 1.36, 18)
            line(
                bez(
                    [
                        (s * 0.05, 3.172),
                        (0.91 * s, 2.98),
                        (1.12 * s, 2.89),
                        (1.5 * s, 3.77),
                    ]
                ),
                0.102 + 0.045 * sign,
                0.027,
                MET,
            )
            volute(s * 1.39, 0.139, 3.86 + sign * 0.437, -s, 0.26, MET, 0, 1.36, 18)
        for j in range(5):
            leaf(
                s * 0.113,
                0.122,
                4.48 + 0.15 * j,
                s * (0.63 - 0.1 * j),
                0.34,
                0.097,
                0.097,
                MET,
                0,
                9,
            )
        leaf(s * 0.135, 0.163, 3.12, s * 0.92, 0.17, 0.12, 0.19, MET)
        volute(0.288 * s, 0.12, 4.292, s, 0.223, MET, 1.59)
        for i in range(5):
            a = 0.21 + i * 0.31
            leaf(
                0.812 * s,
                0.131,
                3.012,
                0.785 * s * cos(a),
                0.475 * sin(a),
                0.069,
                0.071,
                MET,
                0,
                8,
            )
            leaf(
                0.872 * s,
                0.131,
                4.413,
                0.655 * s * cos(a),
                -0.325 * sin(a),
                0.055,
                0.061,
                MET,
                0,
                8,
            )
        line(
            bez(
                [
                    (s * 0.067, 4.29),
                    (s * 0.047, 3.7),
                    (s * 0.316, 3.613),
                    (s * 0.274, 3.384),
                ]
            ),
            0.137,
            0.031,
            MET,
        )
        for j in range(3):
            leaf(
                s * 0.057,
                0.159,
                3.606 + j * 0.146,
                s * 0.248,
                0.18,
                0.065,
                0.09,
                MET,
                0,
                9,
            )

    block(0, 0.112, 0, 0.112, 0.152, 5.48, MET)
    # No reconstructed state monogram or modern gilding without a dated source.
    model("Rosette")
    for j in range(10):
        a = j * pi / 5
        leaf(0, 0, 0, 0.381 * cos(a), 0.381 * sin(a), 0.098, 0.077, FOIL, 0, 8)
    line(arc(0, 0, 0.36, 0.36, 0, 2 * pi, 24), 0.03, 0.024, FOIL)

    b.verts = [(x, z, -y) for x, y, z in b.verts]


def figure(name, male):
    # Draped figures flanking the clock. Cross sections follow the folded, seated pose
    # in the south elevation. Local positive X points down the slope on the right.
    model(name)
    m = PAT

    def folds(steps, n=22, k=6, cloth=False):
        if cloth:
            # Subdivide along the cloth so that creases bend around the raised knee
            # and converge at the hip. The two figures have different drapery.
            dense = []
            for lo, hi in zip(steps, steps[1:]):
                for j in range(5):
                    dense.append(tuple(a + (b - a) * j / 5 for a, b in zip(lo, hi)))
            steps = dense + steps[-1:]
            n = 48
        rows = []
        for x, y, z, rx, ry, f in steps:
            row = []
            for j in range(n):
                t = 2 * pi * j / n
                r = 1 + f * (0.67 * cos(t * k + z * 2.7) + 0.33 * sin(t * 3 - 2.1 * z))
                xx, yy = x + rx * r * cos(t), y + ry * r * sin(t)
                if cloth:
                    u = (z - steps[0][2]) / (steps[-1][2] - steps[0][2])
                    phase = 24 * (u + 0.28 * xx) + 2.64 * cos(3.9 * xx + u)
                    pleat = sin(phase + (0.9 if male else 0)) - 0.39 * cos(2 * phase)
                    yy += (
                        (0.033 * pleat + 0.018 * cos(7 * t + u * 5))
                        * sin(pi * u)
                        * max(0, sin(t))
                    )
                row.append((xx, yy, z))
            rows.append(row)
        surface(rows, m, True, True)

    # Foot, knee and mantle draped over the pediment.
    folds(
        [
            (1.83, 0.07, -0.76, 0.18, 0.11, 0.03),
            (1.68, 0.062, -0.66, 0.25, 0.135, 0.05),
            (1.48, 0.025, -0.53, 0.174, 0.149, 0.042),
            (1.24, 0.04, -0.34, 0.42, 0.225, 0.21),
            (0.90, 0.02, -0.17, 0.71, 0.343, 0.215),
            (0.68, 0.03, 0.02, 0.932, 0.418, 0.23),
            (0.56, 0.02, 0.24, 0.822, 0.382, 0.18),
            (0.53, 0.07, 0.39, 0.591, 0.336, 0.23),
            (0.67, 0.07, 0.48, 0.318, 0.266, 0.17),
        ],
        cloth=True,
    )
    folds(
        [
            (0, 0, -0.105, 0.368, 0.325, 0.09),
            (0, 0, 0.177, 0.405, 0.326, 0.095),
            (-0.097, 0, 0.44, 0.28, 0.219, 0.12),
            (-0.143, 0, 0.666, 0.328, 0.229, 0.05 if male else 0.22),
            (-0.203, 0, 0.905, 0.42, 0.261, 0.033 if male else 0.211),
            (-0.217, -0.022, 1.069, 0.408, 0.206, 0.07),
            (-0.236, -0.02, 1.145, 0.211, 0.167, 0.077),
            (-0.216, -0.025, 1.243, 0.116, 0.127, 0.013),
        ]
    )
    neck = len(b.verts)
    folds(
        [
            (-0.218, 0.08, 1.185, 0.08, 0.102, 0.018),
            (-0.213, 0.064, 1.243, 0.151, 0.193, 0.015),
            (-0.238, 0.073, 1.402, 0.193, 0.214, 0.015),
            (-0.238, 0.046, 1.555, 0.191, 0.206, 0.014),
            (-0.22, 0.013, 1.671, 0.139, 0.11, 0.066),
        ]
    )
    mask(-0.23, 0.171, 1.409, 0.227, m)
    for j in range(6):
        a = pi * j / 5
        volute(
            -0.227 + 0.185 * cos(a),
            0.162,
            1.482 + 0.171 * sin(a),
            1,
            0.069,
            m,
            a,
            1.23,
            11,
        )
    if male:
        for i in range(-2, 3):
            leaf(
                -0.219 + 0.052 * i,
                0.223,
                1.334,
                i * 0.032,
                -0.213 + 0.043 * abs(i),
                0.042,
                0.059,
                m,
            )
    # Turn the draped figure toward the crown, as seen from the square.
    # It is mirrored by kits() after construction.
    turn = 0.082 if male else 0.65
    for i in range(neck, len(b.verts)):
        x, y, z = b.verts[i]
        a = turn * min(1, max(0, (z - 1.185) / 0.106))
        b.verts[i] = (
            -0.218 + (x + 0.218) * cos(a) - (y - 0.073) * sin(a),
            0.073 + (x + 0.218) * sin(a) + (y - 0.073) * cos(a),
            z,
        )
    for s in (-1, 1):
        folds(
            [
                (-0.03 + s * 0.353, 0.17, 0.42, 0.101, 0.121, 0.024),
                (-0.14 + s * 0.403, 0.12, 0.56, 0.117, 0.141, 0.04),
                (-0.186 + s * 0.399, 0.078, 0.718, 0.124, 0.143, 0.05),
                (-0.19 + s * 0.369, 0, 0.933, 0.149, 0.161, 0.052),
                (-0.19 + s * 0.307, -0.01, 1.075, 0.114, 0.157, 0.046),
            ],
            14,
        )
        line(
            bez(
                [
                    (-0.03 + s * 0.35, 0.46),
                    (0.02 + s * 0.38, 0.308),
                    (0.31 + s * 0.294, 0.37),
                    (0.427 + s * 0.244, 0.325),
                ]
            ),
            0.329,
            0.093,
            m,
            9,
        )
        for j in range(4):
            line(
                [
                    (0.411 + s * 0.244, 0.319 + j * 0.025),
                    (0.539 + s * 0.23, 0.26 + 0.037 * j),
                ],
                0.376,
                0.019,
                m,
                5,
            )


def crest():
    model("Crest")
    # Lobed closed imperial crown and open jewelled arches. Separate dated override.
    lathe(
        0,
        0,
        0,
        [
            (0, 0.39),
            (0.09, 0.49),
            (0.158, 0.46),
            (0.21, 0.56),
            (0.41, 0.686),
            (0.59, 0.62),
            (0.72, 0.49),
            (0.82, 0.19),
            (0.867, 0.148),
            (0.951, 0.094),
        ],
        PAT,
        48,
        8,
    )
    for j in range(8):
        a = j * pi / 4
        for h, r in [
            (0.22, 0.58),
            (0.33, 0.664),
            (0.453, 0.704),
            (0.568, 0.664),
            (0.68, 0.567),
        ]:
            lathe(
                r * cos(a),
                r * sin(a),
                h,
                [(0, 0.033), (0.044, 0.064), (0.085, 0.035)],
                PAT,
                7,
            )
    line([(0, 0.877), (0, 1.305)], 0, 0.037, PAT)
    line([(-0.138, 1.166), (0.138, 1.166)], 0, 0.034, PAT)


def kits():
    columns()
    windows()
    ironwork()
    figure("Draped", False)
    left = models["Draped"]
    left.verts = [(-x, y, z) for x, y, z in left.verts]
    left.faces = [f[::-1] for f in left.faces]
    figure("Bearded", True)
    crest()
    trophies()


def elevation(survey, extent):
    model("Portico")
    put("Portico", 0, 0, 0)
    v = survey["view"]
    k = v["metres_per_pixel"]
    X = lambda p: (p - v["origin_px"][0]) * k
    Z = lambda p: (v["origin_px"][1] - p) * k
    ledge = Z(v["balcony_px"])

    # Wall fields with individual reveal depths. Grouped spans do not meet behind glazing.
    def course(left, right, bottom, top, holes):
        edge = left
        for x, r, z, h, rise, name in sorted(holes):
            assert (
                x - r >= edge - 0.0001
                and x + r <= right
                and z >= bottom
                and z + h + rise < top
            ), (name, x, z, h, top)
            w.panel(edge, x - r, bottom, top)
            w.panel(x - r, x + r, bottom, z)
            shape = arc(x, z + h, r, rise, pi, 0, 22 if rise else 1)
            for (p, a), (q, c) in zip(shape, shape[1:]):
                w.plane([(p, 0, a), (p, 0, top), (q, 0, top), (q, 0, c)])
                w.plane([(p, 0, a), (q, 0, c), (q, -0.27, c), (p, -0.27, a)], TR)
                if name:
                    w.plane(
                        [(p, -0.27, z), (p, -0.27, a), (q, -0.27, c), (q, -0.27, z)], G
                    )
            for s in (-1, 1):
                p = x + s * r
                w.plane(
                    [(p, 0, z), (p, -0.27, z), (p, -0.27, z + h), (p, 0, z + h)][::s],
                    TR,
                )
            if name:
                put(name, x, 0, z)
                block(x, -0.107, z - 0.027, 2 * r, 0.33, 0.041, TR)
            edge = x + r
        w.panel(edge, right, bottom, top)

    sides = [X(p) for p in v["side_axes_px"]]
    for s in (-1, 1):
        a, bx = sorted([s * 11.46, s * extent])
        course(
            a,
            bx,
            -0.12,
            1.66,
            [(x, 0.83, 0.094, 0, 0.69, "Sock") for x in sides if x * s > 0],
        )
        course(
            a,
            bx,
            1.66,
            ledge,
            [(x, 0.85, 2.77, 3.55, 0.88, "Street") for x in sides if x * s > 0],
        )
        block((a + bx) / 2, 0.046, 1.52, bx - a, 0.255, 0.144, STONE)
        block((a + bx) / 2, 0.033, 1.742, bx - a, 0.136, 0.078)
        b.hulls.append(box(a, bx, -0.38, 0.13, -0.09, ledge))
    openings = [
        (X(p), rx * k, 0, Z(s), (s - t) * k, None) for p, rx, s, t in v["portals_px"]
    ]
    course(-11.46, 11.46, -0.12, ledge, openings)
    xs = sorted(sides + [X(p) for p in [301, 374, 425.5, 477, 550]])
    course(
        -extent,
        extent,
        ledge,
        15.46,
        [
            (x, 0.927, Z(v["piano_sill_px"]), 3.36, 0.91, "Piano")
            if abs(x) < 11
            else (
                x,
                0.87,
                Z(v["piano_sill_px"]),
                3.99,
                0,
                "Segmental" if abs(x) > 14.5 else "Rect",
            )
            for x in xs
        ],
    )
    course(
        -extent,
        extent,
        15.46,
        22.03,
        [(x, 0.855, Z(v["upper_sill_px"]), 1.475, 0.72, "Attic") for x in xs],
    )
    for x, r, z, h, rise, _ in openings:
        molding(arc(x, h, r + 0.177, rise + 0.163), 0.07, profile(1.397))
        for s in (-1, 1):
            block(x + s * (r + 0.166), 0.104, 0, 0.279, 0.27, h)
            block(x + s * (r + 0.123), 0.138, h - 0.102, 0.497, 0.451, 0.16)
        if abs(x) > 1:
            put("Grille", x, -0.66, 0.08)
            b.hulls.append(box(x - r, x + r, -0.82, -0.58, 0, h))
    for p in v["piers_px"]:
        x = X(p)
        for tag, z, h, y in [
            ("Lower", 0.076, 7.54, 0.48),
            ("Giant", 9.38, 9.87, 0.375),
        ]:
            put(tag, x, y, z)
            put("Composite", x, y, z + h)
        block(x, 0.35, ledge - 0.015, 1.132, 1.18, 9.421 - ledge)
        block(x, 0.37, -0.075, 1.17, 1.227, 0.215, STONE)
        b.hulls.append(box(x - 0.465, x + 0.465, -0.077, 0.935, 0, 8.52))
    for center, span in ((0, extent * 2), (0, 22.71)):
        y = 0.09 if span > 23 else 0.48
        for z, sz in [(ledge - 0.42, 0.79), (ledge - 0.113, 1.33)]:
            molding([(-span / 2, z), (span / 2, z)], y, profile(sz))
    block(0, 0.558, ledge - 0.14, 22.59, 1.387, 0.162)
    for i in range(-11, 12):
        put("Railing", i * 0.923, 1.154, ledge + 0.017)
    for s in (-1, 1):
        put("Railing", s * 10.627, 0.689, ledge + 0.017, 90)
        for x in (4.39, 10.19):
            block(s * x, 0.3, 8.166, 2.22, 1.11, 0.481)
            block(s * x, 0.356, 8.471, 2.315, 1.155, 0.298)
            block(s * x, 0.323, 20.103, 2.26, 1.071, 0.812)
            block(s * x, 0.337, 20.357, 2.425, 1.20, 0.214)
    # Bowed cornice, broken out in front of the pairs of columns.
    eaves = Z(v["cornice_px"])

    def path(z):
        return (
            [(-extent, z), (-1.93, z)]
            + [
                (-1.88 + j * 3.76 / 22, z + 0.565 * sin(j * pi / 22) ** 2)
                for j in range(23)
            ]
            + [(1.93, z), (extent, z)]
        )

    for h, y, sz in [
        (-0.73, 0.133, 1.14),
        (-0.38, 0.214, 0.79),
        (-0.094, 0.33, 1.55),
        (0.198, 0.417, 1.51),
        (0.353, 0.501, 0.72),
    ]:
        molding(path(eaves + h), y, profile(sz))
    for i in range(-29, 30):
        x = i * 0.59
        if abs(x) < 5.61:
            continue
        put("Baluster", x, 0.115, 21.385)
        put("Baluster", x + 0.258, 0.115, 21.385)
    for s in (-1, 1):
        block(s * 11.725, 0.069, 21.12, 2 * (extent - 11.725), 0.56, 0.331)
        block(s * 11.725, 0.077, 22.233, 2 * (extent - 11.725), 0.64, 0.17)
        for x in (5.298, 10.303, 16.186):
            block(s * x, 0.087, 21.117, 1.198, 0.93, 1.27)
            block(s * x, 0.097, 22.299, 1.387, 1.055, 0.186)
    # Restrained plaster returns at the cut. Protect the old parapet end grain.
    for sign in (-1, 1):
        p = sign * (extent - 0.139)
        block(p, 0.015, 21.11, 0.61, 0.834, 2.284)
        block(p, 0.055, 23.28, 0.725, 1.016, 0.205)
        block(p, 0.127, 20.648, 0.648, 0.881, 0.464)
        block(p, 0.063, 8.779, 0.562, 0.506, 11.882)
        block(p, 0.099, 1.471, 0.566, 0.473, 7.23)
        for h in (1.372, 8.541, 8.759, 20.293, 21.1, 22.325, 23.13):
            molding([(p - 0.391, h), (p + 0.391, h)], 0.298, profile(0.781))
    # Clock, moulded tympanum and sculptural group.
    block(0, 0.138, 21.178, 11.11, 0.686, 1.305)
    for i in range(-39, 40):
        x = i * 0.444
        if abs(x) > 2:
            block(x, 0.298, 20.619, 0.203, 0.36, 0.167)
    for x in (-5.11, -2.323, 2.323, 5.11):
        block(x, 0.498, 21.347, 0.243, 0.18, 0.933)
    for h in (21.495, 22.292):
        molding([(-5.491, h), (5.491, h)], 0.485, profile(0.841))
    shell(0, 0.608, 21.07, 1.02)
    for s in (-1, 1):
        leaf(0, 0.592, 21.43, 1.345 * s, 0.662, 0.268, 0.321)
        volute(0.66 * s, 0.765, 21.771, s, 0.267, FOIL)
    verts = [(-5.55, 22.45), (0, 24.817), (5.55, 22.45)]
    surface([[(x, y, z) for x, z in verts] for y in (-0.88, 0.338)], PL, True, True)
    molding(verts, 0.351, profile(1.713))
    molding([(-4.996, 22.414), (0, 24.497), (4.996, 22.414)], 0.381, profile(0.942))
    molding([(-5.664, 22.471), (5.664, 22.471)], 0.471, profile(1.571))
    for r, y, m in [(0.712, 0.37, FOIL), (0.641, 0.42, MET)]:
        for i in range(36):
            a, c = arc(0, 23.401, r, r, i * pi / 18, (i + 1) * pi / 18, 1)
            b.face([(0, y, 23.401), (c[0], y, c[1]), (a[0], y, a[1])], m)
    line(arc(0, 23.401, 0.672, 0.672, 0, 2 * pi, 48), 0.43, 0.047, PAT)
    for i, n in enumerate(
        ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    ):
        a = i * pi / 6
        for j, c in enumerate(n):
            for d in [0] if c == "I" else [-1, 1]:
                path2 = []
                for l in (-1, 1):
                    u = (j - (len(n) - 1) / 2) * 0.072 + 0.035 * d * (
                        l if c == "X" else 0.5 + 0.5 * l
                    )
                    v = 0.509 + 0.071 * l
                    path2.append(
                        (u * cos(a) + v * sin(a), 23.401 + v * cos(a) - u * sin(a))
                    )
                line(path2, 0.457, 0.012, FOIL, 4)
    line([(-0.263, 23.556), (0, 23.401), (0.083, 23.848)], 0.484, 0.025, FOIL)
    block(0, -0.071, 24.70, 1.21, 1.16, 0.612, PAT)
    put("Crest", 0, -0.04, 25.32)
    put("Bearded", 1.731, 0.021, 24.279, 0, 1.119)
    put("Draped", -1.731, 0.03, 24.279, 0, 1.119)
    return b


def box(left, right, y0, y1, z0, z1):
    from modules import cuboid

    return cuboid(left, right, y0, y1, z0, z1)


def tunnel(court):
    # Join the existing three courtyard arches at their actual survey positions.
    for index, (x, r, rise) in enumerate(
        [(-7.769, 1.685, 1.435), (0, 2.621, 1.435), (7.769, 1.685, 1.435)]
    ):
        cx, cy, width = court[index]
        rows = []
        for t in (0, 0.24, 0.54, 0.79, 1):
            u = t * t * (3 - 2 * t)
            xx = x + (cx - x) * u
            R = r + (width * 0.415 - r) * u
            h = 6.365 - 3.475 * u
            rh = rise + (0.48 * width * 0.83 - rise) * u
            y = -0.259 + (cy + 0.259) * t
            arch = arc(xx, h, R, rh, pi, 0, 22)
            rows.append(
                [(xx - R, y, -0.066)]
                + [(a, y, z) for a, z in arch]
                + [(xx + R, y, -0.066)]
            )
            if len(rows) > 1:
                for s in (-1, 1):
                    a0, y0, _ = rows[-2][0 if s < 0 else -1]
                    a1 = xx + R * s
                    b.hulls.append(
                        [
                            (a + off, yy, z)
                            for z in (-0.06, 5.63)
                            for a, yy, off in [
                                (a1, y, 0),
                                (a1, y, s * 0.322),
                                (a0, y0, s * 0.322),
                                (a0, y0, 0),
                            ]
                        ]
                    )
            if index == 1 and t < 1:
                molding(arch, y, profile(0.781))
                for s in (-1, 1):
                    block(xx + s * (R + 0.066), y, 0.004, 0.26, 0.401, h)
                    block(xx + s * R, y, h - 0.125, 0.458, 0.452, 0.183)
        surface(rows, TR)
        if index == 1:
            for j in range(1, 4):
                t = j * 0.157
                u = t * t * (3 - 2 * t)
                put("Rosette", x + (cx - x) * u, cy * t, 7.79 - 2.962 * u, 0, 1.041)
    for left, right in [
        (-11.46, -9.454),
        (-6.084, -2.62),
        (2.62, 6.084),
        (9.454, 11.46),
    ]:
        b.hulls.append(box(left, right, -0.46, 0.11, 0, 8.65))
    b.hulls.append(box(-11.46, 11.46, -0.41, 0.016, 7.86, 8.81))


def trophies():
    # Armour seen in the side view of the attic. Tapered cuirass, skirt, shields, two furled standards.
    model("Armature")
    m = PAT
    lathe(
        0,
        0,
        0,
        [
            (0, 0.47),
            (0.12, 0.456),
            (0.19, 0.328),
            (0.222, 0.39),
            (0.509, 0.31),
            (0.568, 0.275),
            (0.661, 0.296),
            (0.956, 0.381),
            (1.134, 0.344),
            (1.156, 0.184),
            (1.35, 0.15),
        ],
        m,
        24,
    )
    for i in range(18):
        a = 2 * pi * i / 18
        leaf(-0.25 * sin(a), 0.25 * cos(a), 0.622, 0, -0.453, 0.079, 0.186, m, a, 7)
    for s in (-1, 1):
        for j in range(3):
            leaf(s * 0.054, 0.308, 0.947 - j * 0.123, s * 0.248, 0.159, 0.079, 0.065, m)
        line([(s * 0.23, 0.188), (s * 0.91, 1.323)], -0.144, 0.028, m)
        cloth = []
        for i in range(12):
            t = i / 11
            cloth.append(
                [
                    (
                        s * (0.28 + 0.58 * t + u * (0.47 - 0.43 * t)),
                        0.1 * sin(t * 7 + u * 12) - 0.13,
                        0.21 + t + (1 - t) * u * 0.17,
                    )
                    for u in (0, 0.16, 0.33, 0.51, 0.67, 0.85, 1)
                ]
            )
        surface([row[::(-s)] for row in cloth], m)
        line(arc(s * 0.46, 0.48, 0.206, 0.397, 0, pi * 2), 0.201, 0.036, m)
        leaf(s * 0.46, 0.182, 0.094, 0, 0.782, 0.205, 0.135, m)
    lathe(
        0,
        0,
        1.21,
        [(0, 0.151), (0.192, 0.225), (0.322, 0.211), (0.475, 0.114), (0.514, 0.047)],
        m,
        16,
        6,
    )
    leaf(0, 0.162, 1.51, 0.02, 0.468, 0.129, 0.124, m)
    model("Urn")
    lathe(
        0,
        0,
        0,
        [
            (0, 0.289),
            (0.092, 0.305),
            (0.15, 0.239),
            (0.257, 0.143),
            (0.38, 0.132),
            (0.487, 0.268),
            (0.576, 0.296),
            (0.613, 0.349),
            (0.82, 0.372),
            (0.95, 0.317),
            (1.02, 0.246),
            (1.12, 0.292),
            (1.167, 0.301),
            (1.21, 0.191),
            (1.302, 0.112),
            (1.383, 0.084),
        ],
        m,
        32,
        8,
    )
    for s in (-1, 1):
        volute(s * 0.344, 0.036, 0.914, s, 0.168, m)
        leaf(s * 0.149, 0.161, 0.517, s * 0.141, 0.371, 0.095, 0.082, m)
    for j in range(7):
        a = 2 * pi * j / 7
        leaf(0, 0, 1.192, 0.214, 0.478, 0.104, 0.074, m, a)
    for s in (-1, 1):
        put("Urn", s * 16.186, 0.097, 22.485)
        put("Armature", s * 10.303, 0.091, 22.485, 0, 1.34)
    # Halves of the open centre gate face one another inside the reveal.
    model("OpenLeaf")
    grille = models["Grille"]
    b.add([(0.75 * x, y * 0.72, z) for x, y, z in grille.verts], grille.faces, MET)
    for s in (-1, 1):
        put("OpenLeaf", s * 2.506, -1.588, 0.048, -s * 90)
