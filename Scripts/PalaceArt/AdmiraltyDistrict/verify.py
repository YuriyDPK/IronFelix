"""Blender roundtrip of each FBX, with UCX tests at every designated passage."""

from pathlib import Path
import math
import json
import hashlib
import time
import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

start = time.monotonic()
out = Path(__file__).resolve().parents[3] / "Saved/AdmiraltyDistrict"
data = json.loads((out / "layout.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
collisions = []
solids = []
total = 0
lo = np.full(3, np.inf)
hi = -lo
ucx = 0
tested = 0
instances = 0
triangles = 0
for key, m in data["models"].items():
    path = out / m["file"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == m["sha256"]
    bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False)
    obs = list(bpy.context.selected_objects)
    assert len(obs) == m["collision"] + 1, (key, len(obs))
    ob = bpy.data.objects[m["name"]]
    me = ob.data
    assert len(me.polygons) == m["triangles"] and me.uv_layers.active
    assert sorted(s.name for s in me.materials) == m["slots"], key
    assert not me.validate(verbose=True), key
    size = np.diff(m["bounds_m"], axis=0)[0]
    assert np.max(np.abs(size - np.array(ob.dimensions))) < 0.001, (
        key,
        size,
        ob.dimensions[:],
    )
    total += len(me.polygons)
    me.calc_tangents()
    for seq, k, width in (
        (me.loops, "tangent", 3),
        (me.uv_layers.active.uv, "vector", 2),
    ):
        a = np.empty(len(seq) * width, dtype="f")
        seq.foreach_get(k, a)
        assert np.isfinite(a).all(), key
    uv = a.reshape(-1, 3, 2).astype(float)
    av, bv = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    assert (abs(av[:, 0] * bv[:, 1] - av[:, 1] * bv[:, 0]) > 1e-12).all(), key
    me.free_tangents()
    pts = np.empty(len(me.vertices) * 3, dtype="f")
    me.vertices.foreach_get("co", pts)
    pts = pts.reshape(-1, 3)
    for x, y, z, rot, *scale in m["places"]:
        instances += 1
        triangles += len(me.polygons)
        a = math.radians(data["yaw"])
        u, v = (x - data["center"][0]) / 100, (y - data["center"][1]) / 100
        tr = Vector(
            (
                u * math.cos(a) + v * math.sin(a),
                u * math.sin(a) - v * math.cos(a),
                z / 100,
            )
        )
        matrix = (
            Matrix.Translation(tr)
            @ Matrix.Rotation(a - math.radians(rot), 4, "Z")
            @ Matrix.Diagonal(Vector((*scale, 1)))
        )
        mt = np.array(matrix @ ob.matrix_world)
        world = pts @ mt[:3, :3].T + mt[:3, 3]
        lo = np.minimum(lo, world.min(axis=0))
        hi = np.maximum(hi, world.max(axis=0))
        if m["collision"]:
            for item in obs:
                if item == ob and not key.startswith("Shell"):
                    continue
                mesh = item.data
                verts = [matrix @ item.matrix_world @ v.co for v in mesh.vertices]
                tree = BVHTree.FromPolygons(
                    verts, [list(f.vertices) for f in mesh.polygons]
                )
                if item == ob:
                    solids.append(tree)
                else:
                    assert (
                        item.name.startswith("UCX_" + m["name"] + "_")
                        and len(verts) == 8
                    )
                    collisions.append(tree)
                    ucx += 1
    for item in obs:
        mesh = item.data
        bpy.data.objects.remove(item, do_unlink=True)
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    print("SD17_CHECK", key, flush=True)
dims = [hi[0] - lo[0], hi[1] - lo[1], hi[2]]


def ray(trees, start, end):
    d = end - start
    return min(
        (
            distance
            for tree in trees
            if (distance := tree.ray_cast(start, d.normalized(), d.length)[-1])
            is not None
        ),
        default=1000,
    )


assert len(data["models"]["Tuscan"]["places"]) == 8
origin = Vector([*data["frame"]["origin_en"], 0])
tests = []
errors = []
for k, v in data["lots"].items():
    for way in v.get("passages", []):
        a, b = [Vector([*p, 0]) - origin for p in way["en"]]
        t = (b - a).normalized()
        n = Vector((-t.y, t.x, 0))
        checks = 0
        for x in (
            (-1.24, 0, 1.24) if k != "FExtAArch" else (-3.48, -1.24, 0, 1.24, 3.48)
        ):
            for z in (0.25, 1.72, 2.4):
                p = a + n * x + Vector((0, 0, z)) - t * 0.45
                q = b + n * x + Vector((0, 0, z)) + t * 0.45
                for name, trees in [("UCX", collisions), ("geometry", solids)]:
                    hit = ray(trees, p, q)
                    if hit < 999:
                        errors.append((k, name, x, z, hit))
                    checks += 1
        tests.append(dict(key=k, en=way["en"], checks=checks))
p = Vector([*data["lots"]["SD17Peter"]["center_en"], 0]) - origin
assert ray(collisions, p + Vector((0, 0, 13)), p) < 13
report = dict(
    layout_sha256=hashlib.sha256((out / "layout.json").read_bytes()).hexdigest(),
    unique=total,
    instances=instances,
    triangles=triangles,
    ucx=ucx,
    seconds=time.monotonic() - start,
    bounds_local_m=[lo.tolist(), hi.tolist()],
    passages=tests,
    errors=errors,
)
(out / "checks.json").write_text(json.dumps(report, indent=2))
print("SD17_TEST", len(tests), len(errors), errors[:15], flush=True)
assert not errors, errors[:4]
