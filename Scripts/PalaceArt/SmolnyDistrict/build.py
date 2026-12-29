"""blender -b --factory-startup --python-exit-code 1 -P .../build.py"""

import sys, time, json, math, hashlib
from pathlib import Path

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
import bpy, bmesh
from blocks import generate, transform
from fabric import CUBE

out = src.parents[2] / "Saved/SmolnyDistrict"
out.mkdir(parents=True, exist_ok=True)


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def raw(name, v, f):
    m = bpy.data.meshes.new(name)
    m.from_pydata([(x, -y, z) for x, y, z in v], [], [t[::-1] for t in f])
    m.update()
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    o.select_set(True)
    return o


def pack(key, g):
    name = "SM_SMI17_" + key
    slots = sorted(set(g.slots))
    signature = hashlib.sha256(
        repr(
            (bpy.app.version, sha(src / "build.py"), g.v, g.f, g.hulls, g.slots)
        ).encode()
    ).hexdigest()
    file = Path("Fbx") / signature[:16] / (name + ".fbx")
    path = out / file
    record = path.with_suffix(".json")
    if path.exists() and record.exists():
        info = json.loads(record.read_text())
        if info["hash"] == sha(path):
            print("SMI17 hit", name)
            return info
    bpy.ops.object.select_all(action="DESELECT")
    o = raw(name, g.v, g.f)
    m = o.data
    bpy.context.view_layer.objects.active = o
    for s in slots:
        m.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    m.polygons.foreach_set("material_index", [slots.index(t) for t in g.slots])
    bm = bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="BEAUTY")
    degenerate = [f for f in bm.faces if f.calc_area() < 1.0e-7]
    if degenerate:
        bmesh.ops.delete(bm, geom=degenerate, context="FACES")
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = e.is_manifold and e.calc_face_angle(3) < 0.739
    bm.to_mesh(m)
    bm.free()
    m.update()
    assert not m.validate(), name
    import numpy as np

    v = np.empty(len(m.vertices) * 3, dtype=np.float32)
    m.vertices.foreach_get("co", v)
    idx = np.empty(len(m.loops), dtype=np.int32)
    m.loops.foreach_get("vertex_index", idx)
    xyz = v.reshape(-1, 3)[idx].reshape(-1, 3, 3)
    normals = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    axis = np.abs(normals).argmax(axis=1)
    uv = np.stack(
        (
            np.where(axis[:, None] == 0, xyz[:, :, 1], xyz[:, :, 0]),
            np.where(axis[:, None] == 2, xyz[:, :, 1], xyz[:, :, 2]),
        ),
        axis=2,
    )
    assert np.isfinite(uv).all() and np.abs(normals).max(axis=1).min() > 1e-9
    m.uv_layers.new(name="Meters").uv.foreach_set("vector", uv.ravel())
    m.update()
    m.calc_tangents(uvmap="Meters")
    tan = np.empty(3 * len(m.loops), dtype=np.float32)
    m.loops.foreach_get("tangent", tan)
    lengths = np.linalg.norm(tan.reshape(-1, 3), axis=1)
    assert np.isfinite(tan).all() and lengths.min() > 0.9, (
        name,
        lengths.min(),
        xyz[lengths.argmin() // 3],
    )
    m.free_tangents()
    for i, h in enumerate(g.hulls):
        raw(
            "UCX_" + name + "_%03d" % i,
            h,
            (
                CUBE
                if len(h) == 8
                else [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]
            ),
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    assert "FINISHED" in bpy.ops.export_scene.fbx(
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
    bounds = [[min(c), max(c)] for c in zip(*g.v)]
    info = dict(
        name=name,
        file=file.as_posix(),
        hash=sha(path),
        signature=signature,
        slots=slots,
        collision=len(g.hulls),
        triangles=len(m.polygons),
        bounds_m=bounds,
        nanite=not key.startswith("Far") and len(m.polygons) > 3400,
    )
    record.write_text(json.dumps(info))
    print("SMI17 new", name, info["triangles"], len(degenerate), flush=True)
    for obj in list(bpy.context.selected_objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    return info


bpy.ops.wm.read_factory_settings(use_empty=True)
start = time.monotonic()
rows, bodies = generate()
models = {key: pack(key, b) for key, b in bodies.items()}
for k, r in rows.items():
    if "model" not in r:
        continue
    body = bodies[r["model"]]
    v = body.v.copy()
    for key, places in r["groups"].items():
        bounds = models[key]["bounds_m"]
        for x, y, z, yaw, sx, sy, sz in places:
            c = math.cos(math.radians(yaw))
            s = math.sin(math.radians(yaw))
            v.extend(
                (x + i * sx * c - j * sy * s, y + i * sx * s + j * sy * c, z + t * sz)
                for i in bounds[0]
                for j in bounds[1]
                for t in bounds[2]
            )
    r["size_m"] = [max(d) - min(d) for d in zip(*v)]
    r["world_bounds_cm"] = [
        [min(d), max(d)] for d in zip(*(transform(r, p) for p in v))
    ]
manifest = dict(
    schema=1,
    units="UE cm | local m",
    build=bpy.app.version_string,
    survey_hash=sha(src / "survey.json"),
    rows=rows,
    models=models,
)
(out / "layout.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
print("SMI17 elapsed", time.monotonic() - start)
