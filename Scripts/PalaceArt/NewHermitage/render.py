"""Five repeatable, isolated comparison cameras. No edits to game levels."""

import json
import sys
import time
from pathlib import Path
import bpy
from mathutils import Vector

src = Path(__file__).resolve().parent
out = src.parents[2] / "Saved/NewHermitage"
bpy.ops.wm.open_mainfile(filepath=str(out / "NewHermitage1917.blend"))
scene = bpy.context.scene
start = time.monotonic()
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
quick = "draft" in args
settings = scene.render
settings.engine = "CYCLES"
scene.cycles.samples = 4 if quick else 12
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
sun.energy = 3.25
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

# Broad reflector for the portrait only, beneath the deep overhang.
bounce = bpy.data.lights.new("Portico bounce", "AREA")
bounce.shape = "DISK"
bounce.size = 3.65
bounce.energy = 245
bounce.color = (1, 0.942, 0.857)
reflector = bpy.data.objects.new("Portico bounce", bounce)
scene.collection.objects.link(reflector)
reflector.location = (0.017, -6.27, 5.067)
reflector.rotation_euler = (
    (Vector((-1.925, -5.94, 7.672)) - reflector.location)
    .to_track_quat("-Z", "Y")
    .to_euler()
)

# Blender has the street on the negative Y side.
cameras = {
    "Pringle": (
        (-35, -27, 1.75),
        (-7.3, -5.32, 5.94),
        42,
        (1840, 1100),
        (-0.54, -1, 0.537),
    ),
    "Atlantes": (
        (0.64, -9.41, 3.722),
        (-1.986, -5.911, 5.656),
        24,
        (1560, 1680),
        (0.624, -1, 0.485),
    ),
    "Millionnaya": ((7, -106, 12), (0, -1, 12), 31, (2080, 858), (-0.61, -1, 0.562)),
    "Canal": ((137, -29, 21), (48, 39, 12.4), 37, (1960, 1040), (0.96, -0.55, 0.552)),
    "Courts": ((-110, 188, 153), (0, 55, 13), 36, (1840, 1430), (-0.83, 0.24, 1.46)),
}
folder = out / ("Draft" if quick else "Renders")
folder.mkdir(exist_ok=True)
for k, (p, target, lens, (width, height), direction) in cameras.items():
    if set(args) & set(cameras) and k not in args:
        continue
    reflector.hide_render = k != "Atlantes"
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
    print("NH17_VIEW", k, round(time.monotonic() - start, 2), flush=True)
(folder / "views.json").write_text(json.dumps(cameras, indent=2))
