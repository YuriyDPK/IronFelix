"""Blender camera plates. Run with the saved .blend open in a background process."""

from pathlib import Path
import math
import bpy
from mathutils import Vector

out = Path(bpy.data.filepath).parent
world = bpy.context.scene
world.render.engine = "CYCLES"
world.cycles.samples = 6
world.cycles.use_denoising = True
world.world = bpy.data.worlds.new("Sky")
world.world.use_nodes = True
sky = world.world.node_tree.nodes.get("Background")
sky.inputs["Color"].default_value = (0.62, 0.73, 0.92, 1)
sky.inputs["Strength"].default_value = 1.47
bpy.ops.object.light_add(type="SUN", location=(0, -55, 32))
sun = bpy.context.object
sun.rotation_euler = tuple(math.radians(a) for a in (41, -30, -24))
sun.data.energy = 3.12
sun.data.angle = 0.14
world.render.resolution_percentage = 100
world.view_settings.exposure = 0.54
# The last two plates match field width and aspect ratio, without baking photographs onto geometry.
for name, eye, aim, focal, size in [
    ("Elevation", (0, -59, 11), (0, 0, 13.07), 49, (1620, 1200)),
    ("Gable", (2.35, -29, 18.18), (0, 0, 23.88), 68, (1632, 778)),
    ("Gates", (0, -26, 1.66), (1.21, 0, 4.32), 37.5, (1500, 720)),
    ("Sash", (11.5, -11.7, 1.72), (13.68, 0, 4.03), 40.5, (1250, 925)),
]:
    bpy.ops.object.camera_add()
    cam = world.camera = bpy.context.object
    cam.name = "View_" + name
    cam.location = eye
    cam.rotation_euler = (
        (Vector(aim) - cam.location).to_track_quat("-Z", "Y").to_euler()
    )
    cam.data.lens = focal
    world.render.resolution_x, world.render.resolution_y = size
    world.render.filepath = str(out / (name + ".png"))
    bpy.ops.render.render(write_still=True)
