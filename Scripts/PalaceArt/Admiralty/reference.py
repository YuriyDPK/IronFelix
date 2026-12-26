"""Make a small linked study with the complete tower and only its own archway."""

import json
import sys
from pathlib import Path
from mathutils import Vector
import bmesh
import bpy

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
import layout
from handoff import out, sha
import atelier
from portal import triumph

master = out / "Admiralty1917.blend"
study = out / "Tower.blend"
manifest = json.loads((out / "layout.json").read_text())
assert sha(master) == manifest["blend_sha256"]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "AD17 | Tower"
scene.unit_settings.system = "METRIC"
scene["FullScene"] = manifest["blend_sha256"]
# The tower is always the first masonry assembly in fabric.build(). Verify
# each original vertex before trimming the two wings off this local copy.
atelier.models.clear()
atelier.poses.clear()
base = atelier.kit("Shell")
triumph(base)
n = len(base.b.verts)
keys = {
    "Warrior",
    "Fame",
    "FameMirror",
    "Nymphs",
    "NymphsMirror",
    "Barrel",
    "Frieze",
    "Escutcheon",
}
with bpy.data.libraries.load(str(master), link=True) as (source, dest):
    dest.objects = source.objects
for ob in dest.objects:
    key = ob.data.name.removeprefix("SM_AD17_")
    if key == "Shell":
        core = ob.copy()
        mesh = core.data = ob.data.copy()
        for i, p in enumerate(base.b.verts):
            x, y, z = layout.pivot(p)
            assert (mesh.vertices[i].co - Vector((x, -y, z))).length < 0.0001, i
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.delete(bm, geom=list(bm.verts)[n:], context="VERTS")
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        assert len(mesh.vertices) == n and len(mesh.polygons) == sum(
            len(f) - 2 for f in base.b.faces
        )
        assert not mesh.validate()
        mesh.name = core.name = "AD17_PortalStudy"
        scene.collection.objects.link(core)
    elif key in keys or key.startswith(("Lantern", "Element")):
        scene.collection.objects.link(ob)
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        space = area.spaces.active
        space.region_3d.view_distance = 88
        space.region_3d.view_location = (0, 0, 33)
        space.region_3d.view_rotation = Vector((-0.18, 1, -0.12)).to_track_quat(
            "-Z", "Y"
        )
        space.shading.color_type = "MATERIAL"
        space.overlay.show_overlays = False
        space.clip_end = 2000
assert len(bpy.data.libraries) == 1
bpy.data.libraries[0].filepath = "//" + master.name
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(study), compress=True, relative_remap=False)
bpy.ops.wm.open_mainfile(filepath=str(study))
scene = bpy.context.scene
assert scene["FullScene"] == sha(master)
assert all(o.data and not o.is_missing and not o.data.is_missing for o in scene.objects)
assert len(scene.objects) == 1 + sum(
    len(m["places"])
    for k, m in manifest["models"].items()
    if k in keys or k.startswith(("Element", "Lantern"))
)
points = [o.matrix_world @ Vector(v) for o in scene.objects for v in o.bound_box]
assert abs(max(p.z for p in points) - 72) < 0.001
assert abs(min(p.z for p in points) + 0.32) < 0.001
assert not any(o.data.name.startswith("SM_AD17_Shell") for o in scene.objects)
print("AD17_STUDY", len(scene.objects), n, sha(study), flush=True)
(out / "tower.json").write_text(
    json.dumps(
        dict(
            source=sha(master),
            sha256=sha(study),
            objects=len(scene.objects),
            portal_vertices=n,
        ),
        indent=2,
    )
)
