"""Editable metre-scale assembly. All repeats are linked. The source of record is model.py."""

from pathlib import Path
import sys, runpy
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from pf_common import *

namespace = runpy.run_path(str(SRC / "model.py"))
scene = bpy.context.scene
scene.name = "Putilov | December 1917"
scene.unit_settings.system = "METRIC"
scene["UE_Centre_cm"] = world(0, 0, 0)
scene["UE_Yaw"] = YAW
scene["UE_Basis"] = "Blender metres (X,-Y,Z), rotated into the city by UE_Yaw"
palette = read(DOC / "layout.json")["colors"]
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
    if key.startswith("Far_"):
        section.hide_render = True
        section.hide_viewport = True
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
        ob.name = "PF17_" + key + "_" + str(i + 1).zfill(2)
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
            view.region_3d.view_distance = 1090
            view.region_3d.view_location = (234, -190, 0)
            view.region_3d.view_perspective = "ORTHO"
assert pieces and solids
dest = DOC / "PF17.blend"
stamp = hashlib.sha256(
    "".join(sha(f) for f in (SRC / "assembly.py", DOC / "layout.json")).encode()
).hexdigest()
scene["PF17_recipe"] = stamp
bpy.context.preferences.filepaths.save_version = 0
if not dest.exists() or not (OUT / "recipe").exists() or (OUT / "recipe").read_text() != stamp:
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    (OUT / "recipe").write_text(stamp)
else:
    bpy.ops.wm.open_mainfile(filepath=str(dest))
    assert bpy.context.scene.get("PF17_recipe") == stamp
print("PF17_SOURCE", pieces, solids, dest.stat().st_size)
