"""SMI17 local construction. X along street, Y towards court, measurements in metres."""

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
