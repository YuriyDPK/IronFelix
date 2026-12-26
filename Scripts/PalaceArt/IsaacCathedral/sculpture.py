"""Original profile modelling for St Isaac's, December 1917.

Metres. Local front normal is +Y. See NotesSculpture.md for evidence and assumptions.
Loft, contour and facial construction adapted from our GeneralStaff relief study.
"""

from functools import lru_cache
from math import radians
from modules import Wall
from math import cos, sin, pi, hypot, exp
from modules import Batch

PAT = "Patina"
EDGE = "Bronze"
DARK = "Iron"
TAU = 2 * pi


def lerp(a, b, t):
    return tuple(x + t * (y - x) for x, y in zip(a, b))


def bez(a, b, c, d, steps=9):
    def cubic(t):
        ab, bc, cd = lerp(a, b, t), lerp(b, c, t), lerp(c, d, t)
        return lerp(lerp(ab, bc, t), lerp(bc, cd, t), t)

    return [cubic(j / steps) for j in range(steps + 1)]


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return (y * w - z * v, z * u - x * w, x * v - y * u)


def unit(p):
    d = hypot(*p)
    return tuple(x / d for x in p)


class Cast(Batch):
    def stamp(self, other, at=(0, 0, 0), scale=(1, 1, 1), tilt=0, turn=0, pitch=0):
        """Apply local pitch, turn and tilt; compensate reflected profile windings."""
        dx, dy, dz = at
        sx, sy, sz = scale
        ct, st = cos(tilt), sin(tilt)
        ca, sa = cos(turn), sin(turn)
        cp, sp = cos(pitch), sin(pitch)
        first = len(self.verts)
        for x, y, z in other.verts:
            x, y, z = sx * x, sy * y, sz * z
            y, z = y * cp - z * sp, y * sp + z * cp
            x, y = x * ca - y * sa, x * sa + y * ca
            self.verts.append((dx + x * ct - z * st, dy + y, dz + x * st + z * ct))
        direction = 1 if sx * sy * sz > 0 else -1
        self.faces.extend(tuple(j + first for j in f[::direction]) for f in other.faces)
        self.slots.extend(other.slots)

    def skin(self, rows, m=PAT):
        """Closed, capped mantle with CCW cross sections viewed from the far tip."""
        n = len(rows[0])
        last = n * (len(rows) - 1)
        faces = [
            (
                j,
                j + 1 if j % n < n - 1 else j + 1 - n,
                j + 1 + n if j % n < n - 1 else j + 1,
                j + n,
            )
            for j in range(last)
        ]
        faces.extend([tuple(reversed(range(n))), tuple(range(last, last + n))])
        self.add([p for row in rows for p in row], faces, m)

    def loft(self, stations, m=PAT, n=12, shape=None, vertical=False):
        """Transport the casting's elliptical section along a 3D centreline.
        Stations are x, y, z, transverse half width and optional half depth.
        """
        rows = []
        u = None
        for i, k in enumerate(stations):
            a = stations[max(0, i - 1)]
            b = stations[min(i + 1, len(stations) - 1)]
            tangent = (
                (0, 0, 1) if vertical else unit(tuple(b[j] - a[j] for j in range(3)))
            )
            if u is None:
                normal = (0, 1, 0) if abs(tangent[1]) < 0.98 else (0, 0, 1)
                u = unit(cross(normal, tangent))
            v = unit(cross(tangent, u))
            u = cross(v, tangent)
            r = k[3]
            d = k[4] if len(k) > 4 else r
            row = []
            for j in range(n):
                t = j * TAU / n
                x, y = r * cos(t), d * sin(t)
                if shape:
                    x, y = shape(i, t, x, y)
                row.append(tuple(k[h] + x * u[h] + y * v[h] for h in range(3)))
            rows.append(row)
        self.skin(rows, m)

    def line(self, pts, r, m=PAT, n=7):
        self.loft([(*p, r) for p in pts], m, n)

    def boss(self, x, y, z, w, d, h, m=PAT, n=10):
        self.loft(
            [
                (
                    x,
                    y,
                    z + h * sin(i * pi / 10),
                    w * cos(i * pi / 10),
                    d * cos(i * pi / 10),
                )
                for i in (-4.92, -3, -1.5, 0, 1.5, 3, 4.92)
            ],
            m,
            n,
        )


@lru_cache(None)
def face(detail):
    """Idealised antique face. Anatomical landmarks keyed to half a metre."""
    c = Cast()

    def features(j, t, x, y):
        if y < 0:
            return x, y
        # Malar arch, orbital hollow and glabella.
        a = abs(x)
        cheek = exp(-(((a - 0.113) / 0.052) ** 2))
        hollow = exp(-(((a - 0.087) / 0.071) ** 2))
        return x, y + (
            cheek * 0.025
            if j in (4, 5)
            else -0.032 * hollow
            if j == 6
            else 0.018 * hollow
            if j == 7
            else 0
        )

    c.loft(
        [
            (0, y, z, w, d)
            for z, y, w, d in [
                (-0.25, 0.100, 0.039, 0.037),
                (-0.232, 0.057, 0.085, 0.106),
                (-0.195, 0.021, 0.120, 0.152),
                (-0.14, 0, 0.151, 0.177),
                (-0.083, 0, 0.172, 0.177),
                (-0.033, 0, 0.186, 0.180),
                (0.013, 0, 0.184, 0.174),
                (0.059, 0, 0.179, 0.182),
                (0.130, -0.007, 0.174, 0.179),
                (0.194, -0.019, 0.133, 0.16),
                (0.236, -0.028, 0.084, 0.093),
                (0.247, -0.032, 0.024, 0.024),
            ]
        ],
        PAT,
        22 if detail else 10,
        features,
        vertical=True,
    )
    c.loft(
        [
            (0, 0.197, -0.095, 0.015, 0.013),
            (0, 0.205, -0.077, 0.042, 0.034),
            (0, 0.213, -0.056, 0.032, 0.036),
            (0, 0.19, -0.011, 0.023, 0.03),
            (0, 0.175, 0.064, 0.03, 0.021),
        ],
        PAT,
        9 if detail else 4,
        vertical=True,
    )
    for s in (-1, 1):
        if not detail:
            c.line(
                [
                    (s * 0.025, 0.177, 0.04),
                    (s * 0.086, 0.174, 0.064),
                    (s * 0.15, 0.12, 0.028),
                ],
                0.018,
                PAT,
                5,
            )
            c.line([(s * 0.004, 0.19, -0.12), (s * 0.064, 0.16, -0.134)], 0.012, PAT, 5)
            continue
        c.boss(0.034 * s, 0.194, -0.078, 0.024, 0.018, 0.016, PAT, 8)
        c.boss(0.087 * s, 0.145, 0.01, 0.049, 0.023, 0.026, PAT, 8)
        c.boss(0.085 * s, 0.167, 0.008, 0.012, 0.005, 0.014, DARK, 5)
        for sign in (-1, 1):
            c.loft(
                bez(
                    (0.034 * s, 0.17, 0.006, 0.003),
                    (0.058 * s, 0.176, 0.007 + 0.027 * sign, 0.011),
                    (0.113 * s, 0.162, 0.014 + 0.029 * sign, 0.01),
                    (0.143 * s, 0.131, 0.012, 0.003),
                    6,
                ),
                PAT,
                6,
            )
        c.loft(
            bez(
                (s * 0.024, 0.192, 0.05, 0.009),
                (s * 0.058, 0.19, 0.068, 0.017),
                (0.106 * s, 0.166, 0.064, 0.019),
                (0.157 * s, 0.115, 0.038, 0.007),
                7,
            ),
            PAT,
            6,
        )
        c.loft(
            [
                (s * 0.005, 0.181, -0.126, 0.012),
                (s * 0.025, 0.182, -0.121, 0.013),
                (s * 0.052, 0.178, -0.127, 0.009),
                (s * 0.077, 0.161, -0.134, 0.003),
            ],
            PAT,
            7,
        )
        c.boss(0.177 * s, -0.008, -0.036, 0.033, 0.049, 0.071)
        c.line(
            [
                (s * 0.185, 0.02, -0.078),
                (s * 0.207, 0.015, -0.033),
                (s * 0.205, 0.017, 0.007),
                (s * 0.187, 0.028, 0.021),
            ],
            0.012,
            PAT,
        )
    c.loft(
        [
            (-0.063, 0.166, -0.136, 0.003),
            (0, 0.181, -0.146, 0.017),
            (0.063, 0.166, -0.136, 0.003),
        ],
        PAT,
        9,
    )
    return c


def relief_box(b, x, y, z, w, d, h, m=PAT):
    Wall(b, (0, 0), (1, 0)).block(
        x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - h / 2, z + h / 2, m
    )


def crown(c):
    c.loft(
        [
            (0, -0.025, z, r)
            for z, r in ((0.04, 0.195), (0.075, 0.21), (0.136, 0.194), (0.24, 0.22))
        ],
        EDGE,
        14,
    )
    for i in range(8):
        t = i * pi / 4
        c.loft(
            [
                (a * cos(t), a * sin(t) - 0.025, z, r)
                for z, a, r in (
                    (0.14, 0.187, 0.041),
                    (0.245, 0.209, 0.029),
                    (0.29, 0.215, 0.012),
                )
            ],
            EDGE,
            5,
        )


@lru_cache(None)
def head(beard, detail):
    c = Cast()
    c.stamp(face(detail))
    c.loft(
        [
            (0, -0.076, 0.016, 0.176, 0.15),
            (0, -0.053, 0.14, 0.204, 0.188),
            (0, -0.047, 0.226, 0.151, 0.133),
            (0, -0.04, 0.266, 0.073),
        ],
        PAT,
        11 if detail else 8,
    )
    for s in (-1, 1):
        for j in range(4 if detail else 2):
            angle = 0.44 * j if detail else 0.8 * j
            x, y = s * 0.19 * cos(angle), -0.034 - 0.173 * sin(angle)
            c.loft(
                [
                    (x * 0.57, y + 0.076, 0.199, 0.055),
                    (x, y, 0.11, 0.053),
                    (x + 0.014 * s, y - 0.02, 0.02, 0.046),
                    (x * 0.94, y + 0.012, -0.083, 0.048),
                    (x * 0.83, y - 0.038, -0.18 - 0.063 * j, 0.017),
                ],
                PAT,
                6 if detail else 4,
            )
        c.loft(
            [
                (s * 0.009, 0.121, 0.206, 0.047),
                (0.086 * s, 0.133, 0.182, 0.053),
                (0.154 * s, 0.092, 0.146, 0.039),
                (0.181 * s, 0.082, 0.046, 0.017),
            ],
            PAT,
            7 if detail else 5,
        )
    if beard:
        for i in range(-2, 3) if detail else range(-1, 2):
            u = i * 0.5 if detail else i
            c.loft(
                [
                    (
                        0.154 * u,
                        0.142 - 0.056 * u * u,
                        -0.089 - 0.09 * (1 - u * u),
                        0.054,
                    ),
                    (0.135 * u, 0.159 - 0.046 * u * u, -0.225, 0.059),
                    (0.101 * u - 0.012, 0.15, -0.281 - 0.051 * (1 - u * u), 0.051),
                    (0.076 * u + 0.018, 0.2, -0.357 - 0.072 * (1 - u * u), 0.012),
                ],
                PAT,
                6 if detail else 4,
            )
        if detail:
            for s in (-1, 1):
                c.loft(
                    [
                        (0, 0.192, -0.111, 0.016),
                        (s * 0.053, 0.193, -0.111, 0.027),
                        (s * 0.091, 0.161, -0.151, 0.027),
                        (s * 0.12, 0.147, -0.19, 0.01),
                    ],
                    PAT,
                    6,
                )
    return c


def wing(detail):
    c = Cast()
    # Scapular, secondary and primary pinions in two overlapping fans.
    c.loft(
        [
            (0.12, -0.14, 2.52, 0.17, 0.092),
            (0.41, -0.24, 2.86, 0.24, 0.14),
            (0.63, -0.31, 3.13, 0.26, 0.119),
            (0.78, -0.31, 3.38, 0.22, 0.11),
            (1.05, -0.34, 3.52, 0.044, 0.055),
        ],
        PAT,
        10,
    )
    for row in range(2 if detail else 1):
        n = (12, 9)[row] if detail else 7
        for i in range(n):
            t = i / (n - 1)
            x = 0.24 + 0.57 * t
            z = 2.76 + 0.59 * t
            y = -0.26 + 0.08 * row - 0.065 * t
            length = 1.38 - 0.81 * row - 0.25 * cos(t * 4.3)
            c.loft(
                [
                    (x, y, z, 0.041, 0.03),
                    (x + 0.25 * t, y, z - 0.21, 0.11, 0.046),
                    (x + 0.12 + 0.41 * t, y + 0.03, z - 0.57 * length, 0.115, 0.043),
                    (x + 0.27 + 0.48 * t, y - 0.13, z - length, 0.017, 0.015),
                ],
                PAT if row == 0 else EDGE,
                6 if detail else 4,
            )
    return c


def arm(b, s, start, hand, detail, bend):
    a = start
    h = hand
    ex, ey, ez = lerp(a, h, 0.49)
    e = (ex + s * bend, ey + (0.04 if bend < 0.16 else -0.04), ez - 0.22)
    b.loft(
        [
            (*a, 0.18),
            (*lerp(a, e, 0.25), 0.205),
            (*lerp(a, e, 0.83), 0.164),
            (*e, 0.127),
            (*lerp(e, h, 0.27), 0.118),
            (*lerp(e, h, 0.68), 0.077),
            (*lerp(e, h, 0.9), 0.064),
            (*h, 0.082),
        ],
        PAT,
        10 if detail else 5,
    )
    b.loft(
        [
            (*lerp(a, e, q), radius)
            for q, radius in (
                (0.18, 0.21),
                (0.39, 0.187),
                (0.49, 0.213),
                (0.62, 0.194),
                (0.88, 0.16),
            )
        ],
        EDGE,
        10 if detail else 5,
    )
    # Model the cupped palm and curled fingers. The axes follow the forearm.
    u = unit(tuple(p - q for p, q in zip(h, e)))
    v = unit(cross(u, (0, 1, 0))) if abs(u[1]) < 0.95 else unit(cross(u, (0, 0, 1)))

    def point(dx, dy, dz):
        return tuple(h[i] + u[i] * dx + v[i] * dy + (0, dz, 0)[i] for i in range(3))

    b.loft(
        [
            (*point(-0.067, 0, 0), 0.064, 0.043),
            (*h, 0.088, 0.059),
            (*point(0.086, 0, 0), 0.072, 0.048),
            (*point(0.126, 0, -0.026), 0.04, 0.033),
        ],
        PAT,
        9 if detail else 4,
    )
    if detail:
        for i in range(4):
            q = 0.041 * (i - 1.5)
            b.loft(
                [
                    (*point(0.038, q, 0.011), 0.028),
                    (*point(0.116, q, 0.013), 0.022),
                    (*point(0.174 - 0.018 * abs(i - 1), q * 0.91, -0.043), 0.016),
                ],
                PAT,
                5,
            )
        b.line(
            [
                point(-0.022, -s * 0.058, 0.021),
                point(0.03, -s * 0.09, 0.03),
                point(0.092, -s * 0.067, 0.019),
            ],
            0.026,
            PAT,
            6,
        )


def vestment(c, kneel, detail, phase):
    # Broken fall of the chiton over a bent or forward leg. Width, depth,
    # centreline and flute phase are independent along the warp.
    offset = 0.69 if kneel else 0
    k = float(kneel)

    def drape(i, t, x, y):
        w = (sin(9 * t + 0.42 * i + phase) + 0.47 * sin(6 * t - 0.53 * i + phase)) * (
            0.154 if i < 6 else 0.081
        )
        return x * (1 + w), y * (1 + w) + (0.086 + 0.13 * k) * max(
            0, sin(t + 0.58)
        ) ** 7 * exp(-(((i - 3) / 1.53) ** 2))

    c.loft(
        [
            (x, y, z - offset, d, e)
            for x, y, z, d, e in [
                (0.035 * k, -0.045, 0.074 + offset, 0.52 + k * 0.22, 0.38 + 0.13 * k),
                (
                    0.056 * k,
                    -0.037,
                    0.165 + offset,
                    0.536 + k * 0.22,
                    0.393 + 0.127 * k,
                ),
                (
                    0.052 * k,
                    0.003,
                    0.48 + 0.41 * k,
                    0.488 + 0.16 * k,
                    0.319 + 0.127 * k,
                ),
                (-0.033, 0.036, 0.96 + 0.19 * k, 0.428 + 0.065 * k, 0.333 + 0.19 * k),
                (0.008, 0.032, 1.31, 0.398 + 0.05 * k, 0.298 + 0.153 * k),
                (0.052, 0, 1.71, 0.393, 0.278),
                (0.051, -0.018, 1.92, 0.413, 0.303),
                (0.048, -0.025, 2.13, 0.327, 0.258),
                (0.04, 0.006, 2.23, 0.312, 0.206),
                (0.04, 0.023, 2.35, 0.391, 0.283),
                (0.016, 0.012, 2.57, 0.428, 0.291),
                (0.018, 0.006, 2.82, 0.448, 0.281),
                (0.008, 0.001, 2.963, 0.419, 0.205),
                (0, 0.014, 3.038, 0.246, 0.158),
            ]
        ],
        PAT,
        36 if detail else 26,
        drape,
        True,
    )
    # Sandalled feet.
    for s in (-1, 1):
        x = 0.243 * s
        y = 0.103 if s == 1 else -0.046
        if kneel:
            y = -0.31 if s < 0 else 0.19
        c.loft(
            [
                (x, y - 0.097, 0.023, 0.091, 0.16),
                (x, y + 0.063, 0.027, 0.125, 0.253),
                (x, y + 0.159, 0.076, 0.11, 0.22),
                (x, y + 0.03, 0.17, 0.106, 0.157),
                (x, y, 0.328, 0.085, 0.098),
            ],
            PAT,
            10 if detail else 5,
            vertical=True,
        )
        if detail and not kneel:
            for i in range(5):
                c.loft(
                    [
                        (x + (i - 2) * 0.041, y + 0.308, 0.07, 0.029),
                        (x + (i - 2) * 0.045, y + 0.38 - 0.009 * i, 0.059, 0.022),
                    ],
                    EDGE,
                    6,
                )
    # An oblique mantle folds away from the free shoulder.
    for i in range(4 if detail else 2):
        t = i * 0.079
        c.loft(
            bez(
                (-0.457, 0.01, 2.29 - t - offset, 0.084),
                (-0.21, 0.463, 2.11 - t - offset, 0.118),
                (0.29, 0.413, 2.72 - 1.45 * t - offset, 0.105),
                (0.362 + t * 0.48, -0.012, 3.01 - t * 0.42 - offset, 0.071),
                9 if detail else 4,
            ),
            EDGE if i == 0 else PAT,
            7 if detail else 5,
        )
    c.loft(
        [
            (0.38, -0.068, 2.914 - offset, 0.133, 0.192),
            (0.36, -0.19, 2.282 - offset, 0.204, 0.163),
            (0.413, -0.175, 1.766 - offset, 0.201, 0.244),
            (0.483, -0.15, 1.23 - offset, 0.163, 0.162),
            (0.568, -0.167, 0.89 - offset, 0.052, 0.09),
        ],
        PAT,
        10 if detail else 5,
    )
    if detail or not kneel:
        for j in range(4 if detail else 2):
            t = 0.129 * j
            c.loft(
                bez(
                    (-0.328, 0.017, 2.115 - t - offset, 0.074),
                    (-0.57, 0.41, 1.663 - 1.032 * t - offset, 0.082),
                    (0.201, 0.466, 1.926 - t - offset, 0.097),
                    (0.437, 0.035, 2.219 - 0.31 * t - offset, 0.054),
                    9 if detail else 6,
                ),
                PAT,
                7 if detail else 5,
            )


def figure(
    left,
    right,
    *,
    detail=False,
    kneel=False,
    beard=True,
    yaw=0.2,
    nod=-0.08,
    angel=False,
    royal=False,
):
    c = Cast()
    o = 0.69 if kneel else 0
    vestment(c, kneel, detail, yaw)
    c.loft(
        [
            (0, 0.009, 2.88 - o, 0.185),
            (0.02, 0.031, 3.07 - o, 0.145),
            (0.019, 0.074, 3.32 - o, 0.15),
        ],
        PAT,
        10,
    )
    c.stamp(head(beard, detail), (0.02, 0.078, 3.421 - o), turn=yaw, pitch=nod)
    if royal:
        h = Cast()
        crown(h)
        c.stamp(h, (0.02, 0.078, 3.421 - o), turn=yaw, pitch=nod)
    for s, h in ((-1, left), (1, right)):
        x, y, z = h
        arm(
            c,
            s,
            (s * 0.36, 0.012, 2.81 - o),
            (x, y, z - o),
            detail,
            0.17 if abs(x) < 0.68 else 0.059,
        )
        if angel:
            c.stamp(wing(detail), (0, 0, -o), (s, 1, 1))
    return c


def gospel(c, x, y, z):
    for i in (-1, 1):
        book = Cast()
        relief_box(book, i * 0.19, 0.01, 0, 0.37, 0.082, 0.574, EDGE)
        relief_box(book, i * 0.19, 0.057, 0, 0.329, 0.024, 0.522, PAT)
        for k in range(6):
            relief_box(
                book, i * 0.19, 0.072, 0.155 - 0.061 * k, 0.259, 0.013, 0.012, EDGE
            )
        c.stamp(book, (x, y, z), turn=i * 0.29, pitch=-0.36)


def cruciform(c, x, y, z, size):
    relief_box(c, x, y, z, 0.082 * size, 0.081 * size, 1.12 * size, EDGE)
    relief_box(c, x, y, z + 0.237 * size, 0.74 * size, 0.081 * size, 0.094 * size, EDGE)


def beast(kind):
    c = Cast()
    if kind == "Matthew":
        c = figure(
            (-0.63, 0.44, 3.54),
            (-0.12, 0.52, 2.4),
            beard=False,
            angel=True,
            yaw=0.44,
            nod=0.3,
        )
        return c, 0.51
    if kind == "John":
        c.loft(
            [
                (0, 0, 0.08, 0.23),
                (0.12, 0, 0.41, 0.38),
                (0.14, 0.06, 0.72, 0.47),
                (0.08, 0.11, 1.09, 0.34),
                (0, 0.14, 1.43, 0.21),
                (-0.085, 0.15, 1.63, 0.18),
                (-0.125, 0.19, 1.74, 0.092),
            ],
            PAT,
            11,
        )
        c.loft(
            [
                (-0.14, 0.238, 1.613, 0.084),
                (-0.34, 0.291, 1.584, 0.056),
                (-0.375, 0.301, 1.478, 0.012),
            ],
            EDGE,
            6,
        )
        c.boss(-0.17, 0.304, 1.669, 0.041, 0.039, 0.037, DARK, 6)
        for s in (-1, 1):
            c.stamp(
                wing(False), (0.18, 0, -0.85), (s * 0.748, 0.82, 0.643), tilt=-s * 0.07
            )
            for i in range(-1, 2):
                c.line(
                    [
                        (0.19 * s, 0.15, 0.37),
                        (0.25 * s, 0.174, 0.078),
                        (0.23 * s + i * 0.091, 0.431, 0.039),
                    ],
                    0.04,
                    EDGE,
                    5,
                )
        return c, 1
    lion = kind == "Mark"
    c.loft(
        [
            (0, 0, 0.064, 0.369, 0.426),
            (0.12, -0.189, 0.359, 0.412, 0.631),
            (0.138, -0.239, 0.783, 0.45, 0.52),
            (0.021, -0.11, 1.134, 0.334, 0.347),
            (-0.124, 0.043, 1.421, 0.33, 0.41),
            (-0.131, 0.046, 1.629, 0.222, 0.296),
        ],
        PAT,
        11,
        vertical=True,
    )
    c.loft(
        [
            (-0.166, 0.223, 1.449, 0.246),
            (-0.237, 0.349, 1.231, 0.194),
            (-0.303, 0.449, 1.18 if lion else 0.917, 0.187, 0.134),
        ],
        PAT,
        9,
    )
    for s in (-1, 1):
        c.loft(
            [
                (0.212 * s, 0.116, 0.717, 0.126),
                (0.239 * s, 0.135, 0.55, 0.124),
                (0.29 * s, 0.287, 0.158, 0.092),
                (0.29 * s, 0.43, 0.07, 0.149, 0.081),
            ],
            PAT,
            8,
        )
        c.boss(-0.193 + s * 0.117, 0.368, 1.473, 0.051, 0.041, 0.031, DARK, 6)
        c.loft(
            [
                (-0.115 + s * 0.144, 0.06, 1.482, 0.108),
                (-0.105 + s * 0.288, 0.042, 1.558, 0.08),
                (-0.117 + s * 0.356, 0.04, 1.677, 0.026),
            ],
            PAT,
            7,
        )
        if lion:
            for i in range(6):
                q = 0.099 * i
                c.loft(
                    [
                        (-0.119 + s * 0.15, 0.1, 1.642 - q, 0.169),
                        (-0.083 + s * 0.313, 0.195, 1.556 - q, 0.124),
                        (-0.02 + s * 0.404, 0.164, 1.401 - q, 0.082),
                        (0.054 + s * 0.385, 0.21, 1.326 - q, 0.03),
                    ],
                    PAT,
                    6,
                )
        else:
            c.loft(
                [
                    (-0.117 + s * 0.138, 0.025, 1.578, 0.101),
                    (-0.123 + s * 0.355, 0.057, 1.645, 0.082),
                    (-0.169 + s * 0.401, 0.122, 1.76, 0.057),
                    (-0.227 + s * 0.381, 0.158, 1.88, 0.01),
                ],
                EDGE,
                8,
            )
    return c, 1


def apostle(name):
    x, y, z = 0.737, 0.358, 2.13
    evangelist = name in ("Mark", "John", "Luke", "Matthew")
    left, right = (
        ((-1, 0.38, 2.55), (x, y, z))
        if name == "Thomas"
        else ((-0.205, 0.391, 2.583), (x, y, z))
    )
    if evangelist:
        left, right = (
            ((-1.104, 0.312, 3.519), (0.297, 0.424, 2.469))
            if name in ("John", "Matthew")
            else ((-0.476, 0.481, 2.623), (0.32, 0.44, 2.544))
        )
    if name == "Peter":
        left = (-0.373, 0.424, 2.756)
    if name == "Paul":
        left = (-0.799, 0.356, 3.824)
    if name == "James":
        left, right = (-0.705, 0.397, 3.379), (0.523, 0.311, 2.51)
    if name == "Andrew":
        left, right = (0.196, 0.397, 2.581), (-0.113, 0.429, 2.514)
    if name == "Philip":
        left = (-0.383, 0.55, 2.249)
    c = figure(
        left,
        right,
        detail=True,
        kneel=evangelist,
        beard=name not in ("John", "Philip", "Thomas", "Michael"),
        yaw=(
            0.36
            if name in ("John", "Andrew", "Philip", "Thomas", "Peter", "Isaac")
            else -0.26
        ),
        nod=0.21 if name == "John" else -0.19,
        angel=name == "Michael",
    )
    if evangelist:
        gospel(c, 0.118, 0.472, 1.805)
        q = left
        c.loft(
            [
                (q[0], q[1], q[2] - 0.791, 0.021),
                (q[0] - 0.099, q[1], q[2] - 0.592, 0.039),
                (q[0] - 0.272, q[1], q[2] - 0.316, 0.012),
            ],
            EDGE,
            6,
        )
        b, k = beast(name)
        side = 1 if name in ("Mark", "Matthew") else -1
        c.stamp(b, (side * 0.774, 0.049, 0.004), (side * k, k, k), turn=0.32 * side)
    elif name in ("Paul", "Michael", "Alexander"):
        c.loft(
            [
                (x, y, 0.156, 0.016, 0.018),
                (x, y, 0.313, 0.087, 0.032),
                (x, y, 1.932, 0.091, 0.037),
                (x, y, 1.981, 0.04),
            ],
            EDGE,
            4,
        )
        c.line([(x, y, 1.84), (x, y, 2.379)], 0.054, PAT)
        c.line([(x - 0.28, y, 1.95), (x, y, 1.922), (x + 0.28, y, 1.95)], 0.048, EDGE)
        c.boss(x, y, 2.403, 0.073, 0.072, 0.092, EDGE)
    elif name == "Peter":
        for s in (-1, 1):
            k = x + s * 0.072
            c.line([(k, y, 1.593), (k, y, 2.17)], 0.032, EDGE)
            relief_box(c, k + 0.047 * s, y, 1.687, 0.13, 0.06, 0.121, EDGE)
            c.line(
                [
                    (k + 0.115 * cos(a * 0.371), y, 2.268 + 0.115 * sin(a * 0.371))
                    for a in range(17)
                ],
                0.031,
                EDGE,
            )
    elif name in ("Philip", "James", "Bartholomew", "Isaac"):
        c.line([(x, y, 0.056), (x, y, 3.352)], 0.046, EDGE)
        if name == "James":
            gospel(c, 0.409, 0.357, 2.368)
        else:
            cruciform(c, x, y, 3.2, 0.853)
            if name == "Bartholomew":
                c.loft(
                    [
                        (-0.22, 0.408, 2.48, 0.054),
                        (-0.205, 0.412, 2.78, 0.086, 0.029),
                        (-0.27, 0.395, 2.918, 0.027),
                    ],
                    EDGE,
                    5,
                )
    elif name == "Thomas":
        relief_box(c, x, y, 1.981, 0.09, 0.121, 0.976, EDGE)
        relief_box(c, x - 0.244, y, 1.55, 0.458, 0.121, 0.105, EDGE)
    elif name == "Andrew":
        for s in (-1, 1):
            a = Cast()
            relief_box(a, 0, 0, 0, 0.172, 0.143, 3.9, EDGE)
            c.stamp(a, (0.024, -0.219, 1.763), tilt=s * 0.511)

    elif name == "Simon":
        relief_box(c, x, y, 1.582, 0.146, 0.094, 1.476, EDGE)
        for i in range(16):
            c.loft(
                [
                    (x + 0.046, y, 1.957 - 0.067 * i, 0.043),
                    (x + 0.124, y, 1.934 - 0.067 * i, 0.009),
                ],
                EDGE,
                4,
            )
    elif name == "Nicholas":
        c.loft(
            [
                (0.021, 0.069, 3.491, 0.197),
                (0.021, 0.069, 3.626, 0.249),
                (0.021, 0.069, 3.73, 0.19),
                (0.021, 0.069, 3.809, 0.088),
            ],
            EDGE,
            14,
        )
        gospel(c, -0.059, 0.489, 2.448)
    return c


def lamps():
    c = Cast()
    c.loft(
        [
            (0, 0, z, r)
            for z, r in [
                (0.01, 0.53),
                (0.111, 0.558),
                (0.229, 0.419),
                (0.378, 0.331),
                (0.418, 0.42),
                (0.568, 0.29),
                (0.693, 0.179),
                (1.209, 0.125),
                (1.266, 0.173),
                (1.371, 0.144),
                (2.57, 0.1),
                (2.628, 0.209),
                (2.855, 0.18),
                (3.048, 0.273),
                (3.28, 0.627),
                (3.426, 0.752),
                (3.543, 0.728),
                (3.683, 0.806),
                (3.756, 0.823),
            ]
        ],
        PAT,
        24,
    )
    for i in range(18):
        t = i * pi / 9
        c.loft(
            [
                (r * cos(t), r * sin(t), z, w)
                for z, r, w in [
                    (2.95, 0.208, 0.028),
                    (3.27, 0.623, 0.081),
                    (3.417, 0.714, 0.018),
                ]
            ],
            EDGE,
            6,
        )
    for s in (-1, 1):
        b = figure(
            (-0.727, 0.459, 2.132),
            (-0.682, 0.503, 2.851),
            kneel=True,
            angel=True,
            beard=False,
            detail=True,
            yaw=0.472,
            nod=0.13,
        )
        c.stamp(b, (s * 0.916, 0.04, -0.023), (s, 1, 1), turn=0.611 * s)
    return c


def relief(c, model, x, h, z=0.045, width=1, lean=0, turn=0, depth=0.68, back=-0.039):
    """Transform first, then compress the casting to touch its backing."""
    v = Cast()
    v.stamp(model, tilt=lean, turn=turn)
    lo = min(p[1] for p in v.verts)
    hi = max(p[1] for p in v.verts)
    bottom = min(p[2] for p in v.verts)
    top = max(p[2] for p in v.verts)
    k = h / (top - bottom)
    d = depth / (hi - lo)
    c.stamp(v, (x, back - lo * d, z - bottom * k), (k * width, d, k))


def horse():
    c = Cast()
    c.loft(
        [
            (x, 0, z, w, d)
            for x, z, w, d in [
                (-1.04, 1.31, 0.203, 0.174),
                (-0.83, 1.279, 0.394, 0.364),
                (-0.457, 1.219, 0.409, 0.403),
                (-0.01, 1.205, 0.459, 0.418),
                (0.483, 1.239, 0.397, 0.38),
                (0.793, 1.358, 0.345, 0.359),
                (0.841, 1.547, 0.18, 0.208),
            ]
        ],
        PAT,
        14,
    )
    c.loft(
        [
            (-0.647, 0, 1.326, 0.409, 0.312),
            (-0.865, 0, 1.66, 0.35, 0.32),
            (-1.231, 0, 1.923, 0.324, 0.207),
            (-1.423, 0, 2.067, 0.181, 0.159),
            (-1.623, 0, 2.105, 0.171, 0.124),
        ],
        PAT,
        11,
    )
    c.loft(
        [
            (-1.532, 0, 2.052, 0.218, 0.193),
            (-1.68, 0, 1.887, 0.212, 0.172),
            (-1.819, 0, 1.73, 0.125, 0.11),
            (-1.974, 0, 1.55, 0.126, 0.112),
            (-2.01, 0, 1.46, 0.096, 0.078),
        ],
        PAT,
        9,
    )
    for s in (-1, 1):
        c.loft(
            [
                (-1.52, s * 0.112, 2.123, 0.067),
                (-1.483, s * 0.127, 2.25, 0.056),
                (-1.48, s * 0.138, 2.373, 0.008),
            ],
            PAT,
            6,
        )
        c.boss(-1.731, s * 0.15, 1.92, 0.043, 0.039, 0.037, DARK, 6)
        c.line(
            [
                (-1.931, s * 0.118, 1.527),
                (-1.602, s * 0.213, 1.41),
                (-0.736, s * 0.326, 1.63),
                (-0.332, s * 0.412, 1.921),
            ],
            0.022,
            EDGE,
            5,
        )
    for i, (x, knee, ankle, z) in enumerate(
        [
            (-0.748, -1.242, -0.918, 0.223),
            (-0.613, -0.664, -0.937, 0.011),
            (0.459, 0.832, 0.48, 0.156),
            (0.639, 0.997, 1.33, 0.012),
        ]
    ):
        y = 0.21 * (-1) ** i
        c.loft(
            [
                (x, y, 1.266, 0.173),
                (x * 0.976, y, 0.907 + z, 0.146),
                (knee, y, 0.593 + z, 0.093),
                (ankle * 0.93 + 0.07 * knee, y, 0.166 + z, 0.054),
                (ankle, y, 0.128 + z, 0.076),
                (ankle - 0.043, y, z, 0.092),
            ],
            PAT,
            8,
        )
    for i in range(6):
        x = 0.922 + 0.02 * i
        c.loft(
            [
                (x - 0.213, 0, 1.633, 0.107),
                (x, i * 0.041, 1.338, 0.076),
                (x + 0.44, i * 0.049, 1.121, 0.091),
                (x + 0.551, i * 0.01, 0.59 + 0.059 * i, 0.019),
            ],
            PAT,
            5,
        )
        c.loft(
            [
                (-x - 0.041 * i, 0, 1.909 + 0.045 * i, 0.069),
                (-x + 0.174, 0, 1.84, 0.086),
                (-x + 0.372, 0, 1.532, 0.036),
            ],
            PAT,
            5,
        )
    return c


def infant(c, x, z, h):
    b = Cast()
    b.stamp(head(False, False), (0.002, 0.035, 0.614))
    b.loft(
        [(0, 0, -0.183, 0.159), (0.015, 0.003, 0.138, 0.237), (-0.004, 0, 0.379, 0.22)],
        PAT,
        8,
    )
    for s in (-1, 1):
        b.line(
            [(0.159 * s, 0, 0.371), (0.36 * s, 0.127, 0.21), (0.39 * s, 0.179, 0.319)],
            0.066,
            PAT,
            6,
        )
        b.loft(
            [
                (0.106 * s, 0, -0.046, 0.129),
                (0.177 * s, 0.117, -0.293, 0.086),
                (0.217 * s, 0.017, -0.511, 0.046),
            ],
            PAT,
            6,
        )
    relief(
        c,
        b,
        x,
        h,
        z,
        lean=0.154,
        depth=min(0.42, h * 0.184),
        back=min(0.344, h * 0.193),
    )


def crowd(
    c,
    x,
    h,
    index,
    *,
    kneel=False,
    angel=False,
    royal=False,
    z=0.052,
    lean=0,
    bearing=0,
    depth=0.638,
):
    s = 1 if x <= 0 else -1
    gestures = [
        ((-0.43, 0.31, 2.19), (0.95, 0.267, 2.976)),
        ((-0.33, 0.413, 2.438), (0.85, 0.378, 2.184)),
        ((-0.715, 0.348, 3.669), (0.491, 0.391, 2.413)),
        ((-0.158, 0.321, 2.632), (0.06, 0.497, 2.626)),
        ((-0.397, 0.42, 2.64), (1.024, 0.213, 3.46)),
        ((-0.943, 0.42, 2.31), (0.951, 0.21, 2.31)),
        ((-0.86, 0.26, 3.203), (0.718, 0.236, 3.377)),
        ((-0.24, 0.449, 2.183), (0.743, 0.37, 1.919)),
    ]
    left, right = gestures[index % 8]
    a = figure(
        left,
        right,
        kneel=kneel,
        beard=not angel and index % 3 > 0,
        angel=angel,
        royal=royal,
        yaw=-0.48 + 0.20 * sin(index * 3.93),
        nod=-0.29 if kneel else 0.14,
    )
    relief(
        c,
        a,
        x,
        h,
        z,
        width=s * (1.12 + 0.05 * cos(index * 2)),
        lean=lean * s,
        turn=bearing,
        depth=depth,
    )


def front_scene(j):
    c = Cast()
    if j == 0:
        mother = figure(
            (-0.314, 0.44, 2.416),
            (0.322, 0.458, 2.342),
            kneel=True,
            beard=False,
            nod=-0.28,
        )
        mother.loft(
            [
                (0, -0.242, 1.71, 0.442, 0.222),
                (0, -0.209, 2.337, 0.321, 0.2),
                (0.011, -0.11, 2.826, 0.253, 0.22),
                (0.015, -0.029, 3.072, 0.152, 0.172),
            ],
            PAT,
            11,
        )
        relief(c, mother, 0, 4.96, width=1.09)
        infant(c, -0.203, 1.41, 2.42)
        crowd(c, 1.72, 3.02, 1, bearing=0.426)
        crowd(c, -2, 4.408, 3, kneel=True, royal=True, lean=-0.179)
        crowd(c, 3.36, 4.13, 7, kneel=True, royal=True, lean=-0.107)
        crowd(c, -4.32, 4.17, 0, royal=True, lean=-0.104)
        for i, x in enumerate(
            (-5.973, -7.76, -9.039, -11.08, 5.63, 7.355, 9.21, 11.02)
        ):
            crowd(
                c,
                x,
                (15.77 - abs(x)) * 0.351,
                i + 1,
                kneel=i % 4 != 0,
                lean=-0.14 if i % 2 else -0.345,
            )
        for x, z in [(-1.471, 2.438), (2.561, 2.558), (-5.38, 1.735)]:
            # Offerings on trays in the hands of the Magi
            c.loft(
                [
                    (x, 0.35, z - 0.255, 0.25, 0.355),
                    (x, 0.42, z - 0.13, 0.32, 0.227),
                    (x, 0.43, z + 0.146, 0.294, 0.206),
                    (x, 0.435, z + 0.216, 0.336, 0.231),
                ],
                PAT,
                12,
                vertical=True,
            )
            c.boss(x, 0.437, z + 0.326, 0.072, 0.054, 0.081, EDGE, 8)
            for sign in (-1, 1):
                c.line(
                    [
                        (x + 0.222 * sign, 0.44, z - 0.12),
                        (x + 0.271 * sign, 0.626, z + 0.029),
                        (x + 0.22 * sign, 0.63, z + 0.136),
                    ],
                    0.033,
                    EDGE,
                    6,
                )
            relief_box(c, x, 0.443, z + 0.223, 0.675, 0.459, 0.09, EDGE)
    elif j == 1:
        saint = figure((-0.937, 0.27, 2.962), (0.689, 0.256, 2.51), yaw=0.478)
        cruciform(saint, 0.731, 0.259, 2.657, 1.014)
        relief(c, saint, 0.427, 5.26, width=1.056)
        crowd(c, -1.69, 5.08, 3, royal=True, lean=-0.069)
        crowd(c, -3.305, 4.1, 1, lean=0.076)
        for s in (-1, 1):
            for i, x in enumerate(
                (2.02, 3.592, 5.137, 6.506, 7.923, 9.394, 10.802, 12.12)
            ):
                if s < 0 and i < 2:
                    continue
                crowd(
                    c,
                    x * s,
                    (15.709 - x) * 0.36,
                    i + 2,
                    kneel=i > 3,
                    lean=-0.367 if i > 5 else -0.073,
                    depth=0.421 if i % 2 else 0.624,
                )
                if i in (0, 3, 4):
                    c.line(
                        [
                            (x * s + 0.551, 0.247, 0.067),
                            (x * s + 0.711, 0.22, (15.48 - x) * 0.363),
                        ],
                        0.047,
                        EDGE,
                    )
        # Montferrand carries the model, at the observer's left.
        relief_box(c, -10.07, 0.454, 0.993, 1.094, 0.461, 0.611)
        relief_box(c, -10.07, 0.49, 1.329, 1.203, 0.483, 0.139, EDGE)
        c.loft(
            [
                (-10.07, 0.484, z, r)
                for z, r in [
                    (1.37, 0.237),
                    (1.636, 0.237),
                    (1.771, 0.156),
                    (1.835, 0.042),
                ]
            ],
            EDGE,
            10,
        )
    elif j == 2:
        relief_box(c, 0, 0.15, 0.447, 3.7, 0.333, 0.75)
        relief_box(c, 0, 0.221, 0.866, 3.934, 0.487, 0.183, EDGE)
        b = figure((-1.056, 0.266, 3.334), (0.973, 0.357, 3.557), nod=0.137, yaw=0.211)
        relief(c, b, 0, 4.967, z=0.847, width=0.885, depth=0.851)
        crowd(c, -2.899, 4.093, 3, kneel=True, angel=True, lean=-0.101)
        crowd(c, 2.97, 4.59, 4, angel=True, lean=0.056)
        for side in (-1, 1):
            for i, x in enumerate((5.541, 7.824, 10.14, 12.855)):
                crowd(
                    c,
                    side * x,
                    (15.64 - x) * 0.367,
                    (i + 2 if side < 0 else i + 5),
                    kneel=i > 0,
                    lean=-0.167 * i,
                    bearing=-0.32 if i == 1 else 0,
                )
    else:
        relief(c, horse(), 1.1, 4.43, z=0.062, width=1.1, depth=0.665)
        # Valens raises his arm over the horse.
        crowd(c, 0.437, 3.471, 4, kneel=True, royal=True, z=1.906, depth=0.792)
        crowd(c, -2.979, 4.842, 0, lean=-0.043)
        for s in (-1, 1):
            for i, x in enumerate((3.79, 5.639, 7.377, 9.788, 12.461)):
                if s < 0 and i == 0:
                    continue
                crowd(
                    c,
                    s * x,
                    (15.698 - x) * 0.36,
                    i + 2 if s > 0 else i,
                    kneel=i > 2,
                    lean=-0.09 * (1 + i),
                    depth=0.609 if i % 2 == 0 else 0.483,
                )
                if s > 0 and i < 3:
                    c.line(
                        [
                            (x + 0.577, 0.137, 0.157),
                            (x - 0.201, 0.173, (15.39 - x) * 0.36),
                        ],
                        0.052,
                        EDGE,
                    )
    # Continuous low cast ground, rocky margins and trailing cloaks.
    for s in (-1, 1):
        c.loft(
            [
                (s * x, 0.126, z, w, d)
                for x, z, w, d in [
                    (0, 0.106, 0.091, 0.143),
                    (7, 0.112, 0.099, 0.156),
                    (10.45, 0.177, 0.153, 0.279),
                    (12.439, 0.342, 0.308, 0.304),
                    (13.976, 0.261, 0.242, 0.292),
                    (15.02, 0.198, 0.16, 0.181),
                    (16.146, 0.089, 0.056, 0.134),
                ]
            ],
            PAT,
            9,
        )
        for i in range(3):
            c.loft(
                [
                    (s * x, 0.145 + i * 0.037, z * (1 - 0.18 * i), r)
                    for x, z, r in [
                        (10.974, 0.24, 0.14),
                        (11.908, 0.68, 0.279),
                        (13.02, 0.517, 0.181),
                        (14.613, 0.341, 0.061),
                        (15.277, 0.174, 0.022),
                    ]
                ],
                PAT,
                6,
            )
    return c


def lunette(north):
    c = Cast()
    if north:
        cruciform(c, 0, 0.136, 3.012, 4.582)
        body = figure(
            (-0.965, 0.246, 3.182), (0.965, 0.246, 3.182), nod=-0.441, yaw=0.197
        )
        relief(c, body, 0, 3.419, 1.108, width=1.42, depth=0.595)
        for side in (-1, 1):
            for i, x in enumerate((1.283, 2.528, 3.591, 4.73)):
                crowd(
                    c,
                    x * side,
                    (3.891, 3.44, 2.891, 1.866)[i],
                    i + int(side > 0),
                    kneel=i > 0,
                    lean=-0.08 * i,
                    depth=0.393,
                )
            b = figure(
                (-0.916, 0.23, 3.214), (0.897, 0.255, 3.265), beard=False, nod=-0.306
            )
            relief(c, b, side * 3.272, 2.535, 1.562, width=0.85, depth=0.258)
            for x in (-0.68, 0.68):
                c.line(
                    [(side * 3.274, 0.019, 1.49), (side * 3.283 + x, 0.064, 3.872)],
                    0.044,
                    EDGE,
                    6,
                )
    else:
        crowd(c, -0.83, 3.686, 3, kneel=True, depth=0.584)
        infant(c, -0.337, 1.286, 1.342)
        crowd(c, 1.153, 3.938, 7, lean=-0.096, depth=0.548)
        for s in (-1, 1):
            for i, x in enumerate((2.35, 3.645, 4.846)):
                crowd(
                    c,
                    s * x,
                    3.48 - 0.778 * i,
                    i + 1,
                    kneel=i > 0,
                    lean=-0.122 * i,
                    depth=0.401,
                )
        crowd(c, 0.039, 2.06, 5, angel=True, z=3.401, depth=0.387)
    return c


def wall_niche(scene):
    c = Cast()
    if scene == "Cross":
        b = Cast()
        cruciform(b, 0, 0, 0, 3.02)
        c.stamp(b, (-0.22, 0.213, 1.458), tilt=0.679)
        crowd(c, -0.37, 2.053, 7, lean=-0.355, kneel=True, depth=0.568)
    elif scene == "Entombment":
        b = figure((-0.773, 0.21, 1.877), (0.43, 0.076, 1.881), nod=-0.347)
        relief(c, b, 0.44, 1.367, 0.488, width=1.041, lean=1.379, depth=0.514)
    elif scene == "Shepherds":
        crowd(c, 0, 2.543, 6, angel=True, z=0.377, depth=0.478)
    else:
        crowd(c, 0.081, 2.619, 1, kneel=True, depth=0.46)
        infant(c, -0.206, 0.771, 1.087)
    for s in (-1, 1):
        for i, x in enumerate((1.19, 2.18, 3.17, 3.918)):
            n = i + ("Cross", "Entombment", "Shepherds", "Soldiers").index(scene)
            crowd(
                c,
                s * x,
                2.901 - 0.228 * (n % 4),
                n,
                kneel=(n + s) % 3 == 0,
                lean=-0.139 if x < 3 else 0,
                bearing=0.541,
                depth=0.227 if i % 2 else 0.369,
            )
    # Arc length maps to the inner face of the half-cylinder.
    r = 2.84
    c.verts = [
        ((r - y) * sin(0.886 * x / r), -(r - y) * cos(0.886 * x / r), z)
        for x, y, z in c.verts
    ]
    return c


def kneeling_pair():
    c = Cast()
    cruciform(c, 0, 0.109, 0.642, 0.861)
    for s in (-1, 1):
        a = figure(
            (-0.719, 0.391, 2.355),
            (-0.302, 0.479, 2.275),
            angel=True,
            kneel=True,
            yaw=0.66,
            nod=-0.579,
            beard=False,
        )
        relief(
            c, a, s * 0.619, 1.419, width=s * 0.71, turn=0.998, depth=0.206, back=-0.025
        )
    return c


def upper_panel(j, side):
    c = Cast()
    # Three half-length figures inside each upper field.
    for i in (-1, 1, 0):
        k = abs(i)
        b = Cast()
        b.stamp(
            head((i + j) % 3 != 0, False),
            (0.015, 0.083, 1.143),
            turn=i * 0.47,
            pitch=-0.139 if i else 0.128,
        )
        b.loft(
            [
                (0, 0, 0.019, 0.376, 0.263),
                (0, 0, 0.218, 0.348, 0.263),
                (0, 0, 0.581, 0.429, 0.299),
                (0, 0, 0.704, 0.484, 0.248),
                (0, 0.021, 0.798, 0.298, 0.169),
                (0, 0.038, 0.902, 0.131, 0.121),
                (0, 0.053, 1.081, 0.143, 0.121),
            ],
            PAT,
            12,
        )
        for s in (-1, 1):
            arm(
                b,
                s,
                (s * 0.36, 0.012, 0.663),
                (s * 0.38, 0.346, 0.161 + 0.166 * (1 + (j + i + s * side) % 5)),
                False,
                0.079,
            )
        for n in range(3):
            b.loft(
                [
                    (-0.421, 0.021, 0.21 - 0.049 * n, 0.053),
                    (-0.225, 0.22, 0.266 - 0.09 * n, 0.127),
                    (0.256, 0.237, 0.549 - 0.134 * n, 0.111),
                    (0.397, 0.032, 0.745 - 0.147 * n, 0.091),
                ],
                PAT,
                6,
            )
        relief(
            c,
            b,
            0.638 * i,
            1.289 - 0.19 * k,
            width=0.678,
            lean=0.126 * i,
            depth=0.259 - 0.095 * k,
            back=-0.017,
        )
    return c


def transom(j):
    c = Cast()
    if j == 2:
        relief(c, horse(), -0.318, 1.222, 0.053, width=-1.118, depth=0.212)
        crowd(c, -0.62, 1.2, 0, kneel=True, depth=0.278, z=0.691)
    elif j == 1:
        crowd(c, 0, 1.801, 4, depth=0.258)
    else:
        crowd(c, -0.25, 1.579, 3, kneel=True, depth=0.272)
        infant(c, -0.318, 0.554, 0.508)
    for s in (-1, 1):
        for i, x in enumerate((0.717, 1.414, 2.038)):
            crowd(
                c,
                x * s,
                1.464 + 0.131 * ((i + j) % 3),
                i + j + (1 if s > 0 else 0),
                kneel=i == 0,
                lean=-0.096,
                bearing=0.419,
                depth=0.158 + 0.046 * (i % 2),
            )
    return c


def wall_angel(book):
    b = figure(
        (-0.617, 0.317, 2.38),
        (0.407, 0.404, 2.223),
        angel=True,
        detail=True,
        beard=False,
        nod=-0.122,
    )
    if book:
        gospel(b, 0.135, 0.459, 2.327)
    else:
        cruciform(b, -0.617, 0.317, 2.611, 0.915)
        for i in range(9):
            x = 0.417 + 0.249 * i / 9
            z = 2.206 + 0.093 * i
            b.line([(x, 0.398, z), (x + 0.061, 0.402, z + 0.19)], 0.024, EDGE, 5)
            b.loft(
                [
                    (x, 0.397, z, 0.026),
                    (x + 0.125, 0.393, z + 0.158, 0.043),
                    (x + 0.238, 0.388, z + 0.241, 0.012),
                ],
                PAT,
                5,
            )
    c = Cast()
    relief(c, b, 0, 4.9, z=0, width=0.756, depth=0.856)
    return c


def drum_angel(station):
    hands = [
        ((-0.264, 0.457, 2.37), (0.252, 0.469, 2.372)),
        ((-0.456, 0.352, 2.714), (0.471, 0.356, 2.712)),
        ((-0.747, 0.288, 3.102), (0.56, 0.327, 2.147)),
        ((-0.341, 0.448, 2.314), (0.149, 0.437, 2.576)),
        ((-0.041, 0.461, 2.653), (0.036, 0.423, 2.762)),
        ((-0.681, 0.354, 2.438), (0.606, 0.366, 2.232)),
    ]
    k = station % 6
    c = figure(
        *hands[k],
        angel=True,
        beard=False,
        nod=0.126 * cos(station),
        yaw=0.219 * sin(station),
    )
    if k == 0:
        c.loft(
            [
                (0, 0.432, z, r)
                for z, r in [
                    (2.191, 0.206),
                    (2.216, 0.107),
                    (2.449, 0.29),
                    (2.497, 0.302),
                ]
            ],
            EDGE,
            11,
        )
    elif k == 1:
        relief_box(c, 0, 0.451, 2.453, 0.873, 0.054, 0.612)
        cruciform(c, 0, 0.483, 2.496, 0.385)
    elif k == 2:
        c.line([(-0.747, 0.288, 0.128), (-0.747, 0.288, 3.283)], 0.042, EDGE, 6)
        cruciform(c, -0.747, 0.288, 3.35, 0.612)
    elif k == 3:
        gospel(c, -0.014, 0.464, 2.397)
    elif k == 5:
        c.loft(
            [
                (-0.681, 0.354, z, r)
                for z, r in [
                    (2.117, 0.089),
                    (2.197, 0.168),
                    (2.443, 0.092),
                    (2.554, 0.057),
                    (2.626, 0.091),
                ]
            ],
            EDGE,
            11,
        )
    return c


def pedestal(model, h, width=1):
    b = Cast()
    lo = min(p[2] for p in model.verts)
    hi = max(p[2] for p in model.verts)
    q = h / (hi - lo)
    b.stamp(model, (0, 0, -lo * q), (width * q, q, q))
    return b


def build():
    models, poses = {}, {}

    def place(name, j, x, y, z, offset=0):
        a = j * pi / 2
        poses.setdefault(name, []).append(
            (
                x * cos(a) - y * sin(a),
                x * sin(a) + y * cos(a),
                z,
                j * 90 + offset,
                1,
                1,
                1,
            )
        )

    for j, (scene, saints) in enumerate(
        (
            ("Magi", ("Andrew", "Matthew", "Philip")),
            ("Theodosius", ("Thomas", "Mark", "Bartholomew")),
            ("Resurrection", ("Peter", "John", "Paul")),
            ("Valens", ("James", "Luke", "Simon")),
        )
    ):
        y = 44 if j % 2 == 0 else 50.55
        models[scene] = front_scene(j)
        place(scene, j, 0, y, 26.2)
        for i, name in enumerate(saints):
            models[name] = pedestal(apostle(name), 3.55 if i == 1 else 4.12)
            place(
                name,
                j,
                18.25 * (i - 1),
                y - (0.323 if i == 1 else 0),
                33.95 if i == 1 else 27.4,
            )

    models["CrossPair"] = kneeling_pair()
    for j, saints in enumerate(
        (("Michael", "Alexander"), ("Peter", "Paul"), ("Nicholas", "Isaac"))
    ):
        y = 25.946 if j % 2 == 0 else 44.246
        title = ("South", "West", "North")[j]
        out = "Portal" + title
        models[out] = transom(j)
        place(out, j, 0, y, 11.2)
        if j != 1:
            name = "Nativity" if j == 0 else "Calvary"
            models[name] = lunette(j == 2)
            place(name, j, 0, 26.30, 14)
            for s, name in zip(
                (-1, 1),
                ("Shepherds", "Soldiers") if j == 0 else ("Cross", "Entombment"),
            ):
                models[name] = wall_niche(name)
                place(name, j, s * 12.6, 26.28, 14)
        for s, name in zip((-1, 1), saints):
            place("CrossPair", j, 1.45 * s, y, 3.12)
            fig = Cast()
            relief(
                fig,
                apostle(name),
                0,
                2.52,
                z=0.092,
                width=0.845 if name == "Michael" else 1.098,
                depth=0.427,
                back=-0.036,
            )
            models["Door" + name] = fig
            place("Door" + name, j, 1.45 * s, y, 4.99)
            models["Panel" + name] = upper_panel(j, s)
            place("Panel" + name, j, 1.45 * s, y, 8.15)

    models["LampAngels"] = lamps()
    models["LampAngels"].verts = [
        (1.418 * x, 1.215 * y, 1.22 * z + max(0, z - 2.85) * 1.454)
        for x, y, z in models["LampAngels"].verts
    ]
    models["AngelPalm"] = wall_angel(False)
    models["AngelBook"] = wall_angel(True)
    for j in range(4):
        for s in (-1, 1):
            place(
                "AngelPalm" if s > 0 else "AngelBook",
                j,
                s * (24.3 if j % 2 else 42.7),
                45.28 if j % 2 else 26.98,
                27.3,
            )
            if j % 2 == 0:
                place("LampAngels", j, s * 42.7, 24.3, 35.9, -45 * s)

    # Six variants at the twenty-four original colonnade stations.
    stations = (2, 0, 0, 4, 2, 2, 3, 2, 1, 4, 2, 3, 1, 5, 5, 4, 3, 2, 2, 1, 0, 4, 1, 2)
    for k in range(6):
        name = "DrumAngel" + str(k + 1)
        models[name] = pedestal(drum_angel(k), 3.10, 0.885)
        poses[name] = []
        for n, index in enumerate(stations):
            if k != index:
                continue
            yaw = 172.5 + 15 * n
            a = radians(yaw)
            poses[name].append((-18.7 * sin(a), 18.7 * cos(a), 63.3, yaw, 1, 1, 1))
    # Bronze panel extents from KGIOP, pp. 13-14. Model masters use the source
    # sculptural grids, instances fit the actual clear openings.
    for name in poses:
        if name.startswith("Panel"):
            scale = (1.45 / 2.15, 1, 1.20 / 1.38)
            z = 8.22
        elif name.startswith("Door"):
            scale = (0.91, 1, 2.88 / 2.81)
            z = 4.86
        elif name == "CrossPair":
            scale = (1.45 / 2.15, 1, 1.20 / 1.51)
            z = 3.17
        elif name.startswith("Portal"):
            scale = (4.5 / 5.35, 1, 1.65 / 1.9)
            z = 11.38
        else:
            continue
        adjusted = []
        for x, y, _, angle, *_old in poses[name]:
            sign = 1 if x * cos(radians(angle)) + y * sin(radians(angle)) > 0 else -1
            delta = 0 if name.startswith("Portal") else -0.28 * sign
            adjusted.append(
                (
                    x + delta * cos(radians(angle)),
                    y + delta * sin(radians(angle)),
                    z,
                    angle,
                    *scale,
                )
            )
        poses[name] = adjusted
    return models, poses
