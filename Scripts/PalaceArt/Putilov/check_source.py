"""Blender validation of final per-corner data under the export triangulation."""

import bpy, bmesh, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pf_common import *

bpy.ops.wm.open_mainfile(filepath=str(DOC / "PF17.blend"))
stats = {}
for mesh in bpy.data.meshes:
    if mesh.name.startswith("UCX"):
        continue
    tmp = bmesh.new()
    tmp.from_mesh(mesh)
    bmesh.ops.triangulate(tmp, faces=tmp.faces[:])
    tmp.to_mesh(mesh)
    tmp.free()
    mesh.update()
    mesh.calc_tangents()
    uv = mesh.uv_layers.active.uv
    bad = []
    for f in mesh.polygons:
        a, b, c = [uv[j].vector for j in f.loop_indices]
        area = abs((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x))
        if (
            f.area < 1e-10
            or area < 1e-11
            or any(
                mesh.loops[j].tangent.length < 0.95
                or mesh.loops[j].normal.length < 0.95
                or abs(mesh.loops[j].bitangent_sign) < 0.95
                for j in f.loop_indices
            )
        ):
            bad.append([f.index, mesh.materials[f.material_index].name, tuple(f.center), area])
    stats[mesh.name] = dict(bad=len(bad), triangles=len(mesh.polygons))
    if bad:
        print("INVALID", mesh.name, len(bad), bad[:2])
write(OUT / "source_check.json", stats)
print("VALIDATED", len(stats))
assert not any(k["bad"] for k in stats.values())

# Check the actual transformed UCX geometry, including all scaled instances.
from mathutils.bvhtree import BVHTree
from paths import samples

for col in bpy.data.collections:
    col.hide_viewport = False
bpy.context.view_layer.update()
vertices = []
faces = []
names = []
for obj in bpy.context.scene.objects:
    if obj.name.startswith("UCX_"):
        first = len(vertices)
        for v in obj.data.vertices:
            pt = obj.matrix_world @ v.co
            vertices.append((pt.x, -pt.y, pt.z))
        for poly in obj.data.polygons:
            faces.append([first + i for i in poly.vertices])
            names.append(obj.name)
hulls = BVHTree.FromPolygons(vertices, faces)
bad = {}
total = 0
for j, x, y, z in samples():
    total += 1
    pt, _, fi, _ = hulls.ray_cast((x, y, z + 0.25), (0, 0, -1), 0.464)
    if not pt:
        bad.setdefault((j, "unsupported"), []).append((x, y, z))
    for h in [0.56, 1.31, 1.74]:
        pt, _, fi, _ = hulls.find_nearest((x, y, z + h), 0.331 if h < 1.6 else 0.18)
        if pt:
            bad.setdefault((j, names[fi]), []).append((x, y, z))
for n, p in bad.items():
    print(n, len(p), p[0], p[-1])
print("PF17_ROUTES", total, len(bad))
assert not bad

from paths import barriers

for x, y, a, b, h in barriers:
    pt, _, hit, _ = hulls.ray_cast((x, y, h), (a - x, b - y, 0), math.hypot(a - x, b - y))
    print("BARRIER", x, y, names[hit] if pt else "NO HIT")
    assert pt, (x, y)
