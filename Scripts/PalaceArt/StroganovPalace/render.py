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
    files={},
)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(os.getenv("STG17_SAMPLES", 8))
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
sc.render.resolution_percentage = int(os.getenv("STG17_SIZE", 100))
sc.render.image_settings.file_format = "PNG"
bpy.ops.object.camera_add()
cam = sc.camera = bpy.context.object
cam.data.clip_end = 2500

# Camera axes are the same as the UE review. Convert Y to Blender once.
for name, eye, aim, lens, x, y in [
    ("Corner", (121.415, 44.887, 8.16), (41.063, -30.237, 13.787), 39.6, 1599, 1188),
    ("Prospect", (92.68, 18.08, 2.338), (-3.431, -35.419, 21.903), 44.1, 1625, 1440),
    ("Nevsky", (36.78, 46, 2.4), (36.78, 0, 9.3), 20.84, 1820, 932),
    ("Moika", (113.67, -25.5, 2.36), (74.27, -25.404, 9.18), 24.27, 1740, 991),
    ("Gate", (36.78, 11.52, 1.77), (36.78, 0, 4.817), 26.1, 1340, 1470),
    ("Vault", (36.67, -2.61, 1.77), (36.78, -15.6, 2.13), 18.21, 1512, 1080),
    ("Garden", (14.794, -40.61, 1.77), (43, -14.45, 7.237), 19.6, 1560, 1110),
    ("Sphinx", (46.1, -33.5, 1.77), (55.12, -32.58, 2.97), 25.1, 1480, 1050),
    ("Heraldry", (31.351, 11.826, 15.283), (36.78, 0.71, 16.182), 39.31, 1500, 1050),
    ("Roof", (89.12, 35.944, 95), (37.91, -26.44, 6.53), 31.84, 1610, 1260),
    ("Gate1912", (35.365, 9.878, 1.773), (34.168, 0, 2.865), 30.667, 1625, 1085),
]:
    if name == "Gate1912":
        stamp["gate_camera"] = (eye, aim, math.degrees(2 * math.atan(18 / lens)))
        for obj in bpy.context.scene.objects:
            if obj.name.startswith(("SM_STG17_GateL", "SM_STG17_GateR")):
                obj.rotation_euler.z = 0
    if os.getenv("STG17_PLATES") and name not in os.environ["STG17_PLATES"].split(","):
        continue
    sun.rotation_euler = tuple(
        math.radians(v)
        for v in ((-48, -32, 5) if name in ("Garden", "Sphinx") else (51, 26, -11))
    )
    sc.view_settings.exposure = {"Vault": 1.46, "Sphinx": 0.97}.get(name, 0.28)
    eye, aim = [(a, -b, c) for a, b, c in (eye, aim)]
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.render.resolution_x = x
    sc.render.resolution_y = y
    sc.render.filepath = str(out / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    stamp["files"][name] = sha(sc.render.filepath)
    print("STG17_PLATE", name, round(time.monotonic() - start, 2), flush=True)
if not os.getenv("STG17_PLATES") and sc.render.resolution_percentage == 100:
    (out / "plates.json").write_text(json.dumps(stamp, indent=2))
