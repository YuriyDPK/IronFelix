"""Neutral photographic plates from the assembled, instanced asset. No UE map writes."""

import time
import os
from pathlib import Path
import math
import bpy
from mathutils import Vector

start = time.monotonic()
out = Path(bpy.data.filepath).parent
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(os.getenv("KC17_SAMPLES", 8))
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.world = bpy.data.worlds.new("WinterSky")

sky = sc.world.node_tree.nodes.get("Background")
sky.inputs["Strength"].default_value = 1.09
sky.inputs["Color"].default_value = (0.645, 0.747, 0.91, 1)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.28
bpy.ops.object.light_add(type="SUN", location=(0, -55, 32))
sun = bpy.context.object
sun.rotation_euler = tuple(math.radians(a) for a in (55, -31, -17))
sun.data.energy = 3.68
sun.data.color = (1, 0.869, 0.71)
sun.data.angle = 0.061
sc.render.use_persistent_data = True
# Soft winter horizon and zenith gradient in the environment (preview only).
nodes = sc.world.node_tree.nodes
link = sc.world.node_tree.links.new
tc = nodes.new("ShaderNodeTexCoord")
split = nodes.new("ShaderNodeSeparateXYZ")
ramp = nodes.new("ShaderNodeValToRGB")
link(tc.outputs["Generated"], split.inputs[0])
link(split.outputs["Z"], ramp.inputs[0])
values = ramp.color_ramp.elements
values[0].color = (0.973, 0.972, 1.0, 1)
values[1].color = (0.21, 0.36, 0.61, 1)
values[1].position = 0.70
link(ramp.outputs[0], sky.inputs["Color"])
# Shadow receiver only in this unsaved preview.
bpy.ops.mesh.primitive_plane_add(size=3500, location=(0, 0, 0.001))
ground = bpy.context.object
ground.data.materials.append(bpy.data.materials.new("Neutral"))
ground.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
    "Base Color"
].default_value = (0.265, 0.253, 0.235, 1)
sc.render.resolution_percentage = int(os.getenv("KC17_SIZE", 100))
sc.render.image_settings.file_format = "PNG"
bpy.ops.object.camera_add()
cam = sc.camera = bpy.context.object
cam.data.clip_end = 2500

for name, eye, aim, lens, x, y in [
    ("Nevsky", (11, -167, 1.77), (0, -44, 17.1), 23, 1840, 1100),
    ("Arcade", (35.5, -40.9, 2.95), (20, -29, 6.5), 22, 1560, 1090),
    ("Portico", (0, -57, 1.77), (0, -28, 9.52), 25, 1580, 1100),
    ("Gates", (0, -34.9, 2.95), (0, -28.3, 4.27), 21, 1370, 1210),
    ("Kutuzov", (-46, -118, 1.77), (-49, -104, 3.8), 35, 1300, 1060),
    ("Barclay", (45, -119, 1.77), (50, -104, 4), 35, 1300, 1060),
    ("West", (93, -19, 3), (20, 0, 20), 26, 1440, 1120),
    ("Plan", (0, -30, 322), (28, -32, 0), 37, 1620, 1320),
    ("South", (-73, 72, 8), (-5, 0, 20), 24, 1550, 1160),
    ("Icon", (-42, 0, 1.77), (-31, 0, 6.65), 20, 1340, 1300),
    ("Dome", (-50, -37, 43), (0, 0, 46), 34, 1440, 1240),
]:
    if os.getenv("KC17_PLATES") and name not in os.environ["KC17_PLATES"].split(","):
        continue
    sun.rotation_euler = tuple(
        math.radians(v) for v in ((-48, -32, 5) if name == "South" else (51, 26, -11))
    )
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.render.resolution_x = x
    sc.render.resolution_y = y
    sc.render.filepath = str(out / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    print("KC17_PLATE", name, round(time.monotonic() - start, 2), flush=True)
