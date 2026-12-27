"""Blender background build. Pass SD17_PROJECT pointing at the reference checkout."""

import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path
import bpy
import bmesh
import numpy as np

start = time.monotonic()
src = Path(__file__).resolve().parent
repo = src.parents[2]
project = Path(os.environ.get("SD17_PROJECT", repo))
out = repo / "Saved/AdmiraltyDistrict"
out.mkdir(exist_ok=True, parents=True)
nev = repo / "Scripts/Petrograd/Nevsky"
pilot = project / "Scripts/PalaceArt"
sys.path[:0] = [str(src), str(nev), str(pilot)]
from kit import models, poses
from modules import BOX
import streets, district_data as plan, rossi, manege, peter
from palette import palette

bpy.ops.wm.read_factory_settings(use_empty=True)
colors = json.loads((src / "finishes.json").read_text())
d, old = plan.collect(project)
base = (*plan.point(*plan.ORIGIN), 0)
yaw = 90


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def vector(x, y, z):
    a = math.radians(13.3)
    return (-math.sin(a) * x - math.cos(a) * y, math.cos(a) * x - math.sin(a) * y, z)


def ue(x, y, z):
    return [100 * t for t in vector(x - 200, y - 26, z)]


center = ue(*base)


def scene(p):
    x, y, z, angle, *scale = p
    u, v = (x - center[0]) / 100, (y - center[1]) / 100
    a = math.radians(yaw)
    return (
        (u * math.cos(a) + v * math.sin(a), u * math.sin(a) - v * math.cos(a), z / 100),
        math.radians(yaw - angle),
        scale,
    )


def mat(key):
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    template, rgb, rough, metal, strength = colors[key]
    color = [(int(rgb[i : i + 2], 16) / 255) ** 2.2 for i in [0, 2, 4]]
    m.diffuse_color = (*color, 1)
    m.roughness = rough
    m.metallic = metal
    return m


def preview(m):
    # Reuse the pilot tiles, with the DX green component inverted in Blender only.
    template, rgb, rough, metal, strength = colors[m.name]
    tile, _, period, *_ = palette[template]
    means = json.loads((project / "Saved/Art/means.json").read_text())[tile]
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new

    def node(key, x, y):
        a = nodes.new("ShaderNode" + key)
        a.location = (x, y)
        return a

    shader = nodes.get("Principled BSDF")
    shader.inputs["Metallic"].default_value = metal
    tex = node("TexCoord", -1500, 0)
    scale = node("VectorMath", -1310, 0)
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = 1 / period
    link(tex.outputs["UV"], scale.inputs[0])

    def texture(code, y):
        im = node("TexImage", -1090, y)
        im.image = bpy.data.images.load(
            str(project / f"Saved/Art/Tiles/T_PA_{tile}_{code}.png"),
            check_existing=True,
        )
        if code != "C":
            im.image.colorspace_settings.name = "Non-Color"
        link(scale.outputs[0], im.inputs[0])
        return im.outputs[0]

    tint = node("VectorMath", -510, 480)
    tint.operation = "MULTIPLY"
    tint.inputs[1].default_value = tuple(
        (int(rgb[i * 2 : i * 2 + 2], 16) / v) ** 2.2 for i, v in enumerate(means)
    )
    link(texture("C", 480), tint.inputs[0])
    link(tint.outputs[0], shader.inputs["Base Color"])
    split = node("SeparateXYZ", -720, 70)
    link(texture("ORM", 70), split.inputs[0])
    roughness = node("Math", -430, 60)
    roughness.operation = "MULTIPLY_ADD"
    roughness.inputs[1].default_value = 0.31
    roughness.inputs[2].default_value = rough - 0.217
    link(split.outputs[1], roughness.inputs[0])
    link(roughness.outputs[0], shader.inputs["Roughness"])
    convert = node("VectorMath", -720, -260)
    convert.operation = "MULTIPLY_ADD"
    convert.inputs[1].default_value = (1, -1, 1)
    convert.inputs[2].default_value = (0, 1, 0)
    link(texture("N", -260), convert.inputs[0])
    normal = node("NormalMap", -470, -260)
    normal.inputs[0].default_value = strength
    link(convert.outputs[0], normal.inputs["Color"])
    link(normal.outputs[0], shader.inputs["Normal"])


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
    sharp = (
        0.14
        if mesh.name.startswith("SM_SD17_Shell") and not mesh.name.endswith("Peter")
        else 0.91
    )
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
    name = "SM_SD17_" + key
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
                "SD17-FBX-DX-UCX-LOD-3",
                b.hulls,
                [(s, colors[s]) for s in slots],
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
    stamp.update(digest(src / "install.py").encode())
    stamp.update(digest(pilot / "palette.py").encode())
    stamp.update(digest(project / "Saved/Art/means.json").encode())
    checksum = file.with_suffix(".sha256")
    cached = (
        file.is_file() and checksum.exists() and checksum.read_text() == digest(file)
    )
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
        checksum.write_text(digest(file))
    for obj in col:
        bpy.data.objects.remove(obj, do_unlink=True)
    visible = []
    for j, p in enumerate(poses[key]):
        pos = [*ue(*p[:3]), 103.3 + p[3], *p[4:]]
        visible.append(pos)
        item = ob if j == 0 else bpy.data.objects.new(name, mesh)
        if j:
            bpy.context.collection.objects.link(item)
        item.location, item.rotation_euler.z, item.scale = scene(pos)
    assert visible
    low, high = map(list, (map(min, zip(*b.verts)), map(max, zip(*b.verts))))
    print(
        "SD17",
        key,
        len(mesh.polygons),
        len(b.hulls),
        len(visible),
        "cache" if cached else "built",
        flush=True,
    )
    return dict(
        name=name,
        file=str(file.relative_to(out)),
        hash=stamp.hexdigest()[:14],
        sha256=digest(file),
        slots=slots,
        collision=len(col),
        triangles=len(mesh.polygons),
        places=visible,
        bounds_m=[low, high],
        removed=removed,
        cached=cached,
    )


def prepare():
    streets.fittings()
    originals = {}
    for k, v in d.items():
        if k == "FExtAArch":
            b = rossi.make(v)
        elif k == "I11":
            b = manege.make(v)
        elif k == "SD17Peter":
            b = peter.make(v)
        else:
            b = streets.own(k, v, d)
        if k in old:
            raw = old[k]["location"]
            en = (raw[1] / 100 - plan.OFFSET[1], raw[0] / 100 - plan.OFFSET[0])
            originals[k] = old[k]["path"].split("/")[-2]
        elif k == "SD17Peter":
            en = plan.PETER
        else:
            en = v["rings_en"][0][0]
        anchor = plan.point(*en)
        assert math.dist(ue(*anchor, 0), plan.xyz(en)) < 0.001

        def local(p):
            x, y, z = p
            return vector(x - anchor[0], y - anchor[1], z)

        b.verts = [local(p) for p in b.verts]
        b.hulls = [[local(p) for p in h] for h in b.hulls]
        name = "Shell" + k
        v.update(anchor_en=en, pivot_cm=ue(*anchor, 0), model=name)
        models[name] = b
        poses[name] = [(*anchor, 0, -103.3, 1, 1, 1)]
    for b in models.values():
        b.slots = [{0: "Plaster", 1: "Stucco", 3: "Roof"}.get(t, t) for t in b.slots]
    return originals


originals = prepare()
gen = time.monotonic()
print("SD17 geometry", round(gen - start, 2), flush=True)
manifest = out / "layout.json"
assets = {k: export(k, b) for k, b in models.items() if k in poses}
exp = time.monotonic()
for m in bpy.data.materials:
    if m.name in colors:
        preview(m)
bpy.ops.object.select_all(action="DESELECT")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 62
            area.spaces.active.region_3d.view_location = (0, 0, 13)
            area.spaces.active.shading.color_type = "MATERIAL"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(
    filepath=str(out / "AdmiraltyDistrict1917.blend"), compress=True
)
data = dict(
    id="SD17",
    epoch="1917-12-OS",
    base=plan.BASE,
    legacy=old,
    models=assets,
    originals=originals,
    center=center,
    yaw=yaw,
    lots=d,
    frame=dict(
        origin_en=plan.ORIGIN,
        offset=plan.OFFSET,
        CI17_sha256=plan.GEO_SHA,
        road_cm=5.5,
        walk_cm=16.5,
    ),
    dependencies=[
        "/Game/Environment/PalaceArt/M_PA_Masonry",
        "/Game/Environment/Nevsky/BP_NevskyInstances",
    ]
    + sorted(
        {"/Game/Environment/PalaceArt/Finishes/MI_PA_" + c[0] for c in colors.values()}
    ),
    finishes=colors,
    texture_inputs={
        p.name: digest(p)
        for p in (project / "Saved/Art/Tiles").glob("T_PA_*.png")
        if p.stem[5:].rsplit("_", 1)[0] in {palette[c[0]][0] for c in colors.values()}
    },
    pilots={
        name: digest(project / "Saved" / name / "imported.json") for name in plan.PILOT
    },
    inputs={
        f.name: digest(f)
        for f in [
            *[
                src / name
                for name in (
                    "build.py",
                    "kit.py",
                    "casting.py",
                    "equestrian.py",
                    "peter.py",
                    "rossi.py",
                    "manege.py",
                    "district_data.py",
                    "streets.py",
                    "install.py",
                )
            ],
            src / "finishes.json",
            nev / "modules.py",
            *(
                nev / k
                for k in (
                    "plan.py",
                    "isaac_data.py",
                    "isaac_fronts.geojson",
                    "expansion/survey.geojson",
                    "continuous_plan.py",
                    "continuous.tsv",
                    "north_plan.py",
                    "infill_plan.py",
                    "castle_terrain.py",
                    "plan_geometry.py",
                    "geography.py",
                )
            ),
            repo / "Docs/Historical/Completion_A.geojson",
            pilot / "palette.py",
        ]
    },
    seconds=dict(
        geometry=gen - start, export=exp - gen, total=time.monotonic() - start
    ),
)
manifest.write_text(json.dumps(data, indent=2, default=float, allow_nan=False))
print(
    "SD17_DONE",
    data["seconds"],
    sum(v["triangles"] * len(v["places"]) for v in assets.values()),
)
