"""PE17 local construction. X along street, Y towards court, measurements in metres."""

from math import hypot, sin, cos, pi, atan2, degrees

CUBE = [
    (0, 3, 2, 1),
    (4, 5, 6, 7),
    (0, 1, 5, 4),
    (1, 2, 6, 5),
    (2, 3, 7, 6),
    (3, 0, 4, 7),
]


def span(a, b):
    return hypot(b[0] - a[0], b[1] - a[1])


def area(loop):
    return sum(a * d - b * c for (a, b), (c, d) in edges(loop)) / 2


def edges(loop):
    return zip(loop, loop[1:] + loop[:1])


class Body:
    def __init__(self):
        self.v = []
        self.f = []
        self.slots = []
        self.hulls = []
        self.groups = {}

    def add(self, verts, faces, mat):
        i = len(self.v)
        self.v.extend(verts)
        for f in faces:
            self.f.append(tuple(i + j for j in f))
            self.slots.append(mat)

    def wall(self, a=(0, 0), b=(1, 0)):
        return Frame(self, a, b)


class Frame:
    def __init__(self, body, a, b):
        self.g = body
        self.x, self.y = a
        self.w = span(a, b)
        self.c = (b[0] - a[0]) / self.w
        self.s = (b[1] - a[1]) / self.w

    def p(self, x, y, z):
        return (self.x + x * self.c - y * self.s, self.y + x * self.s + y * self.c, z)

    def sub(self, a, b, d=0):
        return Frame(self.g, self.p(a, d, 0)[:2], self.p(b, d, 0)[:2])

    def instance(self, name, x, y, z, sx=1, sy=1, sz=1, turn=0):
        self.g.groups.setdefault(name, []).append(
            (*self.p(x, y, z), degrees(atan2(self.s, self.c)) + turn, sx, sy, sz)
        )

    def box(self, l, r, d, e, b, t, m, solid=False):
        if min(r - l, e - d, t - b) < 0.001:
            return
        v = [
            self.p(x, y, z) for z in (b, t) for x, y in [(l, d), (r, d), (r, e), (l, e)]
        ]
        if m:
            self.g.add(v, CUBE, m)
        if solid:
            self.g.hulls.append(v)

    def prism(self, points, y, Y, mat):
        # Counter-clockwise in the x,z plane as seen from outside.
        if area(points) < 0:
            points = points[::-1]
        n = len(points)
        v = [self.p(x, d, z) for d in (y, Y) for x, z in points]
        faces = [list(range(n)), list(reversed(range(n, n * 2)))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((j, i, i + n, j + n))
        self.g.add(v, faces, mat)

    def rod(self, x, z, u, v, y, r, m, depth=None):
        d = hypot(u - x, v - z)
        if d < 0.001:
            return
        a = (v - z) * r / d
        b = (x - u) * r / d
        self.prism(
            [(x - a, z - b), (u - a, v - b), (u + a, v + b), (x + a, z + b)],
            y,
            y + (depth or 2 * r),
            m,
        )

    def arc(self, x, z, rx, rz, r, y, Y, m, n=13, start=0, end=pi, grout=0):
        for i in range(n):
            a = start + (end - start) * (i + grout) / n
            b = start + (end - start) * (i + 1 - grout) / n
            self.prism(
                [
                    (x + (rx + v) * cos(u), z + (rz + v) * sin(u))
                    for u, v in [(a, 0), (a, r), (b, r), (b, 0)]
                ],
                y,
                Y,
                m,
            )

    def lathe(self, x, y, profile, m, n=12, oval=1):
        v = [
            self.p(x + r * cos(i * 2 * pi / n), y + oval * r * sin(i * 2 * pi / n), z)
            for z, r in profile
            for i in range(n)
        ]
        f = [list(reversed(range(n))), list(range(len(v) - n, len(v)))]
        for j in range(len(profile) - 1):
            for i in range(n):
                k = j * n + i
                l = j * n + (i + 1) % n
                f.append((k, l, l + n, k + n))
        self.g.add(v, f, m)


def mods():
    parts = {}

    def begin(k):
        parts[k] = Body()
        return parts[k].wall()

    # Parametric opening plane and three-quarter reveal, shared per lot.
    for arch in [False, True]:
        w = begin("Fan" if arch else "Sash")
        t = 0.77 if arch else 1
        w.box(-0.5, 0.5, 0.195, 0.23, 0, t, "Glass")
        for s in [-0.483, 0, 0.483]:
            w.box(s - 0.017, s + 0.017, 0.117, 0.2, 0, t, "Painted")
        for s in [0.017, 0.32, 0.61 if arch else 0.67, t - 0.016]:
            w.box(-0.5, 0.5, 0.12, 0.195, s - 0.013, s + 0.013, "Painted")
        if arch:
            w.prism(
                [
                    (0.5 * cos(i * pi / 16), t + 0.23 * sin(i * pi / 16))
                    for i in range(17)
                ],
                0.194,
                0.229,
                "Glass",
            )
            w.arc(0, t, 0.474, 0.211, 0.024, 0.113, 0.2, "Painted", 16)
            for i in range(1, 6):
                w.rod(
                    0,
                    t,
                    0.479 * cos(i * pi / 6),
                    t + 0.215 * sin(i * pi / 6),
                    0.115,
                    0.009,
                    "Painted",
                    0.07,
                )
    w = begin("Dentil")
    w.box(-0.085, 0.085, -0.24, 0.025, -0.18, 0.06, "Limestone")
    w = begin("Console")
    w.prism(
        [(-0.13, 0), (0.13, 0), (0.085, -0.32), (-0.085, -0.32)],
        -0.22,
        0.02,
        "Limestone",
    )
    w.arc(0, -0.11, 0.042, 0.042, 0.045, -0.265, -0.21, "Marble", 12, 0, 2 * pi)
    w = begin("Spindle")
    w.lathe(
        0,
        0,
        [
            (0, 0.092),
            (0.09, 0.092),
            (0.14, 0.062),
            (0.21, 0.105),
            (0.30, 0.11),
            (0.57, 0.047),
            (0.64, 0.064),
            (0.72, 0.055),
            (0.78, 0.093),
            (0.82, 0.093),
        ],
        "Limestone",
        9,
    )
    w = begin("Urn")
    w.box(-0.28, 0.28, -0.28, 0.28, 0, 0.2, "Marble")
    w.lathe(
        0,
        0,
        [
            (0.19, 0.25),
            (0.25, 0.25),
            (0.34, 0.14),
            (0.45, 0.17),
            (0.61, 0.33),
            (0.79, 0.34),
            (0.89, 0.22),
            (0.97, 0.21),
            (1.04, 0.28),
            (1.09, 0.28),
            (1.12, 0.18),
            (1.25, 0.04),
        ],
        "Marble",
        14,
    )
    for s in (-1, 1):
        w.arc(
            0.285 * s, 0.75, 0.115, 0.175, 0.038, -0.045, 0.04, "Bronze", 14, 0, 2 * pi
        )
    w = begin("Scroll")
    for s in [-1, 1]:
        w.rod(s * 0.185, 0, s * 0.185, 0.9, -0.028, 0.018, "Iron")
        for z, r in [(0.22, 0.14), (0.67, 0.14)]:
            w.arc(s * 0.042, z, r, 0.19, 0.021, -0.023, 0.022, "Iron", 14, 0, 2 * pi)
    w.box(-0.02, 0.02, -0.04, 0.035, 0, 0.94, "Iron")
    w.prism(
        [(-0.055, 0.94), (0, 1.08), (0.055, 0.94), (0, 0.88)], -0.038, 0.038, "Bronze"
    )
    w = begin("Swag")
    for i in range(12):

        def z(k):
            return -0.24 * sin(k * pi / 12)

        w.rod(
            (i - 6) * 0.105,
            z(i),
            (i - 5) * 0.105,
            z(i + 1),
            -0.128,
            0.045 + 0.042 * sin(i * pi / 12),
            "Marble",
        )
    for s in [-1, 1]:
        w.arc(
            s * 0.61, -0.025, 0.045, 0.045, 0.06, -0.16, 0.025, "Marble", 12, 0, 2 * pi
        )
        w.rod(s * 0.63, -0.04, s * 0.74, -0.32, -0.13, 0.043, "Marble")
    w = begin("Lamp")
    w.lathe(
        0,
        0,
        [
            (0, 0.075),
            (0.11, 0.16),
            (0.17, 0.115),
            (0.48, 0.072),
            (0.52, 0.19),
            (0.57, 0.19),
        ],
        "Iron",
        8,
    )
    w.lathe(0, 0, [(0.56, 0.158), (1, 0.232)], "Milk", 6)
    w.lathe(
        0, 0, [(0.99, 0.255), (1.05, 0.26), (1.19, 0.09), (1.32, 0.022)], "Bronze", 6
    )
    # Fluted, gathered peplos with contrapposto, mantle, arms and raised hair.
    w = begin("Muse")
    w.lathe(0, 0, [(0, 0.46), (0.12, 0.46), (0.16, 0.4)], "Limestone", 16)
    levels = [
        (0.15, 0.43, 0),
        (0.26, 0.39, 0),
        (0.99, 0.31, -0.055),
        (1.34, 0.32, -0.065),
        (1.55, 0.235, -0.05),
        (1.89, 0.32, 0.025),
        (2.02, 0.39, 0.045),
        (2.11, 0.16, 0.03),
    ]
    v = []
    for z, r, x in levels:
        for i in range(32):
            a = i * pi / 16 + z * 0.17
            d = r * (0.84 if i % 2 else 1)
            v.append((x + d * cos(a), 0.77 * d * sin(a), z + 0.047 * cos(a)))
    w.g.add(
        v,
        [
            (
                j * 32 + i,
                j * 32 + (i + 1) % 32,
                j * 32 + (i + 1) % 32 + 32,
                j * 32 + i + 32,
            )
            for j in range(len(levels) - 1)
            for i in range(32)
        ],
        "Marble",
    )
    w.lathe(
        0.056,
        -0.02,
        [
            (2.04, 0.128),
            (2.16, 0.095),
            (2.21, 0.127),
            (2.36, 0.18),
            (2.47, 0.157),
            (2.54, 0.085),
        ],
        "Marble",
        12,
        1.1,
    )
    w.lathe(
        0.045,
        0.044,
        [(2.38, 0.191), (2.51, 0.173), (2.57, 0.108), (2.61, 0.045)],
        "Marble",
    )
    w.prism([(0.012, 2.29), (0.076, 2.29), (0.037, 2.4)], -0.25, -0.16, "Marble")
    for s in [-1, 1]:
        w.rod(0.3 * s, 1.94, 0.447 * s, 1.61, -0.131, 0.109, "Marble")
        w.rod(
            0.447 * s, 1.61, 0.32 * s, 1.26 if s == -1 else 1.94, -0.23, 0.073, "Marble"
        )
    return parts
