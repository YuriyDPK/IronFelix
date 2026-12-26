"""Blender roundtrip of each FBX, including collision along the bent street."""

from pathlib import Path
import math, json, hashlib, time
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

start = time.monotonic()
out = Path(__file__).resolve().parents[3] / "Saved/GeneralStaff"
data = json.loads((out / "layout.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
collisions = []
solids = []
total = 0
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
    if m["collision"]:
        x, y, z, rot, *scale = m["places"][0]
        a = math.radians(data["yaw"])
        assert abs(rot) < 1e-5 and scale == [1, 1, 1]
        u, v = (x - data["center"][0]) / 100, (y - data["center"][1]) / 100
        for item in obs:
            item.location = (
                u * math.cos(a) + v * math.sin(a),
                u * math.sin(a) - v * math.cos(a),
                0,
            )
            item.rotation_euler.z += a
        bpy.context.view_layer.update()
        for item in obs:
            verts = [item.matrix_world @ v.co for v in item.data.vertices]
            polys = [list(f.vertices) for f in item.data.polygons]
            tree = BVHTree.FromPolygons(verts, polys)
            if item == ob:
                solids.append(tree)
            else:
                assert (
                    item.name.startswith("UCX_" + m["name"] + "_") and len(verts) == 8
                )
                collisions.append(tree)
    for item in obs:
        bpy.data.objects.remove(item, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)

route = [(0, -5), (-0.32, 10), (-1, 32), (-1.1, 41), (1.2, 50), (7.7, 59)]
n = 0
gap = 100
for p, q in zip(route, route[1:]):
    for i in range(math.ceil(math.dist(p, q) * 2) + 1):
        a, b = Vector(p).lerp(Vector(q), i / math.ceil(math.dist(p, q) * 2))
        for z in (0.5, 1.58, 2.52):
            point = Vector((a, b, z))
            for tree in collisions + solids:
                hit = tree.find_nearest(point, gap)[3]
                if hit is not None:
                    gap = min(gap, hit)
                assert gap > 1.2, (a, b, z, gap)
            n += 1
# Both arch piers must obstruct a street-level ray on approach.
for x in (-12, -9, 9, 12):
    for meshes in (collisions, solids):
        assert any(
            t.ray_cast((x, -6, 1.2), (0, 1, 0), 9)[0] is not None for t in meshes
        ), x
stats = dict(
    fbx_hashes={k: m["sha256"] for k, m in data["models"].items()},
    fbx=len(data["models"]),
    triangles=total,
    instances=sum(len(m["places"]) for m in data["models"].values()) - 4,
    rendered=sum(m["triangles"] * len(m["places"]) for m in data["models"].values()),
    ucx=len(collisions),
    samples=n,
    route=route,
    min_clearance_m=round(gap, 3),
    pier_rays=8,
    seconds=round(time.monotonic() - start, 2),
)
(out / "verified.json").write_text(json.dumps(stats, indent=2))
print("GS17_ROUNDTRIP_OK", {k: v for k, v in stats.items() if k != "fbx_hashes"})
