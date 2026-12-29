"""PF17 metre modules. X follows Zavodskaya towards the port, Y towards Puschino."""

from math import sin, cos, pi, atan2, ceil, degrees, hypot
from pathlib import Path
import sys, time, hashlib
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from pf_common import *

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
    name = "SM_PF17_" + m.key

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
    if m.key in ("Smoke", "Steam", "I_Sparks"):
        coords = [f for k in range(len(mesh.polygons)) for t in ((0, 0), (1, 0), (1, 1), (0, 1)) for f in t]
    mesh.uv_layers.new(name="Metres").uv.foreach_set("vector", coords)
    mesh.update()
    mesh.calc_loop_triangles()
    for i, verts in enumerate(m.c):
        obj(
            f"UCX_{name}_{i:03d}",
            verts,
            BOX if len(verts) == 8 else [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)],
        )
    digest = hashlib.sha256(repr(("PF17 rev1", m.v, m.f, m.mat, m.c, coords)).encode()).hexdigest()[:14]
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
    print("PF17_MESH", m.key, len(mesh.loop_triangles), len(m.c), len(m.places), "hit" if cached else "new")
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
        path=BASE + "/" + storage(m.key) + f"/Meshes/{digest}/{name}",
    )


import random
from paths import shops, sites, homes, cranes
from axis import highway, rail_y, rail_yaw
from finishes import specs

rng = random.Random(19171227)
B, C, R, K, L, M, F, S, W, T, H, Z, P, G = (
    "Brick",
    "Clinker",
    "Red",
    "Iron",
    "Stone",
    "Mortar",
    "Cast",
    "Steel",
    "Wood",
    "Pine",
    "Roof",
    "Snow",
    "Painted",
    "Glass",
)
signs = (-1, 1)


def block(p, x, y, z, w, d, h, mat, col=False):
    p.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, mat, col)


def solo(k, x=0, y=0, z=0):
    p = Part(k)
    p.put(x, y, z)
    return p


def pole(p, x, y, z, h, r, mat, n=12, r2=None):
    p.round((x, y, z), (x, y, z + h), r, mat, n, r2)


def row(p, pts, w, h, mat):
    for a, b in zip(pts, pts[1:]):
        p.bar(a, b, w, h, mat)


def ring(p, x, y, z, r, axis, mat, w=0.05, num=24, a=0, b=2 * pi):
    def point(i):
        t = a + (b - a) * i / num
        return (
            (x, y + r * cos(t), z + r * sin(t))
            if axis == 0
            else (x + r * cos(t), y, z + r * sin(t)) if axis == 1 else (x + r * cos(t), y + r * sin(t), z)
        )

    row(p, [point(i) for i in range(num + 1)], w, w, mat)


def wheel(p, x, y, z, r, axis, mat, w=0.058, spokes=8):
    ring(p, x, y, z, r, axis, mat, w, 32)
    v = Vector([x, y, z])
    d = Vector([1 if i == axis else 0 for i in range(3)])
    p.round(v - d * w * 1.41, v + d * w * 1.41, w * 1.68, mat, 12)
    for i in range(spokes):
        th = 2 * pi * i / spokes
        q = Vector((cos(th), sin(th)))
        t = iter(q)
        p.bar(v, v + r * Vector([0 if j == axis else next(t) for j in range(3)]), w * 0.61, w * 0.67, mat)


def text_mesh(p, msg, x, y, z, size, mat, front=True):
    # Use the system typeface only as curves, bake the geometry with Cyrillic glyphs.
    cu = bpy.data.curves.new("Letter", "FONT")
    cu.body = msg
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = 0.016
    cu.resolution_u = 3
    font = Path("/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf")
    cu.font = bpy.data.fonts.load(str(font), check_existing=True)
    o = bpy.data.objects.new("Temp", cu)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    obj = o.to_mesh()
    obj.calc_loop_triangles()
    verts = [
        tuple((x - v.co.z, y + v.co.x, z + v.co.y)) if front else (x + v.co.z, y - v.co.x, z + v.co.y)
        for v in obj.vertices
    ]
    # Text faces are flat. Omit the very small side returns.
    for t in obj.loop_triangles:
        if t.normal.z > 0.99 and t.area > 2e-7:
            p.solid([verts[i] for i in t.vertices], [(0, 2, 1)], mat)
    o.to_mesh_clear()
    bpy.data.objects.remove(o, do_unlink=True)


def patch(p, x, y, z, rx, ry, h, mat, n=11):
    verts = [(x, y, z + h)]
    for i in range(n):
        a = 2 * pi * i / n
        d = rng.uniform(0.72, 1.2)
        verts.append((x + rx * d * cos(a), y + ry * d * sin(a), z))
    p.solid(verts, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], mat)


def turn(p, x, y, a, b, w):
    angle = degrees(atan2(b - y, a - x))
    p.put((x + a) / 2, (y + b) / 2, 0, angle, scale=hypot(a - x, b - y) / w)


# Frontage modules face local -Y. Recessed glazing and voussoirs follow a segmental arch.
def window(p, x, y, z, w, h, material=G, nx=4, ny=5, arch=False):
    block(p, x, y, z, w, 0.049, h, material)
    for j in range(nx + 1):
        t = j / nx * 2 - 1
        block(p, x + w * 0.5 * t, y - 0.036, z, 0.054, 0.083, h + (0.43 * (1 - t * t) if arch else 0), K)
    for j in range(ny + 1):
        block(p, x, y - 0.041, z + j * h / ny, w, 0.077, 0.055, K)
    block(p, x, y - 0.072, z - 0.105, w + 0.29, 0.332, 0.125, L)
    if arch:
        for i in range(14):

            def top(j):
                t = j / 7 - 1
                return (x + t * w * 0.5, y - 0.137, z + h + 0.43 * (1 - t * t) + 0.112)

            p.bar(top(i), top(i + 1), 0.29, 0.224, R if i % 2 else C)
            a, b = top(i), top(i + 1)
            p.solid(
                [
                    (a[0], y, z + h - 0.03),
                    (b[0], y, z + h - 0.03),
                    (b[0], y, b[2] - 0.1),
                    (a[0], y, a[2] - 0.1),
                ],
                [(0, 1, 2, 3)],
                material,
            )


def bay():
    p = Part("Bay")
    block(p, 0, 0, -0.17, 6, 0.47, 1.54, C)
    block(p, 0, 0.005, 1.37, 6, 0.41, 6.45, None, True)
    block(p, 0, 0, -0.15, 6, 0.43, 1.54, None, True)
    for s in signs:
        block(p, s * 2.554, 0, 1.37, 0.892, 0.47, 6.48, B)
        block(p, s * 2.817, -0.255, 0.03, 0.365, 0.36, 7.99, C)
        block(p, s * 2.767, -0.31, 7.53, 0.447, 0.42, 0.65, R)
        for i in range(7):
            block(p, s * 2.81, -0.442, 1.85 + i * 0.746, 0.347, 0.045, 0.099, R)
    block(p, 0, 0, 7.23, 4.23, 0.47, 0.621, B)
    window(p, 0, -0.07, 1.37, 4.22, 5.86, "Window", 6, 7, True)
    for i in range(7):
        block(p, (i - 3) * 4.22 / 6, 0.004, 1.37, 0.063, 0.149, 5.86, K)
    for j in range(8):
        block(p, 0, 0.041, 1.37 + j * 5.86 / 7, 4.22, 0.171, 0.067, K)
    block(p, 0, 0.12, 1.265, 4.365, 0.29, 0.137, "Soot")
    for s in signs:
        block(p, 2.14 * s, 0.056, 1.37, 0.105, 0.389, 5.86, "Soot")
    for z in (0.394, 0.692):
        p.round((-3, 0.336, z), (3, 0.336, z), 0.083, K)
        for i in signs:
            p.round((i * 1.67 - 0.061, 0.336, z), (i * 1.67 + 0.061, 0.336, z), 0.122, "Rust")
    for h, d, t, mat in [
        (0.02, 0.65, 0.56, "Soot"),
        (0.59, 0.62, 0.18, M),
        (7.81, 0.68, 0.253, C),
        (8.05, 0.8, 0.168, R),
        (8.215, 0.88, 0.183, H),
        (8.395, 0.856, 0.086, Z),
    ]:
        block(p, 0, 0, h, 6, d, t, mat)
    for j in range(14):
        block(p, -2.79 + j * 0.429, -0.274, 7.564, 0.215, 0.16, 0.29, R)
    p.round((-2.93, -0.61, 8.12), (2.93, -0.61, 8.12), 0.103, K)
    pole(p, 2.77, -0.534, 0.12, 8, 0.084, "Rust")
    return p


def shape(style, w, y):
    t = abs(y) / (w * 0.5)
    return 8.29 + (1 - t * t) ** 0.65 * w * 0.218 if style == "bow" else 8.29 + (1 - t) * w * 0.193


def span(w, style):
    p = Part("Vault" + style)
    t = Part("I_Truss" + style)

    def h(y):
        return shape(style, w, y)

    for i in range(24):
        a = (i - 12) * w / 24
        b = (i - 11) * w / 24
        for z, mat, th in [(0, H, 0.176), (0.139, Z, 0.127)]:
            if style == "lantern" and 9 <= i < 15:
                continue
            p.solid(
                [
                    (x, y, h(y) + z + dz)
                    for dz in (-th / 2, th / 2)
                    for x, y in [(-3, a), (3, a), (3, b), (-3, b)]
                ],
                BOX,
                mat,
            )
        block(t, 0, a, h(a) - 0.237, 6, 0.153, 0.255, K)
        t.bar((-2.88, a, h(a) - 0.12), (-2.88, b, h(b) - 0.12), 0.182, 0.215, K)
        t.bar((-2.88, a, 8.18), (-2.88, b, h(b) - 0.17), 0.083, 0.116, K)
        if i % 2 == 0:
            block(t, -2.88, a, 8.14, 0.116, 0.147, h(a) - 8.15, K)
            block(t, -2.88, a, 8.04, 0.24, 0.307, 0.33, "Rust")
        if i % 4 == 0:
            p.bar((0, a, h(a) + 0.21), (0, b, h(b) + 0.21), 0.056, 0.063, H)
    block(t, -2.88, 0, 7.99, 0.26, w, 0.25, K)
    for s in signs:
        y = s * w * 0.316
        block(t, 0, y, 6.58, 6, 0.214, 0.36, K)
        block(t, 0, y, 6.91, 6, 0.421, 0.123, S)
        t.bar((-2.88, s * w * 0.31, 5.6), (-2.88, s * w * 0.396, 7.21), 0.102, 0.128, K)
    if style == "lantern":
        for s in signs:
            block(p, 0, s * w * 0.125, h(w * 0.125) - 0.077, 6, 0.077, 2.4, "Window")
            for i in range(6):
                block(p, i - 2.5, s * w * 0.125, h(w * 0.125) - 0.17, 0.09, 0.157, 2.6, K)
        block(p, 0, 0, h(w * 0.125) + 2.27, 6, w * 0.263, 0.21, H)
        block(p, 0, 0, h(w * 0.125) + 2.469, 6, w * 0.269, 0.16, Z)
    return p, t


def portal(w, style):
    p = Part("Portal" + style)
    # Gate opening 6.4 m. Two timber leaves are folded outside the clear width.
    for s in signs:
        block(p, 0, s * (w + 6.4) / 4, -0.14, 0.59, (w - 6.4) / 2, 7.59, C, True)
        block(p, -0.066, s * (w + 6.4) / 4, 0, 0.711, (w - 6.4) / 2, 0.77, "Soot")
        for j in (0, 1):
            y = s * (4.05 + j * (w / 4 - 2))
            block(p, -0.373, y, 0, 0.48, 0.75, 8.27, R)
            block(p, -0.373, y, 7.73, 0.618, 0.93, 0.58, C)
        block(p, -0.394, s * 4.86, 0.19, 0.175, 3.21, 5.37, T)
        for j in range(11):
            block(p, -0.495, s * (3.28 + j * 0.309), 0.22, 0.06, 0.045, 5.21, W)
        for j in range(3):
            block(p, -0.536, s * 4.86, 0.48 + j * 2.27, 0.082, 3.22, 0.134, K)
        for j in range(2):
            p.bar((-0.532, s * 3.3, 0.58 + j * 2.3), (-0.532, s * 6.37, 2.68 + j * 2.3), 0.14, 0.123, K)
        for k in range(2):
            y = s * (7.58 + k * (w / 2 - 9))
            block(p, -0.332, y, 1.64, 0.077, 2.43, 4.61, "Window")
            for j in range(5):
                block(p, -0.398, y - 1.21 + j * 0.608, 1.6, 0.083, 0.061, 4.7, K)
            for j in range(8):
                block(p, -0.398, y, 1.64 + j * 0.65, 0.084, 2.47, 0.07, K)
    block(p, 0, 0, 5.65, 0.58, 6.4, 1.8, B, True)
    block(p, -0.244, 0, 5.55, 0.61, 6.72, 0.274, S)
    block(p, -0.265, 0, 7.34, 0.73, w, 0.348, R)
    for j in range(32):

        def pt(i, x=0):
            y = (i - 16) * w / 32
            return (x, y, shape(style, w, y))

        a = pt(j)
        b = pt(j + 1)
        p.solid(
            [
                (x, y, z)
                for x in (-0.08, 0.08)
                for y, z in [(a[1], 7.45), (b[1], 7.45), (b[1], b[2]), (a[1], a[2])]
            ],
            BOX,
            "Window",
        )
        block(p, -0.118, a[1], 7.47, 0.208, 0.119, a[2] - 7.47, K)
        for i in range(1, 9):
            z = 7.5 + i * 0.84
            if z < min(a[2], b[2]):
                block(p, -0.114, (a[1] + b[1]) * 0.5, z, 0.174, w / 32, 0.071, K)
        p.bar(pt(j, -0.1), pt(j + 1, -0.1), 0.723, 0.544, C)
        p.bar(pt(j, -0.1), pt(j + 1, -0.1), 0.77, 0.21, R)
    if style == "lantern":
        block(p, 0, 0, shape(style, w, w * 0.125), 0.29, w * 0.25, 2.48, H)
    return p


def mills():
    wall = bay()
    post = Part("MetalPost")
    post.turn(
        0,
        0,
        [
            (0.18, 0.44),
            (0.47, 0.44),
            (0.53, 0.36),
            (0.82, 0.34),
            (0.88, 0.279),
            (1.21, 0.246),
            (5.87, 0.194),
            (6.12, 0.299),
            (6.2, 0.35),
            (6.53, 0.35),
        ],
        F,
        16,
    )
    block(post, 0, 0, 0.18, 0.61, 0.61, 6.35, None, True)
    for z in (0.54, 1.07, 5.81, 6.09):
        pole(post, 0, 0, z, 0.083, 0.298, K)
    for s in signs:
        post.bar((0, 0, 5.23), (0, s * 0.967, 6.49), 0.126, 0.165, F)
    for name, x, y, n, w, style in shops:
        roof, truss = span(w, style)
        end = portal(w, style)
        for i in range(n):
            xx = x + i * 6 + 3
            wall.put(xx, y - w / 2)
            wall.put(xx, y + w / 2, 0, 180)
            roof.put(xx, y)
            truss.put(xx, y)
            for s in signs:
                post.put(xx - 2.88, y + w * 0.316 * s)
        end.put(x, y)
        end.put(x + n * 6, y, 0, 180)
        floor = solo("Deck" + name, x, y)
        block(floor, n * 3, 0, -0.028, n * 6, w, 0.208, M, True)
        for s in signs:
            block(floor, 3 * n, s * 2.66, 0.182, 6 * n, 0.167, 0.016, K)
            for i in range(n):
                patch(floor, 6 * i + 3, s * rng.uniform(3.21, 5.7), 0.184, 2.18, 1.04, 0.008, "Oil")


def shed():
    side = Part("Arcade")
    block(side, 0, 0, -0.157, 6, 0.395, 7.63, C, True)
    block(side, 2.73, -0.227, 0.03, 0.54, 0.35, 7.844, R)
    window(side, 0, -0.261, 1.53, 4.27, 4.43, G, 4, 5, True)
    for z, h, d, m in [
        (0.12, 0.6, 0.54, "Soot"),
        (6.88, 0.34, 0.57, B),
        (7.22, 0.184, 0.67, H),
        (7.39, 0.17, 0.67, Z),
    ]:
        block(side, 0, 0, z, 6, d, h, m)
    door = Part("CargoDoor")
    block(door, 0, 0, 0, 6, 0.48, 7.45, B, True)
    for s in signs:
        block(door, s * 1.194, -0.255, 0.14, 2.34, 0.12, 4.93, W)
        for z in (0.47, 2.44, 4.69):
            block(door, s * 1.194, -0.327, z, 2.35, 0.067, 0.115, K)
        door.bar((s * 2.35, -0.341, 4.67), (s * 0.074, -0.341, 0.48), 0.127, 0.105, K)
    block(door, 0, -0.4, 5.23, 5.3, 0.73, 0.121, H)
    block(door, 0, -0.4, 5.34, 5.27, 0.71, 0.097, Z)
    for i, (name, x, y, n, w) in enumerate(sites):
        p = solo("Range" + name, x, y)
        for s in signs:
            for j in range(n):
                (door if j % 7 == 3 else side).put(x + j * 6 + 3, y + s * w * 0.5, 0, 180 if s == 1 else 0)
            for j in range(w // 6):
                (door if j == w // 12 else side).put(
                    x + (n * 6 if s == 1 else 0), y - w * 0.5 + 3 + j * 6, 0, s * 90
                )
        ridges = max(1, int(w / 14))
        for j in range(ridges):
            ww = w / ridges
            f = -w * 0.5 + (j + 0.5) * ww
            for s in signs:
                for z, m in [(7.42, H), (7.59, Z)]:
                    p.bar((n * 3, f + s * ww * 0.5, z), (n * 3, f, z + ww * 0.19), n * 6 + 0.53, 0.177, m)
            # The two pitches share one closed gable volume.
            p.solid(
                [
                    (a, b, z)
                    for a in [0, n * 6]
                    for b, z in [(f - ww * 0.5, 7.26), (f + ww * 0.5, 7.26), (f, 7.47 + ww * 0.19)]
                ],
                [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)],
                C,
            )
            if i % 3 != 2:
                block(p, n * 3, f, 7.13 + ww * 0.19, n * 5.63, 2.72, 1.45, G)
                block(p, n * 3, f, 8.48 + ww * 0.19, n * 5.68, 3.151, 0.24, H)
                block(p, n * 3, f, 8.71 + ww * 0.19, n * 5.68, 3.151, 0.154, Z)
                for k in range(n):
                    block(p, 0.8 + n * 5.61 * (k + 0.38) / n, f, 7.27 + ww * 0.19, 0.19, 2.79, 1.19, K)
        for j in range(n // 4):
            pole(p, j * 21 + 9, -w * 0.31, 8.03, 4.16, 0.411, "Rust")
            pole(p, j * 21 + 9, -w * 0.31, 12, 0.53, 0.626, K, 12, 0.38)


def stacks():
    p = Part("Chimney")
    smoke = Part("Smoke")
    p.turn(
        0,
        0,
        [
            (0, 3.61),
            (0.89, 3.61),
            (1.2, 3.39),
            (5.4, 3.39),
            (6, 3.18),
            (6.37, 2.881),
            (42, 1.667),
            (43.92, 1.616),
        ],
        C,
        32,
    )
    for z in [1.32, 4.97, 5.33, 6.43, 10.4, 16, 22, 28, 34, 40, 42]:
        r = 3.48 if z < 6 else 3.18 - z * 0.034
        pole(p, 0, 0, z, 0.17, r, (R if z < 7 else K), 32)
    for z, r, h, m in [
        (42, 1.79, 2.4, "Soot"),
        (42.4, 1.91, 0.236, B),
        (44.13, 1.9, 0.314, K),
        (44.44, 1.545, 0.025, "Oil"),
    ]:
        pole(p, 0, 0, z, h, r, m, 32)
    for j in range(63):
        z = j * 0.568 + 6.46
        block(p, 0.02, 3.27 - z * 0.034, z, 0.636, 0.22, 0.038, K)
    for s in signs:
        p.bar((s * 0.27, 3.19, 6), (s * 0.27, 1.89, 42), 0.061, 0.067, K)
    block(p, 0, 0, 0, 5.36, 5.36, 41, None, True)
    # Interleaved vertical sheets. Shading fades as a function of height and distance to centre.
    for j in range(3):
        th = j * pi / 3
        smoke.solid(
            [
                (7.2 * cos(th) * a + z * 0.44, 7.2 * sin(th) * a, z)
                for a, z in [(-1, 0), (1, 0), (1, 28), (-1, 28)]
            ],
            [(0, 1, 2, 3)],
            "Fume",
        )
    for j, (x, y) in enumerate(
        [
            (273, 47),
            (286, 47),
            (270, 147),
            (283, 147),
            (349, 193),
            (395, 244),
            (431, 249),
            (524, 143),
            (580, 175),
            (84, 298),
            (229, 179),
            (251, 232),
            (440, 87),
            (464, 175),
            (381, 368),
            (649, 265),
        ]
    ):
        p.put(x, y)
        if j % 3 != 1:
            smoke.put(x, y, 44)


def facade(k, w, d, count, mat, dwelling=False):
    p = Part(k)
    h = count * 3.48 + 0.92
    if k == "Office":
        for side in signs:
            block(p, side * (w / 2 - 0.186), 0, -0.17, 0.372, d, h + 0.17, mat, True)
            block(p, side * 18.185, 10.31, -0.17, 33.63, 0.37, h + 0.17, mat, True)
            block(p, side * 18.185, 10.5, 0.12, 33.63, 0.25, 0.68, M)
            block(p, side * 1.338, 10.323, 0.12, 0.19, 0.68, 3.04, M)
        block(p, 0, -10.318, -0.17, w, 0.364, h + 0.17, mat, True)
        block(p, 0, 10.32, 3.1, 2.77, 0.36, h - 3.1, mat, True)
        block(p, 0, 10.665, 3.11, 3.24, 0.551, 0.332, M)
    else:
        block(p, 0, 0, -0.17, w, d, h + 0.17, mat, True)
    for s in signs:
        if k != "Office" or s < 0:
            block(p, 0, s * d / 2, 0.12, w, 0.25, 0.68, M)
        for a in range(count):
            z = 0.86 + a * 3.48
            for j in range(round(w / 3.1)):
                x = w * ((j + 0.5) / round(w / 3.1) - 0.5)
                if j == round(w / 3.1) // 2 and a == 0:
                    if k == "Office" and s > 0:
                        for side in signs:
                            block(p, side * 1.264, 11.21, 0.171, 0.128, 1.31, 2.88, W, True)
                            for zz in (0.25, 1.23, 2.796):
                                block(p, side * 1.193, 11.21, zz, 0.059, 1.248, 0.092, T)
                        continue
                    block(p, x, s * (d / 2 + 0.088), 0.16, 1.85, 0.21, 2.98, W)
                    for dx in (-0.99, 0, 0.99):
                        block(p, x + dx, s * (d / 2 + 0.21), 0.18, 0.138, 0.17, 3.12, K)
                    block(p, x, s * (d / 2 + 0.67), 3.37, 2.63, 1.61, 0.156, H)
                    block(p, x, s * (d / 2 + 0.67), 3.5, 2.6, 1.61, 0.153, Z)
                    continue
                block(p, x, s * (d / 2 + 0.119), z + 0.34, 1.5, 0.072, 2.23, G)
                for u in (-0.81, 0, 0.81):
                    block(p, x + u, s * (d / 2 + 0.172), z + 0.29, 0.114, 0.132, 2.29, T if dwelling else L)
                for v in (0.25, 1.89, 2.55):
                    block(p, x, s * (d / 2 + 0.172), z + v, 1.829, 0.211, 0.119, T if dwelling else L)
                if not dwelling:
                    block(p, x, s * (d / 2 + 0.172), z + 2.688, 1.986, 0.35, 0.177, R)
                    block(p, x, s * (d / 2 + 0.207), z + 2.57, 0.29, 0.357, 0.41, L)
            block(p, 0, s * (d / 2 + 0.063), z + 3.082, w, 0.292, 0.179, C if not dwelling else W)
        for j in range(int(d / 3)):
            y = d * ((j + 0.5) / int(d / 3) - 0.5)
            for a in range(count):
                z = 1.2 + a * 3.48
                block(p, s * (w / 2 + 0.07), y, z, 0.122, 1.57, 2.17, G)
                for q in (-0.827, 0, 0.827):
                    block(p, s * (w / 2 + 0.175), y + q, z, 0.139, 0.11, 2.16, L)
                for v in (-0.14, 1.59, 2.16):
                    block(p, s * (w / 2 + 0.19), y, z + v, 0.224, 1.85, 0.153, L)
        for j in range(4):
            block(
                p,
                (w / 2 - 0.28) * s,
                (d / 2 - d * j / 3) * 0.982,
                0.52,
                0.79,
                0.729,
                h - 0.412,
                B if not dwelling else W,
            )
        for z, m in [(h, H), (h + 0.18, Z)]:
            p.bar((0, s * (d / 2 + 0.415), z), (0, 0, z + 2.352), w + 0.745, 0.2, m)
        for a in range(2 if w < 30 else 4):
            block(p, (a + 0.5) * w / (2 if w < 30 else 4) - w / 2, s * 2, h + 1, 0.766, 0.973, 2.62, B)
    p.solid(
        [
            (x, y, z)
            for x in (-w / 2, w / 2)
            for y, z in [(-d / 2, h - 0.05), (d / 2, h - 0.05), (0, h + 2.39)]
        ],
        [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)],
        mat,
    )
    if dwelling:
        for j in range(int(h / 0.216)):
            for s in signs:
                block(p, 0, s * (d / 2 + 0.015), j * 0.216, w, 0.085, 0.029, W)
    return p


def entrance():
    facade("Office", 70, 21, 3, R).put(49, 33)
    facade("Keeper", 13, 9, 1, C).put(24, 70)
    facade("Clockhouse", 20, 10, 2, B).put(21, 101)
    p = solo("Entrance", 14, 82)
    for s in signs:
        block(p, 0, s * 5.45, 0, 1.05, 0.94, 7.42, K, True)
        block(p, 0, s * 5.45, 0, 1.55, 1.45, 0.81, M)
        for z in (5.51, 7.04):
            block(p, 0, s * 5.45, z, 1.43, 1.32, 0.38, S)
        for j in range(10):
            y = s * (5.17 + j * 0.066)
            block(p, 2.25, y, 0.27, 4.6, 0.062, 3.84, T)
        for z in (0.54, 2.08, 3.75):
            block(p, 2.25, s * 4.99, z, 4.57, 0.08, 0.157, K)
        block(p, 2.3, s * 5.49, 0.21, 4.65, 0.42, 3.91, None, True)
    block(p, 0, 0, 5.67, 1.087, 11.31, 1.67, P, True)
    for z in (5.67, 7.32):
        block(p, 0, 0, z, 1.26, 12.41, 0.138, S)
    block(p, 0, 0, 7.45, 1.21, 12.19, 0.095, Z)
    text_mesh(p, "ПУТИЛОВСКІЙ ЗАВОДЪ", -0.592, 0, 6.518, 1.12, L)
    fence = Part("Stockade")
    block(fence, 0, 0, 0, 5, 0.219, 4.13, W, True)
    for i in range(22):
        block(fence, -2.36 + i * 0.224, 0.115, 0.18, 0.026, 0.057, 3.93, T)
    block(fence, 2.41, 0, 0, 0.211, 0.398, 4.21, T)
    block(fence, 0, 0, 4.12, 5, 0.51, 0.077, Z)
    for a, b, x, y in [
        (14, 9, 14, 76.61),
        (14, 87.39, 14, 199),
        (14, 211, 14, 386),
        (14, 9, 477, 9),
        (539, 9, 722, 9),
        (722, 9, 722, 362),
    ]:
        steps = round(hypot(a - x, b - y) / 5)
        for i in range(steps):
            t = (i + 0.5) / steps
            fence.put(
                a + (x - a) * t,
                b + (y - b) * t,
                0,
                degrees(atan2(y - b, x - a)),
                scale=hypot(a - x, b - y) / steps / 5,
            )


def quarter():
    homeset = [
        facade("W_House" + str(i), w, d, a, m, i < 2)
        for i, (w, d, a, m) in enumerate(
            [(23, 11, 2, T), (19, 12, 1, "Board"), (30, 14, 3, M), (32, 13, 4, C)]
        )
    ]
    for x, y, j in homes:
        homeset[j].put(x, y, 0, 90 if x == -50 else 0)
    shop = facade("W_Tavern", 24, 12, 2, T, True)
    shop.put(-46, 148, 0, 90)
    stall = Part("W_Counter")
    block(stall, 0, 0, 0.15, 3.54, 1.28, 0.893, W, True)
    for s in signs:
        block(stall, 1.64 * s, 0.41, 1.04, 0.111, 0.16, 1.62, T)
        stall.bar((0, 0, 2.691), (0, s * 0.899, 2.36), 4.09, 0.132, W)
        stall.bar((0, 0, 2.79), (0, s * 0.899, 2.46), 4.09, 0.092, Z)
    for j in range(4):
        block(stall, j * 0.83 - 1.23, 0, 1.04, 0.74, 0.675, 0.25, T)
        for b in range(10):
            pole(
                stall,
                j * 0.83 - 1.48 + (b % 4) * 0.154,
                (b // 4 - 1) * 0.177,
                1.277,
                0.102,
                0.069,
                B,
                7,
                0.053,
            )
    for y in (95, 100, 105, 126, 150, 155, 160):
        stall.put(-28, y, 0, 90)
    p = solo("W_Trades")
    for y, msg, x in [(148, "ТРАКТИРЪ", -39.64), (107, "ЛАВКА", -44.17), (20, "ХЛѢБЪ", -44.17)]:
        block(p, x, y, 3.61, 0.27, 7.63, 1.07, P)
        text_mesh(p, msg, x + 0.165, y, 4.19, 1.05, L, False)
    wood = Part("W_Pale")
    block(wood, 0, 0, 0.12, 5, 0.125, 1.856, W, True)
    for j in range(24):
        block(wood, -2.42 + 0.21 * j, -0.082, 0.152, 0.181, 0.05, 1.876, T)
    block(wood, 0, 0, 2.04, 5, 0.19, 0.076, Z)
    for x, y, j in homes:
        for z in [-6, -1, 4]:
            wood.put(x - 18, y + z, 0, 90)
        wood.put(x - 15.5, y - 8.5)


def yard():
    from paths import basins, crossings

    snow = Part("Snow")
    block(snow, 0, 0, -0.418, 50, 55, 0.538, Z, True)
    for x in range(-218, 732, 50):
        for y in range(-41, 454, 55):
            if x >= 282 and 124 <= y < 289:
                continue
            snow.put(x + 25, y + 27.5)
    canal = solo("Channel", 282, 124)

    def tile(x, y, a, b, z, mat):
        block(canal, (x + a) / 2 - 282, (y + b) / 2 - 124, z - 0.545, a - x, b - y, 0.545, mat, True)

    def parapet(x, y, a, b):
        dx, dy = a - x, b - y
        midx, midy = (x + a) / 2 - 282, (y + b) / 2 - 124
        block(canal, midx, midy, 0.109, dx + 0.23, dy + 0.23, 1.27, None, True)
        block(canal, midx, midy, -0.93, dx + 0.37, dy + 0.37, 1.12, M)
        for z in (0.61, 1.21):
            block(canal, midx, midy, z, dx + 0.1, dy + 0.1, 0.134, K)
        n = ceil((dx + dy) / 4.52)
        for i in range(n + 1):
            pole(canal, x - 282 + i * dx / n, y - 124 + i * dy / n, 0.14, 1.22, 0.091, K)

    last = 124
    for x, y, a, b in basins:
        tile(282, last, 732, y, 0.12, Z)
        tile(282, y, x, b, 0.12, Z)
        tile(a, y, 732, b, 0.12, Z)
        tile(x, y, a, b, -0.773, "Ice")
        for t in (x, a):
            parapet(t, y, t, b)
        xx = x
        for start, end in crossings:
            tile(start, y, end, b, 0.12, "Grime")
            for t in (start, end):
                parapet(t, y, t, b)
            for t in (y, b):
                parapet(xx, t, start, t)
            xx = end
        for t in (y, b):
            parapet(xx, t, a, t)
        last = b
    tile(282, last, 732, 289, 0.12, Z)
    road = solo("Drive")
    drift = Part("Drift")
    for i in range(7):
        patch(
            drift,
            rng.uniform(-1.28, 1.28),
            rng.uniform(-0.45, 0.45),
            0.072,
            rng.uniform(1, 2.1),
            rng.uniform(0.61, 1.41),
            rng.uniform(0.11, 0.34),
            Z,
        )

    def street(a, b, w, m="Grime", h=0.143):
        a = Vector((*a, h))
        b = Vector((*b, h))
        d = (b - a).normalized()
        n = Vector((-d.y, d.x, 0))
        cnt = ceil((b - a).length / 7)
        for i in range(cnt):
            u = a.lerp(b, i / cnt)
            v = a.lerp(b, (i + 1) / cnt)
            road.bar(u, v, w, 0.037, m)
            for s in signs:
                f = u + n * rng.uniform(0.61, 0.86) * s
                road.bar(f, v + n * 0.736 * s, 0.183, 0.059, "Dirt" if m == "Grime" else "Grime")
                for j in range(2):
                    k = u.lerp(v, rng.random()) + n * (w * 0.5 + rng.uniform(-0.342, 0.19)) * s
                    patch(
                        road,
                        k.x,
                        k.y,
                        0.114,
                        rng.uniform(0.6, 1.8),
                        rng.uniform(0.6, 1.6),
                        rng.uniform(0.078, 0.149),
                        Z,
                        9,
                    )
                if rng.random() < 0.23:
                    k = u + n * s * (w * 0.55 + 1.6)
                    drift.put(k.x, k.y, 0, rng.randrange(180))

    for a, b in [(-41, 169.4), (169.4, 454)]:
        street((highway(a), a), (highway(b), b), 12, "Cobbles")
        for s in signs:
            street((s * 7.55 + highway(a), a), (s * 7.55 + highway(b), b), 2.88, "Grime")
    for y in (0, 82, 127, 170, 209, 247, 330, 379):
        street((-218, y), (-9, y), 6.85, "Grime", 0.15)
    for x in (-79, -145, -205):
        street((x, -22), (x, 238), 5.26, "Grime", 0.138)
    for a, b, w in [
        ((0, 0), (492, 0), 8),
        ((-3, 82), (108, 82), 8),
        ((14, 205), (720, 205), 7),
        ((36, 164), (108, 164), 6),
        ((33, 250), (114, 250), 6),
        ((85, 116), (443, 116), 7),
        ((111, 308), (311, 308), 6),
        ((33, 51), (33, 302), 7),
        ((97, 0), (97, 373), 7),
        ((257, 12), (257, 396), 8),
        ((255, 90), (476, 90), 5),
        ((265, 358), (472, 358), 5),
        ((487, 31), (487, 410), 5),
        ((411, 159), (411, 269), 5),
    ]:
        street(a, b, w, "Dirt", 0.142 + rng.random() * 0.01)
    track = Part("Track")
    for s in signs:
        for z, b, h, m in [
            (0.133, 0.138, 0.016, "Rust"),
            (0.146, 0.035, 0.063, K),
            (0.205, 0.069, 0.035, S),
        ]:
            block(track, 0, s * 0.762, z, 6, b, h, m)
    for i in range(9):
        block(track, -2.671 + i * 0.667, 0, 0.088, 0.232, 2.78, 0.057, "Rails")
        for s in signs:
            block(track, -2.671 + i * 0.667, 0.762 * s, 0.139, 0.194, 0.31, 0.033, K)

    def rail(seq):
        for a, b in zip(seq, seq[1:]):
            x, y = a
            u, v = b
            n = round(hypot(u - x, v - y) / 6)
            for i in range(n):
                t = (i + 0.5) / n
                track.put(
                    x + (u - x) * t,
                    y + (v - y) * t,
                    0,
                    degrees(atan2(v - y, u - x)),
                    scale=hypot(u - x, v - y) / (6 * n),
                )

    for i in range(3):
        rail([(-218, rail_y(i, -218)), (732, rail_y(i, 732))])
    # Curves replace sharp turnouts. The station throat remains clear of the main aisles.
    rail(
        [
            (286, rail_y(0, 286)),
            (258, 381),
            (231, 374),
            (212, 366),
            (193, 356),
            (179, 354),
            (130, 354),
            (69, 354),
            (46, 347),
            (34, 327),
            (34, 303),
            (41, 281),
            (43, 241),
            (52, 224),
            (72, 214),
            (91, 210),
            (702, 210),
        ]
    )
    rail([(91, 210), (114, 205), (139, 200), (401, 200), (428, 203), (454, 210)])
    rail([(460, 210), (470, 195), (478, 173), (478, 52)])
    rail([(58, 221), (64, 206), (82, 194), (111, 191), (249, 191)])
    rail([(218, rail_y(2, 218)), (179, 412), (125, 422), (-218, 424)])


def stock():
    p = Part("Crate")
    block(p, 0, 0, 0, 1.4, 1.23, 1.22, W, True)
    for s in signs:
        for z in (0.055, 1.08):
            block(p, 0, 0.623 * s, z, 1.54, 0.103, 0.119, T)
        p.bar((-0.66, 0.642 * s, 0.137), (0.64, 0.642 * s, 1.125), 0.089, 0.134, T)
        for d in signs:
            block(p, 0.69 * s, 0.55 * d, 0.025, 0.107, 0.116, 1.24, T)
    drum = Part("Cask")
    drum.turn(0, 0, [(0, 0.33), (0.37, 0.394), (0.61, 0.395), (0.97, 0.33)], W, 16)
    for z, r in [(0.045, 0.351), (0.26, 0.401), (0.67, 0.4), (0.887, 0.367)]:
        pole(drum, 0, 0, z, 0.06, r, K, 16)
    block(drum, 0, 0, 0, 0.64, 0.64, 0.95, None, True)
    for x, y in [
        (51, 52),
        (52, 127),
        (131, 187),
        (168, 184),
        (286, 194),
        (351, 220),
        (273, 311),
        (324, 311),
        (187, 361),
        (442, 218),
        (544, 191),
        (122, 399),
        (570, 317),
        (358, 45),
        (-57, 119),
        (-96, 54),
    ]:
        for i in range(7):
            p.put(x + i * 1.52, y, 0.12)
            if i in (0, 1, 3):
                p.put(x + i * 1.52, y, 1.36)
        for i in range(5):
            drum.put(x + i * 0.867, y - 1.785, 0.12)
    wagon = Part("Wagon")
    block(wagon, 0, 0, 0.81, 8.26, 2.77, 0.36, K, True)
    for s in signs:
        for j in (0, 1, 2, 3, 4):
            block(wagon, 0, s * 1.364, 1.16 + 0.183 * j, 8.04, 0.123, 0.172, T)
            block(wagon, 4.027 * s, 0, 1.16 + 0.183 * j, 0.11, 2.69, 0.172, T)
        for j in range(6):
            block(wagon, -3.93 + j * 1.565, s * 1.43, 1.15, 0.082, 0.08, 0.91, K)
        for a in signs:
            wheel(wagon, 2.56 * s, 0.762 * a, 0.67, 0.428, 1, K, 0.079, 10)
            block(wagon, 2.56 * s, a * 1.113, 0.522, 0.624, 0.214, 0.367, F)
        wagon.round((2.56 * s, -1.21, 0.67), (2.56 * s, 1.21, 0.67), 0.133, K)
    block(wagon, 0, 0, 0.22, 8.03, 2.762, 1.89, None, True)
    for y, x, n in [(200, 175, 4), (405, 326, 8), (410, 570, 4), (210, 334, 5), (354, 117, 3)]:
        for i in range(n):
            xx = x + i * 9.06
            if y in (405, 410):
                j = 0 if y == 405 else 1
                wagon.put(xx, rail_y(j, xx), 0, rail_yaw(j))
            else:
                wagon.put(xx, y)
    trolley = Part("Cart")
    block(trolley, 0, 0, 0.343, 2.4, 1.2, 0.157, T, True)
    for s in signs:
        for a in signs:
            wheel(trolley, 0.778 * s, 0.494 * a, 0.21, 0.182, 1, K, 0.036, 7)
            block(trolley, 0.913 * s, 0.56 * a, 0.474, 0.085, 0.081, 0.66, K)
    for j in range(5):
        trolley.round((-1.4, j * 0.181 - 0.36, 0.589), (1.2, j * 0.181 - 0.36, 0.589), 0.084, S)
    for x, y in [
        (128, 186),
        (211, 171),
        (245, 87),
        (68, 86),
        (94, 255),
        (152, 154),
        (286, 208),
        (318, 354),
        (219, 235),
        (-35, 124),
        (-84, 138),
        (120, 72),
    ]:
        trolley.put(x, y, 0.12, 16)


def machines():
    lathe = Part("I_Lathe")
    chuck = Part("A_Chuck")
    for s in signs:
        block(lathe, 1.34 * s, 0, 0, 0.63, 0.94, 0.13, K)
        block(lathe, 1.34 * s, 0, 0.117, 0.55, 0.749, 0.71, F)
        block(lathe, 1.34 * s, 0, 0.78, 0.62, 0.86, 0.136, K)
        block(lathe, 0, 0.29 * s, 0.91, 3.98, 0.166, 0.178, S)
    block(lathe, 0, 0, 0.625, 3.93, 0.682, 0.316, F)
    block(lathe, -1.471, 0, 1.035, 0.868, 0.866, 0.598, F)
    block(lathe, -1.46, 0, 0.22, 0.33, 0.79, 0.53, P)
    for j in range(6):
        block(lathe, -1.46, 0.401, 0.27 + j * 0.078, 0.204, 0.023, 0.027, K)
    block(lathe, 0, 0, 0.03, 3.94, 0.974, 1.456, None, True)
    lathe.round((-1.87, 0.412, 0.759), (1.83, 0.412, 0.759), 0.049, S)
    for j in range(32):
        lathe.round((-0.88 + 0.06 * j, 0.412, 0.759), (-0.86 + 0.06 * j, 0.412, 0.759), 0.056, K)
    for i in range(3):
        lathe.round((-1.99 + i * 0.237, 0, 1.71), (-1.75 + i * 0.237, 0, 1.71), 0.297 - i * 0.057, K, 24)
    block(lathe, 1.264, 0, 1.036, 0.72, 0.69, 0.398, F)
    lathe.round((1.602, 0, 1.414), (0.948, 0, 1.414), 0.173, S)
    lathe.round((0.948, 0, 1.414), (0.712, 0, 1.414), 0.097, K, 16, 0.018)
    wheel(lathe, 1.769, 0, 1.415, 0.271, 0, K, 0.041)
    block(lathe, 0.116, 0, 1.045, 0.682, 1.098, 0.124, P)
    block(lathe, 0.116, 0.485, 0.644, 0.716, 0.22, 0.54, F)
    block(lathe, 0.116, 0.21, 1.169, 0.475, 0.5, 0.198, K)
    block(lathe, 0.116, 0.188, 1.37, 0.276, 0.346, 0.149, S)
    for j in range(4):
        pole(lathe, 0.04 + 0.15 * (j % 2), 0.092 + 0.18 * (j // 2), 1.515, 0.056, 0.028, K, 6)
    for x, z, r in [(0.29, 0.902, 0.223), (-0.26, 1.15, 0.095), (-1.56, 1.29, 0.15)]:
        wheel(lathe, x, 0.672, z, r, 1, K, 0.035, 6)
    for j in range(3):
        lathe.bar((-1.44, 0.45, 1.248), (-1.5 + j * 0.153, 0.567, 1.577), 0.027, 0.023, S)
    chuck.round((0, 0, 0), (0.225, 0, 0), 0.285, S, 32)
    for j in range(3):
        th = j * 2 * pi / 3
        chuck.bar(
            (0.248, 0.094 * cos(th), 0.094 * sin(th)),
            (0.248, 0.319 * cos(th), 0.319 * sin(th)),
            0.075,
            0.082,
            K,
        )
    chuck.round((0.157, 0, 0), (1.826, 0, 0), 0.103, S, 24)
    chuck.round((0.22, 0, 0), (0.67, 0, 0), 0.147, "Rust", 18)
    drill = Part("I_Drill")
    block(drill, 0, 0, 0, 1.12, 1.33, 0.16, F, True)
    pole(drill, 0, -0.294, 0.158, 2.4, 0.136, S, 18)
    for z in (0.17, 0.88, 1.01, 2.17, 2.41):
        pole(drill, 0, -0.294, z, 0.132, 0.27, F, 16)
    block(drill, 0, 0.072, 2.07, 0.387, 1.197, 0.371, F)
    block(drill, 0, 0.21, 0.821, 0.894, 0.736, 0.153, K)
    for i in range(5):
        block(drill, i * 0.153 - 0.316, 0.21, 0.963, 0.063, 0.723, 0.023, S)
    pole(drill, 0, 0.438, 1.492, 1.18, 0.08, S)
    pole(drill, 0, 0.438, 1.376, 0.209, 0.118, K)
    pole(drill, 0, 0.438, 1.086, 0.321, 0.031, S)
    for j in range(3):
        pole(drill, 0, 0.438, 2.429 + 0.137 * j, 0.135, 0.272 - 0.039 * j, K, 16)
    wheel(drill, 0.334, 0.291, 2.106, 0.266, 0, S, 0.035, 4)
    block(drill, 0, 0, 0, 0.881, 1.16, 2.51, None, True)
    shaft = Part("I_Shaft")
    shaft.round((-3, 0, 0), (3, 0, 0), 0.067, S)
    # Cantilever the bearing beam below the overhead travelling crane.
    block(shaft, 0, 0, 0.812, 6, 0.22, 0.187, K)
    block(shaft, -2.88, -2.49, 0.865, 0.175, 5.21, 0.244, F)
    shaft.bar((-2.88, -4.98, -0.635), (-2.88, -0.5, 0.905), 0.115, 0.123, K)
    for d in (-2.62, 2.62):
        block(shaft, d, 0, -0.16, 0.145, 0.32, 1.091, K)
        block(shaft, d, 0, -0.145, 0.25, 0.362, 0.312, F)
    for d in (-1.93, -1.71):
        shaft.round((d, 0, 0), (d + 0.18, 0, 0), 0.318, K, 24)
        wheel(shaft, d, 0, 0, 0.315, 0, S, 0.034)
    belt = Part("I_Belt")
    for s in signs:
        block(belt, 0, 0.309 * s, 0, 0.161, 0.014, 3.504, "Strap")
    for i in range(17):
        x = 117 + i * 6
        lathe.put(x, 77.5, 0.18)
        shaft.put(x, 77.5, 5.384)
        belt.put(x - 1.837, 77.5, 1.886)
        if i < 6:
            chuck.put(x - 1.058, 77.5, 1.598)
        else:
            if "I_Stock" not in parts:
                p = Part("I_Stock")
                p.round((0, 0, 0), (0.25, 0, 0), 0.296, K, 24)
                p.round((0, 0, 0), (1.812, 0, 0), 0.116, S)
            parts["I_Stock"].put(x - 1.058, 77.5, 1.598)
        if i % 2 == 0:
            drill.put(x, 86.67, 0.18, 171)
    engine = Part("I_Engine")
    block(engine, 0, 0, 0, 7.88, 2.91, 0.54, C, True)
    block(engine, 0, 0, 0.5, 7.71, 2.76, 0.278, F)
    block(engine, 0, 0, 0.77, 7.46, 2.89, 2.47, None, True)
    engine.round((-3.44, 0, 1.723), (-0.75, 0, 1.723), 0.792, F, 32)
    for x in (-3.47, -3.18, -0.984, -0.741):
        engine.round((x, 0, 1.723), (x + 0.112, 0, 1.723), 0.857, S, 32)
        for i in range(14):
            engine.round(
                (x - 0.036, 0.792 * cos(i * pi / 7), 1.723 + 0.792 * sin(i * pi / 7)),
                (x + 0.175, 0.792 * cos(i * pi / 7), 1.723 + 0.792 * sin(i * pi / 7)),
                0.044,
                K,
                6,
            )
    engine.round((-0.78, 0, 1.723), (2.77, 0, 1.723), 0.157, S)
    for a in (1, 2.586):
        block(engine, a, 0, 0.74, 0.39, 1.16, 0.84, F)
    for j in range(2):
        pole(engine, -2.61 + j * 1.03, 0, 2.19, 1.4, 0.151, "Rust")
        wheel(engine, -2.61 + j * 1.03, 0, 3.595, 0.256, 2, "Bronze", 0.041)
    fly = Part("A_Flywheel")
    wheel(fly, 0, 0, 0, 1.57, 1, F, 0.218, 10)
    for s in signs:
        ring(fly, 0, 0.138 * s, 0, 1.57, 1, S, 0.091, 40)
    fly.round((0, -0.462, 0), (0, 0.31, 0), 0.28, S, 20)
    for x in (128, 164, 200):
        engine.put(x, 89.37, 0.18)
        fly.put(x + 2.55, 88.17, 2.024)


def forging():
    forge = Part("I_Hearth")
    block(forge, 0, 0, 0, 2.861, 1.853, 0.88, "Soot", True)
    block(forge, 0, 0.688, 0.858, 2.868, 0.486, 1.762, C, True)
    block(forge, 0, 0, 0.814, 3.012, 1.99, 0.16, K)
    block(forge, 0, -0.16, 0.97, 2.06, 1.072, 0.048, "Hot")
    for i in range(47):
        pole(
            forge,
            rng.uniform(-1.19, 1.19),
            rng.uniform(-0.645, 0.382),
            0.99,
            rng.uniform(0.064, 0.221),
            rng.uniform(0.062, 0.178),
            K if i % 3 else "Hot",
            6,
            0.041,
        )
    for s in signs:
        block(forge, s * 1.364, 0, 0.9, 0.155, 1.723, 1.511, C)
    forge.solid(
        [
            (x * w, y * w * 0.613, h)
            for w, h in [(1.57, 2.43), (0.391, 3.808)]
            for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ],
        BOX,
        K,
    )
    pole(forge, 0, 0, 3.8, 8.11, 0.289, K, 16)
    for i in range(6):
        pole(forge, 0, 0, 4.114 + i * 1.153, 0.071, 0.328, "Rust", 16)
    anvil = Part("I_Anvil")
    pole(anvil, 0, 0, 0, 0.536, 0.413, T, 11)
    for z in (0.058, 0.41):
        pole(anvil, 0, 0, z, 0.074, 0.425, K)
    block(anvil, 0, 0, 0, 0.797, 0.729, 0.96, None, True)
    for z, a, b, h, m in [
        (0.512, 0.642, 0.454, 0.114, F),
        (0.625, 0.293, 0.277, 0.221, K),
        (0.836, 0.741, 0.28, 0.149, S),
    ]:
        block(anvil, 0, 0, z, a, b, h, m)
    anvil.round((0.349, 0, 0.901), (0.785, 0, 0.901), 0.118, S, 12, 0.022)
    anvil.bar((-0.24, -0.066, 1.057), (0.079, -0.47, 0.994), 0.052, 0.052, T)
    block(anvil, -0.237, -0.056, 0.985, 0.18, 0.114, 0.125, K)
    press = Part("I_Press")
    block(press, 0, 0, 0, 2.47, 1.94, 0.35, F, True)
    for s in signs:
        block(press, 0.921 * s, 0, 0.31, 0.412, 1.46, 3.261, F)
        block(press, 0.933 * s, 0.708, 0.567, 0.252, 0.124, 2.87, S)
        for z in (0.482, 2.76, 3.317):
            block(press, s * 0.912, 0, z, 0.544, 1.55, 0.137, K)
    block(press, 0, 0, 3.218, 2.386, 1.627, 0.877, F)
    block(press, 0, 0.046, 0.53, 1.784, 1.53, 0.511, K)
    block(press, 0, 0.117, 1.021, 1.631, 1.492, 0.166, S)
    block(press, 0, 0, 0.35, 2.3, 1.745, 3.82, None, True)
    for i in range(7):
        pole(press, i * 0.236 - 0.719, 0.642, 4.089, 0.084, 0.052, S, 6)
    wheel(press, 0, 0.825, 3.626, 0.455, 1, K, 0.059, 8)
    ram = Part("A_Ram")
    block(ram, 0, 0, 0, 1.239, 1.48, 0.354, S)
    block(ram, 0, 0, 0.325, 0.716, 0.924, 1.652, K)
    drive = Part("A_Crank")
    wheel(drive, 0, 0, 0, 0.958, 0, K, 0.143, 7)
    ring(drive, 0.066, 0, 0, 0.981, 0, S, 0.052, 36)
    steam = Part("Steam")
    sparks = Part("I_Sparks")
    for j in range(3):
        th = j * pi / 3
        steam.solid(
            [
                (1.28 * a * cos(th) + z * 0.175, 1.28 * a * sin(th), z)
                for a, z in [(-1, 0), (1, 0), (1, 4.25), (-1, 4.25)]
            ],
            [(0, 1, 2, 3)],
            "Mist",
        )
    for i in range(2):
        sparks.solid(
            [(a * (1 - i), a * i, z) for a, z in [(-1, 0), (1, 0), (1, 1.92), (-1, 1.92)]],
            [(0, 1, 2, 3)],
            "Spark",
        )
    for i in range(7):
        x = 116 + 12 * i
        press.put(x, 159, 0.18)
        ram.put(x, 159, 1.627)
        drive.put(x - 1.356, 159, 3.757)
        forge.put(x + 2, 170, 0.18)
        sparks.put(x + 2, 169.567, 1.331)
        anvil.put(x + 2, 167.716, 0.18)
        if i % 2 == 0:
            steam.put(x + 2, 170, 11.91)
    for x, y in [(270, 153), (283, 153), (359, 176), (540, 161), (367, 250)]:
        steam.put(x, y, 11.51)


def casting():
    p = Part("I_Cupola")
    pole(p, 0, 0, 0.045, 1.012, 1.672, "Soot", 20)
    p.turn(
        0, 0, [(0.98, 1.417), (2.457, 1.445), (3.29, 1.72), (6.93, 1.72), (7.94, 0.917), (10, 0.87)], F, 24
    )
    for j in range(11):
        pole(p, 0, 0, 1.12 + j * 0.563, 0.115, 1.51 if j < 4 else 1.813, "Rust", 24)
    for i in range(16):
        t = i * pi / 8
        block(p, 1.735 * cos(t), 1.735 * sin(t), 3.49, 0.091, 0.092, 3.481, K)
    pole(p, 0, 0, 9.69, 5.18, 0.837, "Soot", 24)
    block(p, 0, 0, 0, 3.33, 3.33, 7.9, None, True)
    block(p, 0, 1.378, 1.17, 0.952, 0.408, 0.762, "Hot")
    p.bar((0, 1.59, 1.276), (0, 2.893, 0.849), 0.596, 0.167, F)
    p.bar((0, 1.59, 1.373), (0, 2.893, 0.947), 0.321, 0.052, "Hot")
    bowl = Part("I_Ladle")
    pole(bowl, 0, 0, 0, 1.05, 0.635, "Rust", 24, 0.943)
    pole(bowl, 0, 0, 1.04, 0.031, 0.862, "Hot", 24)
    ring(bowl, 0, 0, 1.047, 0.925, 2, K, 0.085)
    for i in range(19):
        a = pi * i / 19
        bowl.bar(
            (1.053 * cos(a), 0, 1 + 1.052 * sin(a)),
            (1.053 * cos(a + pi / 19), 0, 1 + 1.052 * sin(a + pi / 19)),
            0.072,
            0.046,
            K,
        )
    block(bowl, 0, 0, 0, 1.65, 1.65, 1.17, None, True)
    for i in range(7):
        p.put(126 + 16 * i, 244, 0.18)
        bowl.put(126 + 16 * i, 246.234, 0.18)
        bowl.put(127 + 16 * i, 255.658, 0.18, 30)


def detail():
    bench = Part("I_Bench")
    tools = Part("I_Tools")
    block(bench, 0, 0, 0.848, 3.17, 0.886, 0.126, T)
    block(bench, 0, 0, 0.06, 3.19, 0.886, 0.937, None, True)
    for s in signs:
        for t in signs:
            block(bench, s * 1.326, t * 0.33, 0, 0.143, 0.143, 0.89, W)
        block(bench, 1.316 * s, 0, 0.571, 0.116, 0.813, 0.161, W)
    for j in range(4):
        block(bench, -1.17 + j * 0.773, 0, 0.586, 0.722, 0.832, 0.253, W)
        block(bench, -1.17 + j * 0.773, 0.434, 0.677, 0.186, 0.06, 0.045, K)
        tools.round((-1.47, -0.28 + 0.156 * j, 0.057), (-0.41, -0.28 + 0.156 * j, 0.057), 0.053, S, 10)
        tools.bar((0.26 + j * 0.207, -0.21, 0.039), (0.12 + j * 0.207, 0.237, 0.039), 0.057, 0.069, T)
        block(tools, 0.25 + j * 0.207, -0.203, 0, 0.173, 0.09, 0.121, K)
    block(tools, 1.286, 0, 0, 0.376, 0.561, 0.156, F)
    for s in signs:
        block(tools, 1.264 + 0.133 * s, 0, 0.11, 0.088, 0.339, 0.167, S)
    wheel(tools, 1.594, 0, 0.16, 0.127, 0, K, 0.023, 4)
    lamp = Part("I_Pendant")
    pole(lamp, 0, 0, 0, 0.236, 0.13, "Glow", 12)
    pole(lamp, 0, 0, 0.094, 0.273, 0.412, P, 20, 0.103)
    pole(lamp, 0, 0, 0.349, 0.22, 0.08, K)
    pole(lamp, 0, 0, 0.49, 2.61, 0.022, K, 6)
    for name, x, y, n, w, style in shops:
        crane = Part("A_Bridge" + name)
        for s in signs:
            block(crane, s * 0.82, 0, 0, 0.31, w * 0.645, 0.539, "Rust")
            block(crane, s * 0.82, 0, 0.53, 0.42, w * 0.645, 0.1, F)
            block(crane, 0, s * w * 0.31, -0.23, 2.63, 0.43, 0.65, K)
            for j in range(10):
                crane.bar(
                    (0.83 * s, (j - 5) * w * 0.06, 0.26),
                    (-0.83 * s, (j - 4) * w * 0.06, 0.26),
                    0.072,
                    0.112,
                    K,
                )
        block(crane, 0, 3.8, -0.321, 2.08, 1.544, 0.551, K)
        for s in signs:
            pole(crane, 0, 3.8 + 0.404 * s, -2.61, 2.36, 0.031, K)
        block(crane, 0, 3.8, -2.917, 2.416, 0.956, 0.501, S)
        for t in (0.76, -0.76):
            block(crane, t, 3.8, -2.96, 0.14, 1.01, 0.636, K)
        # Riveted lattice sides and the two suspended steel slings.
        for s in signs:
            for z in (0.047, 0.578):
                block(crane, s * 1.011, 0, z, 0.104, w * 0.614, 0.074, K)
            for i in range(24):
                yy = (i - 12) * w * 0.025
                z = 0.097 if i % 2 else 0.578
                crane.bar((s * 1.024, yy, z), (s * 1.024, yy + w * 0.025, 0.675 - z), 0.069, 0.063, S)
                for h in (0.101, 0.57):
                    crane.round((s * 1.05, yy, h), (s * 1.109, yy, h), 0.037, F, 6)
            crane.bar((0, 3.8, -1.908), (s * 0.76, 3.8, -2.393), 0.054, 0.064, S)
            for t in signs:
                pole(crane, s * 0.76, 3.8 + t * 0.466, -2.85, 0.47, 0.031, K)
        crane.put(cranes[name][0], y, 7.268)
        for j in range(n // 2):
            xx = x + 6 + j * 12
            if name != "Machine" or j > 2:
                yy = y + (0.5 * w - 2.37)
                bench.put(xx, yy, 0.18)
                tools.put(xx, yy, 1.154)
            for s in signs:
                lamp.put(xx, y + 2.57 * s, 5.076)


def finish_yard():
    pile = Part("StockIron")
    block(pile, 0, 0, 0.129, 7.18, 2.1, 1.32, None, True)
    for s in signs:
        block(pile, 2.62 * s, 0, 0.122, 0.29, 2.49, 0.19, T)
        for t in signs:
            block(pile, 2.76 * s, t * 1.077, 0.16, 0.12, 0.171, 1.477, K)
    for j in range(5):
        for i in range(8 - j):
            y = (i - (7 - j) * 0.5) * 0.255
            pile.round(
                (-3.55, y, 0.44 + j * 0.221),
                (3.55, y, 0.44 + j * 0.221),
                0.126,
                "Rust" if i % 3 == 0 else S,
                12,
            )
    for x, y in [
        (65, 69),
        (84, 91),
        (63, 124),
        (127, 105),
        (128, 132),
        (180, 135),
        (230, 158),
        (87, 226),
        (210, 221),
        (234, 273),
        (308, 220),
        (360, 223),
        (432, 271),
        (351, 49),
        (177, 368),
        (480, 217),
        (584, 190),
        (669, 323),
        (449, 343),
        (164, 55),
    ]:
        for i in range(3):
            pile.put(x, y + i * 2.824)
    lamp = Part("YardLamp")
    lamp.turn(
        0, 0, [(0, 0.349), (0.25, 0.36), (0.36, 0.271), (1.17, 0.197), (1.314, 0.16), (6.12, 0.081)], K, 12
    )
    block(lamp, 0, 0, 0.1, 0.412, 0.412, 5.9, None, True)
    lamp.bar((0, 0, 6.1), (0, 1.848, 6.1), 0.099, 0.089, K)
    lamp.bar((0, 0, 5.04), (0, 1.24, 6.11), 0.072, 0.066, K)
    pole(lamp, 0, 1.74, 5.608, 0.511, 0.047, K)
    pole(lamp, 0, 1.74, 5.43, 0.272, 0.389, F, 16, 0.129)
    pole(lamp, 0, 1.74, 5.246, 0.212, 0.126, "Glow")
    for x in (23, 54, 94, 260, 478, 536):
        for y in (76, 157, 197, 269, 339):
            if x == 23 and y == 76:
                continue
            lamp.put(x - 10 if x == 478 else x, (181 if y == 157 else y) if x in (478, 536) else y)
    for y in range(27, 362, 32):
        lamp.put(highway(y) - 9.8, y, 0, -90)
    for y in (69, 101, 176, 258):
        for i in range(3):
            block_base = parts["Drift"]
            block_base.put(15.1, y + 1.68 * i, 0.054, 90)
    bunker = Part("Coal")
    block(bunker, 0, 0, 0.122, 13, 6, 1.47, None, True)
    for s in signs:
        block(bunker, 6.41 * s, 0, 0.09, 0.258, 6, 1.84, W)
        for i in range(9):
            block(bunker, 6.58 * s, -2.62 + i * 0.641, 0.1, 0.13, 0.125, 1.942, K)
    for j in range(32):
        patch(
            bunker,
            rng.uniform(-4.3, 4.3),
            rng.uniform(-1.6, 1.6),
            0.126,
            1.91,
            1.68,
            rng.uniform(1.11, 2.71),
            "Oil",
        )
    for x, y in [(281, 191), (353, 181), (364, 175), (565, 179), (454, 117), (397, 181), (306, 191)]:
        bunker.put(x, y)
    annex = Part("W_LeanTo")
    block(annex, 0, 0, 0, 6.46, 3.8, 2.29, W, True)
    annex.bar((0, -2.21, 2.24), (0, 2.14, 2.81), 6.971, 0.125, T)
    annex.bar((0, -2.21, 2.34), (0, 2.14, 2.91), 6.974, 0.131, Z)
    for s in signs:
        block(annex, 1.61 * s, -1.965, 0.11, 1.986, 0.16, 2.05, T)
        annex.bar((1.61 * s - 0.984, -2.058, 0.16), (1.61 * s + 0.984, -2.058, 2.1), 0.095, 0.125, W)
    for x, y, j in homes:
        if x < -80:
            annex.put(x + 11, y + 10.84)
    tree = Part("W_Birch")
    pole(tree, 0, 0, 0, 7.35, 0.248, "Board", 11, 0.073)
    block(tree, 0, 0, 0, 0.4, 0.4, 6, None, True)
    for j in range(17):
        theta = j * 2.398
        root = Vector((0, 0, 2.584 + j * 0.256))
        d = Vector((cos(theta), sin(theta), 0))
        mid = root + d * (1.71 - j * 0.049) + Vector((0, 0, rng.uniform(0.39, 1.9)))
        tree.round(root, mid, 0.078, W, 6, 0.037)
        for k in range(4):
            q = (
                mid
                + d * rng.uniform(0.27, 1.52)
                + Vector((rng.uniform(-0.75, 0.75), rng.uniform(-0.76, 0.76), rng.uniform(0.65, 2.86)))
            )
            tree.round(mid, q, 0.031, W, 5, 0.008)
            for i in range(3):
                tree.round(
                    mid.lerp(q, 0.56 + i * 0.128),
                    q
                    + Vector((rng.uniform(-0.55, 0.55), rng.uniform(-0.61, 0.61), rng.uniform(-0.44, 0.77))),
                    0.012,
                    W,
                    4,
                    0.004,
                )
    for y in range(21, 366, 21):
        for x in (-19, -90, -154):
            if abs(y - 82) > 4 and abs(y - 209) > 3 and abs(y - 270) > 24:
                tree.put(x, y, 0, rng.randrange(360))


mills()
shed()
stacks()
entrance()
quarter()
yard()
stock()
machines()
forging()
casting()
detail()
finish_yard()
from office import interior

interior(Part, block, pole, solo, text_mesh)

# Distant hand-authored replacement for the Sheds sublevel. No collision.
# Reuse the same profiles, centres, roof pitch and industrial skyline.
proxy = solo("Far_Industry", 380, 200)
for name, x, y, n, w in sites:
    mid = x + 3 * n - 380
    block(proxy, mid, y - 200, 0, n * 6, w, 7.53, C)
    for s in signs:
        block(proxy, mid, y - 200 + w * 0.5 * s, 1.58, n * 6 - 0.9, 0.24, 4.49, G)
    count = max(1, int(w / 14))
    for j in range(count):
        d = w / count
        yy = y - 200 + (j + 0.5) * d - w * 0.5
        for sign in signs:
            proxy.bar((mid, yy + sign * d / 2, 7.6), (mid, yy, 7.6 + d * 0.19), n * 6 + 0.52, 0.342, Z)
        block(proxy, mid, yy, 7.19, n * 6 - 0.04, d * 0.62, d * 0.119, C)
for a, b, *_ in parts["Chimney"].places:
    x, y = local(a, b)
    pole(proxy, x - 380, y - 200, 0, 44.46, 3.54, C, 8, 1.75)
assert all(p.places for p in parts.values())
colors = {k: tuple(min(1, v * 0.47) for v in spec[1]) for k, spec in specs.items()}
colors.update(
    {
        K: (0.05, 0.054, 0.06),
        B: (0.45, 0.125, 0.061),
        W: (0.36, 0.175, 0.1),
        G: (0.15, 0.19, 0.24),
        H: (0.23, 0.25, 0.274),
        P: (0.17, 0.213, 0.206),
        S: (0.49, 0.51, 0.55),
        "Hot": (1, 0.17, 0.018),
        "Window": (0.26, 0.336, 0.448),
    }
)
data = dict(frame=road, colors=colors, models={key: export(p) for key, p in parts.items()})
write(DOC / "layout.json", data)
print("PF17_EXPORT", len(parts), time.monotonic() - start)
