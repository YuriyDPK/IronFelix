"""Blender headless build, independent content hashes for geometry and placement."""

from pathlib import Path
import bpy, sys, hashlib, time, json
from math import cos, sin, tau

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
import terminal, yard, rolling, stone, layout

out = layout.OUT
out.mkdir(parents=True, exist_ok=True)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def hashfile(p):
    return digest(p.read_bytes()) if p.is_file() else None


start = time.monotonic()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mesh(name, vs, fs):
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    assert not me.validate(), name
    me.update()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.select_set(True)
    return ob


def ucx(name, desc):
    x, y, z, w, d, h, n, angle, rise = desc
    c, s = cos(angle), sin(angle)
    unit = (
        [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        if n == 4
        else [(cos(tau * i / n), sin(tau * i / n)) for i in range(n)]
    )
    p = [
        (
            x + (a * w * c - b * d * s) / 2,
            y + (a * w * s + b * d * c) / 2,
            z + k * h / 2 + b * rise / 2,
        )
        for k in (-1, 1)
        for a, b in unit
    ]
    f = [list(range(n))[::-1], list(range(n, n * 2))] + [
        [i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)
    ]
    return mesh(name, p, f)


terminal.shell()
terminal.halls()
yard.generate()
rolling.generate()
cache = out / "source.json"
previous = json.loads(cache.read_text()) if cache.exists() else {}
exported = {}
hits = 0
rev = hashfile(Path(__file__)) + bpy.app.version_string
for key, item in stone.models.items():
    name = "SM_FS17_" + key
    old = previous.get(key, {})
    target = out / (name + ".fbx")
    source = digest((rev + json.dumps(item, separators=(",", ":"))).encode())
    if (
        old.get("geometry") == source
        and target.exists()
        and hashfile(target) == old["fbx"]
    ):
        exported[key] = old
        hits += 1
        continue
    ob = mesh(name, item["v"], item["f"])
    bpy.context.view_layer.objects.active = ob
    me = ob.data
    for t in item["slots"]:
        me.materials.append(bpy.data.materials.get(t) or bpy.data.materials.new(t))
    layer = me.uv_layers.new(name="Surface")
    for f, uv, smooth, i in zip(
        me.polygons, item["uv"], item["smooth"], item["finish"], strict=True
    ):
        f.material_index = i
        f.use_smooth = smooth
        for j, st in zip(f.loop_indices, uv, strict=True):
            layer.data[j].uv = st
    tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    tri.quad_method = "FIXED"
    bpy.ops.object.modifier_apply(modifier=tri.name)
    me = ob.data
    me.calc_tangents()
    assert min(p.area for p in me.polygons) > 1.0e-10, key
    bad = [i for i, tan in enumerate(me.loops) if not tan.tangent.length > 0.99]
    if bad:
        poly = next(p for p in me.polygons if bad[0] in p.loop_indices)
        raise ValueError(
            (key, len(bad), [tuple(me.vertices[v].co) for v in poly.vertices])
        )
    assert all(
        0 <= u <= 40 and 0 <= v <= 1
        for u, v in [d.uv for d in me.uv_layers.active.data]
    ), key
    hulls = [
        ucx("UCX_" + name + f"_{i:03d}", desc) for i, desc in enumerate(item["ucx"])
    ]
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
        use_custom_props=False,
    )
    assert result == {"FINISHED"}
    xyz = list(zip(*[(100 * x, -100 * y, 100 * z) for x, y, z in item["v"]]))
    exported[key] = dict(
        geometry=source,
        fbx=hashfile(target),
        mesh=name,
        triangles=len(me.polygons),
        ucx=item["ucx"],
        slots=item["slots"],
        bounds=[[round(func(v), 4) for v in xyz] for func in (min, max)],
    )
    for o in hulls + [ob]:
        data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(data)
placements = list(layout.rows(stone.placements))
assert set(exported) == {row["id"] for row in placements}
if previous != exported:
    cache.write_text(json.dumps(exported, indent=2))
layout_file = out / "placement.json"
if not layout_file.is_file() or json.loads(layout_file.read_text()) != placements:
    layout_file.write_text(json.dumps(placements, indent=2))
print(
    "FS17 export",
    len(exported),
    "hit",
    hits,
    "placements",
    len(placements),
    "seconds",
    round(time.monotonic() - start, 2),
)

# Editable assembly with linked mesh data, plus a hidden collision collection.
from math import radians

target = layout.DOC / "Source/FS17.blend"
target.parent.mkdir(parents=True, exist_ok=True)
stamp = out / "blend.sha256"
inputs = digest(
    (src / "motion_blender.py").read_bytes()
    + (src / "dispatch.py").read_bytes()
    + cache.read_bytes()
    + layout_file.read_bytes()
    + (out / "textures.json").read_bytes()
)
if not (
    stamp.exists()
    and target.exists()
    and stamp.read_text() == inputs + hashfile(target)
):
    spec = json.loads((out / "textures.json").read_text())["spec"]
    collections = {}
    meshes = {}

    def collection(name):
        if name not in collections:
            cl = bpy.data.collections.new(name)
            sc.collection.children.link(cl)
            collections[name] = cl
        return collections[name]

    hullset = collection("UCX prototypes")
    hullset.hide_viewport = True
    hullset.hide_render = True
    for key, item in stone.models.items():
        name = "SM_FS17_" + key
        me = bpy.data.meshes.new(name)
        me.from_pydata(item["v"], [], item["f"])
        me.update()
        meshes[key] = me
        for t in item["slots"]:
            material = bpy.data.materials.get(t) or bpy.data.materials.new(t)
            rgb = spec[t][1]
            material.diffuse_color = [
                (int(rgb[i : i + 2], 16) / 255) ** 2.2 for i in [0, 2, 4]
            ] + [1.0]
            material.roughness = spec[t][3]
            material.metallic = spec[t][4]
            me.materials.append(material)
        layer = me.uv_layers.new(name="Surface")
        for f, uv, smooth, i in zip(
            me.polygons, item["uv"], item["smooth"], item["finish"], strict=True
        ):
            f.material_index = i
            f.use_smooth = smooth
            for j, st in zip(f.loop_indices, uv, strict=True):
                layer.data[j].uv = st
        for i, h in enumerate(item["ucx"]):
            ob = ucx("UCX_" + name + f"_{i:03d}", h)
            sc.collection.objects.unlink(ob)
            hullset.objects.link(ob)
    for i, (zone, key, x, y, z, a, sx, *pitch) in enumerate(stone.placements):
        ob = bpy.data.objects.new(f"FS17_{key}_{i:04d}", meshes[key])
        collection(zone).objects.link(ob)
        ob.location = (x, y, z)
        ob.rotation_euler = (0, -radians(pitch[0]) if pitch else 0, a)
        ob.scale.x = sx
        ob["world_cm"] = layout.point(x, y, z)
    import motion_blender

    motion_blender.bake(sc)
    sc.unit_settings.system = "METRIC"
    sc["survey"] = layout.SHEET
    sc["origin_cm"] = layout.point(0, 0)
    sc["yaw_deg"] = layout.ANGLE
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    stamp.write_text(inputs + hashfile(target))
