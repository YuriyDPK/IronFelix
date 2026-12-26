"""Neutral photographic plates from the assembled, instanced asset. No UE map writes."""

import time
import os
import json
from pathlib import Path
import math
import bpy
from mathutils import Vector

start = time.monotonic()
out = Path(bpy.data.filepath).parent
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(os.getenv("IC17_SAMPLES", 8))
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
sc.render.resolution_percentage = int(os.getenv("IC17_SIZE", 100))
sc.render.image_settings.file_format = "PNG"
bpy.ops.object.camera_add()
cam = sc.camera = bpy.context.object
cam.data.clip_end = 2500
# Optional matched baseline from the existing Nevsky I01 FBX. No actors or levels.
prefix = ""
if os.environ.get("IC17_BEFORE") == "1":
    prefix = "Before"
    data = json.loads((out / "layout.json").read_text())
    folder = Path(os.environ["IC17_PROJECT"]) / "Saved/Isaac/Build"
    ref = json.loads((folder / "imported.json").read_text())
    for item in sc.objects:
        if item.name.startswith("SM_IC17_"):
            item.hide_render = True
    for key, code in data["originals"].items():
        item = ref[key]
        assert item["hash"].startswith(code)
        bpy.ops.import_scene.fbx(
            filepath=str(folder / (item["mesh"] + ".fbx")), use_image_search=False
        )
        old = bpy.data.objects[item["mesh"]]
        for ob in list(bpy.context.selected_objects):
            if ob != old:
                ob.hide_render = True
        a = math.radians(data["yaw"])
        u, v = [(p - q) / 100 for p, q in zip(item["location"][:2], data["center"][:2])]
        old.location = (
            u * math.cos(a) + v * math.sin(a),
            u * math.sin(a) - v * math.cos(a),
            0,
        )
        old.rotation_euler.z += a
        for i, m in enumerate(old.data.materials):
            keyname = {
                "Lime": "Marble",
                "Trim": "Stone",
                "Zinc": "Roof",
                "Reveal": "Glass",
            }[m.name.split(".")[0]]
            old.data.materials[i] = bpy.data.materials[keyname]

        print("IC17_BEFORE", key, old.dimensions[:])
for name, eye, aim, lens, x, y in [
    ("Square", (88, -194, 1.67), (0, 0, 45.8), 49, 1580, 1440),
    ("West", (-172, -58, 17.4), (-3, 0, 43.2), 45, 1540, 1380),
    ("Portal", (1.7, -40.7, 4.27), (0, -25.9, 10.6), 25, 1376, 1480),
    ("Relief", (-10, -94, 15.4), (0, -44, 27.23), 43, 1740, 1120),
    ("Dome", (65, 88, 84), (0, 0, 65), 46, 1480, 1440),
]:
    if os.getenv("IC17_PLATES") and name not in os.environ["IC17_PLATES"].split(","):
        continue
    sun.rotation_euler = tuple(
        math.radians(a)
        for a in (
            (58, -19, 201)
            if name == "Dome"
            else ((58, -32, -21) if name == "West" else (57, -35, 64))
        )
    )
    sc.view_settings.exposure = 1.02 if name == "Portal" else 0.18
    cam.location = eye
    cam.rotation_euler = (
        (Vector(aim) - cam.location).to_track_quat("-Z", "Y").to_euler()
    )
    cam.data.lens = lens
    sc.render.resolution_x = x
    sc.render.resolution_y = y
    sc.render.filepath = str(out / (prefix + name + ".png"))
    bpy.ops.render.render(write_still=True)
    print("IC17_PLATE", name, round(time.monotonic() - start, 2), flush=True)
