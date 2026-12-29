"""MP17 metre modules. +Y faces the square, X along the wings."""

from math import sin, cos, pi, atan2, ceil, degrees, hypot
from pathlib import Path
import sys, time, hashlib
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from mp_common import *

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
    name = "SM_MP17_" + m.key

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
        if m.key == "MediciLion" and m.mat[f.index] in ("Bronze", "Iron") and f.index >= 42:
            f.use_smooth = True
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
            ("MP17 bronze v3" if m.key == "MediciLion" else "MP17 v2", m.v, m.f, m.mat, m.c, coords)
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
    print("MP17_MESH", m.key, len(mesh.loop_triangles), len(m.c), len(m.places), "hit" if cached else "new")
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


import random

from math import sqrt, radians

W, T, G, S, F, K, A, B, D = "Ochre", "Ivory", "Granite", "Snow", "Glass", "Iron", "Wood", "Bronze", "Ashlar"
colors = {
    W: (0.76, 0.49, 0.21),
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
    "Ice": (0.38, 0.51, 0.59),
    "Roof": (0.19, 0.225, 0.23),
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


def mask(p, x, y, z, s):
    # Low relief of an antique tunic, drapery folds, face and hair.
    def q(a, b, c):
        return (x + s * a, y + s * b, z + s * c)

    oval(p, *q(0, 0, 0.81), 0.115 * s, 0.105 * s, 0.141 * s)
    oval(p, *q(0, -0.015, 0.885), 0.129 * s, 0.105 * s, 0.106 * s)
    oval(p, *q(0, 0.1, 0.80), 0.026 * s, 0.036 * s, 0.045 * s, T, 6)
    p.round(q(0, 0, 0.29), q(0, 0, 0.713), s * 0.109, T, 9, s * 0.16)
    for j in range(-2, 3):
        p.round(q(0.086 * j, 0, 0), q(0.041 * j, 0.043, 0.48), s * 0.055, T, 6, s * 0.035)
    for i in (-1, 1):
        p.round(q(0.109 * i, 0.012, 0.65), q(0.249 * i, 0.056, 0.489), 0.072 * s, T, 8, 0.055 * s)
        p.round(
            q(0.249 * i, 0.056, 0.489), q(0.35 * i, 0.093, 0.704 + 0.12 * i), 0.053 * s, T, 8, 0.034 * s
        )


def column(key, doric=False):
    p = Part(key)
    h = 10.4 if not doric else 9.7
    at(p, 0, 0, 0, 1.65, 1.65, 0.24, T)
    p.turn(
        0, 0, [(0.24, 0.77), (0.33, 0.80), (0.41, 0.69), (0.46, 0.73), (0.54, 0.65), (0.62, 0.67)], T, 40
    )
    # flute fillets, entasis, taper
    rings = []
    for z, r in [
        (0.62, 0.652),
        (1.2, 0.642),
        (3.25, 0.623),
        (5, 0.592),
        (h - 1.42, 0.533),
        (h - 1.25, 0.536),
    ]:
        rings.append(
            [
                (
                    r * (1 - 0.042 * sin(pi * (j % 5) / 5)) * cos(j * pi / 60),
                    r * (1 - 0.042 * sin(pi * (j % 5) / 5)) * sin(j * pi / 60),
                    z,
                )
                for j in range(120)
            ]
        )
    skin(p, rings, T)
    p.turn(
        0,
        0,
        [
            (h - 1.25, 0.546),
            (h - 1.18, 0.59),
            (h - 1.11, 0.546),
            (h - 0.83, 0.55),
            (h - 0.48, 0.679),
            (h - 0.33, 0.771),
            (h - 0.23, 0.816),
        ],
        T,
        32,
    )
    if not doric:
        for i in range(16):
            t = pi * i / 8

            def pt(r, a, z):
                return r * cos(t + a), r * sin(t + a), h + z

            for z, lo, hi, r in [(-1.10, 0, 0.07, 0.72), (-0.83, 0.17, 0.21, 0.83)]:
                p.round(pt(0.55, lo, z), pt(r - 0.11, hi, z + 0.325), 0.067, T, 6, 0.14)
                p.round(pt(r - 0.11, hi, z + 0.325), pt(r, hi, z + 0.28), 0.138, T, 6, 0.032)
        for i in [-1, 1]:
            for j in [-1, 1]:
                a, b = 0.65 * i, 0.65 * j
                for l in range(16):

                    def tip(angle):
                        r = 0.184 - 0.014 * angle
                        return a + r * cos(angle) * i, b + r * cos(angle) * j, h - 0.4 + r * sin(angle)

                    p.round(tip(l * 0.55), tip((l + 1) * 0.55), 0.049, T, 6)
    at(p, 0, 0, h - 0.23, 1.75, 1.75, 0.23, T)
    at(p, 0, 0, 0, 1.12, 1.12, h, None, True)
    return p


def window(p, x, w, z, h, arch=False, door=False, y=0):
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
    else:
        at(p, x, y - 0.057, a, w + 0.335, 0.42, 0.2, T)
        at(p, x, y + 0.115, a + 0.186, w + 0.601, 0.388, 0.133, T)
        at(p, x, y + 0.112, a + 0.305, w + 0.64, 0.425, 0.055, S)


def cornice(p, w, z):
    for base, d, h, mat in [
        (0, 0.17, 0.24, T),
        (0.24, 0.09, 0.71, W),
        (0.95, 0.205, 0.135, T),
        (1.08, 0.285, 0.092, T),
        (1.17, 0.23, 0.414, T),
        (1.58, 0.65, 0.14, T),
        (1.714, 0.747, 0.19, T),
        (1.903, 0.776, 0.057, S),
    ]:
        at(p, 0, d * 0.5 - 0.34, z + base, w, 0.68 + d, h, mat)
    n = round(w / 0.54)
    for j in range(n):
        at(p, (j + 0.5 - n / 2) * w / n, 0.376, z + 1.218, 0.239, 0.455, 0.36, T)
    bloom(p, 0, 0.114, z + 0.591, 0.298)


def panel(p, x, z, w):
    at(p, x, 0, z, w, 0.12, 1.38, "Lime")
    for s in [-1, 1]:
        at(p, x + s * w / 2, 0.08, z, 0.113, 0.155, 1.42, T)
        at(p, x, 0.08, z + 0.656 + s * 0.706, w + 0.11, 0.155, 0.106, T)
        mask(p, x + 0.711 * s, 0.118, z + 0.196, 0.963)
    mask(p, x, 0.123, z + 0.13, 1.134)


def bay(key, kind):
    p = Part(key)
    wing = kind in ["west", "east", "service"]
    height = {"west": 9.55, "east": 12.44, "service": 9.55}.get(kind, 17.55)
    is_end = kind == "end"
    grand = kind == "venetian"
    w = 6 if grand or is_end else 4
    at(p, 0, -0.56, -0.11, w, 0.57, height + 0.11, W, True)
    at(p, 0, -0.12, -0.14, w, 0.463, 0.833, G)
    at(p, 0, 0.051, 0.653, w, 0.44, 0.177, T)
    mid = 5.794 if wing else 6.938

    # Deep cut reveals and actual pitched spandrels above arched heads.
    def opening(z, h, b, e, width, arch=False, door=False, x=0):
        at(p, x, -0.15, b, w, 0.3, z - b, W)
        for s in [-1, 1]:
            at(p, x + (w + width) * s / 4, -0.15, z, (w - width) / 2, 0.3, e - z, W)
        if arch:
            strips(p, x, 0, z + h, width / 2, 0.31, e - z - h, W)
        else:
            at(p, x, -0.15, z + h, width, 0.3, e - z - h, W)
        window(p, x, width, z, h, arch, door)

    if kind == "west":
        opening(1.908, 4.085, 0.82, height, 1.944)
        triangular(p, 0, 0.06, 6.35, 1.45, 0.676, 0.29, T)
        for s in [-1, 1]:
            p.bar((s * 1.52, 0.265, 6.37), (0, 0.265, 7.088), 0.394, 0.118, T)
        p.turn(
            1.86,
            -0.073,
            [
                (0.84, 0.484),
                (1.18, 0.44),
                (1.36, 0.40),
                (8.64, 0.336),
                (8.98, 0.411),
                (9.22, 0.522),
                (9.55, 0.55),
            ],
            T,
            24,
        )
    else:
        opening(1.765, 2.939, 0.825, mid, 1.67, not wing)
        for j in range(12):
            z = 0.85 + j * 0.489
            if z + 0.45 >= mid:
                break
            gap = 1.095 if j in range(2, 10) else 0
            for s in [-1, 1]:
                at(p, s * (w / 4 + gap / 2), 0.02, z, w / 2 - gap, 0.073, 0.456, D)
        if not wing:
            ring(p, 0, 0.015, 4.704, 1.119, 0.053, 0.155, T)
            bloom(p, 0, 0.152, 6.25, 0.282)
        at(p, 0, 0.071, mid - 0.292, w, 0.466, 0.254, T)
        at(p, 0, 0.13, mid - 0.078, w, 0.454, 0.151, T)
        if grand:
            opening(8.27, 5.219, mid, height, 4.79, True)
            for s in [-1, 1]:
                at(p, s * 1.277, 0.021, 8.29, 0.255, 0.526, 5.21, T)
                at(p, s * 1.277, 0.042, 13.18, 0.479, 0.607, 0.308, T)
        elif wing:
            opening(mid + 0.588, height - mid - 1.69, mid, height, 1.538)
            if kind == "east":
                triangular(p, 0, 0.064, 5.06, 1.32, 0.561, 0.259, T)
                at(p, 1.804, 0.073, 0.843, 0.376, 0.49, height - 0.843, T)
        else:
            opening(8.267, 5.23, mid, height, 2.08, not is_end)
            if is_end:
                at(p, 0, 0.07, 14.889, 2.224, 0.139, 1.959, "Lime")
                bloom(p, 0, 0.201, 15.87, 0.86)
                ring(p, 0, 0.16, 15.87, 0.773, 0.18, 0.107, T, 24, 0, 2 * pi)
            else:
                panel(p, 0, 15.65, 2.91)
                at(p, 1.784, 0.041, 7.064, 0.432, 0.47, 10.48, T)
                for z, wid in [(7.13, 0.77), (7.42, 0.59), (16.93, 0.62), (17.12, 0.76), (17.35, 0.92)]:
                    at(p, 1.784, 0.177, z, wid, 0.529, 0.195, T)
            at(p, 0, 0.063, 7.852, w, 0.283, 0.232, T)
    cornice(p, w, height)
    return p


def repeat(p, a, b, n, z=0):
    x, y = a
    dx, dy = b[0] - x, b[1] - y
    w = 6 if p.key in ("CentreLight", "EndLight") else 4
    for i in range(n):
        p.put(
            x + dx * (i + 0.5) / n,
            y + dy * (i + 0.5) / n,
            z,
            degrees(atan2(dy, dx)),
            0,
            hypot(dx, dy) / n / w,
        )


def roof(key, rects, z):
    p = Part(key)
    for x1, x2, y1, y2, h in rects:
        w, d = x2 - x1, y2 - y1
        e = min(w, d) * 0.38
        rings = []
        for a, b in [(0, z - 0.142), (0, z + 0.115), (e, z + h)]:
            rings.append(
                [
                    (x, y, b)
                    for x, y in [(x1 + a, y1 + a), (x2 - a, y1 + a), (x2 - a, y2 - a), (x1 + a, y2 - a)]
                ]
            )
        skin(p, rings, "Roof")
        skin(p, [[(x, y, h + 0.058) for x, y, h in r] for r in rings[1:]], "Rime")
        for side in range(4):
            a, b = (Vector(rings[1][k % 4]) for k in (side, side + 1))
            c, f = (Vector(rings[2][k % 4]) for k in (side, side + 1))
            n = round((b - a).length / 1.26)
            for i in range(n):
                p.bar(
                    a.lerp(b, i / n) + Vector((0, 0, 0.063)),
                    c.lerp(f, i / n) + Vector((0, 0, 0.063)),
                    0.044,
                    0.053,
                    "Roof",
                )
        at(p, (x1 + x2) / 2, (y1 + y2) / 2, z - 0.238, w, d, 0.287, None, True)
    p.put(0)
    return p


def arcade(k, garden=False):
    p = Part(k)
    r = 1.289
    spring = 4.822
    for s in (-1, 1):
        a = s * (2 + r) / 2
        at(p, a, -0.463, 0.98, 2 - r, 0.926, 6.12, W, True)
        for i in range(12):
            at(p, a, 0.018, 1.08 + i * 0.487, 2 - r, 0.083, 0.46, D)
        at(p, a, 0.039, 4.708, 2 - r, 0.208, 0.204, T)
        at(p, a, 0.054, 0.886, 2 - r, 0.268, 0.496, G)
    strips(p, 0, 0, spring, r, 0.921, 2.284, W)
    ring(p, 0, 0.014, spring, r, 0.174, 0.222)
    for i in range(11):
        ring(
            p,
            0,
            0.032,
            spring,
            r + 0.24,
            0.105,
            0.32,
            T if i == 5 else D,
            2,
            pi * (i + 0.027) / 11,
            pi * (i + 0.974) / 11,
        )
    at(p, 0, 0.104, 6.023, 0.319, 0.436, 0.723, T)
    at(p, 0, -0.181, 6.731, 4, 0.93, 0.343, T)
    at(p, 0, -0.062, 7.049, 4, 0.65, 0.133, S)
    at(p, 0, -0.027, 7.155, 4, 0.19, 0.139, T)
    for j in range(9):
        p.turn(
            (j - 4) * 0.367,
            -0.037,
            [
                (7.291, 0.101),
                (7.397, 0.081),
                (7.565, 0.126),
                (7.809, 0.058),
                (7.921, 0.104),
                (7.997, 0.113),
            ],
            T,
            10,
        )
    at(p, 0, -0.028, 7.982, 4, 0.294, 0.136, T)
    at(p, 0, -0.02, 8.109, 4, 0.323, 0.063, S)
    at(p, 0, -0.069, 7.091, 4, 0.24, 1.045, None, True)
    if garden:
        at(p, 0, -0.074, 19.5, 4, 0.764, 1.57, W)
        panel(p, 0, 19.57, 3.54)
        at(p, 0, -0.083, 21.03, 4, 1.027, 0.158, T)
        at(p, 0, -0.074, 21.182, 4, 1.064, 0.074, S)
    cornice(p, 4, 17.55)
    return p


def pediment(name, w, h, decor=True):
    p = Part(name)
    r = w / 2
    triangular(p, 0, -3.3, 0, r, h, 3.46, W)
    for s in [-1, 1]:
        a = Vector((s * (r + 0.256), 0.191, 0.035))
        b = Vector((0, 0.191, h + 0.096))
        for dz, dep, height, m in [
            (0, 0.753, 0.229, T),
            (0.214, 0.943, 0.167, T),
            (0.346, 1.006, 0.122, S),
        ]:
            u = Vector((0, 0, dz))
            p.bar(a + u, b + u, dep, height, m)
        for j in range(1, round(r / 0.419)):
            v = a.lerp(b, j / round(r / 0.419))
            at(p, v.x, 0.214, v.z - 0.302, 0.222, 0.454, 0.318, T)
    if decor:
        # Mirrored seated figures with draped legs and pinions framing the heraldic shield.
        for s in [-1, 1]:

            def t(x, z, d=0.441):
                return s * x, d, z

            oval(p, *t(2.81, 1.365), 0.48, 0.276, 0.799)
            oval(p, *t(2.715, 2.307), 0.271, 0.21, 0.367)
            oval(p, *t(2.772, 2.505), 0.32, 0.224, 0.251)
            p.round(t(2.35, 1.988), t(1.81, 1.53), 0.164, T, 10, 0.131)
            p.round(t(1.81, 1.53), t(1.21, 2.38), 0.146, T, 10, 0.104)
            p.round(t(3.149, 1.89), t(3.53, 0.871), 0.184, T, 10, 0.128)
            for j in range(9):
                p.round(
                    t(3.16, 1.496, 0.29), t(4.541 + 0.197 * j, 2.546 - j * 0.16, 0.33), 0.16, T, 8, 0.043
                )
                p.round(
                    t(2.45 + j * 0.084, 0.773, 0.45), t(4.51 + j * 0.128, 0.229, 0.49), 0.158, T, 7, 0.096
                )
                p.round(
                    t(6.54 + j * 0.186, 0.239, 0.36),
                    t(8.12 + j * 0.563, 1.611 - 0.161 * j, 0.39),
                    0.104,
                    T,
                    7,
                    0.043,
                )
            for j in range(3):
                oval(p, *t(6.22 + j * 1.107, 0.822 - j * 0.108), 0.549, 0.179, 0.632 - j * 0.107)
            for j in range(7):
                p.round(
                    t(1.051, 0.647 + j * 0.272), t(1.65 + 0.089 * j, 0.95 + j * 0.299), 0.116, T, 8, 0.054
                )
        oval(p, 0, 0.393, 1.964, 1.404, 0.401, 1.648)
        oval(p, 0, 0.605, 1.953, 1.215, 0.331, 1.482, "Lime")
        bloom(p, 0, 0.949, 2, 0.924)
        for i in range(5):
            p.round((0.25 * (i - 2), 0.56, 3.324), (0.314 * (i - 2), 0.56, 3.855), 0.109, T, 9, 0.173)
    return p


def lion():
    p = Part("MediciLion")
    at(p, 0, 0, 0, 1.57, 3.76, 1.86, G, True)
    for z, w in [(0.084, 1.886), (0.361, 1.74), (1.591, 1.756), (1.799, 1.886)]:
        at(p, 0, 0, z, w, 3.928, 0.171, G)
    at(p, 0, 0, 1.96, 1.877, 3.925, 0.044, S)
    at(p, 0, 0, 1.982, 1.151, 2.97, 0.111, B)

    # Cast model. Horizontal contour sections follow the spine, with a tucked
    # abdomen, projecting cheekbones, separate eyelids, and locks swept down the neck.
    def longitudinal(sections, n=24):
        skin(
            p,
            [
                [(w * cos(i * 2 * pi / n), y, z - h * sin(i * 2 * pi / n)) for i in range(n)]
                for y, z, w, h in sections
            ],
            B,
        )

    def sweep(coords, widths, n=9, mat=B):
        pts = list(map(Vector, coords))
        bands = []
        axis = Vector(AX)
        for i, (pt, r) in enumerate(zip(pts, widths)):
            along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if abs(axis.dot(along)) > 0.98:
                axis = Vector(AZ if abs(along.z) < 0.87 else AY)
            across = along.cross(axis).normalized()
            axis = across.cross(along)
            bands.append(
                [
                    tuple(pt + (cos(j * 2 * pi / n) * axis + sin(j * 2 * pi / n) * across) * r)
                    for j in range(n)
                ]
            )
        skin(p, bands, mat)

    longitudinal(
        [
            (-1.154, 3.051, 0.105, 0.151),
            (-1.07, 3.046, 0.241, 0.287),
            (-0.888, 3.014, 0.327, 0.352),
            (-0.546, 3.026, 0.288, 0.311),
            (-0.301, 2.998, 0.279, 0.303),
            (0.121, 2.976, 0.344, 0.391),
            (0.435, 3.005, 0.381, 0.489),
            (0.682, 3.122, 0.348, 0.395),
            (0.802, 3.15, 0.279, 0.319),
        ]
    )
    longitudinal(
        [
            (0.203, 3.251, 0.281, 0.332),
            (0.463, 3.312, 0.412, 0.519),
            (0.722, 3.353, 0.451, 0.59),
            (0.955, 3.415, 0.394, 0.477),
            (1.124, 3.447, 0.312, 0.369),
            (1.263, 3.433, 0.259, 0.282),
            (1.343, 3.396, 0.194, 0.206),
        ]
    )
    # Forepaw resting on the sphere and two jointed hocks.
    oval(p, 0.277, 1.083, 2.377, 0.287, 0.287, 0.287, B, 24)
    for s in (-1, 1):
        rear = -0.87 + s * 0.107
        sweep(
            [
                (s * 0.21, rear, 3.169),
                (s * 0.232, rear + 0.054, 2.955),
                (s * 0.207, rear + 0.167, 2.751),
                (s * 0.216, rear - 0.132, 2.443),
                (s * 0.214, rear - 0.164, 2.226),
                (s * 0.214, rear - 0.061, 2.157),
            ],
            [0.149, 0.199, 0.158, 0.092, 0.081, 0.099],
            14,
        )
        raised = s == 1
        z = 2.699 if raised else 2.163
        fore = 1.042 if raised else 0.682
        sweep(
            [
                (s * 0.251, 0.318, 3.253),
                (s * 0.274, 0.362, 3.025),
                (s * 0.24, 0.338, 2.841),
                (s * 0.232, (fore + 0.366) / 2, (z + 2.831) / 2),
                (s * 0.248, fore - 0.05, z + 0.053),
                (s * 0.246, fore + 0.061, z),
            ],
            [0.129, 0.183, 0.154, 0.115, 0.083, 0.091],
            14,
        )
        for y, h in [(rear - 0.019, 2.161), (fore + 0.067, z)]:
            oval(p, s * 0.24, y, h, 0.122, 0.161, 0.086, B, 15)
            for toe in range(-1, 2):
                oval(p, s * 0.24 + toe * 0.067, y + 0.123, h - 0.017, 0.048, 0.077, 0.062, B, 10)
        oval(p, 0.301 * s, 0.995, 3.716, 0.121, 0.071, 0.147, B, 15)
        oval(p, 0.29 * s, 1.046, 3.726, 0.076, 0.035, 0.086, K, 12)
        # Eye sockets and heavy arched brows.
        oval(p, s * 0.164, 1.314, 3.512, 0.086, 0.051, 0.046, K, 14)
        oval(p, s * 0.157, 1.349, 3.503, 0.059, 0.044, 0.032, B, 14)
        sweep(
            [
                (s * 0.049, 1.355, 3.561),
                (s * 0.143, 1.354, 3.592),
                (s * 0.223, 1.297, 3.587),
                (s * 0.286, 1.205, 3.542),
            ],
            [0.038, 0.052, 0.045, 0.009],
        )
        sweep(
            [(s * 0.057, 1.34, 3.52), (s * 0.089, 1.388, 3.447), (s * 0.114, 1.443, 3.371)],
            [0.054, 0.077, 0.063],
        )
        oval(p, s * 0.11, 1.406, 3.321, 0.135, 0.153, 0.102, B, 16)
        oval(p, s * 0.078, 1.554, 3.397, 0.038, 0.019, 0.022, K, 10)
        sweep(
            [(s * 0.173, 1.47, 3.263), (s * 0.089, 1.527, 3.245), (0, 1.5, 3.267)],
            [0.003, 0.009, 0.006],
            7,
            K,
        )
    oval(p, 0, 1.364, 3.218, 0.172, 0.181, 0.091, B, 16)
    oval(p, 0, 1.493, 3.404, 0.125, 0.075, 0.062, B, 16)
    # Each tuft twists along its own taper instead of using a radial fringe.
    rng = random.Random(44)
    for layer in range(3):
        for j in range(36):
            a = (j + layer * 0.34) * pi / 18
            q = rng.uniform(-0.091, 0.091)
            locks = []
            for i in range(6):
                f = i / 5
                t = a + 0.095 * sin(f * pi * 1.445) + q * f
                radius = (0.288 + 0.096 * layer) + 0.108 * sin(f * 2.67) + 0.046 * f
                locks.append(
                    (
                        radius * cos(t),
                        1.121 - 0.205 * layer - 0.391 * f,
                        3.457 + (radius + 0.071) * sin(t) - (0.237 + 0.056 * layer) * f * f,
                    )
                )
            sweep(locks, [0.039, 0.067, 0.078, 0.066, 0.044, 0.006], 7)
    sweep(
        [
            (0, -1.03, 3.171),
            (-0.082, -1.258, 3.097),
            (-0.226, -1.337, 2.855),
            (-0.32, -1.318, 2.446),
            (-0.251, -1.223, 2.227),
            (-0.143, -1.195, 2.185),
            (0.019, -1.162, 2.216),
        ],
        [0.062, 0.058, 0.045, 0.041, 0.046, 0.069, 0.021],
    )
    for s in [-1, 1]:
        p.put(10.745 * s, 33.23)


def palace():
    main = bay("MikhailBay", "main")
    end = bay("EndLight", "end")
    ven = bay("CentreLight", "venetian")
    col = column("Corinthian")
    rear = arcade("Loggia", True)
    front = arcade("Arcade")
    # Two lantern wells are open to the sky. All shells pivot at grade.
    for side in [-1, 1]:
        a, b = (-41, -29) if side == -1 else (25, 37)
        y = 0 if side == -1 else 2
        repeat(main, (a, y), (b, y), 3)
        repeat(main, (b, y + 8), (a, y + 8), 3)
        repeat(main, (a, y + 8), (a, y), 2)
        repeat(main, (b, y), (b, y + 8), 2)
    for x in [-46, 46]:
        for i, p in [(-1, end), (0, ven), (1, end)]:
            p.put(x + 6 * i, 30.5)
        repeat(main, (x + 9, 30.5), (x + 9, 23), 2)
        repeat(main, (x - 9, 23), (x - 9, 30.5), 2)
    repeat(main, (-37, 23), (-15, 23), 6)
    repeat(main, (15, 23), (37, 23), 6)
    repeat(main, (55, -22), (24, -22), 8)
    repeat(main, (-24, -22), (-55, -22), 8)
    repeat(main, (-55, -22), (-55, 30.5), 13)
    repeat(main, (55, 30.5), (55, -22), 13)
    repeat(main, (-15, 23), (15, 23), 7)
    repeat(main, (24, -22), (-24, -22), 13)
    repeat(front, (-15, 30), (15, 30), 7)
    repeat(rear, (24, -30), (-24, -30), 13)
    for s in [-1, 1]:
        for x, y, t in [(15, 30, front), (24, -30, rear)]:
            a = (s * x, y)
            b = (s * x, 23 if y > 0 else -22)
            repeat(t, *((a, b) if s * y > 0 else (b, a)), 2)
    for sign in (-1, 1):
        for j in range(6):
            col.put(sign * (15.03 + 22 * j / 6), 23.01, 7.15)
    for i in range(8):
        col.put((i - 3.5) * 4.02, 29.24, 7.15)
    for i in range(12):
        col.put((i - 5.5) * 48 / 13, -29.199, 7.15, 180)
    pediment("Tympanum", 31.5, 4.403).put(0, 30, 19.441)
    p = Part("Vestibule")
    for x in [-8.57, -4.285, 0, 4.285, 8.57]:
        at(p, x, 23.24, 1.28, 3.208, 0.525, 4.99, W)
        window(p, x, 2.64, 1.382, 3.303, True, True, 23.775)
        at(p, x, 23.438, 1.279, 3.158, 0.187, 4.881, None, True)
    for i in range(9):
        at(p, 0, 34.166 - 0.442 * i, 0.04, 19.84, 0.464, 1.34 * (i + 1) / 9, G, True)
        at(p, 0, 34.344 - 0.442 * i, 1.34 * (i + 1) / 9 + 0.034, 19.84, 0.131, 0.029, "Rime")
    at(p, 0, 26.681, 0.013, 30, 7.527, 1.368, G, True)
    at(p, 0, 26.45, 6.663, 30, 7.255, 0.477, T, True)
    at(p, 0, -26.015, 6.641, 48, 8.123, 0.51, T, True)
    at(p, 0, -26.015, -0.07, 48, 8.299, 1.081, G, True)
    for j in range(7):
        at(p, 0, -32.578 + 0.382 * j, -0.07, 47, 0.409, 1.081 * (j + 1) / 7, G, True)
    for s in [-1, 1]:
        at(p, s * 23.073, -29.458, 7.045, 1.846, 1.193, 10.55, W, True)
        at(p, s * 13.178, 30.4, -0.01, 3.69, 1.84, 1.389, G, True)
        # Curving paired carriage inclines, descending toward the wings.
        for j in range(12):

            def row(i):
                t = i / 12
                return (s * (11.469 + 20.4 * t), 28.993 + 11.46 * t * t, 1.381 - 1.253 * t)

            a, b = row(j), row(j + 1)
            if s < 0:
                a, b = b, a
            p.solid(
                [
                    (x, y + v, z if up else -0.16)
                    for up in (False, True)
                    for (x, y, z), v in [(a, -2.61), (b, -2.61), (b, 2.61), (a, 2.61)]
                ],
                BOX,
                G,
                True,
            )
            for k in [-1, 1]:
                p.bar(
                    (a[0], a[1] + 2.556 * k, a[2] + 0.112),
                    (b[0], b[1] + 2.556 * k, b[2] + 0.112),
                    0.187,
                    0.239,
                    G,
                )
    p.put(0)
    lion()
    roof(
        "BelEtage",
        [
            (-55, 55, -22, 0.005, 3.26),
            (-55, 55, 10, 23, 2.26),
            (-55, -41, 0, 10, 1.74),
            (-29, 25, 0, 10, 1.74),
            (37, 55, 0, 10, 1.74),
            (-55, -37, 23, 30.5, 1.491),
            (37, 55, 23, 30.5, 1.491),
            (-15, 15, 23, 30, 3.4),
            (-24, 24, -30, -22, 2.38),
        ],
        19.45,
    )
    p = roof(
        "Lanterns", [(-11, 11, -10, 11, 2.761), (-49, -41, 19, 26, 1.28), (41, 49, 19, 26, 1.28)], 22.633
    )
    at(p, 0, 0.5, 19.52, 21.786, 20.857, 3.112, W)
    at(p, 0, 0.5, 21.55, 21.962, 20.953, 0.837, F)
    for s in [-1, 1]:
        at(p, s * 45, 22.5, 19.52, 7.847, 6.948, 3.108, W)
        at(p, s * 45, 22.5, 21.24, 7.924, 6.99, 1.083, F)
        for j in range(-10, 11):
            at(p, j, 0.5 + 10.512 * s, 21.359, 0.082, 0.127, 1.231, T)
        for j in range(-9, 10):
            at(p, 10.971 * s, j + 0.5, 21.359, 0.121, 0.11, 1.231, T)
    for j in range(28):
        t = pi * j / 14
        p.round(
            (3.466 * cos(t), 3.466 * sin(t), 25.43), (3.466 * cos(t), 3.466 * sin(t), 26.35), 0.043, K, 6
        )
    for j in range(28):
        t, u = pi * j / 14, pi * (j + 1) / 14
        for z in [25.752, 26.341]:
            p.round((3.466 * cos(t), 3.466 * sin(t), z), (3.466 * cos(u), 3.466 * sin(u), z), 0.041, K, 8)


def passage(name, height):
    p = Part(name)
    for s in [-1, 1]:
        at(p, s * 2.561, -0.41, 0.006, 0.878, 0.82, 4.267, D, True)
    at(p, 0, -0.418, 6.419, 6, 0.844, height - 6.419, W, True)
    strips(p, 0, 0, 4.27, 2.122, 0.824, 2.155, W)
    ring(p, 0, 0.043, 4.27, 2.13, 0.221, 0.324)
    for s in [-1, 1]:
        at(p, 2.262 * s, 0.035, 0.15, 0.295, 0.394, 4.156, T)
    at(p, 0, 0.074, 6.208, 0.55, 0.497, 0.81, T)
    cornice(p, 6, height)
    if height > 11:
        window(p, 0, 1.94, 7.004, 3.719, False, False, 0.27)
    return p


def wings():
    west = bay("Freilina", "west")
    east = bay("Ethnography", "east")
    yard = bay("Service", "service")
    arc = passage("WestPassage", 9.55)
    high = passage("EastPassage", 12.44)

    def row(p, a, b):
        repeat(p, a, b, max(1, round(math.dist(a, b) / 4)))

    def cut(p, a, b, c, through):
        v = Vector(b) - Vector(a)
        t = v.normalized()
        q = Vector(c)
        row(p, a, q - t * 3)
        row(p, q + t * 3, b)
        through.put(*c, 0, degrees(atan2(v.y, v.x)))

    p = Part("Vaults")

    def tunnel(a, b, height):
        x, y = a
        u, v = b
        for s in [-1, 1]:
            if x == u:
                at(p, x + s * 2.37, (y + v) / 2, 0, 0.477, abs(v - y), 6.43, D, True)
            else:
                at(p, (x + u) / 2, y + s * 2.37, 0, abs(u - x), 0.477, 6.43, D, True)
        at(p, (x + u) / 2, (y + v) / 2, 6.427, abs(u - x) or 5, abs(v - y) or 5, 0.24, D, True)
        for j in range(16):
            p.solid(
                [
                    (
                        (a1 + cos(t) * r if x == u else a1),
                        (b1 if x == u else b1 + cos(t) * r),
                        4.27 + r * sin(t),
                    )
                    for a1, b1 in (a, b)
                    for t, r in [
                        (j * pi / 16, 2.13),
                        ((j + 1) * pi / 16, 2.13),
                        ((j + 1) * pi / 16, 2.249),
                        (j * pi / 16, 2.249),
                    ]
                ],
                BOX,
                D,
            )

    # Freilina court and carriage entry. The west and garden cuts share one clear width.
    row(west, (-122, 94), (-55, 94))
    cut(west, (-122, 8), (-122, 94), (-122, 53), arc)
    cut(west, (-55, 94), (-55, 30.5), (-55, 53), arc)
    cut(west, (-55, 8), (-122, 8), (-89, 8), arc)
    cut(yard, (-106, 75), (-106, 31), (-106, 53), arc)
    cut(yard, (-72, 31), (-72, 75), (-72, 53), arc)
    cut(yard, (-106, 31), (-72, 31), (-89, 31), arc)
    row(yard, (-72, 75), (-106, 75))
    for a, b in [((-122, 53), (-106, 53)), ((-72, 53), (-55, 53)), ((-89, 8), (-89, 31))]:
        tunnel(a, b, 9.55)
    roof(
        "FreilinaRoof",
        [
            (-122, -55, 8, 31, 2.863),
            (-122, -55, 75, 94, 2.43),
            (-122, -106, 31, 75, 2.243),
            (-72, -55, 31, 75, 2.274),
        ],
        11.46,
    )
    # The ethnographic block has open north-facing yards at the 1913 plan line.
    cut(east, (55, 94), (55, 30.5), (55, 45), high)
    cut(east, (76, 30.5), (76, 57), (76, 45), high)
    tunnel((55, 45), (76, 45), 12.44)
    for a, b in [
        ((55, 30.5), (76, 30.5)),
        ((76, 57), (118, 57)),
        ((118, 57), (118, 18)),
        ((118, 18), (145, 18)),
        ((145, 18), (145, 58)),
        ((145, 58), (190, 58)),
        ((190, 58), (190, 44)),
        ((190, 44), (209, 44)),
        ((209, 44), (209, 93)),
        ((55, 91), (75, 91)),
        ((75, 91), (75, 87)),
        ((75, 87), (190, 87)),
        ((190, 87), (190, 91)),
        ((190, 91), (209, 91)),
    ]:
        # Traverse all curtain walls with the public face on the left in (X,Y).
        if b[1] == a[1] and a[1] >= 87:
            row(east, a, b)
        else:
            row(east, b, a)
    roof(
        "EthnographicRoof",
        [
            (55, 76, 30.5, 91, 2.292),
            (76, 118, 57, 87, 3.617),
            (118, 145, 18, 87, 3.202),
            (145, 190, 58, 87, 3.481),
            (190, 209, 44, 91, 2.327),
        ],
        14.329,
    )
    p.put(0)
    d = column("Doric", True)
    p = Part("MuseumPortico")
    for x, y, w, n in [(65, 94, 20, 4), (199.5, 94, 19, 4), (128, 92, 39, 8)]:
        for i in range(n):
            d.put(x + (i / (n - 1) - 0.5) * (w - 4.1), y - 0.88, 2.74)
        at(p, x, y - 2.525, -0.084, w, 5.05, 2.824, G, True)
        at(p, x, y - 2.533, 12.44, w, 5.2, 1.914, T)
        at(p, x, y - 2.533, 14.31, w + 0.73, 5.684, 0.27, S)
        for j in range(n - 1):
            cx = x + (j - (n - 2) / 2) * (w - 4.1) / (n - 1)
            at(p, cx, y + 0.084, 0.837, 1.577, 0.207, 1.014, K)
            for i in range(-2, 3):
                at(p, cx + 0.265 * i, y + 0.196, 0.837, 0.043, 0.066, 1.01, B)
        if n == 4:
            at(p, x, y - 1.341, 14.529, w, 1.057, 1.798, D)
            for j in range(-2, 3):
                for i in range(12):
                    t = i * pi / 11
                    oval(
                        p,
                        x + j * 3.514 + 1.481 * cos(t),
                        y - 0.775,
                        15.913 - 0.713 * sin(t),
                        0.19,
                        0.132,
                        0.173,
                        T,
                        6,
                    )
            at(p, x, y - 1.341, 16.279, w + 0.31, 1.361, 0.193, S)
        else:
            for i in range(17):
                at(p, x, y + 5.025 - 0.299 * i, 0.067, 21, 0.323, 2.674 * (i + 1) / 17, G, True)
            pediment("EastPediment", 39.58, 3.865).put(x, y, 14.437)
    p.put(0)


def fence():
    p = Part("SpearGrille")
    at(p, 0, 0, -0.086, 4, 0.837, 0.942, G, True)
    at(p, 0, 0, 0.817, 4, 0.91, 0.078, S)
    at(p, 0, 0, 0.789, 4, 0.126, 2.932, None, True)
    for z in [1.073, 1.325, 3.286, 3.556]:
        at(p, 0, 0, z, 4, 0.096, 0.073, K)
    for j in range(18):
        x = (j - 8.5) * 4 / 18
        p.round((x, 0, 0.839), (x, 0, 3.731), 0.029, K, 8)
        p.turn(x, 0, [(3.695, 0.056), (3.763, 0.046), (3.878, 0.095), (4.108, 0.008)], K, 7)
        ring(p, x, 0, 1.231, 0.084, 0.056, 0.018, K, 8, 0, 2 * pi)
    at(p, 1.937, 0, 0.62, 0.148, 0.157, 3.719, K)
    oval(p, 1.937, 0, 4.292, 0.117, 0.117, 0.17, B)
    leaf = Part("OpenGate")
    at(leaf, 0, 0, 0.14, 4, 0.098, 3.67, None, True)
    for z in [0.173, 1.502, 1.69, 3.776]:
        at(leaf, 0, 0, z, 4, 0.112, 0.085, K)
    for i in range(20):
        x = (i - 9.5) * 0.2
        leaf.round((x, 0, 1.521), (x, 0, 3.942), 0.03, K, 8)
        leaf.turn(x, 0, [(3.897, 0.052), (3.979, 0.069), (4.089, 0.099), (4.323, 0.007)], K, 7)
        ring(leaf, x, 0, 1.612, 0.079, 0.081, 0.017, K, 9, 0, 2 * pi)
    for x in [-1, 1]:
        ring(leaf, x, -0.083, 0.836, 0.516, 0.166, 0.079, K, 24, 0, 2 * pi)
        bloom(leaf, x, 0.005, 0.836, 0.489, B)
        for sign in [-1, 1]:
            for j in [-1, 1]:
                ring(
                    leaf, x + 0.715 * sign, -0.066, 0.836 + j * 0.314, 0.18, 0.132, 0.058, K, 14, 0, 2 * pi
                )
        at(leaf, x + 0.946, 0, 0.137, 0.09, 0.13, 1.418, K)
    q = Part("GatePier")
    at(q, 0, 0, 0, 1.418, 1.355, 4.497, G, True)
    for z, w in [(0.056, 1.931), (0.318, 1.729), (1.05, 1.623), (3.941, 1.607), (4.24, 1.853)]:
        at(q, 0, 0, z, w, w, 0.209, G)
    at(q, 0, 0, 4.449, 1.875, 1.875, 0.071, S)
    for j in range(-3, 4):
        q.round((0, 0, 4.51), (j * 0.269, 0, 6.533 - abs(j) * 0.193), 0.035, K, 7)
        q.round(
            (j * 0.269, 0, 6.533 - abs(j) * 0.193), (j * 0.31, 0, 6.825 - abs(j) * 0.193), 0.078, B, 8, 0.01
        )
    oval(q, 0, 0.096, 5.003, 0.469, 0.246, 0.567, B)
    bloom(q, 0, 0.326, 5.084, 0.378, K)
    for s in [-1, 1]:
        for j in range(5):
            q.round(
                (s * 0.193, 0, 5.108), (s * (0.536 + 0.116 * j), 0, 5.982 - 0.163 * j), 0.137, K, 8, 0.043
            )
        for x in [4.45, 8.48]:
            q.put(s * x, 92)
        repeat(p, (s * 8.48, 92), (s * 55, 92), 11)
        repeat(leaf, (s * 4.45, 92), (s * 4.45, 87.8), 1)
        repeat(leaf, (s * 4.45, 92), (s * 8.48, 92), 1)


def pavilion():
    """Rossi's 1826 plan, Mir Iskusstva 1901 view, and 1912/13 river elevations."""
    p = Part("RossiTeaHouse")

    def append(mesh, x, y, yaw):
        c, s = cos(yaw), sin(yaw)
        p.solid([(x + a * c - b * s, y + a * s + b * c, z) for a, b, z in mesh.v], mesh.f, True)
        p.mat[-len(mesh.mat) :] = mesh.mat

    def columnAt(x, y):
        p.turn(
            x,
            y,
            [
                (1.12, 0.41),
                (1.24, 0.39),
                (1.389, 0.336),
                (1.451, 0.306),
                (5.263, 0.26),
                (5.375, 0.362),
                (5.493, 0.431),
            ],
            T,
            24,
        )
        at(p, x, y, 5.487, 0.884, 0.876, 0.175, T)
        at(p, x, y, 1.08, 0.56, 0.58, 4.522, None, True)

    at(p, 0, -0.685, 0.038, 24.21, 6.972, 1.09, G, True)
    at(p, 0, -0.683, 5.591, 24.512, 7.163, 0.873, W, True)
    at(p, 0, -0.681, 6.44, 24.96, 7.568, 0.226, T)
    at(p, 0, -0.683, 6.625, 24.986, 7.594, 0.097, S)
    at(p, 0, -0.694, 6.717, 12.41, 7.081, 0.917, W)
    at(p, 0, -0.694, 7.621, 12.634, 7.392, 0.148, S)
    for x in [-4.732, -1.578, 1.578, 4.732]:
        for y in [-3.745, 2.38]:
            columnAt(x, y)
    for s in [-1, 1]:
        x = s * 9.472
        at(p, x, -0.411, 0.038, 5.962, 5.854, 5.568, W, True)
        for t in [-1, 1]:
            columnAt(x + t * 1.841, -3.891)
            if s == 1:
                for y in (-1.88, 1.23):
                    columnAt(12.084 * t, y)
        m = Part("FrontFrame")
        window(m, 0, 2.414, 1.773, 2.572, True, y=0.301)
        triangular(m, 0, 0.346, 6.617, 3.376, 1.281, 0.343, T)
        for t in [-1, 1]:
            m.bar((t * 3.571, 0.574, 6.623), (0, 0.574, 8.035), 0.417, 0.155, T)
        bloom(m, 0, 0.688, 7.038, 0.435, T)
        append(m, x, -3.353, pi)
        append(m, x, 2.553, 0)
        del parts[m.key]
        for j in range(7):
            at(p, x + (j - 3) * 0.827, -4.334, 5.832, 0.233, 0.267, 0.461, T)
    for i in range(-2, 3):
        ring(p, i * 2.228, -4.172, 7.13, 0.273, 0.113, 0.057, T, 14, 0, 2 * pi)
    for i in range(7):
        at(p, 0, -6.943 + i * 0.409, 0.116, 9.61, 0.425, 0.145 * (i + 1), G, True)
    # Five openings through the semicircle and four intermediate square piers.
    for i in range(6):
        a = pi * i / 5
        x, y = 6.54 * cos(a), 2.573 + 6.54 * sin(a)
        at(p, x, y, 1.11, 1.017, 0.986, 4.598, T, True)
        at(p, x, y, 4.054, 1.248, 1.249, 0.199, T)
        at(p, x, y, 1.11, 1.276, 1.294, 0.218, G)
        if i == 5:
            break
        angle = a + pi / 10
        m = Part("ArchHead")
        strips(m, 0, 0.456, 4.078, 1.532, 0.935, 1.608, W)
        for sign in (-1, 1):
            ring(m, 0, sign * 0.514 - 0.061, 4.078, 1.525, 0.134, 0.137, T)
        for sign in (-1, 1):
            at(m, 1.789 * sign, 0.011, 4.064, 0.541, 0.932, 1.624, W)
        append(m, 6.22 * cos(angle), 2.573 + 6.22 * sin(angle), angle - pi / 2)
        del parts[m.key]
    for i in range(40):
        a, b = i * pi / 40, (i + 1) * pi / 40

        def sect(r1, r2, z0, z1, m, solid=False):
            if r1 < 0.1:
                p.solid(
                    [
                        (r * cos(t), 2.573 + r * sin(t), z)
                        for z in [z0, z1]
                        for r, t in [(0, a), (r2, a), (r2, b)]
                    ],
                    [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)],
                    m,
                    solid,
                )
                return
            p.solid(
                [
                    (r * cos(t), 2.573 + r * sin(t), z)
                    for z in [z0, z1]
                    for r, t in [(r1, a), (r2, a), (r2, b), (r1, b)]
                ],
                BOX,
                m,
                solid,
            )

        sect(0.004, 7.262, 0.043, 1.126, G, True)
        for j in range(7):
            sect(7.23 + 0.417 * j, 7.678 + 0.417 * j, 0.041, 1.006 - 0.131 * j, G)
        sect(0.006, 7.138, 5.642, 6.589, W)
        sect(6.923, 7.292, 5.677, 5.805, T)
        sect(0.005, 7.493, 6.461, 6.686, T)
        sect(0.005, 7.525, 6.684, 6.79, S)
        for k in range(2):
            t = a + (b - a) * (0.25 + 0.5 * k)
            at(p, 7.205 * cos(t), 2.573 + 7.205 * sin(t), 6.166, 0.259, 0.256, 0.324, T)
    for i in range(15):
        a, b = i * pi / 15, (i + 1) * pi / 15
        for j in range(4):
            p.solid(
                [
                    (r * cos(t), 2.573 + r * sin(t), z)
                    for z in [0.036, 1.024 - 0.233 * j]
                    for r, t in [
                        (7.01 + 0.771 * j, a),
                        (7.81 + 0.771 * j, a),
                        (7.81 + 0.771 * j, b),
                        (7.01 + 0.771 * j, b),
                    ]
                ],
                BOX,
                None,
                True,
            )
    p.put(32, -250)


def footbridge():
    p = Part("GardenBridge")
    for i in range(20):

        def z(x):
            return 0.198 + 1.66 * (1 - x * x / 400)

        x = i * 2 - 20
        p.box(x, x + 2, -2.14, 2.14, z(x) - 0.27, z(x), G, True, z(x + 2) - z(x))
        p.box(x, x + 2, -2.13, 2.13, z(x), z(x) + 0.042, "Track", False, z(x + 2) - z(x))
        for s in [-1, 1]:
            y = 2.095 * s
            p.box(x, x + 2, y - 0.087, y + 0.087, z(x) - 0.052, z(x) + 1.146, None, True, z(x + 2) - z(x))
            at(p, x, y, z(x), 0.135, 0.135, 1.249, K)
            for h in [-0.29, 0.223, 1.112, 1.166]:
                p.bar((x, y, z(x) + h), (x + 2, y, z(x + 2) + h), 0.141, 0.088, S if h > 1.16 else K)
            for j in range(4):
                t = x + 0.25 + 0.5 * j
                ring(p, t, y - 0.041, z(t) + 0.694, 0.211, 0.085, 0.033, K, 10, 0, 2 * pi)
                at(p, t - 0.25, y, z(t) + 0.211, 0.035, 0.057, 0.947, K)
    p.put(128, -79)


def tree(idx):
    p = Part("LindenOak" + str(idx))
    rand = random.Random(632 + idx)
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
    rad = r(0.338, 0.595)
    p.turn(0, 0, [(0, rad * 1.412), (0.658, rad), (h * 0.677, rad * 0.86), (h, rad * 0.732)], "Bark", 13)
    for i in range(9):
        a = i * 2.4
        p.round((0, 0, 0.996), (cos(a) * 1.328, sin(a) * 1.328, 0.04), 0.232, "Bark", 7, 0.045)
        grow(
            Vector((0, 0, h - r(0, 0.691))),
            a,
            r(0.305, 1.142) if i < 6 else r(1.214, 1.526),
            r(2.932, 5.364) + (0.952 if i >= 6 else 0),
            rad * r(0.324, 0.562),
            3,
        )
    at(p, 0, 0, 0.023, rad * 1.573, rad * 1.573, h, None, True)
    return p


def surface(p, pts, z, m):
    v = [Vector((x, y, z)) for x, y in pts]
    from mathutils.geometry import delaunay_2d_cdt

    xy, _, faces, *_ = delaunay_2d_cdt([p.xy for p in v], [], [list(range(len(v)))], 2, 0.00001)
    v = [Vector((q.x, q.y, z)) for q in xy]
    assert faces
    for f in faces:
        a, b, c = [v[i] if isinstance(i, int) else i for i in f]
        if (b - a).cross(c - a).z < 0:
            b, c = c, b
        p.solid([tuple(a), tuple(b), tuple(c)], [(0, 1, 2)], m)
        # CEast is cut around the pond. Carry the entire frozen basin inside the
        # park, independent of both CEast and the non-exported preview terrain.
        if m == S:
            p.c.append([(pt.x, pt.y, q) for q in (-0.24, z) for pt in (a, b, c)])


def dist(q, a, b):
    x, y = q
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx**2 + dy**2)))
    return hypot(x - a[0] - dx * t, y - a[1] - dy * t)


def inside(q, pts):
    x, y = q
    return (
        sum(
            (a[1] > y) != (b[1] > y) and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
            for a, b in zip(pts, pts[1:] + pts[:1])
        )
        % 2
        == 1
    )


def garden():
    r = read(DOC / "survey.json")["rings"]
    park, pond, square = [r[k][0] for k in ("C03", "CPond", "C04")]
    preview = Part("PreviewGrade")
    at(preview, 0, 0, -1.23, 760, 696, 1.291, "Rime", True)
    preview.put(0)
    # Park, square and courtyard have their own load-bearing winter surface.
    snow = Part("GardenSnow")
    surface(snow, park, 0.171, S)
    surface(snow, pond, 0.189, "Ice")
    surface(snow, square, 0.171, S)
    at(snow, 0, 61.25, -0.14, 109.8, 61.371, 0.305, "Track", True)
    snow.put(0)
    q = Part("Parterre")
    q.put(0)

    def ovalPts(x, y, a, b, n=48):
        return [(x + a * cos(i * 2 * pi / n), y + b * sin(i * 2 * pi / n)) for i in range(n)]

    def edge(poly, width, height):
        for a, b in zip(poly, poly[1:] + poly[:1]):
            q.bar((*a, height), (*b, height), width, 0.124, G)

    lawn = ovalPts(0, 60, 35, 16, 68)
    surface(q, lawn, 0.227, S)
    edge(lawn, 0.299, 0.234)
    surface(q, ovalPts(1, 171, 10, 7), 0.272, S)
    edge(ovalPts(1, 171, 10, 7), 0.31, 0.246)
    t = Part("Alleys")
    edges = []

    def walk(w, *pts):
        for a, b in zip(pts, pts[1:]):
            length = math.dist(a, b)
            if length < 0.1:
                continue
            edges.append((a, b, w))
            z = 0.192 + 0.000046 * len(edges)
            lateral = Vector((a[1] - b[1], b[0] - a[0])).normalized() * (w * 0.5)
            t.solid(
                [
                    (*tuple(Vector(q) + lateral * d), z + 0.007)
                    for q, d in [(a, -1), (b, -1), (b, 1), (a, 1)]
                ],
                [(0, 1, 2, 3)],
                "Track",
            )
            t.round((*a, z - 0.01), (*a, z + 0.007), w * 0.5, "Track", 12)

    west = park[42]
    gate = [(a + b) / 2 for a, b in zip(park[33], park[34])]
    walk(4.6, gate, (-148, -146), (-148, -99), west)
    walk(4, (-148, -98), (-148, -57), (1, -57), (93, -57), (93, -154), (130, -154), (159, -188))
    walk(4.2, (-148, -99), (-61, -99))
    walk(4.2, (-148, -47), (-148, -245), (91, -245), (136, -209))
    walk(4.1, (-148, -153), (-62, -153), (-62, -14), (-89, -14), (-89, 8))
    walk(4.6, (-148, -29), (-63, -29))
    walk(4, (-111, -153), (-111, -31))
    walk(4.6, (32, -241), (32, -221), (60, -151), (94, -150), (95, -18), (210, -18))
    walk(4.4, (111, -243), (155, -171), (169, -146), (166, -87), (152, -79), (93, -79))
    walk(4.1, (93, -17), (73, -17), (73, -36), (-56, -36))
    walk(5.2, (0, -33), (0, -51))
    # Flowing outline of the central clearing, cubic arcs fitted to Miller's plan.
    controls = [
        (0, -48),
        (-38, -60),
        (-55, -125),
        (-84, -199),
        (-66, -232),
        (-12, -236),
        (9, -220),
        (39, -161),
        (47, -103),
        (36, -65),
    ]

    def curve(seq):
        out = []
        for i in range(len(seq)):
            a, b, c, d = [Vector(seq[k % len(seq)]) for k in [i - 1, i, i + 1, i + 2]]
            for j in range(8):
                t = j / 8
                out.append(
                    tuple(
                        0.5
                        * (
                            2 * b
                            + (-a + c) * t
                            + (2 * a - 5 * b + 4 * c - d) * t * t
                            + (-a + 3 * b - 3 * c + d) * t**3
                        )
                    )
                )
        return out + [out[0]]

    walk(5, *curve(controls))
    walk(4.8, (-63, -152), (-66, -152))
    walk(4.8, (38, -151), (62, -151))
    for a in [-1, 1]:
        walk(4.8, (1, 171), (1 + 55 * a, 136), (1 + 69 * a, 122))
        walk(4.8, (1, 171), (1 + 55 * a, 206), (1 + 67 * a, 219))
        walk(4.8, (1, 171), (1 + 68 * a, 171), (1 + 89 * a, 171))
    for s in [-1, 1]:
        walk(5.6, (1, 171), (1, 171 + 55 * s))
    walk(
        4.8,
        *curve([(1, 128), (51, 130), (79, 171), (55, 211), (1, 214), (-54, 211), (-77, 171), (-52, 131)]),
    )
    ringpath = ovalPts(1, 171, 12, 9, 24)
    walk(4, *ringpath, ringpath[0])
    t.put(0)
    rng = random.Random(191712)
    trees = [tree(i) for i in range(5)]
    drift = Part("Drift")
    for i in range(5):
        oval(
            drift,
            rng.uniform(-1.459, 1.46),
            rng.uniform(-1.271, 1.27),
            -0.1,
            rng.uniform(1, 2.48),
            rng.uniform(1, 2.217),
            rng.uniform(0.158, 0.42),
            S,
            9,
        )
    line = park[19:53]
    occupied = []

    def plant(x, y, sq=False):
        pt = x, y
        if not inside(pt, square if sq else park):
            return
        if not sq:
            if inside(pt, pond) or any(dist(pt, a, b) < 3.05 for a, b in zip(pond, pond[1:] + pond[:1])):
                return
            if min(dist(pt, a, b) for a, b in zip(line, line[1:])) < 6:
                return
            if -55 < x < 55 and y > -44 or -98 < x < -79 and y > -32 or abs(x - 32) < 21 and y < -227:
                return
            if -33 < x < 16 and -196 < y or inside(pt, controls):
                return
            if min(dist(pt, a, b) for a, b in zip(park, park[1:] + park[:1])) < 3:
                return
        elif abs(x) < 17 or hypot(x - 1, y - 171) < 18:
            return
        if any(dist(pt, a, b) < w / 2 + 1.404 for a, b, w in edges):
            return
        if any(math.dist(q, pt) < 6.289 for q in occupied):
            return
        occupied.append(pt)
        rng.choice(trees).put(x, y, 0.144, rng.uniform(0, 360))
        drift.put(x, y, 0.171, rng.uniform(0, 360))

    for a, b, width in edges[:42]:
        ax, ay = a
        dx, dy = b[0] - ax, b[1] - ay
        length = math.dist(a, b)
        for s in (-1, 1):
            for i in range(round(length / 9)):
                plant(
                    ax + (dx * (i + 0.5) * 9 - s * dy * 5.58) / length,
                    ay + (dy * (i + 0.5) * 9 + s * dx * 5.58) / length,
                )
    for i in range(1150):
        plant(rng.uniform(-166, 217), rng.uniform(-251, -12))
    for i in range(421):
        plant(rng.uniform(-88, 89), rng.uniform(119, 224), True)
    for i in range(270):
        a, b, w = rng.choice(edges)
        f = rng.random()
        dx, dy = b[0] - a[0], b[1] - a[1]
        r = (w / 2 + 2.09) * rng.choice([-1, 1]) / hypot(dx, dy)
        x, y = a[0] + dx * f + r * dy, a[1] + dy * f - r * dx
        if (
            inside((x, y), park)
            and not inside((x, y), pond)
            and min(dist((x, y), a, b) for a, b in zip(line, line[1:])) >= 6
        ):
            drift.put(x, y, 0.166, rng.uniform(0, 360))
    write(DOC / "paths.json", dict(local_m=edges, trees=len(occupied), gate=gate, second=west))


palace()
wings()
fence()
pavilion()
footbridge()
garden()
assert all(p.places for p in parts.values())
data = dict(frame=road, colors=colors, models={key: export(p) for key, p in parts.items()})
write(DOC / "layout.json", data)
print("MP17_TIME", time.monotonic() - start)
