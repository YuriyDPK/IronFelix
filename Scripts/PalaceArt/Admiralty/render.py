"""Five repeatable, isolated comparison cameras. No edits to game levels."""

import json
import sys
import time
from pathlib import Path
import bpy
from mathutils import Vector

src = Path(__file__).resolve().parent
out = src.parents[2] / "Saved/Admiralty"
bpy.ops.wm.open_mainfile(filepath=str(out / "Admiralty1917.blend"))
scene = bpy.context.scene
start = time.monotonic()
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
quick = "draft" in args
settings = scene.render
settings.engine = "CYCLES"
scene.cycles.samples = 4 if quick else 18
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = True
scene.cycles.sample_clamp_indirect = 4
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.057
settings.image_settings.file_format = "PNG"
settings.resolution_percentage = 52 if quick else 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.3
sky = bpy.data.worlds.new("Overcast")
scene.world = sky
sky.use_nodes = True
nodes = sky.node_tree.nodes
link = sky.node_tree.links.new
tc = nodes.new("ShaderNodeTexCoord")
split = nodes.new("ShaderNodeSeparateXYZ")
ramp = nodes.new("ShaderNodeValToRGB")
r = ramp.color_ramp
r.elements[0].color = (0.68, 0.78, 0.96, 1)
r.elements[1].color = (0.165, 0.269, 0.51, 1)
r.elements[1].position = 0.72
link(tc.outputs["Normal"], split.inputs[0])
abs_z = nodes.new("ShaderNodeMath")
abs_z.operation = "ABSOLUTE"
link(split.outputs["Z"], abs_z.inputs[0])
link(abs_z.outputs[0], ramp.inputs["Fac"])
link(ramp.outputs[0], nodes["Background"].inputs[0])
nodes["Background"].inputs[1].default_value = 0.91
sun = bpy.data.lights.new("December", "SUN")
sun.energy = 3.75
sun.angle = 0.035
sun.color = (1, 0.834, 0.65)
light = bpy.data.objects.new("December", sun)
scene.collection.objects.link(light)
bpy.ops.mesh.primitive_plane_add(size=3500, location=(0, 0, -0.013))
floor = bpy.context.object
mat = bpy.data.materials["Granite"].copy()
bs = mat.node_tree.nodes.get("Principled BSDF")
bs.inputs["Roughness"].default_value = 0.84
for node in mat.node_tree.nodes:
    if node.type == "VALTORGB":
        mat.node_tree.links.new(node.outputs["Color"], bs.inputs["Base Color"])
    if node.type == "BUMP":
        mat.node_tree.links.new(node.outputs[0], bs.inputs["Normal"])
    if node.type == "MATH":
        for socket in list(node.outputs[0].links):
            if socket.to_node == bs:
                mat.node_tree.links.remove(socket)
    if node.type == "VALTORGB":
        node.color_ramp.elements[0].color = (0.235, 0.262, 0.275, 1)
        node.color_ramp.elements[1].color = (0.573, 0.59, 0.63, 1)
    if node.type == "TEX_NOISE":
        node.inputs["Scale"].default_value = 0.68
floor.data.materials.append(mat)
cam = bpy.data.cameras.new("Survey")
cam.clip_end = 3200
cam_ob = bpy.data.objects.new("Survey", cam)
scene.collection.objects.link(cam_ob)
scene.camera = cam_ob

# Locations are in Blender space, where the garden lies along -Y.
cameras = {
    "Gate": ((0.3, -42, 1.66), (0, -11, 9.3), 35, (1800, 1270), (-0.59, -1, 0.53)),
    "Tower": ((28, -123, 10), (0, -2, 33.8), 52, (1440, 1920), (-0.59, -1, 0.53)),
    "Portico": ((-116, -77, 6.6), (-146, -9, 10), 47, (1856, 1060), (-0.51, -1, 0.53)),
    "Neva": ((196, 260, 12), (175.5, 145, 21), 44, (1760, 1130), (0.68, 1, 0.48)),
    "Court": ((263, 539, 325), (0, 63, 6), 42, (2032, 1232), (0.56, 1, 0.91)),
}
folder = out / ("Draft" if quick else "Renders")
folder.mkdir(exist_ok=True)
for k, (p, target, lens, (width, height), direction) in cameras.items():
    if set(args) & set(cameras) and k not in args:
        continue
    light.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()
    cam_ob.location = p
    cam_ob.rotation_euler = (
        (Vector(target) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    )
    cam.lens = lens
    settings.resolution_x = width
    settings.resolution_y = height
    settings.filepath = str(folder / (k + ".png"))
    bpy.ops.render.render(write_still=True)
    print("AD17_VIEW", k, round(time.monotonic() - start, 2), flush=True)
(folder / "views.json").write_text(json.dumps(cameras, indent=2))
