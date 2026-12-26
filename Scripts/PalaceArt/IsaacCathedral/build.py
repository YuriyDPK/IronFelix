"""Blender background build. Pass IC17_PROJECT pointing at the reference checkout."""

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
project = Path(os.environ.get("IC17_PROJECT", repo))
out = repo / "Saved/IsaacCathedral"
out.mkdir(exist_ok=True, parents=True)
nev = repo / "Scripts/Petrograd/Nevsky"
pilot = project / "Scripts/PalaceArt"
sys.path[:0] = [str(src), str(nev), str(pilot)]
from modules import Wall, BOX
from isaac_data import survey
import architecture
import domes
import sculpture
from finishes import FINISH as colors
from palette import palette

models, poses = {}, {}

bpy.ops.wm.read_factory_settings(use_empty=True)
r = survey()["I01"][0]
axis = Wall(None, r[7], r[10])
base = (-251.0, 426.85, 0.0)
axis.x, axis.y = base[:2]
yaw = 103.3 + math.degrees(math.atan2(axis.s, axis.c))
old = json.loads((project / "Saved/Isaac/Build/imported.json").read_text())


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
    roughness.inputs[1].default_value = 0.38
    roughness.inputs[2].default_value = rough - 0.266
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
    sharp = 0.14 if mesh.name.startswith("SM_IC17_Shell") else 0.91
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
    name = "SM_IC17_" + key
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
                "IC17-FBX-DX-UCX-LOD-3",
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
    stamp.update(digest(pilot / "materials.py").encode())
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
        "IC17",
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
    assert math.dist(center, old["I01"]["location"]) < 0.05
    for part in (architecture, domes, sculpture):
        items, moves = part.build()
        assert items.keys() == moves.keys() and not (items.keys() & models.keys())
        models.update(items)
        for k, placements in moves.items():
            poses[k] = [
                (*axis.at(x, y, z), degrees + yaw - 103.3, sx, sy, sz)
                for x, y, z, degrees, sx, sy, sz in placements
            ]

    # The long-lived shell actor has no rotation. Only this mesh bakes the two survey rotations.
    def local(p):
        x, y, z = axis.at(*p)
        return vector(x - base[0], y - base[1], z)

    shell = models["Shell"]
    shell.verts = list(map(local, shell.verts))
    shell.hulls = [list(map(local, h)) for h in shell.hulls]
    poses["Shell"] = [(*base, -103.3, 1, 1, 1)]
    return {"I01": old["I01"]["path"].split("/")[-2]}


originals = prepare()
gen = time.monotonic()
print("IC17 geometry", round(gen - start, 2), flush=True)
manifest = out / "layout.json"
assets = {k: export(k, b) for k, b in models.items()}
exp = time.monotonic()
for m in bpy.data.materials:
    if m.name in colors:
        preview(m)
bpy.ops.object.select_all(action="DESELECT")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 170
            area.spaces.active.region_3d.view_location = (0, 0, 44)
            area.spaces.active.shading.color_type = "MATERIAL"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(
    filepath=str(out / "IsaacCathedral1917.blend"), compress=True
)
data = dict(
    id="IC17",
    epoch="1917-12-OS",
    base="0306d8337943f125a82be7137dd9054e93c445ab",
    legacy=old["I01"],
    models=assets,
    originals=originals,
    center=center,
    yaw=yaw,
    registration=dict(
        survey_anchor=base,
        axis_nodes=[7, 10],
        direction=[axis.c, axis.s],
        control_ue_cm=[
            ue(*axis.at(x, y, 0))
            for x, y in [(-44.95, 26.65), (44.95, -26.65), (0, 26.65)]
        ],
        datum="Nevsky.I01",
        units="m",
        target_dimensions_m=[111.2, 97.6, 101.5],
    ),
    replacement_instances=[],
    finishes=colors,
    texture_inputs={
        p.name: digest(p)
        for p in (project / "Saved/Art/Tiles").glob("T_PA_*.png")
        if p.stem[5:].rsplit("_", 1)[0] in {palette[c[0]][0] for c in colors.values()}
    },
    inputs={
        f.name: digest(f)
        for f in [
            *src.glob("*.py"),
            nev / "modules.py",
            nev / "isaac_data.py",
            nev / "plan.py",
            nev / "geography.py",
            nev / "expansion/survey.geojson",
            pilot / "palette.py",
            pilot / "place.py",
            pilot / "materials.py",
            project / "Saved/Art/means.json",
        ]
    },
    seconds=dict(
        geometry=gen - start, export=exp - gen, total=time.monotonic() - start
    ),
)
manifest.write_text(json.dumps(data, indent=2, default=float, allow_nan=False))
print(
    "IC17_DONE",
    data["seconds"],
    sum(v["triangles"] * len(v["places"]) for v in assets.values()),
)
