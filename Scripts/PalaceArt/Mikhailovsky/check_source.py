"""Blender validation of final per-corner data under the export triangulation."""

import bpy, bmesh, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from mp_common import *

bpy.ops.wm.open_mainfile(filepath=str(DOC / "MP17.blend"))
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
