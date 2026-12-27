"""TP17 metre modules. +Y faces Shpalernaya, X along the wings."""

from math import sin, cos, pi, atan2, ceil, degrees, hypot
from pathlib import Path
import sys, time, hashlib
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from tp_common import *

start = time.monotonic()
bpy.ops.wm.read_factory_settings(use_empty=True)
road = validate_frame()
FBX = OUT / "FBX"
FBX.mkdir(parents=True, exist_ok=True)
parts = {}
BOX = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
AX = (1, 0, 0)
AY = (0, 1, 0)
AZ = (0, 0, 1)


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


def export(m):
    name = "SM_TP17_" + m.key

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
    for i, verts in enumerate(m.c):
        obj(
            f"UCX_{name}_{i:03d}",
            verts,
            BOX if len(verts) == 8 else [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)],
        )
    digest = hashlib.sha256(
        repr(
            ("TP17 nanite seat v2" if m.key == "I_Deputy" else "TP17 v1", m.v, m.f, m.mat, m.c, coords)
        ).encode()
    ).hexdigest()[:14]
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
    print("TP17_MESH", m.key, len(mesh.loop_triangles), len(m.c), len(m.places), "hit" if cached else "new")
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
        path=BASE + ("/Interiors" if m.key.startswith("I_") else "/Exterior") + f"/Meshes/{digest}/{name}",
    )


import random

from math import sqrt, radians

W, T, G, S, F, K, A, B, D = "Ochre", "Ivory", "Granite", "Snow", "Glass", "Iron", "Wood", "Bronze", "Ashlar"
colors = {
    W: (0.76, 0.568, 0.334),
    T: (0.94, 0.875, 0.72),
    G: (0.29, 0.21, 0.21),
    S: (0.86, 0.91, 0.98),
    F: (0.067, 0.105, 0.15),
    K: (0.038, 0.045, 0.054),
    A: (0.18, 0.091, 0.045),
    B: (0.19, 0.15, 0.084),
    D: (0.67, 0.43, 0.22),
    "Bark": (0.14, 0.1, 0.07),
    "Track": (0.46, 0.43, 0.38),
    "PackedSnow": (0.441, 0.433, 0.412),
    "Rut": (0.287, 0.265, 0.216),
    "Velvet": (0.188, 0.037, 0.026),
    "Marble": (0.77, 0.697, 0.6),
    "Oak": (0.351, 0.165, 0.075),
    "SkyPane": (0.5, 0.621, 0.703),
    "Celadon": (0.401, 0.503, 0.447),
    "Roof": (0.114, 0.203, 0.18),
    "Rime": (0.71, 0.79, 0.87),
    "Shadow": (0.30, 0.20, 0.12),
    "Sash": (0.42, 0.33, 0.23),
    "Lime": (0.61, 0.51, 0.35),
}


def at(p, x, y, z, w, d, h, m, col=False):
    p.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, m, col)


def skin(p, rings, mat, cap=True):
    n = len(rings[0])
    end = (len(rings) - 1) * n
    f = [
        (i + j, i + (j + 1) % n, i + n + (j + 1) % n, i + n + j) for i in range(0, end, n) for j in range(n)
    ]
    if cap:
        f.extend([tuple(reversed(range(n))), tuple(range(end, end + n))])
    p.solid([v for ring in rings for v in ring], f, mat)


def oval(p, x, y, z, a, b, c, m=T, n=10):
    skin(
        p,
        [
            [
                (x + a * cos(t) * cos(i * 2 * pi / n), y + b * cos(t) * sin(i * 2 * pi / n), z + c * sin(t))
                for i in range(n)
            ]
            for t in [-1.46, -0.91, -0.44, 0, 0.49, 0.95, 1.46]
        ],
        m,
    )


def ring(p, x, y, z, r, d, h, m=T, n=16, base=0, end=pi):
    for k in range(n):
        t, u = [base + (end - base) * i / n for i in [k, k + 1]]
        # CCW looking from +Y, extrude towards viewer
        p.solid(
            [
                (x + a * cos(theta), v, z + a * sin(theta))
                for v in (y, y + d)
                for a, theta in ((r, t), (r, u), (r + h, u), (r + h, t))
            ],
            BOX,
            m,
        )


def strips(p, x, y, z, r, d, h, material):
    for i in range(16):
        t, u = pi * i / 16, pi * (i + 1) / 16
        p.solid(
            [
                (x + r * cos(a), b, z + c)
                for b in (y - d, y)
                for a, c in ((t, r * sin(t)), (u, r * sin(u)), (u, h), (t, h))
            ],
            BOX,
            material,
        )


def triangular(p, x, y, z, r, h, d, m):
    p.solid(
        [(x + a, b, z + c) for b in [y, y + d] for a, c in [(-r, 0), (0, h), (r, 0)]],
        [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)],
        m,
    )


def bloom(p, x, y, z, r, m=T):
    for j in range(8):
        t = pi * j / 4
        p.round(
            (x, y, z), (x + r * 0.83 * cos(t), y + 0.025, z + r * 0.83 * sin(t)), r * 0.095, m, 6, r * 0.195
        )
    oval(p, x, y + 0.05, z, r * 0.32, r * 0.24, r * 0.32, m, 7)


def window(p, x, w, z, h, arch=False, door=False, y=0, plain=False):
    r = w / 2
    mat = A if door else "Sash"
    a = z + h
    at(p, x, y - 0.245, z, w, 0.06, h, A if door else F)
    for i in [-1, 1]:
        at(p, x + i * (r + 0.067), y - 0.058, z - 0.08, 0.165, 0.39, h + 0.156, T)
        at(p, x + i * (r - 0.04), y - 0.153, z, 0.096, 0.156, h, mat)
        at(p, x + i * (r + 0.136), y + 0.116, z - 0.065, 0.062, 0.1, h + 0.14, T)
    at(p, x, y - 0.153, z, 0.082, 0.14, h, mat)
    if door:
        for i in [-1, 1]:
            for j in range(3):
                at(
                    p,
                    x + i * r / 2,
                    y - 0.176,
                    z + j * h / 3 + 0.108,
                    r - 0.16,
                    0.118,
                    h / 3 - 0.214,
                    "Shadow",
                )
                at(p, x + i * r / 2, y - 0.121, z + j * h / 3 + 0.184, r - 0.299, 0.065, h / 3 - 0.37, A)
            oval(p, x + 0.156 * i, y - 0.055, z + 1.11, 0.058, 0.068, 0.096, B)
    else:
        for i in [-1, 1]:
            at(p, x + i * r * 0.5, y - 0.163, z, 0.034, 0.071, h, mat)
        at(p, x, y + 0.045, z - 0.18, w + 0.59, 0.517, 0.18, T)
        at(p, x, y + 0.105, z - 0.03, w + 0.62, 0.45, 0.055, S)
    n = max(3, round(h / 0.72))
    for j in range(n + 1):
        if not door or j in (0, n):
            at(p, x, y - 0.154, z + j * h / n - 0.025, w, 0.09, 0.058 if j != n else 0.113, mat)
    if plain:
        at(p, x, y - 0.058, a, w + 0.34, 0.39, 0.166, T)
    if arch:
        # A true half disc avoids the singular inner arc and its long slivers.
        for j in range(16):
            p.solid(
                [
                    (x + u, v, a + z0)
                    for v in [y - 0.25, y - 0.202]
                    for u, z0 in [
                        (0, 0),
                        (r * cos((j + 1) * pi / 16), r * sin((j + 1) * pi / 16)),
                        (r * cos(j * pi / 16), r * sin(j * pi / 16)),
                    ]
                ],
                [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)],
                F,
            )
        ring(p, x, y - 0.25, a, r, 0.38, 0.15)
        ring(p, x, y + 0.079, a, r + 0.14, 0.12, 0.064)
        ring(p, x, y - 0.193, a, r - 0.09, 0.128, 0.09, mat)
        for j in range(1, 8):
            t = pi * j / 8
            p.bar((x, y - 0.128, a), (x + r * cos(t), y - 0.128, a + r * sin(t)), 0.047, 0.042, mat)
        ring(p, x, y - 0.149, a, r * 0.415, 0.055, 0.036, mat)
        at(p, x, y + 0.124, a + r - 0.06, 0.215, 0.178, 0.393, T)
    elif not plain:
        at(p, x, y - 0.057, a, w + 0.335, 0.42, 0.2, T)
        at(p, x, y + 0.115, a + 0.186, w + 0.601, 0.388, 0.133, T)
        at(p, x, y + 0.112, a + 0.305, w + 0.64, 0.425, 0.055, S)


def repeat(p, a, b, n, z=0):
    x, y = a
    dx, dy = b[0] - x, b[1] - y
    w = 4
    for i in range(n):
        p.put(
            x + dx * (i + 0.5) / n,
            y + dy * (i + 0.5) / n,
            z,
            degrees(atan2(dy, dx)),
            0,
            hypot(dx, dy) / n / w,
        )


def tree(idx):
    p = Part("LindenOak" + str(idx))
    rand = random.Random(19170 + idx)
    r = rand.uniform

    def grow(base, heading, v, span, w, n):
        last = base
        for i in range(3):
            heading += r(-0.36, 0.36)
            v = max(0.02, min(1.54, v + r(-0.18, 0.21)))
            top = last + Vector((cos(heading) * cos(v), sin(heading) * cos(v), sin(v))) * (
                span * r(0.247, 0.411)
            )
            radius = w * (1 - 0.175 * i)
            p.round(last, top, radius, "Bark", max(4, n * 2 + 2), radius * 0.815)
            if n > 0 and v < 1.17:
                lift = Vector((0, 0, radius * 0.791))
                p.round(last + lift, top + lift * 0.817, radius * 0.679, "Rime", 5, radius * 0.568)
            if i >= 1 and n > 0:
                grow(
                    top,
                    heading + (-1 if i == 1 else 1) * r(0.491, 1.499),
                    v * r(0.624, 1.23) + r(-0.19, 0.267),
                    span * r(0.557, 0.899),
                    w * r(0.381, 0.653),
                    n - 1,
                )
            if n == 0:
                for k in (-1, 1):
                    a = heading + k * r(0.55, 1.31)
                    p.round(
                        top,
                        top + Vector((cos(a), sin(a), r(0.16, 1.63))) * r(0.271, 0.781),
                        0.016,
                        "Bark",
                        4,
                        0.005,
                    )
            last = top

    h = r(3.24, 5.212)
    rad = r(0.279, 0.535)
    p.turn(0, 0, [(0, rad * 1.412), (0.658, rad), (h * 0.677, rad * 0.86), (h, rad * 0.732)], "Bark", 13)
    for i in range(9):
        a = i * 2.4
        p.round((0, 0, 0.996), (cos(a) * 1.328, sin(a) * 1.328, 0.04), 0.232, "Bark", 7, 0.045)
        grow(
            Vector((0, 0, h - r(0, 0.691))),
            a,
            r(0.305, 1.142) if i < 6 else r(1.214, 1.526),
            r(2.652, 5.124) + (0.952 if i >= 6 else 0),
            rad * r(0.324, 0.562),
            3,
        )
    at(p, 0, 0, 0.023, rad * 1.573, rad * 1.573, h, None, True)
    return p


# All dimensions in metres. The measured plan runs from Shpalernaya (+Y)
# to the garden (-Y). Right of the portico when entering is west (+X).
H = 0.84
M = "Marble"
O = "Oak"
VLT = "Velvet"
R = "Roof"
C = "Celadon"
SK = "SkyPane"
signs = (-1, 1)


def single(name):
    p = Part(name)
    p.put(0)
    return p


def drum(p, x, y, z, z2, lo, hi, mat, n=64, inside=False):
    a = [
        [(x + r * cos(t * 2 * pi / n), y + r * sin(t * 2 * pi / n), h) for t in range(n)]
        for r, h in [(lo, z), (hi, z2)]
    ]
    skin(p, a[::-1] if inside else a, mat, False)


def axis(p, a, b, n=None, z=0):
    repeat(p, a, b, n or round(math.dist(a, b) / 4), z)


def roof(p, x1, x2, y1, y2, z, h, pyramid=False):
    x = (x1 + x2) / 2
    y = (y1 + y2) / 2
    w = (x2 - x1) / 2 + 0.34
    d = (y2 - y1) / 2 + 0.34
    a = 0.13 if pyramid else max(0.21, w - d)
    b = 0.13 if pyramid else max(0.21, d - w)

    def loop(dx, dy, top):
        return [(x + dx * i, y + dy * j, top) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    low = loop(w, d, z)
    high = loop(a, b, z + h)
    skin(p, [loop(w, d, z - 0.156), low, high], SK if pyramid else R)
    if not pyramid:
        skin(p, [loop(w - 0.13, d - 0.13, z + 0.096), loop(a, b, z + h + 0.047)], S, False)
    for j in range(4):
        p.bar(low[j], high[j], 0.153, 0.186, R)
        p.bar(low[j], low[j - 1], 0.21, 0.21, R)
        n = max(1, round(math.dist(low[j], low[j - 1]) / (1.33 if pyramid else 1.87)))
        for k in range(1, n):
            f = k / n

            def lerp(r):
                return tuple(Vector(r[j]).lerp(Vector(r[j - 1]), f))

            p.bar(lerp(low), lerp(high), 0.045, 0.066 if not pyramid else 0.112, K if pyramid else "Rime")
        if pyramid:
            for i in range(1, 10):
                p.bar(
                    Vector(low[j]).lerp(Vector(high[j]), i / 10),
                    Vector(low[j - 1]).lerp(Vector(high[j - 1]), i / 10),
                    0.061,
                    0.086,
                    K,
                )
    p.bar(high[0], high[2], 0.246, 0.217, R)


def order(name, height, r, ionic=False):
    p = Part(name)
    h = height
    if ionic:
        at(p, 0, 0, 0, 2.77 * r, 2.77 * r, 0.216, M)
        p.turn(
            0,
            0,
            [
                (0.216, 1.33 * r),
                (0.292, 1.372 * r),
                (0.37, 1.208 * r),
                (0.483, 1.09 * r),
                (0.535, 1.26 * r),
                (0.61, r),
            ],
            M,
            32,
        )
        for s in signs:
            for t in signs:
                p.round(
                    (s * r * 0.96, t * 0.76 * r, h - 0.34),
                    (s * r * 0.96, t * 1.14 * r, h - 0.34),
                    r * 0.49,
                    M,
                    18,
                )
                p.round(
                    (s * r * 0.96, t * 1.14 * r, h - 0.34),
                    (s * r * 0.96, t * 1.196 * r, h - 0.34),
                    r * 0.31,
                    D,
                    18,
                )
                oval(p, s * r * 0.96, t * 1.197 * r, h - 0.34, 0.138 * r, 0.072, 0.138 * r, M)
        at(p, 0, 0, h - 0.424, r * 2.15, 2.15 * r, 0.25, M)
    else:
        at(p, 0, 0, 0, 2.48 * r, 2.48 * r, 0.16, G)
        p.turn(
            0, 0, [(0.16, 1.14 * r), (0.243, 1.192 * r), (0.356, r), (0.445, 1.075 * r), (0.49, r)], T, 40
        )
    p.turn(
        0,
        0,
        [
            (0.61 if ionic else 0.49, r),
            (h * 0.323, r * 0.982),
            (h - 0.94, r * 0.86),
            (h - 0.889, r * 0.94),
            (h - 0.832, r * 0.842),
            (h - 0.695, r * 0.853),
            (h - 0.625, r * 0.989),
            (h - 0.58, r * 0.943),
            (h - 0.451, r * 1.107),
            (h - 0.256, r * 1.186),
            (h - 0.212, r * 1.172),
        ],
        M if ionic else T,
        40,
    )
    at(p, 0, 0, h - 0.218, 2.53 * r, 2.53 * r, 0.218, T)
    at(p, 0, 0, 0, 1.68 * r, 1.68 * r, h, None, True)
    return p


def cornice(p, w, z, high):
    for offset, h, d, mat in [
        (0, 0.18, 0.1, T),
        (0.18, 0.22, 0.151, T),
        (0.4, 1.132, 0.098, W),
        (1.532, 0.09, 0.19, T),
        (1.622, 0.133, 0.28, T),
        (1.755, 0.16, 0.51, T),
        (1.915, 0.119, 0.62, T),
        (2.034, 0.071, 0.612, S),
    ]:
        at(p, 0, d * 0.5 - 0.348, z + offset, w, d + 0.696, h, mat)
    if high:
        for i in range(round(w / 1.5)):
            x = (i + 0.5) * w / round(w / 1.5) - w * 0.5
            at(p, x, 0.131, z + 0.4, 0.509, 0.13, 1.132, T)
            for xx in [-0.139, 0, 0.139]:
                at(p, x + xx, 0.201, z + 0.478, 0.047, 0.052, 1.005, "Lime")
            at(p, x, 0.181, z + 1.42, 0.621, 0.13, 0.106, T)
            at(p, x, 0.175, z + 0.294, 0.655, 0.105, 0.093, T)
            for j in range(6):
                at(p, x + (j - 2.5) * 0.084, 0.18, z + 0.239, 0.051, 0.097, 0.063, T)
    else:
        at(p, 0, 0.115, z + 0.82, w, 0.116, 0.135, T)


def bay(name, kind, entry=False, blank=False):
    p = Part(name)
    z = dict(core=11.8, wing=10.12, hall=12.78, link=6.57, annex=7.65)[kind]
    tall = kind in ("core", "wing", "hall")
    w = 1.86 if tall else 1.76
    z0 = 1.793 if not entry else H
    h = (4.078 if tall else 3.381) + (1.793 - z0)
    # Solid reveals around the frames and continuous simple wall collision.
    at(p, 0, -0.536, -0.21, 4, 0.559, z + 0.21, W)
    at(p, 0, -0.362, -0.21, 4, 0.732, z + 0.21, None, True)
    if not entry:
        at(p, 0, -0.331, -0.24, 4, 0.94, 1.13, G)
        at(p, 0, -0.317, 0.89, 4, 0.915, 0.137, D)
        at(p, 0, -0.276, 1.027, 4, 0.827, 0.577, W)
        at(p, 0, -0.283, 1.604, 4, 0.911, 0.115, T)
    else:
        for s in signs:
            at(p, s * 1.493, -0.359, -0.15, 1.014, 0.86, 1.046, G)
        if kind != "wing":
            for j in range(5):
                at(p, 0, 0.193 + (4 - j) * 0.37, 0.102, 2.82, 0.38, 0.1476 * (j + 1), G, True)
    if blank:
        at(p, 0, -0.165, 1.719, 4, 0.33, z - 1.719, W)
    else:
        for s in signs:
            at(p, s * (1 + w / 4), -0.165, z0, 2 - w / 2, 0.33, h, W)
        window(p, 0, w, z0, h, kind == "hall", entry, plain=kind != "hall")
        if kind == "hall":
            strips(p, 0, 0, z0 + h, w / 2, 0.326, 1.374, W)
            at(p, 0, -0.165, z0 + h + 1.374, 4, 0.33, z - z0 - h - 1.374, W)
            ring(p, 0, 0.028, 9.78, 0.827, 0.16, 0.16, T, 24, 0, 2 * pi)
            p.round((0, -0.03, 9.78), (0, 0.049, 9.78), 0.84, F, 24)
            for theta in range(4):
                a = theta * pi / 4
                p.bar(
                    (-0.84 * cos(a), 0.073, 9.78 - 0.84 * sin(a)),
                    (0.84 * cos(a), 0.073, 9.78 + 0.84 * sin(a)),
                    0.067,
                    0.06,
                    "Sash",
                )
        elif tall:
            upper = z - 3.59
            at(p, 0, -0.165, z0 + h, 4, 0.33, upper - z0 - h, W)
            for s in signs:
                at(p, s * (1 + w / 4), -0.165, upper, 2 - w / 2, 0.33, 2.08, W)
            at(p, 0, -0.165, upper + 2.08, 4, 0.33, 1.51, W)
            window(p, 0, w, upper, 2.08, plain=True)
        else:
            at(p, 0, -0.165, z0 + h, 4, 0.33, z - z0 - h, W)
    cornice(p, 4, z, kind == "core")
    return p


def front():
    core = bay("Corps", "core")
    for s in signs:
        axis(core, (-31, 0), (-13, 0), 4) if s < 0 else axis(core, (13, 0), (31, 0), 4)
        axis(core, (31 * s, -38 if s < 0 else -13), (31 * s, -13 if s < 0 else -38), 6)
    p = single("Propylaea")
    caps = single("PortalCaps")
    # The middle door is a detachable closure. Independent side leaves stay shut.
    for s in signs:
        at(p, s * 7.26, -0.375, -0.2, 11.48, 0.75, 12, W, True)
        at(p, s * 7.26, -0.32, -0.2, 11.48, 0.997, 1.048, G)
        for k in [1, 2]:
            window(
                p,
                4.57 * s * k,
                2.136,
                1.531 if k == 2 else 0.86,
                4.029 if k == 2 else 4.7,
                False,
                k == 1,
                0.281,
                True,
            )
    at(p, 0, -0.374, H + 4.55, 3.04, 0.748, 11.8 - H - 4.55, W, True)
    for j in range(-2, 3):
        window(p, 4.57 * j, 1.993, 8.192, 2.274, False, False, 0.281, True)
    at(caps, 0, -0.425, H, 3.053, 0.4, 4.55, A, True)
    window(caps, 0, 2.986, H, 4.55, False, True, 0.132, True)
    at(p, 0, 2.442, -0.264, 25.56, 6.54, 1.104, G, True)
    for j in range(4):
        at(p, 0, 5.905 + 0.39 * j, 0.117, 25.56, 0.391, 0.723 - 0.1446 * (j + 1), G, True)
    for s in signs:
        at(p, s * 12.625, 6.5, 0.117, 0.423, 1.64, 0.98, G, True)
        at(p, s * 12.625, 6.5, 1.097, 0.436, 1.655, 0.061, S)
    col = order("Doric", 10.96, 0.965)
    for j in range(6):
        col.put((j - 2.5) * 4.55, 4.47, H)
    for s in signs:
        col.put(s * 11.375, 1.339, H)
    at(p, 0, 2.48, 11.8, 25.76, 6.08, 2.023, T)
    cornice(p, 26, 11.8, True)  # front band projected below
    f = Part("Mutules")
    cornice(f, 26, 0, True)
    f.put(0, 5.56, 11.8)
    for s in signs:
        f.put(s * 12.865, 2.691, 11.8, -90 * s, 0, 5.73 / 26)
    triangular(p, 0, -0.175, 13.826, 13.174, 3.717, 5.89, W)
    for s in signs:
        for y, z, width, h, m in [
            (5.79, 13.72, 0.35, 0.23, T),
            (5.898, 13.97, 0.45, 0.28, T),
            (5.823, 14.18, 0.741, 0.19, T),
            (5.761, 14.322, 0.928, 0.081, S),
        ]:
            p.bar((s * 13.53, y, z), (0, y, z + 3.777), width, h, m)
        p.bar((s * 13.44, 2.614, 14.21), (0, 2.614, 17.963), 6.236, 0.13, S)
        for i in range(1, 31):
            at(p, s * 0.421 * i, 5.784, 17.347 - i * 0.118, 0.182, 0.258, 0.201, T)


def wings():
    link = bay("Gallery", "link")
    ent = bay("GalleryDoor", "link", True)
    wing = bay("Pavilion", "wing")
    doorway = bay("SidePorch", "wing", True)
    yard = bay("ServiceWindow", "annex")
    backdoor = bay("CoachDoor", "annex", True)
    side = order("CourtDoric", 9.28, 0.631)
    chimney = Part("Chimney")
    at(chimney, 0, 0, -1.7, 0.975, 0.874, 3.8, D)
    for z, w, h, m in [(1.812, 1.08, 0.171, T), (2.09, 1.146, 0.21, R), (2.297, 1.178, 0.07, S)]:
        at(chimney, 0, 0, z, w, w * 0.931, h, m)
    for a in signs:
        at(chimney, 0.282 * a, 0, 2.295, 0.262, 0.315, 0.285, K)
    for s in signs:
        p = single("EastRange" if s < 0 else "WestRange")

        def strip(mesh, x, y, endx, endy, n):
            a = (s * x, y)
            b = (s * endx, endy)
            axis(mesh, a if s == 1 else b, b if s == 1 else a, n)

        def top(x, x2, y, y2, z, h):
            l, r = sorted((x * s, x2 * s))
            roof(p, l, r, y, y2, z, h)

        strip(link, 31, 0, 34.9, 0, 1)
        strip(ent, 34.9, 0, 39.1, 0, 1)
        strip(link, 39.1, 0, 69.5, 0, 8)
        strip(link, 79, -13, 31, -13, 12)
        top(31, 80, -13, 0, 8.675, 1.845)
        strip(wing, 69.5, 0, 69.5, 30.5, 7)
        strip(wing, 69.5, 43.5, 69.5, 59, 4)
        strip(wing, 69.5, 59, 116, 59, 11)
        strip(wing, 116, 59, 116, 13, 11)
        strip(yard, 116, 13, 105.5, 13, 3)
        strip(wing, 105.5, 13, 105.5, -28, 10)
        strip(wing, 105.5, -28, 79, -28, 6)
        strip(wing, 79, -28, 79, -13, 4)
        top(69.5, 82, -0.24, 59, 12.225, 2.32)
        top(82, 116, 46, 59, 12.225, 2.32)
        top(99.5, 116, 13, 46, 12.225, 2.288)
        top(79, 105.5, -28, 13, 12.225, 2.245)
        top(82, 99.5, 13, 30, 9.755, 1.907)
        strip(yard, 82, 46, 82, 30, 4)
        strip(yard, 82, 30, 99.5, 30, 4)
        strip(yard, 99.5, 30, 99.5, 46, 4)
        strip(yard, 99.5, 46, 82, 46, 4)
        at(p, 90.75 * s, 38, 0.103, 17.5, 16, 0.061, "Track")
        strip(wing, 69.5, 30.5, 69.5, 34.9, 1)
        strip(doorway, 69.5, 34.9, 69.5, 39.1, 1)
        strip(wing, 69.5, 39.1, 69.5, 43.5, 1)
        for j in range(4):
            side.put(s * 65.98, 37 + (j - 1.5) * 3.664, H)
        at(p, 67.18 * s, 37, -0.31, 4.712, 13, 1.15, G, True)
        for i in range(4):
            at(p, (64.64 - i * 0.357) * s, 37, 0.1, 0.36, 12.97, 0.592 - i * 0.148, G, True)
        at(p, 67.19 * s, 37, 10.12, 4.92, 13.43, 2.07, T)
        at(p, 67.19 * s, 37, 12.19, 4.98, 13.5, 0.109, S)
        for j in range(9):
            at(p, 64.719 * s, 31 + j * 1.5, 10.573, 0.168, 0.543, 1.025, W)
        for x, y, z in [
            (46, -6, 9.58),
            (60, -6, 9.58),
            (75, 6, 13.68),
            (75, 25, 13.68),
            (75, 48, 13.68),
            (94, 52, 13.63),
            (109, 36, 13.49),
            (93, -7, 13.51),
            (92, -18, 13.44),
            (22, -26, 15.14),
            (24, -6, 15.04),
        ]:
            chimney.put(x * s, y, z)
        # Service returns differ in the 1911 drawing. No invented freestanding stables.
        if s == 1:
            strip(wing, 116, 59, 127, 59, 3)
            strip(wing, 127, 59, 127, 50, 2)
            strip(backdoor, 127, 50, 116, 50, 2)
            top(116, 127, 50, 59, 12.225, 1.44)
        else:
            strip(yard, 103, -28, 103, -32, 1)
            strip(yard, 103, -32, 94, -32, 2)
            strip(backdoor, 94, -32, 90, -32, 1)
            strip(yard, 90, -32, 82, -32, 2)
            strip(yard, 82, -32, 82, -28, 1)
            top(82, 103, -32, -28, 9.755, 1.61)
    # Ministerial garden annex and enclosed gallery as surveyed in 1911.
    p = single("Ministerial")
    for a, b, n in [
        ((-63, -97), (-63, -83), 3),
        ((-63, -83), (-55, -83), 2),
        ((-55, -83), (-55, -78), 1),
        ((-55, -78), (-47, -78), 2),
        ((-47, -78), (-47, -83), 1),
        ((-47, -83), (-44, -83), 1),
        ((-44, -83), (-44, -93), 2),
        ((-47, -97), (-47, -103), 1),
        ((-47, -103), (-55, -103), 2),
        ((-55, -103), (-55, -97), 1),
        ((-55, -97), (-63, -97), 2),
    ]:
        axis(yard, a, b, n)
    axis(backdoor, (-44, -93), (-47, -93), 1)
    roof(p, -63, -44, -97, -83, 9.755, 2.36)
    roof(p, -55, -47, -103, -78, 9.804, 1.86)
    axis(link, (-44, -92), (-15, -92), 7)
    axis(link, (-15, -96), (-47, -96), 8)
    roof(p, -46, -15, -96, -92, 8.675, 0.987)


def crown():
    p = single("MainRoof")
    roof(p, -31, 31, -38, 0, 13.905, 3.333)
    # Drum is a high annular sill and twenty glazed sectors, under a segmental dome.
    p = Part("Lantern")
    p.put(0, -24.3)
    p.turn(
        0,
        0,
        [
            (13.74, 15.373),
            (17.614, 15.373),
            (17.777, 15.614),
            (18.042, 15.619),
            (18.289, 14.817),
            (18.473, 14.82),
            (18.642, 14.33),
        ],
        W,
        80,
    )
    p.turn(0, 0, [(18.53, 14.56), (18.643, 14.69), (18.765, 14.69), (18.806, 14.3)], T, 80)
    p.round((0, 0, 18.79), (0, 0, 23.137), 14.246, W, 80)
    p.turn(
        0,
        0,
        [
            (23.11, 14.322),
            (23.234, 14.416),
            (23.458, 14.722),
            (23.672, 14.776),
            (23.719, 14.919),
            (23.846, 14.926),
        ],
        T,
        80,
    )
    p.round((0, 0, 23.846), (0, 0, 23.943), 14.96, S, 80)
    pane = Part("Clerestory")
    window(pane, 0, 2.267, 0.1, 3.146, plain=True)
    for j in range(20):
        t = j * pi / 10
        pane.put(14.55 * sin(t), -24.3 + 14.55 * cos(t), 19.105, -18 * j)
    p = Part("CopperDome")
    p.put(0, -24.3)

    def ringpoint(i, t):
        a = i * 1.097 / 16
        r = 16.48 * sin(1.097 - a)
        return (r * cos(t), r * sin(t), 23.85 + 16.48 * (cos(1.097 - a) - cos(1.097)))

    profile = [(ringpoint(i, 0)[2], ringpoint(i, 0)[0]) for i in range(15)]
    p.turn(0, 0, profile, R, 80)
    for j in range(40):
        t = pi * j / 20
        for i in range(14):
            p.bar(ringpoint(i, t), ringpoint(i + 1, t), 0.067, 0.095, K)
        p.round(
            (14.538 * cos(t), 14.538 * sin(t), 23.861),
            (14.538 * cos(t), 14.538 * sin(t), 24.921),
            0.036,
            K,
            6,
        )
        for z in [24.394, 24.875]:
            p.bar(
                (14.538 * cos(t), 14.538 * sin(t), z),
                (14.538 * cos(t + pi / 20), 14.538 * sin(t + pi / 20), z),
                0.063,
                0.052,
                K,
            )
    for i in range(9, 14):
        z, r = profile[i]
        zz, rr = profile[i + 1]
        drum(p, 0, 0, z + 0.061, zz + 0.061, r, rr, "Rime", 80)
    z = profile[-1][0]
    p.turn(
        0,
        0,
        [(z - 0.13, 2.32), (z + 0.21, 2.242), (z + 0.288, 2.457), (z + 0.391, 2.46), (z + 0.64, 0.366)],
        R,
        48,
    )
    p.round((0, 0, z + 0.44), (0, 0, z + 0.69), 2.174, S, 48, 0.308)
    hall = bay("GalleryApsis", "hall")
    for s in signs:
        for i in range(9):
            t = pi * i / 9

            def edge(t):
                return (s * (29.8 + 10.636 * sin(t)), -49 + 10.636 * cos(t))

            a, b = edge(t), edge(t + pi / 9)
            axis(hall, a if s == 1 else b, b if s == 1 else a, 1)
        axis(hall, (31 * s, -91.9 if s < 0 else -59.16), (31 * s, -59.16 if s < 0 else -91.9), 8)
        x = 31 * s
        axis(hall, (x if s > 0 else -16, -91.9), (16 if s > 0 else x, -91.9), 4)
    p = single("GardenRoofs")
    for s in signs:
        p.round((29.8 * s, -49, 14.773), (29.8 * s, -49, 17.789), 10.99, S, 36, 1.361)
        p.round((29.8 * s, -49, 17.687), (29.8 * s, -49, 17.949), 1.363, R, 32)
        roof(p, min(16 * s, 31 * s), max(16 * s, 31 * s), -92, -59.29, 14.885, 2.517)
    roof(p, -30, 30, -59.48, -38.22, 14.885, 3.32)
    roof(p, -16.7, 16.7, -92, -59.28, 18.37, 11.347, True)
    # The clerestory is a curb, not a solid block above the amphitheatre.
    for sign in signs:
        at(p, 16.49 * sign, -75.5, 14.611, 0.42, 32.997, 3.734, W)
        at(p, 0, -75.5 + 16.28 * sign, 14.611, 32.58, 0.412, 3.734, W)
        for z in [15.01, 17.92]:
            at(p, 16.59 * sign, -75.5, z, 0.367, 33.228, 0.211, T)
            at(p, 0, -75.5 + 16.39 * sign, z, 32.884, 0.373, 0.211, T)
    # Rear semicircle. The shallower radius follows the courtyard survey, not a second dome.
    for i in range(13):

        def end(j):
            return (16 * cos(j * pi / 13), -91.93 - 14.86 * sin(j * pi / 13))

        axis(hall, end(i), end(i + 1), 1)

    def apse(r, h):
        return [(r * cos(j * pi / 32), -91.92 + 0.9287 * r * sin(j * pi / 32), h) for j in range(32, 65)]

    skin(p, [apse(16.428, 14.721), apse(0.91, 17.606)], R)
    skin(p, [apse(16.314, 14.854), apse(0.936, 17.721)], S)
    for a, b in zip(apse(16.418, 14.813)[::4], apse(0.895, 17.723)[::4]):
        p.bar(a, b, 0.112, 0.105, "Rime")


def estate():
    fence = Part("Interlace")
    leaf = Part("Gate")
    wicket = Part("Wicket")
    for p, w in [(fence, 4), (leaf, 3.8), (wicket, 1.63)]:
        if p == fence:
            at(p, 0, 0, 0, w, 0.618, 0.829, G)
            at(p, 0, 0, 0.79, w, 0.677, 0.106, G)
            at(p, 0, 0, 0.896, w, 0.691, 0.048, S)
        else:
            at(p, 0, 0, 0.196, w, 0.13, 0.726, K)
            n = 5 if p == leaf else 3
            for j in range(n):
                at(p, (j + 0.5 - n / 2) * w / n, 0.078, 0.264, w / n - 0.067, 0.062, 0.552, B)
                at(p, (j + 0.5 - n / 2) * w / n, 0.116, 0.318, w / n - 0.159, 0.042, 0.431, K)
            if p == leaf:
                for s in signs:
                    ring(p, s * 1.214, -0.036, 2.246, 0.286, 0.078, 0.059, K, 20, -0.94, 4.644)
                    p.bar((s * 1.23, 0, 2.537), (s * 0.131, 0, 2.009), 0.069, 0.074, K)
                    oval(p, s * 0.493, 0, 2.111, 0.154, 0.093, 0.076, B)
                oval(p, 0, 0, 2.183, 0.092, 0.093, 0.284, B)
        for z in [0.922, 1.113, 1.864, 2.052]:
            at(p, 0, 0, z, w, 0.108, 0.053, K)
        n = round(w / 0.571)
        for j in range(n):
            x = (j + 0.5 - n / 2) * w / n
            for z in [1.046, 1.982]:
                ring(p, x, -0.022, z, 0.066, 0.044, 0.023, K, 10, 0, 2 * pi)
            ring(p, x, -0.022, 1.512, 0.346, 0.052, 0.037, K, 24, 0, 2 * pi)
            for s in signs:
                p.round((x, s * 0.023, 1.512), (x, s * 0.083, 1.512), 0.071, B, 8, 0.047)
        for t in signs:
            at(p, t * (w / 2 - 0.038), 0, 0.875, 0.076, 0.105, 1.196, K)
        at(p, 0, 0, 0.106, w, 0.26 if p != fence else 0.58, 1.986, None, True)
    pillar = Part("Urn")
    for z, w, h, m in [
        (0, 1.146, 0.865, G),
        (0.853, 0.945, 1.225, G),
        (1.957, 1.016, 0.138, T),
        (2.09, 1.114, 0.161, D),
        (2.242, 1.154, 0.071, S),
    ]:
        at(pillar, 0, 0, z, w, w * 0.877, h, m)
    at(pillar, 0, 0, 0, 1, 1, 2.318, None, True)
    pillar.turn(
        0,
        0,
        [
            (2.286, 0.267),
            (2.36, 0.311),
            (2.482, 0.151),
            (2.574, 0.309),
            (2.716, 0.434),
            (2.927, 0.458),
            (2.964, 0.39),
            (3.001, 0.476),
            (3.074, 0.47),
            (3.138, 0.283),
        ],
        B,
        22,
    )
    pillar.round((0, 0, 3.137), (0, 0, 3.229), 0.414, S, 20, 0.113)
    for i in range(12):
        t = i * pi / 6
        oval(pillar, 0.41 * cos(t), 0.41 * sin(t), 2.772, 0.053, 0.061, 0.118, B)
    guard = Part("GuardPylon")
    at(guard, 0, 0, -0.17, 3.37, 3.066, 5.234, W, True)
    for z, w, h, m in [
        (0, 3.49, 0.89, G),
        (0.89, 3.58, 0.116, D),
        (4.112, 3.47, 0.217, T),
        (4.443, 3.69, 0.184, T),
        (4.617, 3.756, 0.084, S),
    ]:
        at(guard, 0, 0, z, w, w - 0.285, h, m)
    # Semicircular top springing from the upper cornice (postcards 1900s).
    for i in range(16):
        lo = i * pi / 16
        hi = (i + 1) * pi / 16
        guard.solid(
            [
                (x, y, 5.064 + z)
                for y in [-1.532, 1.532]
                for x, z in [(0, 0), (1.382 * cos(hi), 1.382 * sin(hi)), (1.382 * cos(lo), 1.382 * sin(lo))]
            ],
            [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)],
            W,
        )
    ring(guard, 0, -1.663, 5.064, 1.38, 3.326, 0.083, R, 28)
    ring(guard, 0, -1.668, 5.064, 1.462, 3.336, 0.068, S, 22, 0.388, pi - 0.388)
    at(guard, 0, 0, 4.918, 3.452, 3.277, 0.145, T)
    for x in [-1.395, 1.395]:
        at(guard, x, 0, 1.097, 0.337, 3.158, 2.973, D)
        at(guard, x, 0, 3.893, 0.398, 3.182, 0.259, T)
    for s in signs:
        ring(guard, 0, 1.537 * s - 0.048, 5.064, 1.216, 0.1, 0.132, T, 24)
        ring(guard, 0, 1.548 * s - 0.046, 5.064, 1.123, 0.094, 0.069, D, 24)
        at(guard, 0, 1.531 * s, 5.071, 2.322, 0.153, 0.104, D)
        guard.round((0, s * 1.493, 3.101), (0, s * 1.567, 3.101), 0.53, F, 24)
        ring(guard, 0, 1.534 * s - 0.067, 3.101, 0.514, 0.146, 0.114, T, 24, 0, 2 * pi)
        at(guard, 0.0, 1.57 * s, 2.57, 0.065, 0.057, 1.072, K)
        at(guard, 0.0, 1.57 * s, 3.08, 1.041, 0.051, 0.056, K)
        at(guard, s * 1.684, 0, 0.29, 0.125, 1.794, 2.992, A)
        at(guard, s * 1.802, 0, 3.214, 0.437, 2.365, 0.197, T)
    for i in range(-10, 11):
        pillar.put(i * 4.82, 58.4)
    for i in range(-10, 10):
        fence.put((i + 0.5) * 4.82, 58.4, scale=0.99)
    for s in signs:
        guard.put(s * 50.38, 58.4)
        pillar.put(s * 54.1, 58.4)
        pillar.put(s * 62.96, 58.4)
        for k in signs:
            leaf.put((58.53 + k * 3.86) * s, 56.427, yaw=90 * k * s)
        fence.put(s * 66.05, 58.4, scale=1.274 if s < 0 else 0.917)
        fence.put(s * 52.901, 58.4, scale=0.359)
        pillar.put(s * 68.943, 58.4)
    wicket.put(63.839, 58.4, scale=0.758)
    base = single("Snow")
    for a, b, l, r in [
        (-119, 128, -34, 62),
        (-107, 94, -79, -34),
        (-99, 90, -108, -79),
        (-82, 44, -114, -108),
    ]:
        base.box(a, b, l, r, -0.224, 0.12, S, True)
    drive = single("Drive")

    # Churned compacted paths, shallow ruts, and the bow of the carriage approach.
    spray = random.Random(4717)

    def trail(pts, w, z=0.143):
        # One cambered surface. The two outer strips taper under the ground sheet.
        # Avoid butt joints between straight segments and keep the path non-blocking.
        path = []
        for (x, y), (a, b) in zip(pts, pts[1:]):
            n = max(1, ceil(hypot(a - x, b - y) / 0.923))
            path.extend(Vector((x + (a - x) * i / n, y + (b - y) * i / n, z)) for i in range(n))
        path.append(Vector((*pts[-1], z)))
        up = Vector(AZ)
        bank = w * 0.5
        previous = None
        for i, p in enumerate(path):
            q = path[min(i + 1, len(path) - 1)]
            d = (q - path[max(i - 1, 0)]).normalized()
            n = up.cross(d)
            height = spray.uniform(-0.002, 0.002)
            row = []
            for side in (-1, 1):
                edge = bank + spray.uniform(-0.225, 0.21)
                offsets = [
                    (edge - spray.uniform(0.13, 0.46), height),
                    (edge, spray.uniform(0.012, 0.061)),
                    (edge + spray.uniform(0.215, 0.571), -0.038),
                ]
                if side == -1:
                    offsets.reverse()
                for radius, h in offsets:
                    row.append(tuple(p + n * (side * radius) + up * h))
            if previous:
                for j, tint in enumerate(("Rime", "Rime", "PackedSnow", "Rime", "Rime")):
                    drive.solid(
                        [previous[j], row[j], row[j + 1], previous[j + 1]],
                        [(0, 1, 2), (0, 2, 3)],
                        tint,
                    )
            previous = row
            if i + 1 == len(path):
                break

            def patch(centre, long, short, tone, rise):
                # Variable radial profile gives each remnant of snow a tapered edge.
                v = [tuple(centre + up * rise)]
                for j in range(9):
                    theta = (j + spray.uniform(-0.19, 0.19)) * 2 * pi / 9
                    delta = long * cos(theta) * d + short * sin(theta) * n
                    v.append(tuple(centre + delta * spray.uniform(0.68, 1.24) - up * 0.004))
                drive.solid(v, [(0, j + 1, (j + 1) % 9 + 1) for j in range(9)], tone)

            for side in signs:
                if w > 3 and spray.random() < 0.86:
                    rut = 0.745 + 0.093 * sin(i * 0.25) + spray.uniform(-0.068, 0.068)
                    patch(
                        p.lerp(q, spray.uniform(0.17, 0.67)) + side * n * rut,
                        spray.uniform(0.341, 1.138),
                        spray.uniform(0.059, 0.142),
                        "Rut",
                        spray.uniform(0.004, 0.009),
                    )
                for j in range(spray.randrange(1, 4)):
                    offset = side * spray.uniform(0.117, bank) * n
                    patch(
                        p.lerp(q, spray.random()) + offset,
                        spray.uniform(0.089, 0.545),
                        spray.uniform(0.057, 0.215),
                        "Rime",
                        spray.uniform(0.008, 0.023),
                    )

    trail(
        [
            (58.49, 62),
            (58.49, 48),
            *[(58.49 * cos(i * pi / 40), 48 - 36.682 * sin(i * pi / 40)) for i in range(1, 41)],
            (-58.49, 62),
        ],
        7.663,
    )
    trail([(-58.49, 50), (58.49, 50)], 4.353, 0.14)
    trail([(0, 50), (0, 9)], 3.573, 0.151)
    for s in signs:
        trail([(s * 58.49, 37), (s * 63.19, 37)], 4.22)
        trail([(s * 37, 2), (s * 37, 17.92)], 2.532)
        trail(
            [(s * 72, -34), (s * 62, -42), (s * 53, -51), (s * 52, -65), (s * 67, -80), (s * 81, -85)],
            3.811,
        )
    trail([(-84, -55), (-50, -55), (-47, -63), (-48, -72), (-78, -89), (-75, -107)], 2.655)
    trail(
        [(78, -48), (53, -51), (49, -64), (44, -83), (35, -98), (18, -108), (1, -110), (-39, -109)],
        3.18,
        0.148,
    )
    pad = single("Parterre")
    for s in signs:
        for i in range(25):
            t = i * pi / 52

            def curve(a):
                return (s * (2.59 + 50.574 * sin(a)), 46.689 - 30.547 * cos(a), 0.2)

            pad.bar(curve(t), curve(t + pi / 52), 0.227, 0.163, "Rime")
        for x in [2.59, 53.174]:
            at(
                pad,
                s * x,
                46.725 if x > 4 else 31.433,
                0.126,
                0.226,
                0.237 if x > 4 else 30.572,
                0.147,
                "Rime",
            )
        at(pad, s * 27.86, 46.703, 0.126, 50.51, 0.205, 0.135, "Rime")
    rng = random.Random(191712)
    dr = Part("Drift")
    for i in range(6):
        oval(
            dr,
            rng.uniform(-1, 1),
            rng.uniform(-0.592, 0.592),
            -0.019,
            rng.uniform(0.85, 1.638),
            rng.uniform(0.441, 0.852),
            rng.uniform(0.135, 0.328),
            S,
            9,
        )
    trees = [tree(i) for i in range(5)]
    for s in signs:
        for j in range(5):
            x = (10.97 + 8.773 * j) * s
            dr.put(x, 42.849, 0.114, j * 29)
        for y in range(-42, -103, -9):
            for j in [0, 1, 2]:
                x = (71.1 + 8.61 * j + rng.uniform(-3.7, 3.7)) * s
                yy = y + rng.uniform(-3, 3)
                if abs(y + 55) < 7 or -91 < yy < -76:
                    continue
                rng.choice(trees).put(x, yy, 0.118, rng.randrange(360))
                dr.put(x, yy, 0.119, rng.randrange(360))
        for j in range(43):
            x = s * rng.uniform(6, 89)
            y = rng.uniform(-104, -36)
            if abs(x) > 42 and (abs(x) > 64 or y > -79):
                dr.put(x, y, 0.115, rng.randrange(360))
        for j in range(9):
            dr.put(s * (6 + j * 4.988), 57.312, 0.121, rng.uniform(-7, 7), scale=1.32)
        for j in range(10):
            dr.put(s * 61.692, 7.7 + j * 2.569, 0.121, 88)
    for x, y in [
        (47, -44),
        (63, -58),
        (62, -69),
        (54, -76),
        (45, -92),
        (34, -105),
        (-55, -41),
        (-59, -51),
        (-44, -69),
        (-62, -76),
        (-74, -95),
        (-85, -37),
        (-37, -103),
        (-27, -103),
    ]:
        rng.choice(trees).put(x, y, 0.12, rng.randrange(360))


def wall(p, x, y, w, d, h=7, m=M, z=H):
    at(p, x, y, z, w, d, h, m, True)
    if z != H:
        return
    a, b = (w + 0.158, d + 0.16)
    for base, hei, ex, mat in [
        (0, 0.179, 0.045, A),
        (0.175, 0.793, 0.0, T),
        (0.973, 0.111, 0.072, D),
        (1.084, 0.044, 0.085, M),
        (h - 0.46, 0.196, 0.03, T),
        (h - 0.265, 0.083, 0.086, D),
        (h - 0.182, 0.178, 0.171, T),
    ]:
        at(p, x, y, H + base, a + ex, b + ex, hei, mat)


def steps(p, x, y, width, n, rise, run, start, mat=G):
    for i in range(n):
        at(p, x, y - (i + 0.5) * run, start - 0.15, width, run + 0.001, 0.15 + (i + 1) * rise, mat, True)
        at(p, x, y - i * run, start + (i + 1) * rise - 0.04, width + 0.012, 0.044, 0.039, B)
    for s in signs:
        xx = x + s * (width / 2 - 0.078)
        for i in range(0, n + 1, 2):
            z = start + (i + 1) * rise
            p.turn(
                xx,
                y - i * run,
                [
                    (z - 0.187, 0.059),
                    (z + 0.18, 0.042),
                    (z + 0.29, 0.076),
                    (z + 0.531, 0.042),
                    (z + 0.88, 0.058),
                ],
                A,
                8,
            )
        p.bar(
            (xx, y, start + rise + 0.89), (xx, y - run * n, start + rise * (n + 1) + 0.89), 0.137, 0.128, A
        )
        at(p, xx, y - run * n / 2, start, 0.167, run * n, 1 + n * rise, None, True)


def pendant():
    p = Part("I_Pendant")
    p.turn(
        0,
        0,
        [
            (0, 0.102),
            (0.29, 0.326),
            (0.542, 0.114),
            (0.644, 0.269),
            (0.769, 0.101),
            (1.87, 0.056),
            (2.36, 0.222),
            (2.47, 0.078),
            (3.62, 0.038),
        ],
        B,
    )
    for j in range(12):
        t = j * pi / 6

        def arm(r, h):
            return (r * cos(t), r * sin(t), h)

        for a, b in [
            ((0, 0.63), (0.592, 0.468)),
            ((0.592, 0.468), (0.878, 0.674)),
            ((0.878, 0.674), (0.971, 0.931)),
            ((0.878, 0.674), (0.689, 0.996)),
            ((0.689, 0.996), (0.31, 1.392)),
            ((0.31, 1.392), (0, 2.284)),
        ]:
            p.round(arm(*a), arm(*b), 0.024, B, 7)
        p.round(arm(0.971, 0.935), arm(0.971, 1.048), 0.064, B, 9, 0.126)
        oval(p, *arm(0.971, 1.198), 0.096, 0.096, 0.165, T)
        oval(p, *arm(0.618, 0.377), 0.062, 0.062, 0.157, SK)
    return p


def axis_rooms():
    p = single("I_Vestibule")
    # Square vestibule with replaceable side portals. Limits and openings keyed to A20060.
    at(p, 0, -6.16, 0.44, 12.282, 10.972, 0.4, M, True)
    at(p, 0, -6.217, 7.236, 12.37, 11.576, 0.36, T)
    for i in range(-4, 5):
        for j in range(7):
            if (i + j) % 2 == 0:
                at(p, i * 1.407, -1.616 - j * 1.509, H, 1.401, 1.502, 0.011, "Lime")
    for s in signs:
        wall(p, s * 6.459, -3.18, 0.387, 4.876, 6.42)
        wall(p, s * 6.459, -9.821, 0.387, 3.575, 6.42)
        wall(p, s * 4.426, -11.477, 4.496, 0.359, 6.42)
        wall(p, s * 6.459, -6.818, 0.387, 2.48, 2.31, T, H + 4.132)
        at(p, s * 4.201, -6.11, 7.071, 0.317, 10.68, 0.176, D)
        # If the external walls are absent the vestibule is still enclosed at the sides.
        wall(p, s * 4.062, -0.966, 4.934, 0.32, 6.42)
        for y in [-2.167, -5.192, -8.483, -10.663]:
            at(p, s * 6.158, y, H, 0.298, 0.628, 6.119, T)
            at(p, s * 6.084, y, 6.507, 0.451, 0.911, 0.341, D)
    for y in [-2.442, -9.612]:
        at(p, 0, y, 7.066, 8.52, 0.279, 0.177, D)
    at(p, 0, -11.47, H + 4.979, 4.45, 0.42, 1.58, T)
    at(p, 0, -13.077, 0.438, 5.07, 2.88, 0.402, M, True)
    at(p, 0, -13.21, 5.81, 5.07, 3.24, 0.362, M)
    for s in signs:
        wall(p, s * 2.489, -13.21, 0.488, 3.25, 4.98, T)
    p = single("I_Rotunda")
    at(p, 0, -25.34, 0.437, 22.864, 21.82, 0.403, O, True)
    for s in signs:
        wall(p, 3.732 * s, -14.629, 3.112, 0.578, 13.6)
        for j in signs:
            wall(p, 11.071 * s, -25.281 + j * 3.48, 0.614, 4.27, 13.6)
        wall(p, 11.071 * s, -25.281, 0.614, 2.79, 9.383, T, H + 4.213)
        at(p, 11.086 * s, -25.294, 0.441, 1.21, 3.143, 0.399, O, True)
        at(p, s * 3.974, -36.017, H, 2.346, 0.581, 13.561, M, True)
        for j in signs:
            a = (5.003 * s, -25.3 + 10.66 * j)
            b = (11.071 * s, -25.3 + 5.276 * j)
            for z, h, w, m in [
                (H, 13.56, 0.697, C),
                (H, 0.237, 0.992, A),
                (H + 0.221, 0.897, 0.848, M),
                (H + 1.092, 0.147, 0.96, D),
                (9.622, 0.348, 0.811, T),
            ]:
                p.bar((*a, z + h * 0.5), (*b, z + h * 0.5), w, h, m)
            unit = (Vector(b) - Vector(a)).normalized()
            perp = Vector((-unit.y, unit.x)) * 0.304
            p.c.append(
                [
                    (*v, z)
                    for z in [H, 14.4]
                    for v in [Vector(a) - perp, Vector(b) - perp, Vector(b) + perp, Vector(a) + perp]
                ]
            )
            for k in [0.066, 0.94]:
                v = Vector(a).lerp(Vector(b), k) * 1
                at(p, v.x - 0.334 * s, v.y - 0.422 * j, H, 0.775, 0.737, 8.749, M)
                at(p, v.x - 0.334 * s, v.y - 0.422 * j, 9.502, 0.852, 0.856, 0.31, D)
    at(p, 0, -14.61, 5.814, 4.36, 0.588, 8.621, T)
    at(p, 0, -36.017, 10.283, 6.112, 0.663, 4.189, T)
    # Inlaid circular floor and radial coffers, shallow inner vault under the outer drum.
    for i in range(48):
        a = i * pi / 24
        b = (i + 1) * pi / 24

        def pt(t, r, z):
            return (r * cos(t), -25.3 + r * sin(t), z)

        for r, w, m in [(1, 0.17, D), (2, 0.21, A), (7.495, 0.177, A), (7.873, 0.056, M), (8.2, 0.295, A)]:
            p.bar(pt(a, r, H + 0.009), pt(b, r, H + 0.009), w, 0.012, m)
        p.bar(pt(a, 2.072, H + 0.008), pt(a, 7.462, H + 0.008), 0.024, 0.012, D)
        if i % 2 == 0:
            p.bar(pt(a, 9.98, 10.23), pt(a, 3.104, 13.438), 0.22, 0.13, T)
            p.bar(pt(a, 3.104, 13.438), pt(a, 1.701, 13.65), 0.23, 0.158, M)
    for z, r, zz, rr, m in [
        (9.62, 13, 9.702, 10.127, M),
        (9.702, 10.127, 9.885, 10.122, D),
        (9.885, 10.122, 10.223, 9.884, M),
        (10.223, 9.884, 13.552, 3.091, T),
        (13.552, 3.091, 13.772, 1.332, M),
    ]:
        drum(p, 0, -25.3, z, zz, r, rr, m, 72, True)
    p.round((0, -25.3, 13.703), (0, -25.3, 13.863), 1.69, SK, 48)
    # Short screen between the two historical halls.
    at(p, 0, -38.375, 0.39, 11.049, 4.25, 0.45, O, True)
    at(p, 0, -38.428, 10.17, 11.219, 4.576, 0.45, T)
    for s in signs:
        wall(p, s * 5.513, -38.425, 0.461, 4.672, 10.03)
    lamp = pendant()
    lamp.put(0, -6, 3.614)
    lamp.put(0, -25.3, 10.101)
    col = order("I_Ionic", 8.211, 0.463, True)
    for x in [-4.33, -1.698, 1.698, 4.33]:
        col.put(x, -38, H)
    for s in signs:
        col.put(s * 1.633, -15.08, H)
    # West and east remain unnamed where the 1911 plans lack a legible label.
    p = single("I_Corridors")
    offices = single("I_SideRooms")
    stair = single("I_Staircases")
    # Panelled door reveals at both study entrances. Leaves stand open against the wall.
    panel = Part("I_PanelDoor")
    for s in signs:
        at(panel, s * 1.293, 0, H, 0.166, 0.742, 4.208, O)
        at(panel, s * 1.412, 0, H, 0.099, 0.833, 4.306, D)
        at(panel, s * 1.952, 0.401, H + 0.031, 1.195, 0.132, 3.933, A, True)
        for k in range(3):
            at(panel, s * 1.943, 0.488, 1.038 + k * 1.247, 1.033, 0.132, 1.122, O)
            at(panel, s * 1.943, 0.574, 1.143 + k * 1.247, 0.824, 0.069, 0.94, A)
        oval(panel, s * 2.381, 0.649, 1.985, 0.054, 0.096, 0.063, B)
    at(panel, 0, 0, H + 3.99, 2.944, 0.817, 0.168, O)
    at(panel, 0, 0, H + 4.195, 3.222, 1.04, 0.121, M)
    for s in signs:
        for y in (-23.669, -33.445):
            panel.put(s * 19.378, y, 0, -s * 90)
    for s in signs:
        at(p, s * 20.526, -20.56, 0.446, 18.19, 39.27, 0.394, O, True)
        at(p, s * 20.526, -20.56, 7.728, 18.19, 39.27, 0.411, T)
        at(p, s * 8.784, -7.67, 0.445, 5.294, 13.49, 0.395, O, True)
        at(p, s * 8.784, -7.67, 7.728, 5.294, 13.49, 0.411, T)
        at(p, s * 8.478, -38.309, 0.445, 5.906, 4.114, 0.395, O, True)
        at(p, s * 8.478, -38.309, 7.728, 5.906, 4.114, 0.411, T)
        wall(p, s * 18.137, -1.194, 23.063, 0.414)
        wall(p, s * 29.503, -20.42, 0.416, 38.67)
        wall(p, s * 18.143, -4.984, 23.212, 0.39)
        wall(p, s * 10.445, -9.214, 7.914, 0.419)
        wall(p, s * 14.113, -14.315, 0.438, 10.59)
        wall(p, s * 16.709, -19.502, 5.077, 0.54)
        wall(p, s * 16.993, -9.205, 5.447, 0.426, 1.141, M, H + 5.84)
        wall(p, s * 11.431, -22.027, 0.387, 4.196)
        for j in signs:
            wall(p, s * 11.431, -25.281 + 3.46 * j, 0.418, 4.213)
        wall(p, s * 11.401, -35.195, 0.491, 9.568)
        wall(p, s * 11.415, -25.281, 0.416, 2.881, 2.954, M, H + 4.107)
        wall(p, s * 25.075, -9.217, 9.159, 0.44)
        wall(p, s * 20.516, -5.275, 0.392, 2.727)
        for y1, y2 in [(-8.064, -22.4), (-24.928, -32.319), (-34.568, -40.12)]:
            wall(p, s * 19.378, (y1 + y2) / 2, 0.456, y1 - y2)
        for y in [-23.66, -33.462]:
            wall(p, s * 19.378, y, 0.456, 2.665, 3.01, T, H + 4.081)
        for y in [-28.766, -39.994]:
            wall(offices, s * 24.422, y, 10.425, 0.424)
        wall(offices, s * 25.018, -6.623, 0.446, 5.144)
        for y in [-14.632, -20.718, -26.935, -31.226, -37.72]:
            at(offices, s * 29.196, y, 2.012, 0.07, 2.289, 3.192, SK)
            for z in [1.804, 5.22]:
                at(offices, s * 29.11, y, z, 0.307, 2.61, 0.173, T)
            for k in range(-2, 3):
                at(offices, s * 29.152, y + 0.551 * k, 1.93, 0.11, 0.061, 3.32, T)
            for k in range(1, 5):
                at(offices, s * 29.139, y, 1.91 + k * 0.662, 0.132, 2.258, 0.057, T)
        # One accessible lower flight at each of the two marks on the plan.
        steps(stair, 16.817 * s, -10, 4.122, 20, 0.17, 0.36, H, M)
        at(stair, s * 16.817, -18.298, 3.84, 4.12, 2.205, 0.4, M, True)
    return col, lamp


def catherine(col, lamp):
    p = single("I_Catherine")
    # 59.60 m straight length plus 2 x 7.45 m semicircular ends.
    p.box(-29.8, 29.8, -59.61, -40.5, 0.41, H, O, True)
    at(p, 0, -49.719, 13.966, 60.18, 19.877, 0.402, T)
    for s in signs:
        for a, b in [(5.352, 12.76), (18.378, 29.811)]:
            wall(p, s * (a + b) / 2, -40.532, b - a, 0.53, 13.16)
        wall(p, s * 15.61, -40.532, 5.747, 0.53, 8.29, T, H + 4.874)
        at(p, s * 15.627, -40.31, 0.397, 5.776, 0.537, 0.443, O, True)
        wall(p, s * 17.159, -59.363, 25.404, 0.477, 13.16)
        wall(p, s * 3.061, -59.29, 2.857, 0.45, 13.16)
        for y in [-40.94, -56.042, -59.032]:
            for z, w, h, m in [
                (9.051, 1.367, 0.207, M),
                (9.252, 1.213, 0.56, T),
                (9.8, 1.477, 0.178, D),
                (9.978, 1.604, 0.168, T),
                (13.305, 1.439, 0.191, D),
                (13.497, 1.613, 0.262, T),
            ]:
                at(p, s * 14.92, y, z, 29.84, w, h, m)
    at(p, 0, -59.29, 7.994, 3.535, 0.538, 6.011, T)
    # Four columns appear in the opening of the domed hall. 18 pairs form the southern screen.
    for i in range(18):
        x = (i - 8.5) * 3.404
        for y in (-55.904, -58.854):
            col.put(x, y, H)
        if abs(x) > 5.25 and not 12.371 < abs(x) < 18.68:
            col.put(x, -40.939, H)
        for y in [-41.016, -59.036]:
            p.round((x, y - 0.122, 11.774), (x, y + 0.122, 11.774), 0.921, SK, 32)
            ring(p, x, y - 0.204, 11.774, 0.921, 0.409, 0.143, M, 32, 0, 2 * pi)
            for theta in range(4):
                a = theta * pi / 4
                p.bar(
                    (x - 0.92 * cos(a), y + 0.146, 11.774 - 0.92 * sin(a)),
                    (x + 0.92 * cos(a), y + 0.146, 11.774 + 0.92 * sin(a)),
                    0.046,
                    0.044,
                    D,
                )
    for s in signs:
        for y in [-48 + 5.556 * s, -48 + 3.234 * s]:
            at(p, 0, y, H + 0.004, 59.6, 0.144, 0.012, A)
        for z, w, h, m in [
            (H, 7.45, 13.2, M),
            (H, 7.26, 0.322, A),
            (H + 0.322, 7.39, 0.943, T),
            (9.037, 7.142, 0.992, T),
            (13.527, 7.009, 0.466, D),
        ]:
            for j in range(16):

                def point(j, r):
                    a = j * pi / 16
                    return (s * (29.8 + r * sin(a)), -47.95 + r * cos(a))

                a, b = point(j, w), point(j + 1, w)
                p.bar((*a, z + h * 0.5), (*b, z + h * 0.5), 0.371, h, m)
                if z == H and w == 7.45:
                    v = [(s * 29.8, -47.95), a, b]
                    if s > 0:
                        v.reverse()
                    p.solid([(*t, H) for t in v], [(0, 1, 2)], O)
                    p.c.append([(*t, q) for q in [0.411, H] for t in v])
                    p.c.append(
                        [
                            (*v, q)
                            for q in [H, H + 5.088]
                            for v in [a, b, point(j + 1, 7.679), point(j, 7.679)]
                        ]
                        if s > 0
                        else [
                            (*v, q)
                            for q in [H, H + 5.088]
                            for v in [b, a, point(j, 7.679), point(j + 1, 7.679)]
                        ]
                    )
        for i in range(1, 8):
            a = pi * i / 8
            x = s * (29.8 + 6.85 * sin(a))
            y = -47.95 + 6.85 * cos(a)
            col.put(x, y, H, 180 * i / 8 * s)
            for z, r, h in [(2.006, 0.842, 5.345), (10.651, 0.769, 2.041)]:
                p.bar(
                    (x + 0.46 * s * sin(a) - r * cos(a), y + 0.46 * cos(a) + r * s * sin(a), z + h * 0.5),
                    (x + 0.46 * s * sin(a) + r * cos(a), y + 0.46 * cos(a) - r * s * sin(a), z + h * 0.5),
                    0.054,
                    h,
                    SK,
                )
        wall(p, s * 29.774, -57.435, 0.36, 4.459, 13.15)
        p.round((s * 29.8, -47.95, 13.972), (s * 29.8, -47.95, 14.279), 7.642, T, 48)
    for i in range(-4, 5):
        x = i * 7.017
        lamp.put(x, -48.11, 9.491)
        p.round((x, -48.11, 12.98), (x, -48.11, 14.025), 0.046, B)
        for d, w in [(0, 6.898), (0.221, 6.323)]:
            for s in signs:
                at(p, x + w * s / 2, -48.017, 13.775 + d * 0.269, 0.136, 13.289 - 2 * d, 0.209, D)
                at(p, x, -48.017 + s * (6.644 - d), 13.775 + d * 0.269, w, 0.129, 0.222, D)
    for j in range(-16, 17):
        at(p, j * 1.704, -48.017, H + 0.001, 0.038, 12, 0.011, A)
    for j in range(-3, 4):
        at(p, 0, -48.017 + j * 1.699, H + 0.003, 57.709, 0.031, 0.013, A)


def chamber():
    p = single("I_Duma")
    # Rear entrance at the top of the rake, front rostrum on the garden side.
    steps(p, 0, -56.556, 2.19, 15, 0.16, 0.35, H, M)
    p.box(-16.58, 16.58, -63, -61.806, 2.832, 3.24, O, True)
    p.box(-1.175, 1.175, -61.812, -61.792, 2.832, 3.24, O, True)
    vs = [
        (x, y, z + (y + 86) * 2.4 / 23)
        for z in [0.381, H]
        for x, y in [(-16.58, -86), (16.58, -86), (16.58, -63), (-16.58, -63)]
    ]
    p.solid(vs, BOX, O, True)
    at(p, 0, -88.854, 0.384, 33.16, 5.712, 0.456, O, True)
    for s in signs:
        wall(p, s * 16.479, -75.729, 0.593, 31.964, 13.253)
        wall(p, s * 8.859, -61.879, 15.419, 0.583, 13.251)
        wall(p, s * 1.302, -60.561, 0.257, 2.523, 7.311)
        for y in [-86, -80, -74, -68, -63]:
            at(p, s * 16.15, y, H, 0.384, 1.185, 13.121, T)
            at(p, s * 16.06, y, 12.65, 0.687, 1.574, 0.473, D)
        # Gallery behind the tall order, visible in the Fourth Duma photograph.
        for z, w, h, m in [
            (7.227, 2.173, 0.413, M),
            (7.633, 2.247, 0.184, D),
            (7.797, 2.196, 0.13, T),
            (8.766, 2.128, 0.175, M),
        ]:
            at(p, s * 15.343, -75.867, z, w, 27.353, h, m)
        for j in range(6):
            y = -85.903 + j * 4.043
            at(p, s * 16.163, y, 9.036, 0.205, 3.396, 3.784, "Shadow")
            at(p, s * 15.923, y, 6.964, 0.751, 3.277, 0.296, T)
            for k in range(1, 12):
                yy = y - 2.021 + k * 0.337
                p.turn(
                    s * 14.458,
                    yy,
                    [(7.882, 0.089), (8.019, 0.051), (8.213, 0.097), (8.603, 0.044), (8.803, 0.082)],
                    M,
                    7,
                )
            for d in signs:
                at(p, s * 15.791, y + d * 1.27, 6.47, 1.164, 0.242, 0.578, T)
        for j in range(12):
            y = -86.91 + j * 2
            at(p, s * 16.037, y, 5.812, 0.134, 0.192, 0.511, B)
            p.bar((s * 16.034, y, 5.863), (s * 15.666, y, 6.104), 0.044, 0.05, B)
            oval(p, s * 15.63, y, 6.221, 0.105, 0.093, 0.162, T)
    for y in [-91.24, -62.12]:
        if y < -80:
            wall(p, 0, y, 32.561, 0.658, 13.134, C)
        else:
            at(p, 0, y, 7.924, 32.561, 0.563, 6.181, M)
        for z, h, d, m in [
            (7.28, 0.261, 0.949, D),
            (7.543, 0.37, 1.073, T),
            (12.754, 0.537, 1.227, M),
            (13.328, 0.22, 1.387, D),
            (13.532, 0.551, 1.81, T),
        ]:
            at(p, 0, y, z, 32.82, d, h, m)
    # Framed wall panels behind the desk. No insignia, flags or modern screens.
    for i in range(-4, 5):
        x = i * 3.436
        at(p, x, -90.817, 3.962, 3.087, 0.186, 7.237, M)
        at(p, x, -90.698, 4.145, 2.817, 0.084, 6.845, T)
        at(p, x, -90.646, 4.295, 2.572, 0.083, 6.539, M)
        at(p, x, -90.831, 11.31, 3.078, 0.279, 1.221, T)
    for s in signs:
        for i in [9.968, 13.687]:
            x = i * s
            window(p, x, 2.535, 1.01, 3.39, False, True, -90.407, True)
            at(p, x, -90.51, 4.702, 3.233, 0.693, 0.221, M)
        x = s * 11.854
        p.round((x, -90.68, 5.421), (x, -90.392, 5.421), 0.663, B, 24)
        p.round((x, -90.38, 5.421), (x, -90.341, 5.421), 0.539, M, 24)
        for j in range(12):
            t = j * pi / 6
            p.bar(
                (x + 0.425 * cos(t), -90.322, 5.421 + 0.425 * sin(t)),
                (x + 0.5 * cos(t), -90.322, 5.421 + 0.5 * sin(t)),
                0.041,
                0.039,
                K,
            )
    col = order("I_Balcony", 12.02, 0.602, True)
    for s in signs:
        for i in range(7):
            col.put(s * 14.239, -87.926 + i * 4.043, H, 90)
        for i in range(4):
            col.put(s * (2.937 + i * 3.774), -63.712, H)
        for j in range(6):
            a = j * pi / 12

            def curve(u):
                return (s * (11.711 + 4.706 * cos(u)), 13.143 + 4.768 * sin(u))

            x, z = curve(a)
            b, h = curve(a + pi / 12)
            p.bar((x, -76.491, z), (b, -76.491, h), 29.988, 0.262, M)
            for i in range(9):
                y = -90.654 + i * 3.516
                p.bar((x, y, z - 0.155), (b, y, h - 0.155), 0.286, 0.29, D)
    for y in [-91.332, -61.627]:
        at(p, 0, y, 14.064, 31.72, 0.473, 3.885, M)
    at(p, 0, -76.491, 17.832, 23.834, 30.01, 0.36, SK)
    for i in range(17):
        at(p, (i - 8) * 1.453, -76.491, 17.642, 0.094, 30.063, 0.237, M)
    for i in range(17):
        at(p, 0, -90.605 + i * 1.764, 17.608, 23.886, 0.127, 0.234, D)
    stand = single("I_Presidium")
    for j in range(6):
        at(stand, 0, -88.547 - j * 0.251, H, 17.678, 4.911 - j * 0.502, 0.148 * (j + 1), O, True)
    for i in range(21):
        x = (i - 10) * 0.693
        at(stand, x, -88.722, 1.734, 0.695, 0.569, 1.014, A, True)
        at(stand, x, -88.423, 1.858, 0.573, 0.082, 0.737, O)
        at(stand, x, -88.376, 1.956, 0.414, 0.06, 0.561, A)
    at(stand, 0, -88.727, 2.744, 14.737, 0.801, 0.138, O)
    for z, w, d, h, m in [
        (H, 2.423, 1.78, 0.417, A),
        (1.256, 2.125, 1.541, 1.241, O),
        (2.494, 2.391, 1.798, 0.151, A),
        (2.642, 2.412, 1.825, 0.077, B),
    ]:
        at(stand, 0, -86.642, z, w, d, h, m, True)
    for x in [-0.67, 0, 0.67]:
        at(stand, x, -85.846, 1.399, 0.51, 0.097, 0.94, A)
    # Empty furniture module, removable without changing the historical enclosure.
    seat = Part("I_Deputy")
    for s in signs:
        at(seat, s * 0.247, 0.038, -0.064, 0.053, 0.492, 0.678, A)
        at(seat, s * 0.247, 0.043, 0.6, 0.068, 0.547, 0.067, O)
        seat.bar((s * 0.247, 0.213, 0.439), (s * 0.247, 0.292, 0.966), 0.051, 0.06, A)
        at(seat, s * 0.223, -0.32, -0.079, 0.048, 0.067, 0.78, A)
    at(seat, 0, 0, 0.317, 0.515, 0.482, 0.091, A)
    at(seat, 0, -0.013, 0.406, 0.433, 0.398, 0.074, VLT)
    at(seat, 0, 0.249, 0.527, 0.502, 0.083, 0.466, A)
    at(seat, 0, 0.196, 0.579, 0.408, 0.064, 0.348, VLT)
    at(seat, 0, 0.257, 0.967, 0.551, 0.113, 0.055, O)
    at(seat, 0, -0.312, 0.691, 0.554, 0.184, 0.053, O)
    at(seat, 0, -0.384, 0.444, 0.528, 0.043, 0.251, A)
    at(seat, 0, -0.038, -0.087, 0.537, 0.654, 1.071, None, True)
    for i in range(24):
        if i in (8, 16):
            continue
        r = 5.1 + i * 0.894
        for j in range(46):
            a = (j + 0.5) * 0.5668 / r
            x, y = r * sin(a), r * cos(a)
            if a >= 1.17 or not 1.47 < x < 15.62 or y <= 3.4 or abs(a - 0.558) * r <= 0.95:
                continue
            if any(hypot(14.239 - x, -87.926 + j * 4.043 - (-89 + y)) < 1.093 for j in range(7)):
                continue
            if any(hypot(2.937 + j * 3.774 - x, -63.712 - (-89 + y)) < 1.093 for j in range(4)):
                continue
            for s in signs:
                seat.put(x * s, -89 + y, H + (y - 3) * 2.4 / 23, -degrees(a) * s)
    assert len(seat.places) == 788
    for s in signs:
        p.bar((1.304 * s, -85.96, H + 0.013), (1.304 * s, -63, 3.257), 0.066, 0.018, B)
    p.bar((0, -85.97, H + 0.011), (0, -63, 3.255), 2.507, 0.02, VLT)
    for j in range(23):
        y = -86 + j
        for s in signs:
            p.bar(
                (s * 1.36, y, H + j * 2.4 / 23 + 0.01),
                (s * 16.114, y, H + j * 2.4 / 23 + 0.01),
                0.035,
                0.013,
                A,
            )


front()
wings()
crown()
estate()
c, l = axis_rooms()
catherine(c, l)
chamber()
assert all(p.places for p in parts.values())
data = dict(frame=road, colors=colors, models={key: export(p) for key, p in parts.items()})
write(DOC / "layout.json", data)
print("TP17_EXPORT", len(parts), time.monotonic() - start)
