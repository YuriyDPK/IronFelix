"""Parametric masonry in survey metres. Wall coordinates: run, outward offset, height."""

from math import cos, sin, hypot, pi

PLASTER, STONE, GLASS, SLATE, ROAD, RIVER = range(6)
PALETTE = [
    ("Lime", 0.59),
    ("Trim", 0.76),
    ("Reveal", 0.075),
    ("Zinc", 0.31),
    ("Street", 0.315),
    ("Water", 0.17),
]
BOX = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


# Corners of a convex prism, bottom then top.
def cuboid(x0, x1, y0, y1, z0, z1):
    return [(x, y, z) for z in (z0, z1) for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]


class Batch:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.slots = []
        self.hulls = []
        self.apertures = 0

    def add(self, points, faces, material):
        offset = len(self.verts)
        self.verts.extend(points)
        for f in faces:
            self.faces.append(tuple(i + offset for i in f))
            self.slots.append(material)

    def face(self, points, material):
        self.add(points, [range(len(points))], material)


class Wall:
    def __init__(self, batch, a, b):
        self.b = batch
        self.x, self.y = a
        dx, dy = b[0] - self.x, b[1] - self.y
        self.length = hypot(dx, dy)
        self.c, self.s = dx / self.length, dy / self.length

    def at(self, x, y, z):
        return self.x + self.c * x - self.s * y, self.y + self.s * x + self.c * y, z

    def block(self, l, r, d0, d1, b, t, mat=STONE, collision=False, visible=True):
        if r - l < 0.002 or t - b < 0.002 or d1 - d0 < 0.002:
            return
        pts = [self.at(*p) for p in cuboid(l, r, d0, d1, b, t)]
        if visible:
            self.b.add(pts, BOX, mat)
        if collision:
            self.b.hulls.append(pts)

    def plane(self, points, mat=PLASTER):
        self.b.face([self.at(*p) for p in points], mat)

    def panel(self, l, r, b, t, d=0, mat=PLASTER):
        if r - l > 0.001 and t - b > 0.001:
            self.plane([(l, d, b), (l, d, t), (r, d, t), (r, d, b)], mat)

    def ring(self, x, d, b, t, r1, r2, mat=STONE, n=12):
        points = [
            self.at(x + r * cos(2 * pi * i / n), d + r * sin(2 * pi * i / n), z)
            for z, r in [(b, r1), (t, r2)]
            for i in range(n)
        ]
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        faces.extend([tuple(reversed(range(n))), tuple(range(n, 2 * n))])
        self.b.add(points, faces, mat)

    def column(self, x, b, t, r=0.29, d=0.22, square=False):
        if square:
            self.block(x - r, x + r, -0.04, d + r * 0.65, b, t)
        else:
            self.ring(x, d, b + 0.24, t - 0.30, r, r * 0.86)
            for z in (b + 0.12, t - 0.34):
                self.ring(x, d, z, z + 0.16, r * 1.23, r * 1.16)
        for z, h in [(b, 0.17), (t - 0.24, 0.24)]:
            self.block(x - 1.42 * r, x + 1.42 * r, d - 1.42 * r, d + 1.42 * r, z, z + h)

    def pediment(self, x, z, w, h, d=0.39):
        for depth, scale, mat in [(d - 0.06, 1, STONE), (d, 0.79, PLASTER)]:
            a = w * scale / 2
            self.plane(
                [(x - a, depth, z + 0.03), (x, depth, z + h * scale), (x + a, depth, z + 0.03)], mat
            )
        self.block(x - w * 0.53, x + w * 0.53, 0, d + 0.1, z - 0.14, z + 0.04)
        for side in (-1, 1):
            p = x + side * w / 2
            verts = [
                self.at(u, v, k)
                for k0 in (0, 0.145)
                for u, v, k in [
                    (p, -0.12, z + k0),
                    (x, -0.12, z + h + k0),
                    (x, d + 0.08, z + h + k0),
                    (p, d + 0.08, z + k0),
                ]
            ]
            self.b.add(verts, BOX if side < 0 else [f[::-1] for f in BOX], STONE)

    def balcony(self, x, z, w, d=1.0):
        self.block(x - w / 2, x + w / 2, -0.08, d, z - 0.19, z)
        self.block(x - w / 2, x + w / 2, d - 0.09, d, z + 0.86, z + 0.95, SLATE)
        for j in range(int(w / 0.22) + 1):
            u = x - w / 2 + w * j / int(w / 0.22)
            self.block(u - 0.022, u + 0.022, d - 0.08, d - 0.025, z, z + 0.9, SLATE)
        for sign in (-1, 1):
            u = x + sign * (w / 2 - 0.06)
            self.block(u - 0.04, u + 0.04, 0, d, z + 0.86, z + 0.95, SLATE)
            self.block(u - 0.09, u + 0.09, 0, d * 0.64, z - 0.48, z - 0.17)

    def opening(self, x, w, b, t, top, arch=0, door=False, through=False, trim=True, divs=2):
        """Actual hole in a wall strip, reveals at the sides and curved soffit."""
        a, c = x - w * 0.5, x + w * 0.5
        depth = -0.34 if door else -0.22
        spring = t - arch
        steps = 12 if arch else 1
        curve = [
            (x - w * 0.5 * cos(pi * i / steps), spring + arch * sin(pi * i / steps))
            for i in range(steps + 1)
        ]
        for (u, z), (v, k) in zip(curve, curve[1:]):
            self.plane([(u, 0, z), (u, 0, top), (v, 0, top), (v, 0, k)])
            self.plane([(u, 0, z), (v, 0, k), (v, depth, k), (u, depth, z)], STONE)
            if not through:
                self.plane([(u, depth, b), (u, depth, z), (v, depth, k), (v, depth, b)], GLASS)
            if trim:
                self.plane([(u, 0.09, z), (u, 0.09, z + 0.15), (v, 0.09, k + 0.15), (v, 0.09, k)], STONE)
        for u in (a, c):
            pts = [(u, 0, b), (u, depth, b), (u, depth, spring), (u, 0, spring)]
            self.plane(pts if u == c else pts[::-1], STONE)
            if trim:
                self.block(u - 0.068, u + 0.068, -0.01, 0.095, b - 0.05, spring + 0.14)
        self.plane([(a, depth, b), (c, depth, b), (c, 0, b), (a, 0, b)], STONE)
        if not through:
            for i in range(1, divs):
                u = a + w * i / divs
                self.block(
                    u - 0.033, u + 0.033, depth, depth + 0.093, b, spring, STONE if not door else SLATE
                )
            z = b + (spring - b) * 0.69
            self.block(a, c, depth, depth + 0.09, z, z + 0.08, STONE if not door else SLATE)
        if not door:
            self.block(a - 0.17, c + 0.17, -0.04, 0.23, b - 0.125, b + 0.012)
        self.b.apertures += 1

    def cornice(self, h):
        for z, d, t in [(h - 0.54, 0.18, 0.12), (h - 0.25, 0.35, 0.15), (h - 0.1, 0.52, 0.19)]:
            self.block(0, self.length, -0.14, d, z, z + t)

    def arcade_band(self, x, w, b, t, arch):
        self.opening(x, w, b, t, t + 0.24, arch=arch, door=True)

    def stairs(self, x, width, n, rise, run):
        for i in range(n):
            self.block(
                x - width / 2, x + width / 2, i * run, (i + 1) * run, 0, (n - i) * rise, STONE, True
            )
