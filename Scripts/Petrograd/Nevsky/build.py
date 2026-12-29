"""Blender 5 background entry point. Use a disposable Blender process."""

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled for the generation checks.")

import bpy
import sys
import json
import math
import hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from plan import drawing, load, read_features
from modules import PALETTE, SLATE, BOX
from architecture import structure
from street import landscape

infill = "infill" in sys.argv
castle = "castle" in sys.argv or infill
mikhail = "mikhail" in sys.argv
isaac = "isaac" in sys.argv
palace = "palace" in sys.argv
east = "east" in sys.argv
OUT = HERE.parents[2] / (
    "Saved/Infill/Build" if infill else "Saved/Castle/Build"
    if castle
    else "Saved/Mikhail/Build"
    if mikhail
    else (
        "Saved/Isaac/Build"
        if isaac
        else "Saved/Palace/Build" if palace else "Saved/East/Build" if east else "Saved/Nevsky/Build"
    )
)
extension = next((v.split("=")[1] for v in sys.argv if v.startswith("extend=")), None)
districts = "district-links" in sys.argv
quay_only = "quay-fix" in sys.argv
if quay_only:
    assert infill and not extension
    OUT = HERE.parents[2] / "Saved/QuayFix/Build"
elif extension:
    from continuous_plan import BATCHES
    assert infill and extension in BATCHES
    OUT = HERE.parents[2] / "Saved/Continuous" / extension / "Build"
elif castle and "preview" in sys.argv:
    OUT = OUT.parent / "Preview"
if districts:
    assert extension == "X" and infill
    OUT = HERE.parents[2] / "Saved/Districts/Build"
OUT.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
if castle:
    PALETTE = PALETTE + [('Paving', .19), ('Earth', .425)]
mats = []
for name, v in PALETTE:
    m = bpy.data.materials.new(name)
    m.diffuse_color = (v, v, v, 1)
    m.roughness = 0.84
    node = m.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = m.diffuse_color
    node.inputs["Roughness"].default_value = 0.84
    mats.append(m)


def triangulate(rings, grid=False):
    points = []
    polygons = []
    for ring in rings:
        first = len(points)
        points.extend(map(Vector, ring))
        polygons.append(list(range(first, len(points))))
    if grid:
        xs, ys = zip(*rings[0])
        for x in range(math.floor(min(xs)), math.ceil(max(xs)), 2):
            for y in range(math.floor(min(ys)), math.ceil(max(ys)), 2):
                sample = Vector((x + 0.355, y + 0.217))
                if castle:
                    # Exclude roof samples almost coincident with an eave. Such slivers
                    # are harmless in double precision but can collapse during FBX import.
                    from mathutils.geometry import intersect_point_line
                    if any(0 <= t <= 1 and (sample-p).length < .002
                           for loop in polygons for i,j in zip(loop,loop[1:]+loop[:1])
                           if min(points[i].x,points[j].x)-.02 < sample.x < max(points[i].x,points[j].x)+.02
                           and min(points[i].y,points[j].y)-.02 < sample.y < max(points[i].y,points[j].y)+.02
                           for p,t in [intersect_point_line(sample,points[i],points[j])]):
                        continue
                points.append(sample)
    edges = [(a, b) for r in polygons for a, b in zip(r, r[1:] + r[:1])]
    verts, _, faces, *_ = delaunay_2d_cdt(points, edges, [], 1, 0.0001, False)

    def inside(x, y):
        return (
            sum(
                1
                for r in rings
                for (a, b), (c, d) in zip(r, r[1:] + r[:1])
                if (b > y) != (d > y) and x < a + (c - a) * (y - b) / (d - b)
            )
            % 2
        )

    result = []
    for f in faces:
        if inside(*sum((verts[i] for i in f), Vector((0, 0))) / 3):
            a, b, c = [verts[i] for i in f]
            if abs((b - a).cross(c - a)) > 1.0e-6:
                result.append((a, b, c) if (b - a).cross(c - a) > 0 else (a, c, b))

    def size(r):
        return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1])) * 0.5)

    delta = abs(sum(size(list(t)) for t in result) - size(rings[0]) + sum(size(r) for r in rings[1:]))
    if delta > 0.08:
        raise ValueError(f"Triangulation area mismatch {delta}")
    return result


def slab(batch, rings, b, t, mat, collision):
    for tri in triangulate(rings):
        top = [(p.x, p.y, t) for p in tri]
        batch.face(top, mat)
        if collision:
            batch.hulls.append([(p.x, p.y, b) for p in tri] + top)
    for r in rings:
        for a, c in zip(r, r[1:] + r[:1]):
            batch.face([(*a, b), (*c, b), (*c, t), (*a, t)], mat)


def roof(batch, rings, h, rise, mansard):
    edges = [(Vector(p), Vector(q)) for loop in rings for p, q in zip(loop, loop[1:] + loop[:1])]

    def height(p):
        d = min(
            (p - a - (b - a) * max(0, min(1, (p - a).dot(b - a) / (b - a).length_squared))).length
            for a, b in edges
        )
        return h + rise * min(1, d / (2.8 if mansard else 7))

    cache = {}
    for tri in triangulate(rings, True):
        face = []
        for p in tri:
            key = tuple(p)
            if key not in cache:
                cache[key] = height(p)
            face.append((*key, cache[key]))
        batch.face(face, SLATE)


def xyz(x, y, z):
    # Drawing u,v -> Blender north, west, up. UE FBX importer reflects Y.
    a = math.radians(13.3)
    return (-math.sin(a) * x - math.cos(a) * y, -math.cos(a) * x + math.sin(a) * y, z)


def mesh(name, verts, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], [tuple(reversed(f)) for f in faces])
    data.update()
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    return ob


def export(key, batch, origin):
    name = "SM_Nev_" + key.replace("-", "_")
    bpy.ops.object.select_all(action="DESELECT")
    x0, y0 = origin

    def coords(p):
        return xyz(p[0] - x0, p[1] - y0, p[2])

    verts = [coords(p) for p in batch.verts]
    asset = mesh(name, verts, batch.faces)
    data = asset.data
    slots = sorted(set(batch.slots))
    for i in slots:
        data.materials.append(mats[i])
    data.polygons.foreach_set("material_index", [slots.index(i) for i in batch.slots])
    uv = data.uv_layers.new(name="UVMap")
    tex = []
    for face in data.polygons:
        n = face.normal
        axis = max(range(3), key=lambda j: abs(n[j]))
        u, v = (axis + 1) % 3, (axis + 2) % 3
        coords2 = [(verts[i][u], verts[i][v]) for i in face.vertices]
        # Very long strips and thin triangles need a local origin for half precision UVs.
        if castle or palace or mikhail or isaac or key in ("04", "15", "Shore"):
            left, base = map(min, zip(*coords2))
            right, top = map(max, zip(*coords2))
            coords2 = [
                ((x - left) / max(1.0e-7, right - left), (y - base) / max(1.0e-7, top - base))
                for x, y in coords2
            ]
        for pair in coords2:
            tex.extend(pair)
    uv.uv.foreach_set("vector", tex)
    data.validate(verbose=False)
    data.update()
    bpy.context.view_layer.objects.active = asset
    asset.select_set(True)
    explicit_tangents = (
        castle
        or mikhail
        or isaac
        or key
        in {
            "E19",
            "E20",
            "E24",
            "E25",
            "E26",
            "E32",
            "E33",
            "E34",
            "E38",
            "E48",
            "E50",
            "ECanal",
            "EEast",
            "EPeter",
            "EWest",
        }
    )
    if explicit_tangents:
        tri = asset.modifiers.new("FBXTriangles", "TRIANGULATE")
        bpy.ops.object.modifier_apply(modifier=tri.name)
    if extension:
        from check_mesh import check_object
        check_object(asset)
    hulls = []
    for i, hull in enumerate(batch.hulls):
        faces = (
            BOX if len(hull) == 8 else [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]
        )
        part = mesh("UCX_" + name + f"_{i:03d}", list(map(coords, hull)), faces)
        part.select_set(True)
        hulls.append(part)
    path = OUT / (name + ".fbx")
    result = bpy.ops.export_scene.fbx(
        filepath=str(path),
        use_selection=True,
        axis_forward="-Y",
        axis_up="Z",
        mesh_smooth_type="FACE",
        bake_anim=False,
        use_triangles=True,
        use_tspace=explicit_tangents,
        path_mode="STRIP",
        use_custom_props=False,
    )
    assert "FINISHED" in result
    for part in hulls:
        bpy.data.objects.remove(part, do_unlink=True)
    pos = xyz(x0 - 200, y0 - 26, 0)
    asset.location = pos
    dims = [(max(v) - min(v)) * 100 for v in zip(*verts)]
    digest = hashlib.sha256(repr((verts, batch.faces, batch.slots, batch.hulls)).encode()).hexdigest()
    if castle or palace or mikhail or isaac or key in ("04", "15", "Shore"):
        digest = hashlib.sha256((digest + "local_uv").encode()).hexdigest()
    if explicit_tangents:
        digest = hashlib.sha256((digest + "fbx-tspace1").encode()).hexdigest()
    info = dict(
        mesh=name,
        hash=digest,
        location=[pos[0] * 100, -pos[1] * 100, 0],
        bounds=dims,
        materials=[PALETTE[i][0] for i in slots],
        hulls=len(hulls),
        openings=batch.apertures,
        triangles=sum(len(f) - 2 for f in batch.faces),
    )
    if explicit_tangents:
        info["tangents"] = True
    print("NEV_EXPORT", key, info["triangles"], len(hulls), batch.apertures, flush=True)
    if extension in ('Z','L','T','P','V','W','S','X'):
        data = asset.data
        bpy.data.objects.remove(asset, do_unlink=True)
        bpy.data.meshes.remove(data)
    return info


if districts:
    sys.path.insert(0,str(HERE.parents[1] / "PalaceArt/Districts"))
    from joins import generate
    manifest = generate(export, roof, slab)
elif quay_only:
    from infill import edge_pad, edge_support, point
    ring = edge_support()["FPadMil"]
    manifest = {"FPadMil": export("FPadMil", edge_pad("FPadMil", ring, slab), point(*ring[0]))}
elif extension:
    if extension == 'X':
        from industrial import generate
    elif extension == 'S':
        from southwest import generate
    elif extension == 'W':
        from density import generate
    elif extension == 'V':
        from vasilyevsky import generate
    elif extension == 'P':
        from peterside import generate
    elif extension == 'T':
        from taurida import generate
    elif extension == 'L':
        from liteiny import generate
    elif extension == 'Z':
        from znamenskaya import generate
    else:
        from continuous import generate
    from dev_cache import Cache
    cache=Cache(OUT,bpy.app.version)
    manifest = generate(extension,export,roof,slab,xyz,cache)
    cache.finish()
elif infill:
    from infill import generate
    manifest = generate(export, roof, slab, xyz)
elif castle:
    from castle import generate
    manifest = generate(export, roof, slab, xyz)
elif mikhail:
    from mikhail import generate

    manifest = generate(export, roof, slab, xyz)
elif isaac:
    from isaac import generate

    manifest = generate(export, roof, slab, xyz)
elif palace:
    from palace import generate

    manifest = generate(export, roof, slab, xyz)
elif east:
    from east import generate

    manifest = generate(export, roof, slab, xyz)
else:
    fs = read_features(load("modern.geojson"))
    profiles = load("profiles.json")

    def polygon(k):
        return [list(map(drawing, r[:-1])) for r in fs[k]["geometry"]["coordinates"]]

    manifest = {}
    for key, cfg in profiles.items():
        if cfg["type"] == "vacant":
            continue
        rings = polygon("NEV-" + key)
        start = rings[0][cfg["front"][0]]
        manifest[key] = export(key, structure(key, cfg, rings, roof), start)
    water, bridge = polygon("moika")[0], polygon("NEV-bridge")[0]
    ground, crossing = landscape(water, bridge, slab)
    manifest["Shore"] = export("Shore", ground, (200, 26))
    manifest["Bridge"] = export("Bridge", crossing, (430, 26))
(OUT / "manifest.json").write_text(json.dumps(dict(assets=manifest, palette=dict(PALETTE)), indent=2))
if not extension and not quay_only:
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "Nevsky.blend"))

# Refresh the shared plan once per sector export, outside the game loop.
import runpy
if not extension and not quay_only and "preview" not in sys.argv:
    runpy.run_path(str(HERE.parents[1] / "Interface" / "atlas.py"))["build"]()
