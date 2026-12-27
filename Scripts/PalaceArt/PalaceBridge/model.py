"""Blender 5.2, metres. +X to the island, +Y to the upstream edge in Unreal."""

from math import sin, cos, pi, atan2, ceil, degrees, hypot
from pathlib import Path
import sys, time, hashlib
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from bridge import *

start = time.monotonic()
bpy.ops.wm.read_factory_settings(use_empty=True)
road = validate_survey()
FBX = OUT / "FBX"
FBX.mkdir(parents=True, exist_ok=True)
parts = {}
BOX = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
AX = (1, 0, 0)
AY = (0, 1, 0)
AZ = (0, 0, 1)
IRON = "Iron"
STEEL = "Green"
EDGE = "Edge"
OAK = "Oak"
GRAN = "Granite"
POST = "Post"
RIBS = [-12.6 + 3.6 * i for i in range(8)]


class Part:
    def __init__(self, key):
        self.key = key
        self.v = []
        self.f = []
        self.mat = []
        self.c = []
        self.places = []
        parts[key] = self

    def put(self, x, y=0, h=0, yaw=0, pitch=0, scale=1):
        self.places.append([*world(x, y, h), round(yaw + YAW, 6), round(pitch, 6), round(scale, 7)])

    def solid(self, v, f, m, col=False):
        if col:
            self.c.append(v)
        if m:
            offset = len(self.v)
            self.v.extend(v)
            self.f.extend(tuple(i + offset for i in face) for face in f)
            self.mat.extend([m] * len(f))

    def box(self, a, b, l, r, d, h, m, col=False, delta=0):
        assert b > a and r > l and h > d, (self.key, a, b, l, r, d, h)
        self.solid(
            [
                (x, y, zz + (delta if x == b else 0))
                for zz in (d, h)
                for x, y in [(a, l), (b, l), (b, r), (a, r)]
            ],
            BOX,
            m,
            col,
        )

    def bar(self, p, q, w, h, m):
        a, b = Vector(p), Vector(q)
        n = (b - a).normalized()
        i = Vector(AZ if abs(n.z) < 0.99 else AX).cross(n).normalized()
        j = n.cross(i)
        self.solid(
            [
                tuple(t + i * (w * 0.5 * k) + j * (h * 0.5 * s))
                for s in (-1, 1)
                for t, k in ((a, -1), (b, -1), (b, 1), (a, 1))
            ],
            BOX,
            m,
        )

    def round(self, p, q, r, m, n=10, r2=None):
        a, b = Vector(p), Vector(q)
        d = (b - a).normalized()
        i = Vector(AZ if abs(d.z) < 0.98 else AX).cross(d).normalized()
        j = d.cross(i)
        v = [
            tuple(t + (i * cos(k * 2 * pi / n) + j * sin(k * 2 * pi / n)) * radius)
            for t, radius in ((a, r), (b, r if r2 is None else r2))
            for k in range(n)
        ]
        f = [tuple(reversed(range(n))), tuple(range(n, n * 2))]
        f += [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        self.solid(v, f, m)

    def turn(self, x, y, profile, m, n=16):
        for (u, r), (v, s) in zip(profile, profile[1:]):
            self.round((x, y, u), (x, y, v), r, m, n, s)

    def rivet(self, x, y, z0, d, r=0.023):
        self.round((x, y, z0), (x, y + d * r * 0.72, z0), r, EDGE, 7, r * 0.68)

    def ibeam(self, a, b, y, p, q, w, h):
        # Paired flanges and web of a lattice member in the vertical plane.
        l = hypot(b - a, q - p)
        dx, dz = (p - q) / l, (b - a) / l
        self.bar((a, y, p), (b, y, q), w * 0.25, h, STEEL)
        for s in (-h * 0.48, h * 0.48):
            self.bar((a + dx * s, y, p + dz * s), (b + dx * s, y, q + dz * s), w, 0.029, EDGE)

    def append(self, part, x, y, h):
        self.solid([(a + x, b + y, c + h) for a, b, c in part.v], part.f, True)
        self.mat[-len(part.f) :] = part.mat
        self.c.extend([[(a + x, b + y, c + h) for a, b, c in hull] for hull in part.c])


def truss(m, length, za, zb, panels, deep0, deep1, leaf=False):
    def top(t):
        return za + (zb - za) * t - 0.46

    def low(t):
        dip = (
            (deep0 * (1 - t) ** 2 + deep1 * t**2)
            if not leaf
            else (deep0 - deep1) * (1 - t) ** 1.68 + deep1 - 0.69
        )
        return top(t) - 0.69 - dip

    for i in range(panels + 1):
        t = i / panels
        x = t * length
        a = top(t)
        b = low(t)
        m.box(x - 0.083, x + 0.083, -13.6, 13.6, a - 0.23, a - 0.03, STEEL)
        if i % 2 == 0:
            m.box(x - 0.064, x + 0.064, -12.63, 12.63, b - 0.07, b + 0.07, EDGE)
        for j, y in enumerate(RIBS):
            outer = j in (0, 7)
            if i < panels:
                t1 = (i + 1) / panels
                x1 = length * t1
                b1 = low(t1)
                a1 = top(t1)
                m.bar((x, y, a), (x1, y, a1), 0.34, 0.27, STEEL)
                m.ibeam(x, x1, y, b, b1, 0.32, 0.32)
                p, q = (a, b1) if leaf or t < 0.5 else (b, a1)
                if outer:
                    m.ibeam(x, x1, y, p, q, 0.175, 0.162)
                else:
                    m.bar((x, y, p), (x1, y, q), 0.135, 0.173, STEEL)
                if j % 2 == 0:
                    m.bar((x, y, b + 0.1), (x1, y + 3.6, b1 + 0.1), 0.10, 0.109, STEEL)
                    m.bar((x, y + 3.6, b + 0.1), (x1, y, b1 + 0.1), 0.10, 0.109, STEEL)
            m.box(x - 0.075, x + 0.075, y - 0.09, y + 0.09, b, a, STEEL)
            if outer:
                sign = -1 if y < 0 else 1
                for level, h in [(a - 0.14, 0.39), (b + 0.1, 0.44)]:
                    f = y + 0.17 * sign
                    m.box(
                        x - 0.244,
                        x + 0.244,
                        f - 0.016,
                        f + 0.016,
                        level - h * 0.50,
                        level + h * 0.50,
                        STEEL,
                    )
                    for dx in [-0.18, 0, 0.18]:
                        for dz in [-0.128, 0.128]:
                            m.rivet(x + dx, f + 0.017 * sign, level + dz, sign, 0.031)
                m.bar((x, y, b + 0.06), (x, sign * 13.72, a + 0.06), 0.101, 0.112, STEEL)
    # Continuous sill and tangent plates at the fascia.
    for sign in (-1, 1):
        f = 13.785 * sign
        m.box(0, length, f - 0.071, f + 0.071, za - 0.515, za - 0.207, STEEL, False, zb - za)
        for t in range(int(length * 2.7)):
            x = (t + 0.5) / 2.7
            m.rivet(x, f + sign * 0.072, top(x / length) + 0.09, sign, 0.026)


def rail(m, x, y, h, l, diag=False):
    m.box(x - 0.077, x + 0.077, y - 0.077, y + 0.077, h - 0.18, h + 1.183, POST)
    m.box(x - 0.108, x + 0.108, y - 0.099, y + 0.099, h - 0.05, h + 0.18, IRON)
    for k in (0, 0.145):
        m.box(x - 0.119, x + 0.119, y - 0.11, y + 0.11, h + k, h + k + 0.023, EDGE)
    m.box(x - 0.083, x + 0.083, y - 0.083, y + 0.083, h + 1.114, h + 1.156, IRON)
    for c in (0.285, 0.535, 0.785, 1.04):
        m.box(x + 0.072, x + l - 0.072, y - 0.057, y + 0.057, h + c - 0.049, h + c + 0.05, OAK)
        for d in (-1, 1):
            m.rivet(x, y + d * 0.077, h + c, d, 0.019)
    m.box(x, x + l, y - 0.102, y + 0.102, h + 1.171, h + 1.232, OAK)
    if diag:
        m.bar((x + 0.08, y + 0.085, h + 0.16), (x + l - 0.08, y + 0.085, h + 1.09), 0.056, 0.079, POST)


def panel(m, x, y, h, length):
    m.box(x, x + length, y - 0.092, y + 0.092, h, h + 1.29, "Ply")
    for t in (0, 0.16, 1.13, 1.26):
        m.box(x, x + length, y - 0.129, y + 0.129, h + t, h + t + 0.057, POST)
    for j in range(4):
        a = x + length * j / 4
        m.box(a, a + 0.075, y - 0.111, y + 0.111, h, h + 1.27, OAK)


def pylon(m):
    m.turn(
        0,
        0,
        [
            (0, 0.23),
            (0.07, 0.24),
            (0.13, 0.185),
            (0.23, 0.17),
            (0.30, 0.192),
            (0.36, 0.158),
            (0.83, 0.139),
            (0.95, 0.151),
            (1.05, 0.118),
            (1.17, 0.094),
            (5.5, 0.071),
            (6.1, 0.063),
            (7.56, 0.058),
            (7.61, 0.086),
            (7.69, 0.048),
        ],
        IRON,
    )
    for zz in (0.21, 1, 5.51, 6.12, 6.61, 7.36):
        m.round((0, 0, zz), (0, 0, zz + 0.048), 0.099 if zz > 2 else 0.194, EDGE, 14)
    m.box(-0.156, 0.156, -0.156, 0.156, 0, 2.1, None, True)
    m.round((0, 0, 6.62), (0, 1.69, 6.62), 0.041, IRON)
    m.round((0, 0, 6.16), (0, 0.88, 6.62), 0.028, IRON)
    m.round((0, 0, 7.35), (0, 1.48, 6.61), 0.012, IRON)
    m.turn(0, 1.65, [(6.13, 0.14), (6.24, 0.174), (6.41, 0.093), (6.43, 0.052), (6.62, 0.052)], IRON)
    m.turn(0, 1.65, [(6.039, 0.328), (6.07, 0.33), (6.14, 0.167)], STEEL)
    m.turn(0, 1.65, [(5.83, 0.047), (5.89, 0.122), (6.05, 0.143)], "Porcelain")
    for d in (-1, 1):
        m.round((0.09 * d, 0, 6.55), (0.09 * d, 0, 6.72), 0.057, "Porcelain")


def furniture():
    for k in range(2):
        rail(Part(("Fence", "Brace")[k]), 0, 0, 0, 2.5, k)
    pylon(Part("Standard"))
    m = Part("Screen")
    panel(m, 0, 0, 0, 2.5)


def surface(m, l, za, zb, kind, leaf=False):
    rise = zb - za
    if kind == "road":
        m.box(0, l, -13.84, 13.84, za - 0.36, za, "Plank" if leaf else "EndGrain", True, rise)
        for s in (-1, 1):
            # Two tracks, 1524 mm inside faces. Recessed flangeways and steel heads.
            for d in (-1, 1):
                y = s * 1.61 + d * 0.796
                m.box(0, l, y - 0.083, y + 0.083, za - 0.035, za + 0.004, IRON, False, rise)
                m.box(0, l, y - 0.034, y + 0.034, za + 0.003, za + 0.013, "Polished", False, rise)
                t = y - d * 0.071
                m.box(0, l, t - 0.009, t + 0.009, za + 0.003, za + 0.01, EDGE, False, rise)
            for k in range(int(l / 2.5)):
                x = (k + 0.5) * 2.5
                level = za + rise * x / l
                y = s * 10.79
                for j in range(8):
                    m.box(
                        x + 0.045 * j,
                        x + 0.045 * j + 0.024,
                        y - 0.116,
                        y + 0.116,
                        level + 0.001,
                        level + 0.007,
                        IRON,
                        False,
                        0.024 * rise / l,
                    )
        for x in (0, l - 0.044):
            m.box(
                x,
                x + 0.044,
                -11,
                11,
                za + x * rise / l - 0.03,
                za + x * rise / l + 0.006,
                EDGE,
                False,
                0.044 * rise / l,
            )
    else:
        for s in (-1, 1):
            a, b = sorted((s * 11, s * 13.86))
            m.box(0, l, a, b, za - 0.09, za + 0.15, "Plank", True, rise)
            y = s * 11.078
            m.box(0, l, y - 0.082, y + 0.082, za + 0.02, za + 0.163, "Quay", False, rise)
            y = s * 13.76
            m.box(0, l, y - 0.12, y + 0.12, za + 0.12, za + 1.39, None, True, rise)
            m.box(0, l, y - 0.108, y + 0.108, za + 0.056, za + 0.196, POST, False, rise)
            m.box(0, l, y - 0.135, y + 0.135, za - 0.11, za - 0.058, EDGE, False, rise)


def overhead(m, l, za, zb):
    for sign in (-1, 1):
        for k in range(6):

            def pos(t):
                return (l * t, sign * 1.61, za + (zb - za) * t + 5.73 - 0.11 * 4 * t * (1 - t))

            m.round(pos(k / 6), pos((k + 1) / 6), 0.012, IRON, 6)


def hanger(m, x, level):
    for d in (-1, 1):
        m.round((x, d * 11.49, level + 6.78), (x, d * 1.61, level + 5.77), 0.011, IRON, 6)
        m.round((x, d * 1.61, level + 5.73), (x, d * 1.61, level + 5.91), 0.044, "Porcelain", 8)
    m.round((x, -1.61, level + 5.78), (x, 1.61, level + 5.78), 0.012, IRON, 6)


def leaves():
    m = Part("Leaf")
    m.put(-29.30, 0, PIN)
    m.put(29.30, 0, PIN, 180)
    l = 29.3
    h = 1.48
    surface(m, l, h, h, "road", True)
    surface(m, l, h, h, "walk", True)
    truss(m, l, h, h, 10, 3.98, 0.73, True)
    for s in (-1, 1):
        for i in range(12):
            rail(m, i * l / 12, s * 13.76, h + 0.15, l / 12, i % 3 == 0)
        m.box(l - 0.142, l, s * 13.76 - 0.09, s * 13.76 + 0.09, h + 0.14, h + 1.33, POST)
        m.box(l - 0.215, l, s * 13.76 - 0.13, s * 13.76 + 0.13, h + 0.55, h + 0.68, IRON)
        # Toe lock cheeks and heel anchorage tied to the leaf.
        m.box(l - 0.42, l, s * 9 - 0.15, s * 9 + 0.15, h - 1.11, h - 0.22, IRON)
        m.box(-5.65, -4.05, s * 6.28 - 5.8, s * 6.28 + 5.8, -1.76, -0.07, IRON)
        for y in RIBS[:4]:
            m.bar((-4.88, s * y, -0.96), (0.02, s * y, 0.18), 0.28, 0.326, STEEL)
        # The terminal conductor travels with each leaf, with an insulated break at the centre.
        m.round((0, s * 1.61, h + 5.73), (l - 0.08, s * 1.61, h + 5.64), 0.013, IRON, 6)
    for y in RIBS:
        m.round((0, y - 0.36, 0), (0, y + 0.36, 0), 0.38, STEEL, 20)
    m.box(0.12, 0.34, -12.6, 12.6, -0.21, 0.12, STEEL)
    for x in (l - 0.18, 0.21):
        m.box(x - 0.033, x + 0.033, -11, 11, h - 0.02, h + 0.014, EDGE)


def approach():
    for j, (key, (a, za), (b, zb)) in enumerate(
        zip(("Return", "Bank", "Channel", "Heel"), SECTIONS, SECTIONS[1:])
    ):
        l = b - a
        dh = zb - za

        def piece(label):
            m = Part(key + label)
            m.put(a)
            m.put(-a, 0, 0, 180)
            return m

        surface(piece("Deck"), l, za, zb, "road")
        surface(piece("Walk"), l, za, zb, "walk")
        if j in (1, 2):
            truss(
                piece("Span"),
                l,
                za,
                zb,
                14 if j == 1 else 16,
                1.27 if j == 1 else 3.48,
                2.76 if j == 1 else 3.7,
            )
        m = piece("Catenary")
        overhead(m, l, za, zb)
        for side in (-1, 1):

            def point(x, y):
                return (-side * x, -side * y) if side == 1 else (x, y)

            n = round(l / 2.44)
            for sign in (-1, 1):
                for i in range(n):
                    t = i / n
                    h = za + dh * t + 0.15
                    name = (
                        "Screen"
                        if j in (0, 3) or (j == 1 and i == n - 1) or (j == 2 and i == 0)
                        else ("Brace" if i % 3 == 0 else "Fence")
                    )
                    parts[name].put(
                        *point(a + l * t, sign * 13.76),
                        h,
                        180 if side == 1 else 0,
                        degrees(atan2(dh, l)),
                        hypot(l, dh) / n / 2.5,
                    )
            if j in (1, 2, 3):
                for t in [0.09, 0.59] if j == 1 else ([0.09, 0.6] if j == 2 else [0.952]):
                    for sign in (-1, 1):
                        parts["Standard"].put(
                            *point(a + l * t, 11.49 * sign),
                            za + dh * t + 0.15,
                            (180 if side == 1 else 0) + (180 if sign > 0 else 0),
                        )
        for t in [0.09, 0.59] if j == 1 else ([0.09, 0.6] if j == 2 else ([0.952] if j == 3 else [])):
            hanger(m, l * t, za + t * dh)


def pier(m, x, r, reach, a, b, material, col=False):
    # Parallel sides with semicircular ice noses, courses set back over a plinth.
    profile = [
        (x + r * cos(k * pi / 12), side * reach + r * sin(k * pi / 12))
        for side, k0 in ((1, 0), (-1, 12))
        for k in range(k0, k0 + 13)
    ]
    n = len(profile)
    v = [(u, v, t) for t in (a, b) for u, v in profile]
    f = [tuple(reversed(range(n))), tuple(range(n, n * 2))] + [
        (i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)
    ]
    m.solid(v, f, material, col)


def foundation():
    m = Part("Abutment")
    m.put(-END)
    m.put(END, 0, 0, 180)
    m.box(0, 3.55, -14, 14, -4.75, -0.382, "Quay", True)
    for s in (-1, 1):
        m.box(-0.1, 3.78, s * 13.85 - 0.46, s * 13.85 + 0.46, -4.62, 0.023, GRAN, True)
        for t in range(8):
            m.box(
                -0.11,
                3.82,
                s * 13.85 - 0.485,
                s * 13.85 + 0.485,
                -4.12 + t * 0.51,
                -4.081 + t * 0.51,
                "Quay",
            )
        m.box(-0.1, 3.92, s * 13.85 - 0.574, s * 13.85 + 0.574, -0.256, -0.11, GRAN)
    m = Part("Pier")
    m.put(-85.62)
    m.put(85.62, 0, 0, 180)
    pier(m, 0, 2.104, 12.17, -4.96, -3.38, "Quay")
    pier(m, 0, 1.996, 12.17, -3.38, -3.17, GRAN)
    pier(m, 0, 1.96, 12.17, -4.94, -1.24, None, True)
    for j in range(5):
        pier(
            m,
            0,
            1.93 - j * 0.039,
            12.17,
            -3.17 + 0.357 * j,
            -2.818 + 0.357 * j,
            "Quay" if j % 2 == 0 else GRAN,
        )
    pier(m, 0, 1.935, 12.17, -1.385, -1.26, GRAN)
    for y in RIBS:
        m.box(-0.59, 0.59, y - 0.405, y + 0.405, -1.32, -1.06, IRON)
        m.round((0, y - 0.307, -0.98), (0, y + 0.307, -0.98), 0.16, EDGE)
    m = Part("Caisson")
    m.put(-38.50)
    m.put(38.50, 0, 0, 180)
    # The recessed counterweight well is left open under the back spans.
    pier(m, 4.55, 5.25, 10.16, -5.015, -3.56, "Quay", True)
    for s in (-1, 1):
        r = s * 13.82
        m.box(-0.41, 9.68, r - 0.76, r + 0.76, -3.68, 2.18, "Quay", True)
        for j in range(11):
            a = -3.56 + j * 0.476
            m.box(-0.47, 9.71, r - 0.825, r + 0.825, a, a + 0.463, GRAN if j % 3 == 1 else "Quay")
        # Broad, rounded granite ends. Boarded upper chambers and sheeted covers.
        for j in range(12):
            a = -3.62 + j * 0.44
            m.round((4.55, r, a), (4.55, r, a + 0.438), 2.63 - 0.019 * j, "Quay", 20)
        m.round((4.55, r, 1.64), (4.55, r, 1.88), 2.52, GRAN, 20)
        m.box(-0.21, 9.49, r - 0.592, r + 0.592, 1.64, 3.108, "Ply")
        for j in range(24):
            x = -0.16 + j * 0.405
            m.box(x, x + 0.049, r - 0.624, r + 0.624, 1.7, 3.15, POST)
        m.box(-0.26, 9.52, r - 0.68, r + 0.68, 3.09, 3.21, IRON)
        m.box(2.33, 6.8, r - 1.11, r + 1.11, 1.82, 2.84, OAK, True)
        m.box(2.2, 6.94, r - 1.22, r + 1.22, 2.83, 2.96, IRON, False, -0.18)
    m.box(-0.50, 1.58, -13.21, 13.21, -4.9, 1.98, "Quay", True)
    m.box(8.63, 9.62, -13.12, 13.12, -4.91, 1.56, GRAN, True)
    m.box(0, 1.95, -13.42, 13.42, 1.86, 2.17, GRAN)
    # Bearing plinths.
    for y in RIBS:
        m.box(8.46, 9.59, y - 0.5, y + 0.5, 1.37, 1.89, IRON)
        m.round((9.2, y - 0.46, PIN), (9.2, y + 0.46, PIN), 0.21, EDGE, 20)

    m = Part("Drive")
    for s in (-1, 1):
        m.put(-29.3, 12.92 * s, PIN)
        m.put(29.3, 12.92 * s, PIN, 180)
    for x0, r, level in ((-0.37, 0.74, -0.36), (-1.39, 0.31, -0.36)):
        m.round((x0, -0.116, level), (x0, 0.116, level), r, IRON, 28)
        for f in (-1, 1):
            m.round((x0, f * 0.11, level), (x0, f * 0.205, level), r * 0.30, EDGE, 16)
        n = 36 if r > 0.5 else 16
        for i in range(n):
            angle = 2 * pi * i / n
            p = [(x0 + cos(angle) * d, 0, level + sin(angle) * d) for d in (r * 0.988, r + 0.056)]
            m.bar(*p, 0.21, 0.062, EDGE)
        for i in range(8):
            a = pi * i / 4
            m.round(
                (x0 + r * 0.72 * cos(a), -0.13, level + r * 0.72 * sin(a)),
                (x0 + r * 0.72 * cos(a), 0.13, level + r * 0.72 * sin(a)),
                0.039,
                "Bronze",
                8,
            )


def export(m):
    name = "SM_PB17_" + m.key

    def obj(key, v, f):
        geo = bpy.data.meshes.new(key)
        geo.from_pydata([(x, -y, h) for x, y, h in v], [], [face[::-1] for face in f])
        geo.update()
        if geo.validate():
            raise RuntimeError("invalid geometry " + key)
        ob = bpy.data.objects.new(key, geo)
        bpy.context.collection.objects.link(ob)
        ob.select_set(True)
        return ob

    bpy.ops.object.select_all(action="DESELECT")
    ob = obj(name, m.v, m.f)
    bpy.context.view_layer.objects.active = ob
    mesh = ob.data
    slots = sorted(set(m.mat))
    for label in slots:
        mesh.materials.append(bpy.data.materials.get(label) or bpy.data.materials.new(label))
    mesh.polygons.foreach_set("material_index", [slots.index(i) for i in m.mat])
    coords = []
    for f in mesh.polygons:
        assert f.area > 1e-10, (name, f.index)
        ax = max(range(3), key=lambda j: abs(f.normal[j]))
        for ix in f.vertices:
            p = m.v[ix]
            coords.extend((p[(ax + 1) % 3] / 2.56, p[(ax + 2) % 3] / 2.56))
    mesh.uv_layers.new(name="Metres").uv.foreach_set("vector", coords)
    mesh.update()
    mesh.calc_loop_triangles()
    # FBX/Chaos quantization can open cracks at coincident convex boundaries.
    # Extend either side of each internal joint by 1 cm along its own tangent.
    # Return covers the first seam, Channel both pier seams, Leaf the hinge and lock.
    # These are the deck solids themselves. No surface remains under a raised wing.
    if m.key in ("ReturnDeck", "ReturnWalk", "ChannelDeck", "ChannelWalk", "Leaf"):
        for j, hull in enumerate(m.c):
            run = hull[1][0] - hull[0][0]
            slope = (hull[1][2] - hull[0][2]) / run
            padded = []
            for x, y, height in hull:
                over = 0.01 if x > 0 else (0 if m.key.startswith("Return") else -0.01)
                padded.append((x + over, y, height + over * slope))
            m.c[j] = padded
    for i, verts in enumerate(m.c):
        obj(
            f"UCX_{name}_{i:03d}",
            verts,
            BOX
            if len(verts) == 8
            else [tuple(reversed(range(26))), tuple(range(26, 52))]
            + [(k, (k + 1) % 26, 26 + (k + 1) % 26, 26 + k) for k in range(26)],
        )
    digest = hashlib.sha256(repr(("PB17 v2", m.v, m.f, m.mat, m.c, coords)).encode()).hexdigest()[:14]
    file = FBX / (name + "_" + digest + ".fbx")
    cached = file.exists()
    if not cached:
        assert "FINISHED" in bpy.ops.export_scene.fbx(
            filepath=str(file),
            use_selection=True,
            axis_forward="-Y",
            axis_up="Z",
            mesh_smooth_type="FACE",
            bake_anim=False,
            use_triangles=True,
            use_tspace=True,
            path_mode="STRIP",
        )
    bounds = [[round(func(p) * 100, 3) for p in zip(*m.v)] for func in (min, max)]
    print("PB17_MESH", m.key, len(mesh.loop_triangles), len(m.c), len(m.places), "hit" if cached else "new")
    return dict(
        name=name,
        file=file.name,
        hash=digest,
        sha256=sha(file),
        slots=slots,
        collision=len(m.c),
        bounds_cm=bounds,
        triangles=len(mesh.loop_triangles),
        places=m.places,
        path=f"{BASE}/Meshes/{digest}/{name}",
    )


furniture()
approach()
leaves()
foundation()
assert all(m.places for m in parts.values())
# Check load-bearing solids only. Heel weights, gussets and rivets extend past bearings.
for name, (x0, h0), (x1, h1) in zip(("Return", "Bank", "Channel", "Heel", "Leaf"), SECTIONS, SECTIONS[1:]):
    if name == "Leaf":
        solids = parts[name].c
        lift = PIN
    else:
        solids = parts[name + "Deck"].c + parts[name + "Walk"].c
        lift = 0
    assert len(solids) == 5
    for hull, offset in zip(solids, (0, 0.15, 1.39, 0.15, 1.39)):
        for i, (x, y, h) in enumerate(hull[4:]):
            end = i in (1, 2)
            assert abs(x - (x1 - x0 if end else 0)) < 1e-6
            assert abs(h + lift - (h1 if end else h0) - offset) < 1e-6
print("PB17_UCX_JOINTS", len(SECTIONS) - 1)
data = dict(
    authoring="PB17",
    map=MAP,
    root=BASE,
    legacy_id=LEGACY,
    legacy_mesh=ORIGINAL,
    atlas=road,
    axis_cm=[[*A, 0], [*B, 0]],
    yaw_deg=YAW,
    bearing_span_m=[38.63, 47.12, 9.2, 58.6, 9.2, 47.12, 38.63],
    envelope_m=[255.27, 32.90, 16.481],
    deck_length_m=END * 2,
    road_m=22,
    walk_m=2.86,
    profile_m=SECTIONS,
    joins_cm={"PQuay": world(-END), "FPadExtVN2_2": world(END)},
    pivots_cm=[world(i, 0, PIN) for i in (-29.3, 29.3)],
    placement="world XYZ cm, yaw deg, pitch deg, scale X. Y and Z unit scale",
    models={k: export(m) for k, m in parts.items()},
)
write(DOC / "layout.json", data)
print(
    "PB17_BUILT",
    len(parts),
    sum(r["triangles"] * len(r["places"]) for r in data["models"].values()),
    time.monotonic() - start,
)
