"""Blender background. Meter UV / FBX contract adapted from the IronFelix IC17 exporter."""

import sys, json, time, hashlib, math
from pathlib import Path
import bpy, bmesh, numpy as np

start = time.monotonic()
sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_data import (
    src,
    repo,
    out,
    doc,
    base,
    level,
    geography,
    sha,
    paints,
    nev,
    finishes,
    cm,
    v,
    keys,
)
from forms import models, construct, placements, owners, BOX

bpy.ops.wm.read_factory_settings(use_empty=True)
data = geography()
data.update(
    id="VI17",
    level=level,
    revision="1917-12",
    base_commit="8c0d955aeca78f53d0d2fee24ffd646d4a445640",
    materials=paints(),
)
out.mkdir(exist_ok=True, parents=True)
doc.mkdir(exist_ok=True, parents=True)
construct(data["legacy"])


def mat(name):
    if name not in bpy.data.materials:
        m = bpy.data.materials.new(name)
        _, rgb, m.roughness, m.metallic, _ = finishes[name]
        m.diffuse_color = (
            *((int(rgb[i : i + 2], 16) / 255) ** 2.2 for i in [0, 2, 4]),
            1,
        )
    return bpy.data.materials[name]


def object_mesh(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, -y, z) for x, y, z in points], [], [f[::-1] for f in faces])
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.select_set(True)
    return ob


def finish_mesh(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.000035)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bad = [f for f in bm.faces if f.calc_area() < 1.0e-8]
    bmesh.ops.delete(bm, geom=bad, context="FACES")
    for f in bm.faces:
        f.smooth = True
    sharp = 0.46
    for e in bm.edges:
        e.smooth = e.is_manifold and e.calc_face_angle(3) < sharp
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.validate()
    mesh.update()
    # Metre-scale tiled UV0. Orient projected charts consistently with the normal.
    coords = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", coords)
    idx = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", idx)
    points = coords.reshape(-1, 3)[idx].reshape(-1, 3, 3).astype(float)
    normals = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    axes = np.argmax(abs(normals), axis=1)
    j = np.arange(len(axes))
    uv = np.stack([points[j, :, (axes + k) % 3] for k in (1, 2)], axis=2)
    uv[:, :, 0] *= np.sign(normals[j, axes])[:, None]
    uv = uv.astype(np.float32)
    u = uv[:, 1] - uv[:, 0]
    v = uv[:, 2] - uv[:, 0]
    areas = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    assert np.isfinite(uv).all() and areas.min() > 0, (mesh.name, areas.min())
    mesh.uv_layers.new(name="Metres").uv.foreach_set("vector", uv.ravel())
    mesh.update()
    mesh.calc_tangents()
    tangents = np.empty(len(mesh.loops) * 3, np.float32)
    mesh.loops.foreach_get("tangent", tangents)
    assert np.isfinite(tangents).all()
    mesh.free_tangents()
    assert not mesh.validate(verbose=True), mesh.name
    return len(bad)


def export(key, b):
    name = "SM_VI17_" + key
    slots = sorted(set(b.slots))
    bpy.ops.object.select_all(action="DESELECT")
    ob = object_mesh(name, b.verts, b.faces)
    bpy.context.view_layer.objects.active = ob
    mesh = ob.data
    for slot in slots:
        mesh.materials.append(mat(slot))
    mesh.polygons.foreach_set("material_index", [slots.index(s) for s in b.slots])
    removed = finish_mesh(mesh)
    col = [object_mesh(f"UCX_{name}_{j:03d}", h, BOX) for j, h in enumerate(b.hulls)]
    stamp = hashlib.sha256()
    stamp.update(
        repr(
            (
                bpy.app.version,
                "VI17-FBX-DX-UCX-LOD-3",
                b.hulls,
                [(s, finishes[s]) for s in slots],
            )
        ).encode()
    )
    for data, prop, dtype, size in [
        (mesh.vertices, "co", "f", 3),
        (mesh.loops, "vertex_index", "i", 1),
        (mesh.uv_layers.active.uv, "vector", "f", 2),
        (mesh.polygons, "material_index", "i", 1),
        (mesh.edges, "use_edge_sharp", "?", 1),
    ]:
        ar = np.empty(len(data) * size, dtype=dtype)
        data.foreach_get(prop, ar)
        stamp.update(ar.tobytes())
    code = stamp.hexdigest()[:14]
    file = out / code / (name + ".fbx")
    stamp.update(b"VI17-staticmesh-LOD-4-1")
    checksum = file.with_suffix(".sha256")
    cached = file.is_file() and checksum.exists() and checksum.read_text() == sha(file)
    if not cached:
        file.parent.mkdir(exist_ok=True)
        assert "FINISHED" in bpy.ops.export_scene.fbx(
            filepath=str(file),
            use_selection=True,
            axis_forward="-Y",
            axis_up="Z",
            mesh_smooth_type="FACE",
            bake_anim=False,
            use_triangles=True,
            use_tspace=True,
            path_mode="STRIP",
        )
        checksum.write_text(sha(file))
    for obj in col:
        bpy.data.objects.remove(obj, do_unlink=True)
    lo, hi = [list(map(fn, zip(*b.verts))) for fn in (min, max)]
    assert set(slots) <= set(finishes), slots
    poses = placements[key]
    instances = []
    for j, p in enumerate(poses):
        item = ob if j == 0 else bpy.data.objects.new(name, mesh)
        if j:
            bpy.context.collection.objects.link(item)
        item.location = (p[0] / 100, -p[1] / 100, p[2] / 100)
        item.rotation_euler.z = -math.radians(p[3])
        item.scale = p[4:]
        instances.append(
            dict(owner="FExtV" + owners[key][j], transform=[round(x, 6) for x in p])
        )
    rev = stamp.hexdigest()[:14]
    print(
        "VI17_MESH",
        key,
        len(mesh.polygons),
        len(col),
        len(poses),
        "cache" if cached else "built",
        flush=True,
    )
    return dict(
        name=name,
        file=str(file.relative_to(out)),
        hash=rev,
        sha256=sha(file),
        slots=slots,
        collision=len(col),
        triangles=len(mesh.polygons),
        bounds_m=[lo, hi],
        instances=instances,
        path=base + "/Meshes/" + rev + "/" + name,
        degenerate_removed=removed,
    )


data["models"] = {k: export(k, b) for k, b in models.items()}
data["inputs"] = {
    str(p.relative_to(repo)): sha(p)
    for p in [
        doc / "seams.json",
        src / "build.py",
        src / "forms.py",
        src / "site_data.py",
        src.parent / "palette.py",
        repo / "Docs/Historical/Vasilyevsky_preparation.geojson",
        *(
            nev / f
            for f in (
                "modules.py",
                "palace_forms.py",
                "vasilyevsky_plan.py",
                "vasilyevsky.json",
                "castle_terrain.py",
                "plan_geometry.py",
                "parcel_plan.py",
            )
        ),
    ]
}
data["assets"] = {}
for k in keys:
    points = []
    for name, b in models.items():
        for p, owner in zip(placements[name], owners[name]):
            if owner != k:
                continue
            u = math.radians(p[3])
            c, s = math.cos(u), math.sin(u)
            points.extend(
                (
                    p[0] / 100 + x * c * p[4] - y * s * p[5],
                    p[1] / 100 + x * s * p[4] + y * c * p[5],
                    p[2] / 100 + z * p[6],
                )
                for x, y, z in b.verts
            )
    bounds = [list(map(fn, zip(*points))) for fn in (min, max)]
    data["assets"]["FExtV" + k] = dict(
        bounds_world_m=bounds,
        dimensions_world_m=[round(b - a, 3) for a, b in zip(*bounds)],
        shell=k,
    )
data["rostral"] = {
    k: dict(en_m=v.centre(k), world_cm=cm(v.centre(k)), height_m=32)
    for k in v.SOURCE["rostral"]
}
manifest = doc / "manifest.json"
new = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
if not manifest.exists() or manifest.read_text() != new:
    manifest.write_text(new)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "VI17.blend"), compress=True)
print("VI17_BUILD", len(models), round(time.monotonic() - start, 2), "s", sha(manifest))
