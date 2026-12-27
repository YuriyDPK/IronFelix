"""Editable metre-scale assembly. All repeats are linked. The source of record is model.py."""

from pathlib import Path
import sys, runpy
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from bridge import *

namespace = runpy.run_path(str(SRC / "model.py"))
scene = bpy.context.scene
scene.name = "Palace Bridge | 1917"
scene.unit_settings.system = "METRIC"
scene["UE_Centre_cm"] = world(0, 0, 0)
scene["UE_Yaw"] = YAW
scene["UE_Basis"] = "Blender metres (X,-Y,Z), rotated into the city by UE_Yaw"
palette = {
    "Oak": (0.34, 0.18, 0.092),
    "Post": (0.18, 0.093, 0.05),
    "Ply": (0.38, 0.23, 0.14),
    "Green": (0.052, 0.105, 0.093),
    "Edge": (0.115, 0.17, 0.163),
    "Iron": (0.044, 0.053, 0.057),
    "Granite": (0.35, 0.25, 0.24),
    "Quay": (0.23, 0.18, 0.16),
    "Bronze": (0.46, 0.22, 0.077),
    "Plank": (0.329, 0.225, 0.141),
    "EndGrain": (0.24, 0.175, 0.119),
    "Polished": (0.38, 0.4, 0.4),
    "Porcelain": (0.91, 0.9, 0.82),
}
for m in bpy.data.materials:
    if m.name in palette:
        m.diffuse_color = (*palette[m.name], 1.0)


def group(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


hulls = group("UCX | toggle visibility to inspect collision")
hulls.hide_render = True
hulls.hide_viewport = True
pieces = solids = 0
for key, row in namespace["data"]["models"].items():
    section = group(key)
    mesh = bpy.data.objects[row["name"]]
    colliders = [
        bpy.data.objects["UCX_" + row["name"] + "_" + str(i).zfill(3)] for i in range(row["collision"])
    ]
    for src in [mesh] + colliders:
        scene.collection.objects.unlink(src)
    for i, (a, b, h, yaw, pitch, scale) in enumerate(row["places"]):
        x, y = local(a, b)
        ob = mesh.copy() if i else mesh
        section.objects.link(ob)
        ob.name = "PB17_" + key + "_" + str(i + 1).zfill(2)
        ob.location = (x, -y, h / 100)
        ob.rotation_euler = (0, math.radians(-pitch), math.radians(YAW - yaw))
        ob.scale = (scale, 1, 1)
        ob["UE_Package"] = row["path"]
        pieces += 1
        for base in colliders:
            shape = base.copy() if i else base
            shape.parent = ob
            shape.display_type = "WIRE"
            hulls.objects.link(shape)
            solids += 1
        if key == "Leaf":
            tip = ob.matrix_basis @ Vector((29.3, 0, 1.48))
            assert (tip - Vector((0, 0, HZ))).length < 0.001, tip
            ob["Opening"] = "Local Y axis, negative rotation lifts the toe."
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = None
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.shading.color_type = "MATERIAL"
            view.shading.show_cavity = True
            view.overlay.show_floor = False
            view.overlay.show_axis_x = view.overlay.show_axis_y = False
            view.overlay.show_cursor = False
            view.region_3d.view_rotation = Vector((0.56, 1, -0.38)).to_track_quat("-Z", "Y")
            view.region_3d.view_distance = 215
            view.region_3d.view_perspective = "ORTHO"
assert pieces == 220 and solids == 92
dest = DOC / "PB17.blend"
stamp = hashlib.sha256(
    "".join(sha(f) for f in (SRC / "assembly.py", DOC / "layout.json")).encode()
).hexdigest()
scene["PB17_recipe"] = stamp
if not dest.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
else:
    bpy.ops.wm.open_mainfile(filepath=str(dest))
    assert bpy.context.scene.get("PB17_recipe") == stamp
print("PB17_SOURCE", pieces, solids, dest.stat().st_size)
