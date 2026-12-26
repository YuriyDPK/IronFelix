"""Neutral photographic plates from the assembled, instanced asset. No UE map writes."""

import time, os, json
from pathlib import Path
import math
import bpy
from mathutils import Vector

start = time.monotonic()
out = Path(bpy.data.filepath).parent
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(os.getenv("GS17_SAMPLES", 8))
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.world = bpy.data.worlds.new("WinterSky")

sky = sc.world.node_tree.nodes.get("Background")
sky.inputs["Strength"].default_value = 1.09
sky.inputs["Color"].default_value = (0.645, 0.747, 0.91, 1)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.12
bpy.ops.object.light_add(type="SUN", location=(0, -55, 32))
sun = bpy.context.object
sun.rotation_euler = tuple(math.radians(a) for a in (55, -31, -17))
sun.data.energy = 3.68
sun.data.color = (1, 0.869, 0.71)
sun.data.angle = 0.10
# Shadow receiver only in this unsaved preview.
bpy.ops.mesh.primitive_plane_add(size=3500, location=(0, 0, 0.001))
ground = bpy.context.object
ground.data.materials.append(bpy.data.materials.new("Neutral"))
ground.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
    "Base Color"
].default_value = (0.265, 0.253, 0.235, 1)
sc.render.resolution_percentage = int(os.getenv("GS17_SIZE", 100))
sc.render.image_settings.file_format = "PNG"
bpy.ops.object.camera_add()
cam = sc.camera = bpy.context.object
cam.data.clip_end = 2500
# Optional matched baseline from the existing 4 Nevsky FBXs. No actors or levels.
prefix = ""
if os.environ.get("GS17_BEFORE") == "1":
    prefix = "Before"
    data = json.loads((out / "layout.json").read_text())
    folder = Path(os.environ["GS17_PROJECT"]) / "Saved/Palace/Build"
    ref = json.loads((folder / "imported.json").read_text())
    for item in sc.objects:
        if item.name.startswith("SM_GS17_"):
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
                "Lime": "Plaster",
                "Trim": "Stucco",
                "Zinc": "Patina" if key == "PArch" else "Roof",
                "Reveal": "Glazing",
            }[m.name.split(".")[0]]
            old.data.materials[i] = bpy.data.materials[keyname]

        print("GS17_BEFORE", key, old.dimensions[:])
for name, eye, aim, lens, x, y in [
    ("Archive", (19, -69, 1.66), (0, 0, 15.2), 46, 1680, 1220),
    ("Elevation", (0, -86, 14.35), (0, 0, 17.78), 56, 1700, 1480),
    ("Crown", (-8, -32, 23), (0, 2, 29.3), 45, 1800, 1020),
    ("Street", (3.15, -14.5, 1.69), (11, 0, 9.3), 33, 1280, 1536),
    ("Courts", (-65, -332, 294), (24, -3, 3), 29, 1900, 1330),
    ("Vault", (-2, -7, 1.67), (0, 12, 10.2), 24, 1520, 1210),
    ("Wing", (16, -20, 1.7), (38, 2, 10.3), 31, 1710, 1200),
]:
    if os.getenv("GS17_PLATES") and name not in os.environ["GS17_PLATES"].split(","):
        continue
    cam.location = eye
    cam.rotation_euler = (
        (Vector(aim) - cam.location).to_track_quat("-Z", "Y").to_euler()
    )
    cam.data.lens = lens
    sc.render.resolution_x = x
    sc.render.resolution_y = y
    sc.render.filepath = str(out / (prefix + name + ".png"))
    bpy.ops.render.render(write_still=True)
    print("GS17_PLATE", name, round(time.monotonic() - start, 2), flush=True)
