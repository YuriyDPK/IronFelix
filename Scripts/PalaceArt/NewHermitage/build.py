"""Blender background entry point. Produces a standalone NH17 kit and import manifest."""

import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import bpy
import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout
import surface
from layout import out, src, nev, spec, world, yaw, pivot
from modules import BOX

start = time.monotonic()
bpy.ops.wm.read_factory_settings(use_empty=True)
out.mkdir(exist_ok=True, parents=True)
colors = json.loads((src / "finishes.json").read_text())
surface.configure(Path(os.environ.get("NH17_PA_ROOT", layout.root)))
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1
scene.name = "NH17 | PNew"
scene["Target"] = "IronFelix / UE 5.9 / December 1917"
scene["LocationUE_cm"] = world(0, 0, 0)
scene["YawUE"] = yaw
catalog = {}
settings = {
    "units": "m",
    "forward": "-Y",
    "up": "Z",
    "normals": "MikkTSpace",
    "lightmap": False,
    "ucx_per_hull": True,
    "rev": 3,
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def material(k):
    if k in bpy.data.materials:
        return bpy.data.materials[k]
    template, hexcolor, rough, metal, strength = colors[k]
    mat = bpy.data.materials.new(k)
    color = tuple((int(hexcolor[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1,)
    mat.diffuse_color = color
    mat.metallic = metal
    mat.roughness = rough
    mat["M_PA_Template"] = template
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = color
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    # Keep the working blend portable. UE instances use the project's texture sets.
    n = mat.node_tree.nodes
    link = mat.node_tree.links.new
    uv = n.new("ShaderNodeTexCoord")
    uv.location = (-960, 0)
    noise = n.new("ShaderNodeTexNoise")
    noise.location = (-700, 0)
    noise.inputs["Scale"].default_value = (
        13 if k in ("Granite", "GraniteDark", "Rapakivi") else 4.7
    )
    noise.inputs["Detail"].default_value = 5
    link(uv.outputs["Object"], noise.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.location = (-415, 140)
    amp = 0.65 if k in ("Granite", "Rapakivi") else 0.24
    for elem, sign in zip(ramp.color_ramp.elements, (-1, 1)):
        elem.color = tuple(c * (1 + amp * sign) for c in color[:3]) + (1,)
    link(noise.outputs["Fac"], ramp.inputs["Fac"])
    link(ramp.outputs["Color"], bs.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.location = (-405, -195)
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.018
    link(noise.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], bs.inputs["Normal"])
    surface.apply(mat, bs, colors[k])
    return mat


def raw(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, -y, z) for x, y, z in verts], [], [f[::-1] for f in faces])
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    ob.select_set(True)
    return ob


def finish(mesh, key):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="BEAUTY")
    small = [f for f in bm.faces if f.calc_area() < 1e-8]
    if small:
        bmesh.ops.delete(bm, geom=small, context="FACES")
    # Preserve the intentional normals of open reveals, window panels and roof slopes.
    closed = [f for f in bm.faces if all(e.is_manifold for e in f.edges)]
    if closed:
        bmesh.ops.recalc_face_normals(bm, faces=closed)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = e.is_manifold and e.calc_face_angle(3) < 0.792
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    assert not mesh.validate(), key
    # UV0, projected in metres by major normal axis. No per-triangle rescaling.
    xyz = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", xyz)
    idx = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", idx)
    tri = xyz.reshape(-1, 3)[idx].reshape(-1, 3, 3)
    normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    if key == "Shell":
        # Re-align metric UVs with the facades in the local entrance coordinate system.
        a = math.radians(yaw)
        c, s = math.cos(a), math.sin(a)
        mat = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]], dtype=np.float64)
        tri = (tri - tri[0, 0]) @ mat
        normals = normals @ mat
    axis = np.abs(normals).argmax(axis=1)
    u = np.take_along_axis(tri, np.where(axis == 0, 1, 0)[:, None, None], axis=2)
    v = np.take_along_axis(tri, np.where(axis == 2, 1, 2)[:, None, None], axis=2)
    tex = np.concatenate((u, v), axis=2).astype(np.float32)
    assert np.isfinite(tex).all() and np.min(np.abs(normals).max(axis=1)) > 1.0e-9, key
    uv = mesh.uv_layers.new(name="Local")
    uv.uv.foreach_set("vector", tex.ravel())
    mesh.update()
    mesh.calc_tangents(uvmap="Local")
    tan = np.empty(3 * len(idx), dtype=np.float32)
    mesh.loops.foreach_get("tangent", tan)
    assert (
        np.isfinite(tan).all()
        and np.linalg.norm(tan.reshape(-1, 3), axis=1).min() > 0.90
    ), key
    mesh.free_tangents()
    return len(small), [
        xyz.reshape(-1, 3).min(axis=0).tolist(),
        xyz.reshape(-1, 3).max(axis=0).tolist(),
    ]


def policy(k):
    pinned = False
    cull = (
        345
        if k.startswith(("Atlas", "Master", "Eagle", "Stack", "Pediment", "Patronage"))
        else 205
    )
    lod = [] if k == "Shell" else [[1.0, 1.0], [0.48, 0.11], [0.18, 0.038]]
    return dict(pinned=pinned, cull_m=cull, lod=lod, nanite=k == "Shell")


def export(k, b, poses):
    name = "SM_NH17_" + k
    slots = sorted(set(b.slots))
    options = policy(k)
    bpy.ops.object.select_all(action="DESELECT")
    if k == "Shell":
        b.verts = [pivot(p) for p in b.verts]
        b.hulls = [[pivot(p) for p in h] for h in b.hulls]
    ob = raw(name, b.verts, b.faces)
    bpy.context.view_layer.objects.active = ob
    mesh = ob.data
    for m in slots:
        mesh.materials.append(material(m))
    mesh.polygons.foreach_set("material_index", [slots.index(m) for m in b.slots])
    removed, bounds = finish(mesh, k)
    col = [raw(f"UCX_{name}_{i:03d}", h, BOX) for i, h in enumerate(b.hulls)]
    # Effective producer inputs. Changes to a single ornament don't invalidate the rest.
    stamp = hashlib.sha256(
        repr(
            (
                bpy.app.version,
                settings,
                sha(src / "build.py"),
                b.verts,
                b.faces,
                b.slots,
                b.hulls,
            )
        ).encode()
    ).hexdigest()
    filename = Path("Fbx") / stamp[:16] / (name + ".fbx")
    target = out / filename
    target.parent.mkdir(exist_ok=True, parents=True)
    checksum = target.with_suffix(".sha256")
    hit = target.exists() and checksum.exists() and sha(target) == checksum.read_text()
    if not hit:
        result = bpy.ops.export_scene.fbx(
            filepath=str(target),
            use_selection=True,
            axis_forward="-Y",
            axis_up="Z",
            mesh_smooth_type="FACE",
            bake_anim=False,
            use_triangles=True,
            use_tspace=True,
            path_mode="STRIP",
        )
        assert "FINISHED" in result, k
        checksum.write_text(sha(target))
    for c in col:
        bpy.data.objects.remove(c, do_unlink=True)
    locs = []
    assert poses
    for j, (x, y, z, rot, sx, sy, sz) in enumerate(poses):
        item = ob
        if j:
            item = bpy.data.objects.new(name, mesh)
            scene.collection.objects.link(item)
        if k == "Shell":
            # Undo the old NEV actor pivot and world yaw only for the local preview.
            q = pivot((0, 0, 0))
            item.rotation_euler.z = math.radians(yaw)
            item.location = item.rotation_euler.to_matrix() @ Vector(
                (-q[0], q[1], -q[2])
            )
            locs.append([*spec["original"]["xyz_cm"], 0, 1, 1, 1])
        else:
            item.location = (x, -y, z)
            item.rotation_euler.z = -math.radians(rot)
            item.scale = (sx, sy, sz)
            locs.append([*world(x, y, z), yaw + rot, sx, sy, sz])
    t = len(mesh.polygons)
    print("NH17_MODEL", k, t, len(locs), "cache" if hit else "fbx", flush=True)
    return dict(
        name=name,
        file=str(filename),
        geometry=stamp,
        sha256=checksum.read_text(),
        hash=digest(
            [
                stamp,
                checksum.read_text(),
                {s: colors[s] for s in slots},
                options,
                settings,
            ]
        )[:16],
        bounds_blender_m=bounds,
        slots=slots,
        triangles=t,
        removed_degenerate=removed,
        collision=len(col),
        places=locs,
        **options,
    ), hit


def main():
    models, poses = layout.compose()
    checks = layout.check()
    made = time.monotonic()
    hits = 0
    for k, b in models.items():
        catalog[k], hit = export(k, b, poses[k])
        hits += int(hit)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.update()
    extrema = []
    vertex_data = {}
    for o in scene.objects:
        if o.data.name not in vertex_data:
            xyz = np.empty(3 * len(o.data.vertices), dtype=np.float32)
            o.data.vertices.foreach_get("co", xyz)
            vertex_data[o.data.name] = xyz.reshape(-1, 3)
        mat = np.array(o.matrix_world)
        xyz = vertex_data[o.data.name] @ mat[:3, :3].T + mat[:3, 3]
        extrema.extend([xyz.min(axis=0), xyz.max(axis=0)])
    bounds = [np.min(extrema, axis=0).tolist(), np.max(extrema, axis=0).tolist()]
    assert (
        118 < bounds[1][0] - bounds[0][0] < 132
        and 140 < bounds[1][1] - bounds[0][1] < 147
    ), bounds
    assert 25 < bounds[1][2] < 32, bounds
    counts = dict(
        unique=sum(m["triangles"] for m in catalog.values()),
        instances=sum(len(m["places"]) for m in catalog.values()),
        placed=sum(m["triangles"] * len(m["places"]) for m in catalog.values()),
        ucx=sum(m["collision"] for m in catalog.values()),
    )
    dependencies = sorted(
        [
            *src.glob("*.py"),
            *src.glob("*.json"),
            *(
                nev / f
                for f in [
                    "modules.py",
                    "palace_data.py",
                    "geography.py",
                    "plan.py",
                    "palace.geojson",
                    "palace.json",
                    "palace_forms.py",
                    "plan_geometry.py",
                ]
            ),
        ]
    )
    manifest = dict(
        **spec,
        shared_tiles=surface.used,
        producer="Blender " + bpy.app.version_string,
        checks=checks,
        models=catalog,
        center_cm=world(0, 0, 0),
        yaw=yaw,
        bounds_blender_m=bounds,
        counts=counts,
        materials=colors,
        dependencies={str(p.relative_to(layout.root)): sha(p) for p in dependencies},
        replacements=["NEV_PNew"],
        shared_PA17_instances=layout.legacy,
        import_options=settings,
    )
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type == "VIEW_3D":
                a.spaces.active.region_3d.view_distance = 148
                a.spaces.active.region_3d.view_location = (0, 43, 9)
                a.spaces.active.region_3d.view_rotation = Vector(
                    (0.31, 1, -0.43)
                ).to_track_quat("-Z", "Y")
                a.spaces.active.overlay.show_overlays = False
                a.spaces.active.shading.color_type = "MATERIAL"
                a.spaces.active.clip_end = 2500
    target = out / "NewHermitage1917.blend"
    scene["NH17"] = digest(manifest)
    cache = out / "scene.sha256"
    if not (
        target.exists()
        and cache.exists()
        and cache.read_text() == scene["NH17"] + " " + sha(target)
    ):
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
        cache.write_text(scene["NH17"] + " " + sha(target))
    manifest["blend_sha256"] = sha(target)
    temp = out / "layout.tmp"
    temp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    temp.replace(out / "layout.json")
    report = dict(
        total_s=round(time.monotonic() - start, 3),
        geometry_s=round(made - start, 3),
        cached=hits,
        models=len(models),
        **counts,
    )
    with (out / "timing.jsonl").open("a") as f:
        print(json.dumps(report), file=f)
    print("NH17_DONE", report)


main()
