"""Blender roundtrip of each FBX, with UCX tests on every portico."""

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
out = Path(__file__).resolve().parents[3] / "Saved/IsaacCathedral"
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
                if item == ob and key != "Shell":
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
    print("IC17_CHECK", key, flush=True)
dims = [hi[0] - lo[0], hi[1] - lo[1], hi[2]]
assert np.allclose(dims, data["registration"]["target_dimensions_m"], atol=0.002), (
    lo,
    hi,
)
for k, n in {
    "Order": 48,
    "DrumOrder": 24,
    "Gable": 4,
    "Campanile": 4,
    "CrownCross": 5,
    "Aisle": 8,
    "Altar": 1,
    "Bell": 11,
    "Portal": 2,
    "WestPortal": 1,
}.items():
    assert len(data["models"][k]["places"]) == n, k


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


for j in range(4):
    a = math.pi * j / 2

    def point(x, y, z):
        return Vector(
            (x * math.cos(a) - y * math.sin(a), -x * math.sin(a) - y * math.cos(a), z)
        )

    rear, front, edge, foot = (
        (26.65, 42.91, 44.75, 48.8) if j % 2 == 0 else (44.95, 49.46, 51.25, 55.6)
    )
    for x in (-0.6, 0, 0.6):
        for z in (2.92, 4.27):
            assert (
                ray(collisions, point(x, foot + 1, z), point(x, rear + 0.4, z)) > 100
            ), j
            assert (
                ray(collisions, point(x, rear + 0.4, z), point(x, rear - 1, z)) < 1.38
            ), j
        for i in range(-1, 16 if j != 3 else 0):
            y = edge - 0.35 if i < 0 else edge + (foot - edge) * (i + 0.5) / 16
            height = 2.6 * (1 - max(i, 0) / 16)
            for trees in [collisions, solids]:
                hit = ray(trees, point(x, y, 3.8), point(x, y, -0.4))
                assert abs(3.8 - hit - height) < 0.012, (j, x, y, i, height, hit)
                tested += 1
    for x in (-18.55, -13.25, -7.95, -2.65, 2.65, 7.95, 13.25, 18.55):
        assert (
            ray(collisions, point(x, front + 2, 4.66), point(x, front - 2, 4.66)) < 1.25
        ), (j, x)
report = dict(
    fbx=len(data["models"]),
    fbx_hashes={k: m["sha256"] for k, m in data["models"].items()},
    layout_sha256=hashlib.sha256((out / "layout.json").read_bytes()).hexdigest(),
    seconds=time.monotonic() - start,
    triangles=total,
    instances=instances,
    placed_triangles=triangles,
    ucx=ucx,
    unique_ucx=sum(m["collision"] for m in data["models"].values()),
    bounds_m=[lo.tolist(), hi.tolist()],
    dimensions_ok=True,
    approaches=3,
    ground_rays=tested,
)
(out / "verified.json").write_text(json.dumps(report, indent=2))
print(
    "IC17_VERIFIED", total, instances, triangles, ucx, tested, lo, hi, report["seconds"]
)
