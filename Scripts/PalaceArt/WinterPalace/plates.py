"""Blender inspection of the full mesh independent of Unreal shaders."""

import bpy, sys
from pathlib import Path
from mathutils import Vector

dest = Path(bpy.data.filepath).parent
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_percentage = 100
scene.render.resolution_x, scene.render.resolution_y = 1560, 940
shade = scene.display.shading
shade.light = "STUDIO"
shade.color_type = "MATERIAL"
shade.show_cavity = True
shade.cavity_type = "BOTH"
shade.show_object_outline = False
shade.show_backface_culling = True
shade.show_specular_highlight = True
scene.display.render_aa = "8"
scene.world = bpy.data.worlds.new("Review")
scene.world.color = (0.45, 0.51, 0.6)
scene.view_settings.view_transform = "Standard"
for name, eye, aim, lens in [
    ("Survey", (76, -352, 236), (0, -94, 8), 32),
    ("South", (-60, 173, 27), (0, -5, 13), 26),
    ("North", (20, -371, 27), (6, -170, 12), 25),
    ("West", (-222, -76, 23), (-87, -89, 10), 22),
    ("East", (244, -142, 63), (82, -91, 10), 26),
    ("Court", (21, -125, 7), (0, -35, 12), 32),
]:
    if "--" in sys.argv and name not in sys.argv[sys.argv.index("--") + 1 :]:
        continue
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    cam.location = (eye[0], -eye[1], eye[2])
    cam.rotation_euler = (
        (Vector((aim[0], -aim[1], aim[2])) - cam.location)
        .to_track_quat("-Z", "Y")
        .to_euler()
    )
    cam.data.lens = lens
    scene.render.filepath = str(dest / ("Study" + name + ".png"))
    bpy.ops.render.render(write_still=True)
