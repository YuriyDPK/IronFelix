"""Neutral photographic plates from the assembled, instanced asset. No UE map writes."""

import time
import os
from pathlib import Path
import math
import bpy
import json, hashlib
from mathutils import Vector

start = time.monotonic()
out = Path(bpy.data.filepath).parent


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


stamp = dict(
    layout=sha(out / "layout.json"),
    blend=sha(bpy.data.filepath),
    renderer=sha(__file__),
    cameras=sha(Path(__file__).with_name("cameras.py")),
    files={},
)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(os.getenv("NG17_SAMPLES", 8))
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
sc.render.resolution_percentage = int(os.getenv("NG17_SIZE", 100))
sc.render.image_settings.file_format = "PNG"
bpy.ops.object.camera_add()
cam = sc.camera = bpy.context.object
cam.data.clip_end = 3000

import sys

sys.path.insert(0, str(Path(__file__).parent))
from cameras import VIEWS

for name, eye, aim, hfov in VIEWS:
    if name not in ("Bank", "Society", "Approach", "Guard", "Portico", "GuardFar"):
        continue
    light = (
        (0.93, 0.48, 1.12) if name in ("Bank", "Approach") else (-0.79, 0.641, 0.941)
    )
    sun.rotation_euler = Vector(light).to_track_quat("Z", "Y").to_euler()
    x, y = 1728, 972
    lens = 18 / math.tan(math.radians(hfov / 2))
    eye, aim = [(a, -b, c) for a, b, c in (eye, aim)]
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.render.resolution_x = x
    sc.render.resolution_y = y
    sc.render.filepath = str(out / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    stamp["files"][name] = sha(sc.render.filepath)
    print("NG17_PLATE", name, round(time.monotonic() - start, 2), flush=True)
if sc.render.resolution_percentage == 100:
    (out / "plates.json").write_text(json.dumps(stamp, indent=2))
