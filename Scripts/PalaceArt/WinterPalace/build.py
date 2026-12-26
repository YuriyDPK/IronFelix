"""Blender background. Pass -- --exterior to build the full palace beside the pilot."""

from pathlib import Path
import math, sys, hashlib, time, json, types
import bpy, bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

src = Path(__file__).resolve().parent
root = src.parents[2]
nev = root / "Scripts/Petrograd/Nevsky"
out = root / "Saved/WinterPalace"
full = "--exterior" in sys.argv
if full:
    out = out / "Exterior"
out.mkdir(exist_ok=True, parents=True)
sys.path[:0] = [str(src), str(nev)]
from modules import Wall, Batch, BOX, PALETTE
import palace_forms
from palace_data import survey, load
import atelier as art

start = time.monotonic()
bpy.ops.wm.read_factory_settings(use_empty=True)
spec = json.loads((src / "survey.json").read_text())
d = survey()["PWinter"]
front = Wall(None, d[0][44], d[0][48])
middle = front.length / 2
extent = middle * spec["extent_old_bays"] / 15
origin = d[0][0]
yaw = 103.3 + math.degrees(math.atan2(front.s, front.c))


def xyz(p):
    x, y, z = p
    a = math.radians(13.3)
    return (-math.sin(a) * x - math.cos(a) * y, math.cos(a) * x - math.sin(a) * y, z)


def local(p):
    x = p[0] - front.x
    y = p[1] - front.y
    return (front.c * x + front.s * y - middle, front.c * y - front.s * x, p[2])


def world(p):
    x, y, z = p
    return [v * 100 for v in xyz((x - 200, y - 26, z))]


base_pos = world((*origin, 0))
center = world(front.at(middle, 0, 0))


def convert(p):
    return xyz((p[0] - origin[0], p[1] - origin[1], p[2]))


def slab(b, rings, bottom, top, mat, col):
    assert not col
    verts = []
    edges = []
    for r in rings:
        j = len(verts)
        for i, p in enumerate(r):
            verts.append(Vector(p))
            edges.append((j + i, j + (i + 1) % len(r)))
            q = r[(i + 1) % len(r)]
            b.face([(*p, bottom), (*q, bottom), (*q, top), (*p, top)], mat)
    pts, _, faces, *_ = delaunay_2d_cdt(verts, edges, [], 1, 0.0001, False)
    for indices in faces:
        tri = [pts[i] for i in indices]
        x, y = sum(tri, Vector((0, 0))) / 3
        if (
            sum(
                1
                for i, j in edges
                if (verts[i].y > y) != (verts[j].y > y)
                and x
                < verts[i].x
                + (verts[j].x - verts[i].x)
                * (y - verts[i].y)
                / (verts[j].y - verts[i].y)
            )
            % 2
        ):
            b.face([(*p, top) for p in tri], mat)


def facade(w, c, rich, gate=False):
    if not gate or math.dist(front.at(0, 0, 0), w.at(0, 0, 0)) > 0.01:
        return palace_forms.facade(w, c, rich, gate)

    class BoundaryBatch(Batch):
        def add(self, points, faces, material):
            # Keep complete ornaments at the right boundary. At the left, remove
            # the entire ornament if its anchor is already inside the replacement.
            xs = [local(p)[0] for p in points]
            if (
                max(xs) - min(xs) < 1.32
                and -extent - 0.002 <= (min(xs) + max(xs)) * 0.5 < -extent + 0.75
            ):
                return
            super().add(points, faces, material)

    tmp = BoundaryBatch()
    palace_forms.facade(Wall(tmp, d[0][44], d[0][48]), c, rich, gate)
    # Clip only the outside facade of the southern run. No edits to adjacent elevations.
    for face, mat in zip(tmp.faces, tmp.slots):
        pts = [local(tmp.verts[i]) for i in face]
        for s in (-1, 1):
            keep = []
            for a, q in zip(pts[-1:] + pts[:-1], pts):
                k, l = s * a[0] - extent, s * q[0] - extent
                if k * l < 0:
                    t = k / (k - l)
                    keep.append(tuple(u + t * (v - u) for u, v in zip(a, q)))
                if l >= 0:
                    keep.append(q)
            if len(keep) > 2:
                w.b.face([w.at(middle + x, y, z) for x, y, z in keep], mat)
    for s in (-1, 1):
        a, b = sorted([middle + s * extent, middle + s * middle])
        w.block(a, b, -0.27, 0.05, 0.22, 22, 0, True, False)
        w.block(a, b, -0.32, 0.06, -0.25, 0.25, 1, True, False)
    w.block(middle - extent, middle + extent, -0.27, 0.05, 8.75, 22, 0, True, False)


def transition(batch, outer, court):
    # Preserve the courtyard elevation. Only the tunnel leading to its three exits changes.
    ends = [local(court.at(court.length * (0.5 - s / 15), 0, 0)) for s in (-1, 0, 1)]
    art.tunnel([(x, y, court.length / 15) for x, y, _ in ends])
    for shape in art.models["Portico"].hulls:
        batch.hulls.append([outer.at(middle + x, y, z) for x, y, z in shape])


def build():
    art.kits()
    if full:
        import envelope, ornaments, roofline

        ornaments.kits()
    # tunnel() continues the active Portico batch and contributes the three
    # passage collision hulls. Do not select another atelier model between them.
    art.elevation(spec, extent)
    if full:

        def place(key, wall, x, y, z, scale=1, angle=0):
            assert key in art.models, key
            rot = math.degrees(
                math.atan2(wall.s, wall.c) - math.atan2(front.s, front.c)
            )
            art.put(key, *local(wall.at(x, y, z)), rot + angle, scale)

        base = envelope.build(d, extent, place, transition)
        rings = roofline.loops(d)
        slab(base, rings, 20.90, 21.18, 3, False)
        roofline.build([[local((*p, 0))[:2] for p in ring] for ring in rings])
        del art.models["Crest"], art.poses["Crest"]
        assert 300 <= len(base.hulls) <= 500
    else:
        g = dict(vars(palace_forms), facade=facade, winter_tunnel=transition)
        generate = types.FunctionType(palace_forms.house.__code__, g)
        base = generate("PWinter", load("palace.json")["PWinter"], d, slab)
        assert 226 <= len(base.hulls) <= 300 and len(base.faces) > 60000
    base.verts = [convert(p) for p in base.verts]
    base.hulls = [[convert(p) for p in h] for h in base.hulls]
    base.slots = [PALETTE[m][0] for m in base.slots]
    art.models["Shell"] = base
    art.poses["Shell"] = [(0, 0, 0, 0, 1)]
    for b in art.models.values():
        b.slots = [art.PL if i == 0 else i for i in b.slots]
    return base


pilot_colors = json.loads((src / "finishes.json").read_text())
colors = dict(pilot_colors)
if full:
    from winter_finishes import load_finishes, SHELL_MAP

    colors = load_finishes()


def material(slot):
    if bpy.data.materials.get(slot):
        return bpy.data.materials[slot]
    m = bpy.data.materials.new(slot)
    cfg = colors.get(slot, ["", "995e4a", 0.77, 0])
    c = cfg[1]
    m.diffuse_color = tuple((int(c[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (
        1,
    )
    m.roughness = cfg[2]
    m.metallic = cfg[3]
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = m.diffuse_color
    bsdf.inputs["Roughness"].default_value = m.roughness
    bsdf.inputs["Metallic"].default_value = m.metallic
    return m


def mesh_obj(name, pts, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata([(x, -y, z) for x, y, z in pts], [], [f[::-1] for f in faces])
    data.update()
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    ob.select_set(True)
    return ob


def export(key, b):
    name = "SM_WP17_" + key
    slots = sorted(set(b.slots))
    bpy.ops.object.select_all(action="DESELECT")
    ob = mesh_obj(name, b.verts, b.faces)
    bpy.context.view_layer.objects.active = ob
    mesh = ob.data
    for m in slots:
        mesh.materials.append(material(m))
    mesh.polygons.foreach_set("material_index", [slots.index(m) for m in b.slots])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(
        bm, verts=bm.verts[:], dist=0.00006
    ) if key != "Shell" else None
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.delete(
        bm, geom=[f for f in bm.faces if f.calc_area() < 1.0e-9], context="FACES"
    )
    if key != "Shell":
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            e.smooth = e.is_manifold and e.calc_face_angle(3) < 0.91
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    uv = mesh.uv_layers.new(name="Local")
    tex = []
    for f in mesh.polygons:
        j = max(range(3), key=lambda j: abs(f.normal[j]))
        pts = [
            (mesh.vertices[i].co[(j + 1) % 3], mesh.vertices[i].co[(j + 2) % 3])
            for i in f.vertices
        ]
        a, c = map(min, zip(*pts))
        x, z = map(max, zip(*pts))
        for u, v in pts:
            tex.extend(((u - a) / max(1.0e-8, x - a), (v - c) / max(1.0e-8, z - c)))
    uv.uv.foreach_set("vector", tex)
    mesh.validate()
    mesh.update()
    collision = []
    if key == "Shell":
        for i, h in enumerate(b.hulls):
            collision.append(mesh_obj(f"UCX_{name}_{i:03d}", h, BOX))
    digest = hashlib.sha256(
        repr(
            (
                "r3",
                b.verts,
                b.faces,
                b.slots,
                b.hulls,
                (
                    pilot_colors
                    if set(slots) <= pilot_colors.keys()
                    else {s: colors[s] for s in slots}
                )
                if key != "Shell"
                else None,
            )
        ).encode()
    ).hexdigest()[:14]
    file = out / (name + "_" + digest + ".fbx")
    if full and not file.exists() and (out.parent / file.name).is_file():
        file.hardlink_to(out.parent / file.name)
    cached = file.exists()
    if not cached:
        result = bpy.ops.export_scene.fbx(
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
        assert "FINISHED" in result
    for item in collision:
        bpy.data.objects.remove(item, do_unlink=True)
    locs = []
    assert art.poses[key], key
    for i, (x, y, z, rot, scale) in enumerate(art.poses[key]):
        if key == "Shell":
            locs.append([*base_pos, 0, 1])
            ob.hide_set(not full)
            ob.hide_render = not full
            if full:
                # From rotated map origin back into the portico-local Blender frame.
                ob.location = (local((*origin, 0))[0], -local((*origin, 0))[1], 0)
                ob.rotation_euler.z = math.radians(yaw)
                for i, s in enumerate(slots):
                    ob.material_slots[i].link = "OBJECT"
                    ob.material_slots[i].material = material(SHELL_MAP[s])
            else:
                ob.location = (base_pos[0] / 100, -base_pos[1] / 100, 0)
        else:
            size = list(scale) if isinstance(scale, (tuple, list)) else [scale]
            locs.append([*world(front.at(middle + x, y, z)), yaw + rot, *size])
            item = ob if i == 0 else bpy.data.objects.new(name, mesh)
            if i:
                bpy.context.collection.objects.link(item)
            item.location = (x, -y, z)
            item.rotation_euler.z = -math.radians(rot)
            item.scale = size if len(size) == 3 else size * 3
            if full and key in painted:
                for slot in item.material_slots:
                    if slot.material.name == "Patina":
                        slot.link = "OBJECT"
                        slot.material = material("StoneTrim")
    return dict(
        name=name,
        file=file.name,
        hash=digest,
        triangles=len(mesh.polygons),
        slots=slots,
        collision=len(collision),
        places=locs,
        cached=cached,
        bounds_m=[[fn(axis) for axis in zip(*b.verts)] for fn in (min, max)],
    )


painted = {
    "Draped",
    "Bearded",
    "Urn",
    "Armature",
    "StatueA",
    "StatueB",
    "StatueC",
    "CrestVase",
}
build()
data = {key: export(key, b) for key, b in art.models.items()}
# Gate and decor batches from the original pilot are split by local coordinates in Editor.
records = dict(
    models=data, center=center, yaw=yaw, extent=extent, original=spec["source_hash"]
)
if full:
    import ledger

    records.update(
        version="WP17.exterior.1", legacy=ledger.cut(), painted=sorted(painted)
    )
    pilot = json.loads((out.parent / "layout.json").read_text())["models"]
    for k, m in pilot.items():
        if k not in ("Shell", "Crest"):
            assert m["hash"] == data[k]["hash"], ("changed pilot", k)
(out / "layout.json").write_text(json.dumps(records, indent=2))
for key, value in data.items():
    print(
        "WINTER_KIT", key, value["triangles"], len(value["places"]), value["collision"]
    )
bpy.ops.object.select_all(action="DESELECT")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 290 if full else 40
            area.spaces.active.region_3d.view_location = (0, 88 if full else 0, 11)
            area.spaces.active.shading.color_type = "MATERIAL"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out / "Winter1917.blend"))
print(
    "WINTER_DONE",
    round(time.monotonic() - start, 2),
    sum(t["cached"] for t in data.values()),
    sum(v["triangles"] * len(v["places"]) for v in data.values()),
)
