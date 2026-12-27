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
sc.cycles.samples = int(os.getenv("SD17_SAMPLES", 8))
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
sc.render.resolution_percentage = int(os.getenv("SD17_SIZE", 100))
sc.render.image_settings.file_format = "PNG"
bpy.ops.object.camera_add()
cam = sc.camera = bpy.context.object
cam.data.clip_end = 2500

data = json.loads((out / "layout.json").read_text())
origin = Vector([*data["frame"]["origin_en"], 0])
prefix = ""
if os.getenv("SD17_BEFORE") == "1":
    prefix = "Legacy"
    for item in sc.objects:
        if item.name.startswith("SM_SD17_"):
            item.hide_render = True
    for k in (
        "FExtASenate",
        "FExtASynod",
        "FExtAArch",
        "I11",
        "FExtBLandBank",
        "FExtBDuke",
    ):
        old = data["legacy"][k]
        group = (
            "Isaac"
            if k == "I11"
            else "Continuous/A"
            if k.startswith("FExtA")
            else "Continuous/BC"
        )
        folder = Path(os.environ["SD17_PROJECT"]) / "Saved" / group / "Build"
        ref = json.loads((folder / "imported.json").read_text())
        assert old["hash"] == ref[k]["hash"], k
        bpy.ops.import_scene.fbx(
            filepath=str(folder / (old["mesh"] + ".fbx")), use_image_search=False
        )
        ob = bpy.data.objects[old["mesh"]]
        for other in bpy.context.selected_objects:
            if other != ob:
                other.hide_render = True
        a, b = [(v - u) / 100 for v, u in zip(old["location"][:2], data["center"][:2])]
        ob.location = (b, a, 0)
        ob.rotation_euler.z += math.pi / 2
        for i, mat in enumerate(ob.data.materials):
            name = {
                "Lime": "Plaster",
                "Trim": "Stucco",
                "Zinc": "Roof",
                "Reveal": "Glazing",
                "Earth": "Plinth",
            }.get(mat.name.split(".")[0], "Plaster")
            ob.data.materials[i] = bpy.data.materials[name]
for name, eye, aim, lens, x, y in [
    ("Galernaya", (-540, -168, 1.77), (-589, -193, 11.3), 35, 1680, 1032),
    ("Senate", (-522, -103, 1.78), (-615, -170, 10), 22, 1800, 908),
    ("Manege", (-464, -281, 1.78), (-510, -337, 8), 32, 1680, 950),
    ("Banks", (-408, 163, 1.78), (-370, 95, 9), 28, 1760, 944),
    ("Horseman", (-556, -81, 1.76), (-566, -96, 5.15), 34, 1420, 1040),
    ("Rider", (-581, -89, 1.77), (-566, -96, 5.1), 32, 1510, 1120),
    ("Bronze", (-565, -77, 1.77), (-566, -96, 5.2), 34, 1510, 1120),
    ("River", (-317, 209, 1.77), (-270, 144, 7.9), 25, 1650, 990),
    ("Plan", (-246, -270, 742), (-453, -101, 0), 31, 1480, 1520),
    ("Court", (-625, -185, 37), (-641, -185, 8), 24, 1280, 920),
]:
    if os.getenv("SD17_PLATES") and name not in os.environ["SD17_PLATES"].split(","):
        continue
    sun.rotation_euler = tuple(
        math.radians(a)
        for a in (
            (-52, 32, 8)
            if name in ("Horseman", "Bronze")
            else (-48, -35, 7)
            if name in ("Banks", "Rider")
            else (-48, 32, -27)
        )
    )
    cam.location = Vector(eye) - origin
    cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.render.resolution_x = x
    sc.render.resolution_y = y
    sc.render.filepath = str(out / (prefix + name + ".png"))
    bpy.ops.render.render(write_still=True)
    print("SD17_PLATE", name, round(time.monotonic() - start, 2), flush=True)
