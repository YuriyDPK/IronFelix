"""Generate only additive pieces. Local axes and survey from the existing generator."""

import bpy, sys, json, random, hashlib
from pathlib import Path
from math import sin, cos, pi, radians, degrees, atan2, dist, hypot

src = Path(__file__).resolve().parent
root = src.parents[1]
sys.path[:0] = [str(src), str(root / "Scripts/Petrograd/Nevsky")]
from modules import Wall, Batch, BOX
from palace_forms import solid, rod
from palace_data import survey, load
from palette import houses, palette
from plan_geometry import inside, edges
from castle_terrain import point
from vasilyevsky_plan import BRIDGES
import palace_forms

bpy.ops.wm.read_factory_settings(use_empty=True)
out = root / "Saved/Art/Fbx"
out.mkdir(parents=True, exist_ok=True)
d = survey()
rng = random.Random(1917)
mats = {k: bpy.data.materials.new(k) for k in palette}
a = radians(13.3)


def xyz(x, y, z, a=a):
    return (-sin(a) * x - cos(a) * y, -cos(a) * x + sin(a) * y, z)


def ue(x, y, z):
    u, v, z = xyz(x - 200, y - 26, z)
    return [100 * u, -100 * v, 100 * z]


models = {}
layout = {}


def model(k):
    b = Batch()
    models[k] = b
    return Wall(b, (0, 0), (1, 0))


def place(k, p, yaw=0, scale=(1, 1, 1)):
    assert all(t > 0 for t in scale)
    layout.setdefault(k, []).append([*ue(*p), yaw + 103.3, *scale])


def along(k, w, x, y, z, scale=(1, 1, 1), ang=0):
    place(k, w.at(x, y, z), degrees(atan2(w.s, w.c)) + ang, scale)


def lathe(w, steps, mat="Iron", n=12, x=0, y=0):
    # Connected profile without hidden endcaps at every change of radius.
    pts = [
        w.at(x + r * cos(2 * pi * j / n), y + r * sin(2 * pi * j / n), z)
        for z, r in steps
        for j in range(n)
    ]
    faces = [
        (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
        for i in range(len(steps) - 1)
        for j in range(n)
    ]
    w.b.add(
        pts,
        faces + [tuple(reversed(range(n))), tuple(range(len(pts) - n, len(pts)))],
        mat,
    )


def curve(w, path, r, m="Iron", n=5):
    verts = []
    for i, (x, y, z) in enumerate(path):
        start, end = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        angle = atan2(end[2] - start[2], end[0] - start[0])
        for j in range(n):
            t = 2 * pi * j / n
            verts.append(
                w.at(
                    x - r * sin(angle) * cos(t),
                    y + r * sin(t),
                    z + r * cos(angle) * cos(t),
                )
            )
    w.b.add(
        verts,
        [
            (i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n)
            for i in range(len(path) - 1)
            for j in range(n)
        ],
        m,
    )


def scroll(w, x, y, z, r, sign, m="Iron"):
    path = []
    for i in range(18):
        t = i / 17
        a = 2.7 * pi * t
        path.append(
            (x + sign * cos(a) * r * (1 - 0.88 * t), y, z + sin(a) * r * (1 - 0.88 * t))
        )
    curve(w, path, 0.021, m)


def winter_tree(k, bush=False):
    w = model(k)
    if not bush:
        lathe(
            w,
            [
                (0, 0.33),
                (0.51, 0.25),
                (2.3, 0.192),
                (4.5, 0.153),
                (6.1, 0.09),
                (8.2, 0.032),
            ],
            "Bark",
            10,
        )
        w.block(-0.174, 0.174, -0.174, 0.174, 0, 3.8, "Bark", True, False)

    def split(o, t, length, r, level):
        x, y, z = o
        tilt = rng.uniform(0.36, 1.08)
        end = (
            x + length * cos(t) * cos(tilt),
            y + length * sin(t) * cos(tilt),
            z + length * sin(tilt),
        )
        mid = (
            (x + end[0]) * 0.5 + rng.uniform(-0.12, 0.12),
            (y + end[1]) * 0.5 + rng.uniform(-0.1, 0.1),
            (z + end[2]) * 0.5 + 0.057,
        )
        pts = []
        for p, radius in [(o, r), (mid, r * 0.82), (end, r * 0.55)]:
            for i in range(5):
                a = i * 2 * pi / 5
                pts.append((p[0] + radius * cos(a), p[1] + radius * sin(a), p[2]))
        w.b.add(
            pts,
            [
                (i * 5 + j, i * 5 + (j + 1) % 5, i * 5 + (j + 1) % 5 + 5, i * 5 + j + 5)
                for i in (0, 1)
                for j in range(5)
            ],
            "Bark",
        )
        if level:
            for s in (-1, 1):
                split(
                    end,
                    t + s * rng.uniform(0.34, 1.27),
                    length * rng.uniform(0.49, 0.81),
                    r * 0.62,
                    level - 1,
                )
            if level >= 2:
                split(mid, t + 1.66, length * 0.55, r * 0.49, level - 2)

    for i in range(13):
        split(
            (0, 0, 0.03 if bush else 2.45 + i * 0.445),
            i * 2.4,
            rng.uniform(0.32, 0.68)
            if bush
            else rng.uniform(1.59, 2.38) * (1 - 0.026 * i),
            0.029 if bush else 0.115 - i * 0.006,
            2 if bush else 3,
        )


def export(k, b):
    name = "SM_PA_" + k

    def new_mesh(label, verts, faces):
        data = bpy.data.meshes.new(label)
        data.from_pydata(
            [(x, -y, z) for x, y, z in verts], [], [f[::-1] for f in faces]
        )
        data.update()
        ob = bpy.data.objects.new(label, data)
        bpy.context.collection.objects.link(ob)
        ob.select_set(True)
        return ob

    bpy.ops.object.select_all(action="DESELECT")
    ob = new_mesh(name, b.verts, b.faces)
    bpy.context.view_layer.objects.active = ob
    slots = sorted(set(b.slots))
    mesh = ob.data
    for m in slots:
        mesh.materials.append(mats[m])
    mesh.polygons.foreach_set("material_index", [slots.index(m) for m in b.slots])
    uv = mesh.uv_layers.new(name="Local")
    values = []
    for f in mesh.polygons:
        n = f.normal
        axis = max(range(3), key=lambda j: abs(n[j]))
        pts = [
            (mesh.vertices[j].co[(axis + 1) % 3], mesh.vertices[j].co[(axis + 2) % 3])
            for j in f.vertices
        ]
        low = list(map(min, zip(*pts)))
        high = list(map(max, zip(*pts)))
        for j, p in enumerate(pts):
            values.extend(
                ((0, 0), (1, 0), (1, 1), (0, 1))[j]
                if slots[f.material_index] in ("Rose", "TerraRose")
                else [(p[a] - low[a]) / max(1e-7, high[a] - low[a]) for a in range(2)]
            )
    uv.uv.foreach_set("vector", values)
    mesh.validate()
    mesh.update()
    assert all(f.area > 1e-10 for f in mesh.polygons), k
    for i, hull in enumerate(b.hulls):
        new_mesh(f"UCX_{name}_{i:02d}", hull, BOX)
    digest = hashlib.sha256(
        repr((b.verts, b.faces, b.slots, b.hulls, values)).encode()
    ).hexdigest()[:14]
    file = out / (name + "_" + digest + ".fbx")
    if not file.exists():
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
    boxes = []
    for hull in b.hulls + ([b.verts] if k in ("Walk", "Draw") else []):
        lo = list(map(min, zip(*hull)))
        hi = list(map(max, zip(*hull)))
        boxes.append(
            [
                [50 * (u + v) for u, v in zip(lo, hi)],
                [100 * (v - u) for u, v in zip(lo, hi)],
            ]
        )
    return dict(
        name=name,
        file=file.name,
        hash=digest,
        slots=slots,
        boxes=boxes,
        collision=len(boxes),
        tri=sum(len(f) - 2 for f in b.faces),
        placements=layout.get(k, []),
    )


