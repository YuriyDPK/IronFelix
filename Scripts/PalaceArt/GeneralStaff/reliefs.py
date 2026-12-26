"""Rossi arch. Original sculptural studies, after the 1896–98 and modern views.

Metres, +Y towards Palace Square. Figures modelled for the right spandrel/pier.
These are interpretations of projected outlines rather than survey geometry.
"""

from math import cos, sin, pi, hypot, exp
from modules import Batch

PAT = "Patina"
EDGE = "Bronze"
DARK = "Ironwork"
STONE = "Relief"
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

    def disc(self, x, y, z, profile, m=PAT, n=24):
        """Turned relief around +Y; profiles run from backing towards viewer."""
        self.skin(
            [
                [
                    (x + r * cos(a), y + depth, z - r * sin(a))
                    for a in (j * TAU / n for j in range(n))
                ]
                for depth, r in profile
            ],
            m,
        )

    def laurel(self, x, y, z, w, h, thickness=0.032, m=PAT, leaves=20):
        def joint(t):
            return x + w * cos(t), y, z + h * sin(t)

        self.line([joint(TAU * i / 28) for i in range(29)], thickness, m, 7)
        for i in range(leaves):
            t = i * TAU / leaves
            for s in (-1, 1):
                a = joint(t)
                q = joint(t + 0.25)
                c = (
                    q[0] + s * thickness * 2.3 * cos(t),
                    y + thickness * 0.6,
                    q[2] + s * thickness * 2.3 * sin(t),
                )
                self.loft(
                    [
                        (*a, thickness * 0.33),
                        (*lerp(a, c, 0.45), thickness * 0.91, thickness * 0.6),
                        (*c, thickness * 0.09),
                    ],
                    m,
                    5,
                )


def face():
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
            else -0.032 * hollow if j == 6 else 0.018 * hollow if j == 7 else 0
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
        32,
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
        12,
        vertical=True,
    )
    for s in (-1, 1):
        c.boss(0.034 * s, 0.194, -0.078, 0.024, 0.018, 0.016, PAT, 8)
        c.boss(0.087 * s, 0.145, 0.01, 0.049, 0.023, 0.026, PAT, 12)
        c.boss(0.085 * s, 0.167, 0.008, 0.012, 0.005, 0.014, DARK, 7)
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


def helmet(plume=True):
    c = Cast()
    c.loft(
        [
            (0, 0, h, r, r * 1.07)
            for h, r in [
                (-0.07, 0.20),
                (-0.041, 0.213),
                (-0.022, 0.214),
                (0, 0.23),
                (0.03, 0.213),
                (0.095, 0.193),
                (0.158, 0.157),
                (0.195, 0.096),
                (0.214, 0.035),
            ]
        ],
        PAT,
        20,
    )
    for y, r, z in [(0, 0.224, -0.024), (0, 0.208, 0.032)]:
        c.loft(
            [(0, y, z - 0.012, r), (0, y, z, r + 0.016), (0, y, z + 0.013, r)], EDGE, 20
        )
    for s in (-1, 1):
        c.loft(
            [
                (s * 0.121, 0.145, -0.191, 0.015, 0.01),
                (s * 0.163, 0.119, -0.135, 0.038, 0.026),
                (s * 0.184, 0.113, -0.083, 0.044, 0.058),
                (s * 0.19, 0.07, -0.018, 0.033, 0.056),
            ],
            PAT,
            10,
        )
        c.boss(0.19 * s, 0.126, -0.039, 0.028, 0.019, 0.027, EDGE, 8)
        c.loft(
            bez(
                (0, 0.229, -0.009, 0.015),
                (0.074 * s, 0.215, 0.012, 0.028),
                (0.14 * s, 0.136, 0.11, 0.015),
                (0.13 * s, 0.047, 0.145, 0.002),
            ),
            EDGE,
            6,
        )
    if plume:
        c.loft(
            [
                (0, 0, 0.19, 0.056, 0.087),
                (0, 0, 0.25, 0.03, 0.098),
                (0, 0, 0.29, 0.04, 0.16),
            ],
            EDGE,
            10,
        )
        for i in range(15):
            t = (i - 7) / 7
            a = t * 1.06
            c.loft(
                bez(
                    (0, t * 0.117, 0.25, 0.014),
                    (0.015 * cos(i), t * 0.17, 0.32, 0.034),
                    (0.011 * sin(i), 0.315 * sin(a), 0.12 + 0.34 * cos(a), 0.042),
                    (0.034 * sin(i * 1.1), 0.34 * sin(a), 0.13 + 0.34 * cos(a), 0.019),
                    6,
                ),
                PAT,
                7,
            )
    return c


def cuirass():
    """Muscle cuirass, shoulder straps, embossed plates and rounded pteryges."""
    c = Cast()

    def modelled_plate(i, t, x, y):
        if y < 0:
            return x, y
        k = abs(x)
        delta = (
            0.047 * exp(-(((k - 0.151) / 0.16) ** 2))
            if i in (12, 13, 14)
            else 0.014 * exp(-(((k - 0.104) / 0.075) ** 2)) if i in (4, 6, 8, 10) else 0
        )
        return x, y + delta - 0.013 * exp(-((k / 0.023) ** 2))

    c.loft(
        [
            (0, 0, z, w, d)
            for z, w, d in [
                (-0.11, 0.34, 0.245),
                (-0.035, 0.371, 0.264),
                (0, 0.35, 0.258),
                (0.13, 0.317, 0.234),
                (0.155, 0.32, 0.239),
                (0.21, 0.332, 0.235),
                (0.25, 0.34, 0.244),
                (0.31, 0.345, 0.233),
                (0.35, 0.352, 0.238),
                (0.41, 0.364, 0.24),
                (0.48, 0.391, 0.261),
                (0.521, 0.412, 0.246),
                (0.55, 0.421, 0.261),
                (0.632, 0.451, 0.269),
                (0.72, 0.462, 0.263),
                (0.805, 0.451, 0.249),
                (0.87, 0.435, 0.232),
                (0.95, 0.28, 0.164),
            ]
        ],
        PAT,
        40,
        modelled_plate,
    )
    for j in range(7):
        a = (j - 3) * 0.199
        c.disc(
            0.345 * sin(a),
            0.261 * cos(a),
            0.383,
            [(0, 0.028), (0.014, 0.034), (0.032, 0.014)],
            EDGE,
            8,
        )
    c.disc(
        0,
        0.248,
        0.085,
        [(0, 0.076), (0.033, 0.081), (0.046, 0.068), (0.055, 0.032)],
        EDGE,
        14,
    )
    for z, w, d in [
        (-0.06, 0.37, 0.269),
        (0.065, 0.345, 0.258),
        (0.385, 0.396, 0.27),
        (0.436, 0.398, 0.27),
    ]:
        c.loft(
            [
                (0, 0, z - 0.02, w - 0.017, d - 0.012),
                (0, 0, z, w, d),
                (0, 0, z + 0.02, w - 0.003, d - 0.004),
            ],
            EDGE,
            22,
        )
    for s in (-1, 1):
        c.loft(
            bez(
                (s * 0.285, -0.13, 0.91, 0.036),
                (s * 0.356, 0.028, 1.052, 0.085),
                (0.338 * s, 0.234, 0.892, 0.088),
                (s * 0.265, 0.243, 0.741, 0.053),
            ),
            EDGE,
            9,
        )
        c.disc(
            s * 0.265,
            0.242,
            0.744,
            [(0, 0.073), (0.023, 0.077), (0.038, 0.05), (0.066, 0.014)],
            PAT,
            12,
        )
        c.loft(
            bez(
                (0, 0.29, -0.13, 0.025),
                (0.135 * s, 0.27, -0.054, 0.052),
                (0.33 * s, 0.166, -0.05, 0.043),
                (0.36 * s, 0.047, 0.03, 0.021),
            ),
            EDGE,
            7,
        )
    for j in range(3):
        q = j * 0.05
        c.line(
            bez(
                (-0.259, 0.126, 0.929 - q),
                (-0.127, 0.316, 0.817 - q),
                (0.127, 0.316, 0.817 - q),
                (0.259, 0.126, 0.929 - q),
            ),
            0.015,
            EDGE,
        )
    c.loft(
        [
            (0, 0, -0.766, 0.419, 0.257),
            (0, 0, -0.45, 0.411, 0.254),
            (0, 0, -0.141, 0.336, 0.211),
            (0, 0, -0.05, 0.314, 0.202),
        ],
        DARK,
        22,
        lambda i, t, x, y: (
            x * (1 + 0.033 * sin(t * 16)),
            y * (1 + 0.043 * sin(t * 16)),
        ),
    )
    for j in range(18):
        t = TAU * j / 18
        for layer in (0, 1):
            h = -0.75 + layer * 0.37 + 0.046 * cos(t * 5 + 0.6)
            tab = Cast()
            tab.loft(
                [
                    (0, 0.337 - layer * 0.019, h - 0.062, 0.016, 0.009),
                    (0, 0.341 - layer * 0.019, h - 0.034, 0.068, 0.025),
                    (0, 0.337 - layer * 0.019, h, 0.077, 0.029),
                    (0, 0.332 - layer * 0.019, h + 0.06, 0.078, 0.024),
                    (0, 0.31, h + 0.21, 0.068, 0.022),
                    (0, 0.241, -0.02, 0.049, 0.016),
                ],
                PAT,
                8,
                vertical=True,
            )
            tab.boss(0, 0.363 - layer * 0.019, h + 0.006, 0.03, 0.012, 0.03, EDGE, 6)
            c.stamp(tab, scale=(1.44, 1, 1), turn=t + 0.096 * layer)
    return c


def spear(length):
    c = Cast()
    c.loft(
        [
            (0, 0, z, r)
            for z, r in [
                (0, 0.022),
                (0.028, 0.039),
                (0.051, 0.031),
                (length - 0.41, 0.03),
                (length - 0.393, 0.054),
                (length - 0.365, 0.053),
                (length - 0.34, 0.034),
            ]
        ],
        EDGE,
        10,
    )
    c.loft(
        [
            (0, 0, length + z, r, d)
            for z, r, d in [
                (-0.36, 0.022, 0.021),
                (-0.303, 0.071, 0.032),
                (-0.269, 0.096, 0.038),
                (-0.19, 0.067, 0.028),
                (-0.028, 0.012, 0.009),
                (0, 0.003, 0.003),
            ]
        ],
        PAT,
        6,
    )
    return c


def scutum(m=PAT):
    """Octagonal Roman shield. Canted facets, turned studs and central boss."""
    c = Cast()
    # Shield raised mouldings follow the clipped corners, shortening at the feet.
    outline = [
        (0.25, 0.95),
        (0.41, 0.69),
        (0.41, -0.66),
        (0.23, -0.93),
        (-0.23, -0.93),
        (-0.41, -0.66),
        (-0.41, 0.69),
        (-0.25, 0.95),
    ]
    c.skin(
        [
            [(x * u, y, z * v) for x, z in outline]
            for y, u, v in [
                (-0.11, 0.98, 0.98),
                (0, 1, 1),
                (0.025, 0.962, 0.975),
                (0.032, 0.88, 0.94),
                (0.006, 0.82, 0.925),
                (0.017, 0.78, 0.9),
                (0.055, 0.54, 0.79),
            ]
        ],
        m,
    )
    for s in (-1, 1):
        for i in range(7):
            c.boss(s * 0.372, 0.028, (i - 3) * 0.199, 0.023, 0.02, 0.023, EDGE, 6)
        for sign in (-1, 1):
            c.loft(
                bez(
                    (0, 0.072, sign * 0.204, 0.025),
                    (0.167 * s, 0.067, sign * 0.22, 0.05),
                    (0.283 * s, 0.073, sign * 0.46, 0.074),
                    (0.21 * s, 0.056, sign * 0.664, 0.006),
                    7,
                ),
                m,
                7,
            )
            c.line(
                [
                    (0, 0.069, sign * 0.218),
                    (0.049 * s, 0.068, sign * 0.435),
                    (0.103 * s, 0.065, sign * 0.422),
                    (0, 0.06, sign * 0.775),
                ],
                0.022,
                EDGE,
                6,
            )
    # Chased rim around the boss, hammered fleurettes, inset arrises.
    for i in range(14):
        a = i * TAU / 14
        c.boss(0.186 * cos(a), 0.128, 0.186 * sin(a), 0.022, 0.013, 0.022, EDGE, 6)
    for s in (-1, 1):
        for sign in (-1, 1):
            c.line(
                [
                    (s * 0.288, 0.042, sign * 0.109),
                    (s * 0.302, 0.059, sign * 0.676),
                    (s * 0.19, 0.052, sign * 0.823),
                    (0.01 * s, 0.063, sign * 0.826),
                ],
                0.014,
                EDGE,
                5,
            )
            c.loft(
                bez(
                    (s * 0.067, 0.077, sign * 0.409, 0.009),
                    (s * 0.154, 0.11, sign * 0.372, 0.028),
                    (s * 0.212, 0.127, sign * 0.414, 0.022),
                    (s * 0.221, 0.065, sign * 0.455, 0.007),
                    5,
                ),
                EDGE,
                5,
            )
    c.disc(
        0,
        0.062,
        0,
        [
            (0, 0.224),
            (0.025, 0.248),
            (0.06, 0.22),
            (0.074, 0.178),
            (0.082, 0.14),
            (0.154, 0.113),
            (0.18, 0.041),
        ],
        EDGE,
        18,
    )
    return c


def guard():
    """Right sentry. The wreath rests on his shield, spear against his cloak."""
    c = Cast()
    c.stamp(cuirass(), (-0.035, 0.424, 2.369), tilt=-0.021, turn=0.082)
    c.loft(
        [
            (-0.05, 0.415, 3.18, 0.208),
            (-0.045, 0.418, 3.32, 0.163),
            (-0.07, 0.43, 3.56, 0.156),
        ],
        PAT,
    )
    head = Cast()
    head.stamp(face())
    head.stamp(helmet(), (0, 0, 0.142))
    c.stamp(head, (-0.072, 0.458, 3.625), turn=0.374, pitch=0.104)
    for s in (-1, 1):
        # Weight on the right foot; knee, tibial ridge, calf and ankle.
        x = 0.26 * s
        y = 0.418 - s * 0.053
        c.loft(
            [
                (x, y, 0.124, 0.086, 0.117),
                (x, y, 0.254, 0.077, 0.081),
                (x - 0.019 * s, y, 0.436, 0.091, 0.111),
                (x - 0.039 * s, y - 0.033, 0.694, 0.138, 0.151),
                (x - 0.053 * s, y - 0.017, 0.774, 0.125, 0.146),
                (x - 0.06 * s, y + 0.04, 0.93, 0.12, 0.136),
                (x - 0.073 * s, y + 0.042, 1.03, 0.139, 0.146),
                (x - 0.072 * s, y + 0.011, 1.137, 0.134, 0.153),
                (x - 0.065 * s, y, 1.389, 0.17, 0.179),
                (x - 0.072 * s, y, 1.72, 0.19, 0.2),
            ],
            PAT,
            14,
        )
        # Patella and the descending edge of the tibia merge into the calf.
        c.loft(
            [
                (x - 0.043 * s, y + 0.051, 0.572, 0.009, 0.011),
                (x - 0.054 * s, y + 0.103, 0.79, 0.052, 0.039),
                (x - 0.059 * s, y + 0.126, 0.93, 0.079, 0.041),
                (x - 0.063 * s, y + 0.132, 1.011, 0.092, 0.051),
                (x - 0.07 * s, y + 0.11, 1.102, 0.089, 0.056),
                (x - 0.07 * s, y + 0.085, 1.193, 0.064, 0.04),
            ],
            PAT,
            11,
            vertical=True,
        )
        foot = Cast()
        foot.loft(
            [
                (0, 0.115, 0.008, 0.111, 0.251),
                (0, 0.12, 0.037, 0.119, 0.265),
                (0, 0.12, 0.087, 0.119, 0.259),
                (0, 0.058, 0.129, 0.11, 0.203),
                (0, 0.018, 0.194, 0.084, 0.109),
            ],
            PAT,
            15,
            vertical=True,
        )
        foot.loft(
            [
                (0, 0.119, 0.0, 0.118, 0.254),
                (0, 0.119, 0.03, 0.123, 0.27),
                (0, 0.119, 0.05, 0.118, 0.266),
            ],
            EDGE,
            14,
        )
        for i in range(3):
            foot.loft(
                [
                    (0, 0, h + i * 0.12, r, d)
                    for h, r, d in [
                        (0.209, 0.088, 0.106),
                        (0.231, 0.094, 0.116),
                        (0.248, 0.085, 0.104),
                    ]
                ],
                EDGE,
                12,
            )
        for sign in (-1, 1):
            foot.line(
                bez(
                    (sign * 0.115, 0.24, 0.059),
                    (sign * 0.121, 0.194, 0.135),
                    (sign * 0.04, 0.107, 0.253),
                    (-sign * 0.08, 0.084, 0.344),
                ),
                0.018,
                EDGE,
            )
        c.stamp(foot, (x, y, 0), turn=-0.35 * s + 0.15)
        for i in range(6):
            a = pi * (i + 0.33) / 6
            c.loft(
                [
                    (
                        s * (0.449 + 0.158 * cos(a)) - 0.032,
                        0.41 + 0.173 * sin(a),
                        2.899,
                        0.027,
                        0.02,
                    ),
                    (
                        s * (0.447 + 0.153 * cos(a)) - 0.032,
                        0.41 + 0.176 * sin(a),
                        2.954,
                        0.05,
                        0.044,
                    ),
                    (
                        s * (0.412 + 0.137 * cos(a)) - 0.032,
                        0.41 + 0.145 * sin(a),
                        3.149,
                        0.058,
                        0.052,
                    ),
                    (
                        s * (0.369 + 0.121 * cos(a)) - 0.032,
                        0.41 + 0.098 * sin(a),
                        3.254,
                        0.054,
                        0.041,
                    ),
                ],
                PAT,
                8,
            )
    # Contrasting arm gestures and articulated grips.
    c.loft(
        [
            (-0.45, 0.435, 3.191, 0.185),
            (-0.516, 0.429, 2.967, 0.151),
            (-0.534, 0.46, 2.79, 0.138),
            (-0.558, 0.53, 2.58, 0.11),
            (-0.636, 0.566, 2.499, 0.126),
            (-0.758, 0.714, 2.276, 0.088),
            (-0.829, 0.751, 2.175, 0.07),
        ],
        PAT,
        14,
    )
    c.loft(
        [
            (0.41, 0.403, 3.167, 0.184),
            (0.524, 0.431, 2.978, 0.143),
            (0.57, 0.51, 2.867, 0.121),
            (0.621, 0.622, 2.795, 0.104),
            (0.652, 0.728, 2.855, 0.128),
            (0.673, 0.779, 3.044, 0.106),
            (0.676, 0.787, 3.228, 0.075),
        ],
        PAT,
        14,
    )
    for s, x, y, z in [(-1, -0.815, 0.784, 2.135), (1, 0.666, 0.806, 3.277)]:
        c.boss(x, y, z, 0.105, 0.093, 0.132, PAT, 12)
        for j in range(4):
            k = z - 0.067 + j * 0.047
            c.loft(
                [
                    (x + s * 0.05, y + 0.015, k, 0.024),
                    (x + s * 0.045, y + 0.088, k, 0.026),
                    (x - s * 0.01, y + 0.114, k, 0.027),
                    (x - s * 0.069, y + 0.084, k - 0.012, 0.019),
                    (x - s * 0.078, y + 0.04, k - 0.025, 0.014),
                ],
                PAT,
                7,
            )
        c.loft(
            [
                (x - 0.064 * s, y + 0.02, z + 0.07, 0.04),
                (x - 0.087 * s, y + 0.04, z + 0.121, 0.035),
                (x - 0.028 * s, y + 0.097, z + 0.079, 0.028),
            ],
            PAT,
            8,
        )
    c.stamp(spear(4.5), (0.594, 0.876, 0), tilt=-0.022)
    c.stamp(
        scutum(),
        (-0.69, 0.596, 1.048),
        scale=(0.901, 0.84, 1.05),
        tilt=0.146,
        turn=0.18,
    )
    c.laurel(-0.85, 0.827, 1.853, 0.246, 0.235, 0.026, EDGE, 16)

    def folds(i, t, x, y):
        a = 1 + 0.095 * sin(t * 13 + i * 0.67) + 0.046 * sin(8 * t + i)
        return x * a, y * a

    c.loft(
        [
            (x, y, z, w, d)
            for x, y, z, w, d in [
                (-0.03, 0.237, 3.254, 0.442, 0.152),
                (0.178, 0.204, 3.112, 0.485, 0.207),
                (0.143, 0.168, 2.69, 0.55, 0.189),
                (0.04, 0.154, 2.252, 0.564, 0.174),
                (-0.064, 0.152, 1.917, 0.492, 0.164),
                (-0.174, 0.167, 1.427, 0.342, 0.191),
                (-0.365, 0.179, 0.637, 0.213, 0.162),
            ]
        ],
        PAT,
        52,
        folds,
    )
    # Himation gathered over the shoulder and trailing behind the spear.
    for j in range(5):
        d = j * 0.047
        c.loft(
            bez(
                (0.304 + d, 0.21, 3.211, 0.045),
                (0.388 + d, 0.372, 3.56, 0.07),
                (0.459 + d, 0.81, 3.19, 0.078),
                (0.411 + d, 0.632, 2.904 - d, 0.041),
            ),
            PAT,
            9,
        )
    return c


def _wing():
    c = Cast()
    c.loft(
        bez(
            (7.076, 0.105, 8.008, 0.144, 0.082),
            (7.188, 0.126, 9.418, 0.336, 0.13),
            (8.02, 0.121, 8.802, 0.371, 0.097),
            (9.267, 0.093, 8.31, 0.063, 0.071),
            12,
        ),
        PAT,
        14,
    )
    # Layered primaries. Each lanceolate feather has a raised midrib.
    for layer, count in enumerate((7, 6, 6)):
        for i in range(count):
            u = i / (count - 1)
            x = 7.112 + 0.406 * layer
            y = 0.082 + 0.076 * (2 - layer)
            a = (x + 0.325 * u, y, 8.308 + 0.296 * u, 0.066, 0.059)
            end = (
                7.916 + 1.431 * u - 0.531 * (2 - layer),
                y + 0.046,
                7.408 + 0.917 * u + 0.47 * (2 - layer),
                0.02,
                0.018,
            )
            # Secondary coverts are much shorter than the flight feathers.
            if layer == 0:
                a = (7.113 + 0.15 * u, 0.306, 8.116 + 0.424 * u, 0.054, 0.04)
                end = (7.467 + 0.838 * u, 0.29, 7.729 + 0.811 * u, 0.023, 0.029)
            elif layer == 1:
                a = (7.183 + 0.29 * u, 0.221, 8.199 + 0.391 * u, 0.058, 0.043)
                end = (7.577 + 1.278 * u, 0.227, 7.505 + 0.879 * u, 0.024, 0.021)
            else:
                a = (7.256 + 0.395 * u, 0.119, 8.081 + 0.48 * u, 0.058, 0.047)
            b = (a[0] + 0.117, y + 0.099, a[2] + 0.057, 0.128, 0.07)
            d = (end[0] - 0.195, y + 0.068, end[2] - 0.091, 0.131, 0.071)
            feather = bez(a, b, d, end, 8)
            c.loft(feather, PAT, 10)
            c.loft(
                [(x, y + depth * 0.92, z, r * 0.105) for x, y, z, r, depth in feather],
                EDGE,
                5,
            )
    # Scalloped overlapping coverts at the shoulder of the wing.
    for j in range(3):
        for i in range(7):
            u = i / 6
            x = 7.188 + 1.153 * u + 0.12 * j
            z = 8.518 + 0.388 * sin(pi * (0.19 + u * 0.802)) - 0.184 * j
            y = 0.231 + 0.028 * j
            c.loft(
                bez(
                    (x - 0.075, y - 0.055, z + 0.075, 0.065, 0.037),
                    (x + 0.041, y + 0.038, z + 0.16, 0.173, 0.086),
                    (x + 0.146, y + 0.09, z - 0.122, 0.138, 0.093),
                    (x + 0.281, y + 0.056, z - 0.151, 0.033, 0.036),
                    6,
                ),
                PAT,
                8,
            )
    # Foreshortened fan behind the head, tapering into the nape.
    c.loft(
        bez(
            (7.236, 0.051, 8.096, 0.125, 0.11),
            (7.36, 0.097, 8.811, 0.286, 0.147),
            (6.587, 0.061, 9.089, 0.254, 0.117),
            (6.358, 0.124, 8.683, 0.103, 0.111),
        ),
        PAT,
        14,
    )
    # Inner wing curves behind the head.
    for i in range(6):
        u = i / 5
        c.loft(
            bez(
                (7.14, 0.092, 8.115, 0.113, 0.088),
                (7.24, 0.119, 8.752, 0.155, 0.118),
                (6.031 + u * 0.48, 0.183, 9.244, 0.116, 0.085),
                (6.684 + u * 0.261, 0.25, 8.474 + 0.123 * u, 0.019, 0.023),
            ),
            PAT,
            9,
        )
    return c


def glory():
    """Right winged Glory, based on the 2003 elevation, seen from Palace Square."""
    c = _wing()
    c.boss(8.55, 0.251, 5.567, 0.341, 0.31, 0.343, PAT, 24)

    def folds(i, t, x, y):
        wave = (
            1
            + 0.101 * sin(11 * t + 0.65 * i)
            + 0.047 * cos(15 * t + i)
            + 0.034 * sin(t * 21 - i * 0.22)
        )
        return x * wave, y * wave

    # Swept mantle behind the torso and free foot.
    c.loft(
        bez(
            (7.34, 0.138, 7.383, 0.374, 0.156),
            (7.695, 0.104, 6.818, 0.64, 0.164),
            (8.432, 0.139, 7.502, 0.559, 0.133),
            (8.968, 0.153, 6.779, 0.045, 0.079),
            13,
        ),
        PAT,
        56,
        folds,
    )
    for i in range(5):
        h = i * 0.109
        c.loft(
            bez(
                (7.304, 0.291, 7.487 - h, 0.024),
                (8.112, 0.3, 6.957 - h, 0.081),
                (8.43, 0.271, 7.759 - h, 0.083),
                (8.818, 0.273, 7.232 - h, 0.038),
            ),
            PAT,
            8,
        )
    # A narrow scarf curls back into the arch below the raised arm.
    for i in range(4):
        x = i * 0.071
        a = bez(
            (6.737 + x, 0.182, 8.074, 0.042),
            (6.242 + x, 0.225, 7.397, 0.088),
            (7.242 + x, 0.183, 7.019, 0.084),
            (7.053 + x, 0.188, 6.749, 0.051),
            9,
        )
        b = bez(
            a[-1],
            (6.867 + x, 0.171, 6.217, 0.063),
            (7.472 + x, 0.207, 6.415, 0.073),
            (7.684 + x, 0.221, 6.633, 0.019),
            9,
        )
        c.loft(a + b[1:], PAT, 8)
    # Broad, folded hem pulled by the free hand.
    for j in range(3):
        q = j * 0.031
        c.loft(
            bez(
                (8.027, 0.61, 7.004 + q, 0.031),
                (8.291, 0.406, 6.879 + q, 0.054),
                (8.662, 0.422, 7.402 + q, 0.034),
                (8.749, 0.31, 7.229 + q, 0.016),
            ),
            PAT,
            6,
        )
    # Legs cross under flying chiton. Point of the sandal rests on the orb.
    c.loft(
        [
            (7.44, 0.32, 7.167, 0.203, 0.184),
            (7.6, 0.422, 6.916, 0.233, 0.195),
            (7.736, 0.483, 6.781, 0.169, 0.153),
            (7.888, 0.52, 6.67, 0.139, 0.145),
            (8.074, 0.5, 6.454, 0.179, 0.147),
            (8.257, 0.489, 6.327, 0.147, 0.117),
            (8.484, 0.449, 6.087, 0.079, 0.081),
            (8.57, 0.438, 6.025, 0.091, 0.083),
            (8.595, 0.416, 5.991, 0.084, 0.085),
            (8.566, 0.392, 5.934, 0.069, 0.086),
            (8.51, 0.381, 5.883, 0.078, 0.099),
            (8.424, 0.371, 5.841, 0.053, 0.085),
            (8.381, 0.364, 5.818, 0.017, 0.041),
        ],
        PAT,
        14,
    )
    for i in range(4):
        c.loft(
            [
                (8.417 + i * 0.019, 0.441 - i * 0.029, 5.878, 0.02),
                (8.391 + i * 0.011, 0.412 - i * 0.025, 5.828, 0.018),
                (8.375 + i * 0.009, 0.4 - i * 0.023, 5.782, 0.012),
            ],
            PAT,
            6,
        )
    c.loft(
        [
            (7.72, 0.17, 6.901, 0.183),
            (8.393, 0.185, 6.673, 0.164),
            (8.539, 0.213, 6.748, 0.138),
            (8.808, 0.229, 6.901, 0.096),
            (8.93, 0.246, 6.74, 0.083),
            (8.989, 0.24, 6.556, 0.029),
        ],
        PAT,
        12,
    )
    c.loft(
        [
            (6.943, 0.32, 8.195, 0.132, 0.155),
            (7.02, 0.346, 8.062, 0.273, 0.173),
            (7.089, 0.358, 7.912, 0.357, 0.236),
            (7.151, 0.36, 7.75, 0.303, 0.214),
            (7.281, 0.331, 7.501, 0.211, 0.157),
            (7.397, 0.329, 7.292, 0.333, 0.223),
            (7.487, 0.342, 7.126, 0.367, 0.238),
            (7.592, 0.341, 6.941, 0.334, 0.208),
            (7.676, 0.329, 6.695, 0.364, 0.179),
            (7.857, 0.303, 6.408, 0.291, 0.157),
            (8.094, 0.235, 5.957, 0.239, 0.133),
        ],
        PAT,
        44,
        folds,
    )
    # Crisp rolled lips on fabric crossing the raised knee.
    for i in range(6):
        k = 0.083 * i
        c.loft(
            bez(
                (7.264 + k, 0.513, 7.191 + 0.094 * sin(i), 0.03),
                (7.654 + k, 0.636, 7.034, 0.069),
                (7.235 + k, 0.519, 6.454, 0.081),
                (8.149 + k * 0.29, 0.424, 5.922 + 0.148 * sin(i * 0.88), 0.035),
            ),
            PAT,
            8,
        )
    for i in range(5):
        k = 0.104 * i
        c.loft(
            bez(
                (6.75 + 0.239 * k, 0.47, 8.032 - k, 0.021),
                (7.007, 0.662, 7.682 - k, 0.066),
                (7.246, 0.61, 7.722 - k, 0.045),
                (7.383 + 0.32 * k, 0.438, 7.883 - k, 0.02),
            ),
            PAT,
            9,
        )
    c.loft(
        [
            (6.965, 0.381, 8.015, 0.145),
            (6.91, 0.413, 8.222, 0.12),
            (6.835, 0.407, 8.28, 0.116),
        ],
        PAT,
        11,
    )
    # Outstretched arm, fingers and laurel wreath.
    c.loft(
        [
            (6.956, 0.356, 7.984, 0.151),
            (6.743, 0.371, 7.971, 0.144),
            (6.571, 0.368, 8.052, 0.133),
            (6.405, 0.379, 8.123, 0.103),
            (6.294, 0.381, 8.231, 0.112),
            (6.106, 0.394, 8.281, 0.089),
            (5.996, 0.409, 8.304, 0.071),
            (5.926, 0.442, 8.276, 0.091),
            (5.858, 0.456, 8.243, 0.062),
        ],
        PAT,
        14,
    )
    c.laurel(5.695, 0.411, 8.197, 0.242, 0.128, 0.031, EDGE, 16)
    for i in range(4):
        k = 0.034 * i
        c.loft(
            bez(
                (5.947 - k, 0.496, 8.286, 0.021),
                (5.915 - k, 0.539, 8.238, 0.023),
                (5.945 - k, 0.452, 8.184, 0.02),
                (5.973 - k, 0.416, 8.203, 0.012),
                5,
            ),
            PAT,
            6,
        )
    c.loft(
        [
            (7.25, 0.408, 7.931, 0.148),
            (7.414, 0.435, 7.794, 0.145),
            (7.538, 0.449, 7.607, 0.121),
            (7.615, 0.489, 7.457, 0.093),
            (7.756, 0.577, 7.354, 0.12),
            (7.924, 0.606, 7.214, 0.073),
            (8.054, 0.592, 7.093, 0.082),
            (8.099, 0.58, 7.026, 0.061),
        ],
        PAT,
        13,
    )
    for i in range(4):
        d = i * 0.039
        c.loft(
            [
                (8.011 + d, 0.598, 7.117, 0.022),
                (8.043 + d, 0.623, 7.026, 0.027),
                (8.078 + d, 0.579, 6.956, 0.016),
            ],
            PAT,
            6,
        )
    head = face()
    head.boss(0.018, -0.077, 0.091, 0.203, 0.202, 0.193, PAT, 16)
    # Fillet, rolls of hair and high knot.
    for i in range(17):
        t = i * TAU / 17
        head.loft(
            bez(
                (0.034 * cos(t), -0.058 + 0.029 * sin(t), 0.27, 0.031),
                (0.221 * cos(t - 0.34), -0.035 + 0.224 * sin(t - 0.34), 0.223, 0.049),
                (0.209 * cos(t), -0.041 + 0.23 * sin(t), 0.122, 0.048),
                (
                    0.189 * cos(t),
                    -0.031 + 0.216 * sin(t),
                    0.041 + 0.071 * sin(t),
                    0.026,
                ),
            ),
            PAT,
            7,
        )
    for i in range(8):
        t = i * TAU / 8
        head.boss(
            0.075 * cos(t), -0.193 + 0.069 * sin(t), 0.217, 0.063, 0.067, 0.071, PAT, 7
        )
    head.loft(
        [
            (0, -0.041, 0.175, 0.203),
            (0, -0.041, 0.194, 0.211),
            (0, -0.041, 0.22, 0.187),
        ],
        EDGE,
        24,
    )
    c.stamp(
        head,
        (6.846, 0.426, 8.314),
        scale=(1.16, 0.977, 1.14),
        tilt=0.211,
        turn=1.008,
        pitch=0.216,
    )
    return c


def _crest():
    """Plumed war helmet on a hollow mount, echoing the pierced crest at the piers."""
    c = helmet(False)
    c.loft(
        [
            (0, -0.045, -0.22, 0.177, 0.167),
            (0, -0.034, -0.087, 0.19, 0.177),
            (0, -0.017, -0.024, 0.176, 0.198),
        ],
        DARK,
        18,
    )
    for j in range(9):
        x = 0.032 * (j - 4)
        c.loft(
            [
                (x, 0.152, 0.014, 0.017),
                (x * 0.872, 0.181, 0.076, 0.022),
                (x * 0.754, 0.139, 0.118, 0.008),
            ],
            EDGE,
            6,
        )
    for i in range(-4, 5):
        a = i * 0.338
        c.loft(
            bez(
                (0.114 * sin(a), -0.007, 0.129 + 0.042 * cos(a), 0.019),
                (0.27 * sin(a), -0.027, 0.12 + 0.213 * cos(a), 0.057),
                (0.27 * sin(a), 0.034, 0.112 + 0.286 * cos(a), 0.065),
                (0.253 * sin(a), 0.061, 0.109 + 0.245 * cos(a), 0.014),
                7,
            ),
            PAT,
            7,
        )
        for j in (-1, 1):
            c.loft(
                bez(
                    (0.114 * sin(a), 0.051, 0.105 + 0.06 * cos(a), 0.012),
                    (0.19 * sin(a + 0.143 * j), 0.063, 0.107 + 0.198 * cos(a), 0.014),
                    (0.306 * sin(a + 0.08 * j), 0.076, 0.125 + 0.311 * cos(a), 0.022),
                    (0.23 * sin(a + 0.111 * j), 0.09, 0.12 + 0.284 * cos(a), 0.007),
                    6,
                ),
                EDGE,
                5,
            )
    return c


def panoply():
    """Armature at pavement level on a separate stone pedestal."""
    c = Cast()
    c.stamp(cuirass(), (0, 0.307, 2.503), scale=(1.34, 0.92, 1.074))
    for s in (-1, 1):
        for j in range(5):
            a = 0.21 + j * 0.448
            c.loft(
                bez(
                    (s * 0.649, 0.168, 1.677, 0.037),
                    (s * 0.76, 0.246, 2.127, 0.099),
                    (s * 1.17, 0.348, 2.407, 0.127),
                    (s * (1.094 + 0.19 * cos(a)), 0.346, 2.28 + 0.57 * sin(a), 0.023),
                ),
                PAT,
                8,
            )
    c.stamp(_crest(), (0, 0.413, 3.892), scale=(1.532, 1.372, 1.457))
    for s in (-1, 1):
        # Paired shields splay outwards at the foot.
        c.stamp(
            scutum(),
            (0.56 * s, 0.684, 0.981),
            scale=(1.174, 1.37, 1.012),
            tilt=s * 0.183,
            turn=-s * 0.195,
        )
        for j in range(2):
            c.stamp(
                spear(2.66 - j * 0.23),
                (0.231 * s, 0.204 + j * 0.109, 1.779),
                tilt=-s * (0.196 + 0.152 * j),
            )
        banner = Cast()
        banner.skin(
            [
                [
                    (x * u, y, z * v)
                    for x, z in [
                        (-0.365, 0.734),
                        (0.365, 0.734),
                        (0.365, -0.734),
                        (-0.365, -0.734),
                    ]
                ]
                for y, u, v in [
                    (-0.114, 0.95, 0.97),
                    (0, 1, 1),
                    (0.047, 0.97, 0.99),
                    (0.074, 0.882, 0.917),
                    (0.026, 0.777, 0.88),
                ]
            ],
            PAT,
        )
        banner.disc(
            0,
            0.019,
            0.166,
            [
                (0, 0.251),
                (0.046, 0.263),
                (0.073, 0.19),
                (0.031, 0.159),
                (0.084, 0.145),
                (0.143, 0.104),
                (0.152, 0.028),
            ],
            EDGE,
            18,
        )
        for side in (-1, 1):
            for i in range(6):
                banner.boss(
                    side * 0.332, 0.069, (i - 2.5) * 0.242, 0.023, 0.019, 0.023, EDGE, 6
                )
            banner.loft(
                bez(
                    (0, 0.079, -0.556, 0.009),
                    (side * 0.184, 0.113, -0.444, 0.068),
                    (side * 0.226, 0.118, -0.283, 0.072),
                    (side * 0.235, 0.099, -0.064, 0.014),
                    7,
                ),
                EDGE,
                8,
            )
        c.stamp(
            banner,
            (0.644 * s, 0.61, 3.082),
            scale=(1, 1, 1),
            tilt=-s * 0.254,
            turn=s * 0.193,
        )
        # Ancient sword with knuckle guards, reeded handle and domed pommel.
        sword = Cast()
        sword.loft(
            [
                (0, 0, z, w, d)
                for z, w, d in [
                    (0, 0.019, 0.007),
                    (0.293, 0.102, 0.056),
                    (1.141, 0.135, 0.089),
                    (1.2, 0.15, 0.076),
                    (1.234, 0.053, 0.048),
                    (1.462, 0.063, 0.071),
                    (1.571, 0.084, 0.085),
                    (1.633, 0.04, 0.043),
                ]
            ],
            PAT,
            8,
        )
        for i in range(4):
            sword.loft(
                [(0, 0, 1.241 + 0.064 * i, 0.077), (0, 0, 1.27 + 0.064 * i, 0.072)],
                EDGE,
                9,
            )
        sword.line(
            [
                (-0.215, 0, 1.111),
                (-0.175, 0.04, 1.237),
                (0, 0.047, 1.199),
                (0.175, 0.04, 1.237),
                (0.215, 0, 1.111),
            ],
            0.036,
            EDGE,
            8,
        )
        c.stamp(sword, (0.481 * s, 0.262, 1.34), tilt=-0.522 * s)
    c.laurel(0, 0.576, 2.195, 0.296, 0.238, 0.053, EDGE, 14)
    return c


def plaque():
    """Crested mask on the octagonal shield above each sentry."""
    c = Cast()
    for s in (-1, 1):
        for j in range(3):
            # Crossed weapons, pennons and laurel branches.
            c.stamp(
                spear(2.55),
                (-0.54 * s, 0.07, 0.421),
                scale=(0.75, 0.775, 1.087),
                tilt=-s * (0.407 + j * 0.074),
            )
            flag = Cast()
            flag.loft(
                bez(
                    (0, 0.031, -0.557, 0.046, 0.048),
                    (-0.131 * s, 0.026, -0.217, 0.187, 0.117),
                    (0.164 * s, -0.053, 0.168, 0.184, 0.076),
                    (0, 0, 0.382, 0.036, 0.031),
                    8,
                ),
                PAT,
                16,
                lambda i, t, x, y: (x, y + 0.025 * cos(t * 5 + 0.377 * i)),
            )
            c.stamp(
                flag,
                ((0.528 + 0.127 * j) * s, 0.076, 2.404 + 0.079 * j),
                tilt=-s * (0.432 + 0.116 * j),
            )
            c.stamp(
                flag,
                ((0.423 + 0.107 * j) * s, 0.086, 0.847 + 0.126 * j),
                scale=(0.68, 0.64, 0.741),
                tilt=-s * (2.814 - 0.181 * j),
            )
        for j in range(5):
            c.loft(
                bez(
                    (s * 0.115, 0.179, 0.596, 0.07),
                    (s * 0.396, 0.181, 0.227, 0.074),
                    (s * (0.397 + j * 0.078), 0.138, 0.283 + j * 0.064, 0.069),
                    (s * (0.293 + j * 0.084), 0.202, 0.061 + j * 0.083, 0.021),
                ),
                PAT,
                7,
            )
    c.disc(
        0,
        0.076,
        0.578,
        [(0, 0.274), (0.11, 0.309), (0.133, 0.263), (0.196, 0.14)],
        EDGE,
        16,
    )
    c.stamp(scutum(), (0, 0.284, 1.638), scale=(1.24, 0.767, 1.162))
    c.laurel(0, 0.416, 1.64, 0.372, 0.871, 0.032, EDGE, 19)
    c.stamp(face(), (0, 0.504, 1.633), scale=(1.25, 0.84, 1.26), pitch=0.156)
    for i in range(-6, 7):
        a = i * 0.261
        c.loft(
            bez(
                (0.114 * sin(a), 0.465, 1.907, 0.054),
                (0.342 * sin(a), 0.543, 1.783 + 0.274 * cos(a), 0.08),
                (0.348 * sin(a), 0.592, 1.812 + 0.315 * cos(a), 0.074),
                (0.306 * sin(a), 0.612, 1.741 + 0.194 * cos(a), 0.023),
                6,
            ),
            PAT,
            7,
        )
    c.stamp(_crest(), (0, 0.212, 3.038), scale=(1.82, 1.273, 1.76))
    return c


def fasces():
    """One upright bundle shared by adjacent festoons, bottom centred."""
    c = Cast()
    for i in range(7):
        x = (i - 3) * 0.071
        y = 0.074 - 0.032 * (i - 3) ** 2 / 9
        c.loft(
            [
                (x, y, 0, 0.034),
                (x, y, 0.11, 0.041),
                (x, y, 2.16, 0.041),
                (x, y, 2.218, 0.037),
            ],
            PAT,
            8,
        )
    for z in (0.279, 1.117, 1.806):
        c.loft(
            [
                (0, 0.051, z + k, w, d)
                for k, w, d in [
                    (-0.064, 0.259, 0.117),
                    (-0.043, 0.283, 0.132),
                    (0.029, 0.286, 0.13),
                    (0.057, 0.269, 0.119),
                ]
            ],
            EDGE,
            14,
        )
    for s in (-1, 1):
        for z in (0.279, 1.113):
            c.loft(
                [
                    (0.193 * s, 0.141, z, 0.034),
                    (0.003, 0.166, z + 0.34, 0.034),
                    (-0.191 * s, 0.141, z + 0.706, 0.034),
                ],
                EDGE,
                6,
            )
    return c


def trophy():
    """Attic bay, pitch 2.7 m. Finish the run with a single right fasces."""
    c = Cast()
    c.stamp(fasces(), (-1.35, 0, 0))

    def point(a):
        return 1.142 * sin(a), 0.11, 1.762 - 1.446 * cos(a)

    c.loft(
        [
            (*point((i / 18 - 0.5) * pi), 0.213 + 0.063 * sin(i * pi / 18), 0.173)
            for i in range(19)
        ],
        PAT,
        18,
        lambda i, t, x, y: (
            x * (1 + 0.064 * sin(7 * t + i)),
            y * (1 + 0.123 * sin(7 * t + i)),
        ),
    )
    # Imbricated laurel leaves tied to a continuous stem.
    for i in range(26):
        a = (i / 25 - 0.5) * 2.914
        x, y, z = point(a)
        sign = 1 if i < 13 else -1
        for s in (-1, 1):
            a0 = (x, 0.279, z)
            u, v, w = point(a + 0.12 * sign)
            k = (u + 0.188 * sin(a) * s, 0.251, w - 0.188 * cos(a) * s)
            c.loft(
                [(*a0, 0.011), (*lerp(a0, k, 0.5), 0.074, 0.039), (*k, 0.013)], PAT, 6
            )
    # The crown is a helmet in profile in the elevation, with muted relief.
    c.stamp(helmet(False), (0, 0.122, 1.669), scale=(1.698, 0.893, 1.73), turn=0.078)
    c.loft(
        [
            (0, 0.041, z, w, d)
            for z, w, d in [
                (0.971, 0.422, 0.114),
                (1.035, 0.371, 0.159),
                (1.279, 0.194, 0.157),
                (1.506, 0.269, 0.145),
            ]
        ],
        DARK,
        16,
    )
    for s in (-1, 1):
        for j in range(3):
            c.loft(
                bez(
                    (s * 0.361, 0.14, 1.67, 0.054),
                    (s * 0.592, 0.15, 1.721, 0.086),
                    (s * 0.69, 0.131, 1.976 + 0.123 * j, 0.13),
                    (s * (0.8 - 0.182 * j), 0.134, 2.203 - 0.066 * j, 0.012),
                ),
                PAT,
                7,
            )
    return c


def relief_band():
    """Shallow plaster relief of tilted shields and arms beneath the cornice."""
    c = Cast()
    for s in (-1, 1):
        c.loft(
            [
                (-1.482, 0.037, 0.39 - 0.224 * s, 0.042),
                (1.478, 0.03, 0.379 + 0.238 * s, 0.042),
            ],
            STONE,
            7,
        )
        c.disc(
            s * 0.532,
            0.036,
            0.377,
            [
                (-0.065, 0.317),
                (0.013, 0.342),
                (0.042, 0.322),
                (0.02, 0.293),
                (0.073, 0.148),
                (0.107, 0.112),
                (0.133, 0.085),
                (0.141, 0.031),
            ],
            STONE,
            20,
        )
        for i in range(8):
            a = i * pi / 4
            c.loft(
                [
                    (s * 0.532 + 0.131 * cos(a), 0.103, 0.377 + 0.131 * sin(a), 0.014),
                    (s * 0.532 + 0.189 * cos(a), 0.099, 0.377 + 0.189 * sin(a), 0.034),
                    (s * 0.532 + 0.276 * cos(a), 0.072, 0.377 + 0.276 * sin(a), 0.009),
                ],
                STONE,
                5,
            )
        shield = Cast()
        corners = [
            (0.42, 0.212),
            (0.486, 0),
            (0.421, -0.21),
            (-0.42, -0.21),
            (-0.49, 0),
            (-0.415, 0.214),
        ]
        shield.skin(
            [
                [(u * x, y, u * z) for x, z in corners]
                for u, y in [
                    (1, -0.078),
                    (1, 0.024),
                    (0.93, 0.05),
                    (0.868, 0.018),
                    (0.641, 0.058),
                ]
            ],
            STONE,
        )
        shield.disc(
            0,
            0.054,
            0,
            [(0, 0.139), (0.02, 0.144), (0.062, 0.066), (0.084, 0.023)],
            STONE,
            10,
        )
        for j in (-1, 1):
            shield.line(
                [
                    (j * 0.151, 0.089, 0),
                    (j * 0.316, 0.076, 0.11),
                    (j * 0.224, 0.076, 0),
                    (j * 0.316, 0.076, -0.11),
                    (j * 0.151, 0.089, 0),
                ],
                0.017,
                STONE,
                5,
            )
        c.stamp(shield, (1.128 * s, 0.104, 0.382), tilt=s * 0.377)
    c.loft(
        [
            (0, 0.027, z, w, d)
            for z, w, d in [
                (0.083, 0.218, 0.088),
                (0.181, 0.133, 0.079),
                (0.336, 0.148, 0.11),
                (0.349, 0.189, 0.124),
                (0.404, 0.186, 0.121),
                (0.568, 0.133, 0.093),
                (0.652, 0.074, 0.061),
                (0.679, 0.027, 0.02),
            ]
        ],
        STONE,
        12,
    )
    return c
