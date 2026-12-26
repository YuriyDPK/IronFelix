"""Bake and verify artistic LODs. Architecture uses the UE reduction settings in layout."""

import hashlib
import json
from pathlib import Path
import time
import bpy
import bmesh
import numpy as np
from mathutils import Vector

src = Path(__file__).resolve().parent
out = src.parents[2] / "Saved/Admiralty"
data = json.loads((out / "layout.json").read_text())
started = time.monotonic()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(source, path, ratio):
    mesh = source.copy()
    ob = bpy.data.objects.new("AD17_LOD", mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    op = ob.modifiers.new("AD17 collapse", "DECIMATE")
    op.ratio = ratio
    op.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=op.name)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    small = [f for f in bm.faces if f.calc_area() < 1e-8]
    if small:
        bmesh.ops.delete(bm, geom=small, context="FACES")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if mesh.validate():
        # A collapsed fan can leave a duplicate triangle on its own cap.
        print("AD17_REPAIR",path.name)
        mesh.update()
        assert not mesh.validate()

    # Decimation can merge adjacent UV islands. Reproject the final triangles.
    uv = mesh.uv_layers.active
    for f in mesh.polygons:
        major = max(range(3), key=lambda j: abs(f.normal[j]))
        for loop, index in zip(f.loop_indices, f.vertices):
            p = mesh.vertices[index].co
            uv.uv[loop].vector = (p[1 if major == 0 else 0], p[1 if major == 2 else 2])
    mesh.calc_tangents()
    mesh.free_tangents()
    result = bpy.ops.export_scene.fbx(
        filepath=str(path),
        use_selection=True,
        axis_forward="-Y",
        axis_up="Z",
        mesh_smooth_type="FACE",
        bake_anim=False,
        use_triangles=True,
        use_tspace=True,
        path_mode="STRIP",
    )
    assert "FINISHED" in result
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def check(record, path):
    bpy.ops.wm.fbx_import(filepath=str(path))
    obs = list(bpy.context.selected_objects)
    assert len(obs) == 1
    obj = obs[0]
    m = obj.data
    assert sorted(s.name.split(".")[0] for s in m.materials) == record["slots"]
    assert len(set(f.material_index for f in m.polygons)) == len(m.materials)
    n = len(m.polygons)
    assert 0 < n < record["triangles"] and len(m.loops) == 3 * n
    corners = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    bounds = [[f(a) for a in zip(*corners)] for f in (min, max)]
    delta = float(
        np.max(np.abs(np.array(bounds) - np.array(record["bounds_blender_m"])))
    )
    assert delta < 0.12, (delta, path)
    uv = np.empty(len(m.loops) * 2, dtype=np.float32)
    m.uv_layers.active.uv.foreach_get("vector", uv)
    points = uv.reshape((-1, 3, 2)).astype(float)
    p, q = points[:, 1] - points[:, 0], points[:, 2] - points[:, 0]
    assert (
        np.isfinite(uv).all()
        and (abs(p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]) > 1e-12).all()
    )
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(m)
    return dict(
        file=str(path.relative_to(out)),
        triangles=n,
        sha256=sha(path),
        extent_error_m=delta,
    )


def bake():
    assert sha(out / "Admiralty1917.blend") == data["blend_sha256"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(out/"Admiralty1917.blend")) as (available,needed):
        needed.meshes=[name for name in available.meshes if name!="SM_AD17_Shell"]
    bpy.ops.object.select_all(action="DESELECT")
    parts = {}
    cached = 0
    for k, m in data["models"].items():
        if not (
            k.startswith(("Element", "Fame", "Nymphs", "Mask"))
            or k
            in {
                "Warrior",
                "Frieze",
                "Navigation",
                "Industry",
                "Science",
                "Trophies",
                "LanternRearRelief",
            }
        ):
            continue
        parts[k] = []
        for i, (ratio, screen) in enumerate(m["lod"][1:], 1):
            stamp = hashlib.sha256(
                repr(
                    [m["geometry"], ratio, sha(Path(__file__)), bpy.app.version]
                ).encode()
            ).hexdigest()[:16]
            path = out / "LOD" / stamp / (m["name"] + f"_LOD{i}.fbx")
            path.parent.mkdir(exist_ok=True, parents=True)
            side = path.with_suffix(".sha256")
            if not (path.exists() and side.exists() and sha(path) == side.read_text()):
                generate(bpy.data.meshes[m["name"]], path, ratio)
                side.write_text(sha(path))
            else:
                cached += 1
            parts[k].append(check(m, path))
        print(
            "AD17_LOD",
            k,
            m["triangles"],
            *(p["triangles"] for p in parts[k]),
            flush=True,
        )
    result = dict(layout=sha(out / "layout.json"), parts=parts)
    (out / "lods.json").write_text(json.dumps(result, indent=2))
    print(
        "AD17_LODS_OK",
        len(parts),
        cached,
        round(time.monotonic() - started, 2),
        flush=True,
    )


bake()
