"""Modelling tools for human and animal reliefs adapted from the IronFelix sculpture workshops."""

from functools import lru_cache
from modules import Wall
from math import cos, sin, pi, hypot, exp
from modules import Batch

PAT = "Patina"
EDGE = "Bronze"
DARK = "Ironwork"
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
