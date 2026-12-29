"""Blender background export of the supplied actor's bust in rest pose.
The film renderer interpolates normals and samples the original UVs per pixel.
"""

from pathlib import Path
import bpy
import numpy as np

root = Path(__file__).resolve().parents[3]
source = root / "RawAssets/Characters/Dzerzhinsky"
dest = root / "Saved/StartupIntro"
dest.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(
    filepath=str(next(source.glob("*_animate.fbx"))), use_anim=False
)
(actor,) = (o for o in bpy.context.scene.objects if o.type == "MESH")
mesh = actor.data.copy()
mesh.transform(actor.matrix_world)
mesh.calc_loop_triangles()
vertices = np.empty((len(mesh.vertices), 3), dtype="f")
normals = np.empty_like(vertices)
mesh.vertices.foreach_get("co", vertices.ravel())
mesh.vertices.foreach_get("normal", normals.ravel())
uv = np.empty((len(mesh.loops), 2), dtype="f")
mesh.uv_layers.active.data.foreach_get("uv", uv.ravel())
tri = np.empty((len(mesh.loop_triangles), 3), dtype="i")
corners = np.empty_like(tri)
mesh.loop_triangles.foreach_get("vertices", tri.ravel())
mesh.loop_triangles.foreach_get("loops", corners.ravel())
keep = vertices[tri, 2].max(axis=1) > 1.28
tri = tri[keep]
uv = uv[corners[keep]]
np.concatenate([vertices[tri], normals[tri], uv], axis=2).astype("<f4").tofile(
    dest / "bust.bin"
)
print("Bust triangles", len(tri), "bounds", vertices.min(0), vertices.max(0))
for z in np.arange(1.59, 1.9, 0.025):
    band = vertices[np.abs(vertices[:, 2] - z) < 0.0125]
    print("z", round(z, 3), band.min(0), band.max(0))
