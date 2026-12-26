"""UE Editor Python, under the ensemble lock. Replace only the named carriers and batches."""

from pathlib import Path
import math, json, sys, hashlib
import unreal as u
import place, meshes, materials as m, cluster_meshes

src = Path(__file__).resolve().parent
folder = project / "Saved/Architecture/Refresh/Fbx"
data = json.loads((folder / "layout.json").read_text())
assert not place.lv.is_in_play_in_editor()
lib = m.lib
edit = m.edit
st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
meshes.import_modules(folder)
models = {}
for k, item in data.items():
    mesh = m.asset(m.root + "/Kits/" + item["hash"] + "/" + item["name"])
    assert mesh and lib.get_metadata_tag(mesh, "PARecipe") == item["hash"]
    if k in ("Victory", "WinterIron", "ParkElm", "Hawthorn"):
        cluster_meshes.enable_clusters(st, mesh)
    assert st.get_simple_collision_count(mesh) == item["collision"]
    if k in ("Victory", "WinterGround") and not st.get_convex_collision_count(mesh):
        # Interchange can discard UCX. Preserve signed azimuth as well as box lengths.
        body = mesh.get_editor_property("body_setup")
        shapes = body.get_editor_property("agg_geom")
        assert len(shapes.get_editor_property("box_elems")) == len(item["oriented"]) == item["collision"]
        if lib.get_metadata_tag(mesh, "CourtBoxes") != item["hash"]:
            mesh.modify()
            body.modify()
            boxes = []
            for center, extent, yaw in item["oriented"]:
                box = u.KBoxElem()
                box.set_editor_property("center", u.Vector(*center))
                box.set_editor_property("rotation", u.Rotator(yaw=yaw))
                for axis, length in zip("xyz", extent):
                    box.set_editor_property(axis, length)
                boxes.append(box)
            shapes.set_editor_property("box_elems", boxes)
            body.set_editor_property("agg_geom", shapes)
            lib.set_metadata_tag(mesh, "CourtBoxes", item["hash"])
            m.save(mesh)
        assert st.get_simple_collision_count(mesh) == item["collision"]
        print("COURT_BOXES", k, len(item["oriented"]))
    models[k] = mesh
    print("COURT_MESH", k, mesh.get_num_triangles(0), st.get_nanite_settings(mesh).enabled)

# Dedicated material parent so no other district, building or graphics setting changes.
code = (src.parent / "finish.usf").read_text()
assert code.count("float mask=1;") == 1
code = code.replace("float mask=1;", (src / "thaw.usf").read_text() + "\nfloat mask=1;")


def tex(tile):
    t = m.asset(m.root + "/Tiles/T_PA_" + tile)
    assert t, tile
    return t


master = m.master({"Cast_" + s: tex("Cast_" + s) for s in ("C", "N", "ORM")}, "M_PA_PalaceThaw", code)
means = json.loads((m.out / "means.json").read_text())
finishes = {}
for k, (color, size, rough, metal, strength, kind) in {
    "Square": ("77736d", 2.08, 0.61, 0, 1.06, 4),
    "Sets": ("595b61", 1.82, 0.54, 0, 0.91, 10),
    "Grass": ("6f654b", 3.9, 0.86, 0, 0.72, 11),
    "Earth": ("7e7060", 2.76, 0.75, 0, 0.71, 12),
    "River": ("8a989c", 3.9, 0.36, 0, 0.47, 13),
    "Column": ("955442", 0.74, 0.34, 0, 0.27, 14),
    "Granite": ("867970", 0.76, 0.57, 0, 0.49, 0),
    "Bronze": ("796340", 0.47, 0.45, 0.73, 0.49, 0),
    "Copper": ("50635a", 0.57, 0.62, 0.56, 0.52, 0),
    "Bark": ("503f36", 1.3, 0.86, 0, 0.94, 0),
    "Iron": ("2a3337", 0.56, 0.43, 0.58, 0.4, 0),
}.items():
    tile = m.palette[k][0]
    name = "MI_Thaw_" + k
    dest = m.root + "/Square"
    mi = m.asset(dest + "/" + name) or m.tools.create_asset(
        name, dest, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()
    )
    stamp = hashlib.sha256(
        str((color, size, rough, metal, strength, kind, tile, means[tile])).encode()
    ).hexdigest()
    if lib.get_metadata_tag(mi, "Thaw") == stamp:
        finishes[k] = mi
        continue
    edit.set_material_instance_parent(mi, master)
    rgb = [(int(color[i * 2 : i * 2 + 2], 16) / v) ** 2.2 for i, v in enumerate(means[tile])]
    assert edit.set_material_instance_vector_parameter_value(mi, "Paint", u.LinearColor(*rgb, 1))
    for param, value in dict(
        Metres=size, Rough=rough, Metal=metal, Strength=strength, Kind=kind, Limit=0
    ).items():
        assert edit.set_material_instance_scalar_parameter_value(mi, param, float(value))
    for param, suffix in [("Tile", "C"), ("Bump", "N"), ("Packed", "ORM")]:
        assert edit.set_material_instance_texture_parameter_value(mi, param, tex(tile + "_" + suffix))
    edit.update_material_instance(mi)
    lib.set_metadata_tag(mi, "Thaw", stamp)
    m.save(mi)
    finishes[k] = mi
print("COURT_FINISHES", len(finishes))

# Re-use the three existing WP fence actors and their original identifiers.
anchors = {"NEV_PAlexander": "Victory", "NEV_PGarden": "WinterGround", "NEV_PTrees": "ParkElm"}
batches = {}
for k, label in [
    ("WinterIron", "PA17_Fence"),
    ("WinterPier", "PA17_GatePier"),
    ("Hawthorn", "Court17_Hawthorn"),
    ("Drift0", "Court17_DriftA"),
    ("Drift1", "Court17_DriftB"),
    ("ParkLight", "Court17_Lamp"),
]:
    for row in data[k]["placements"]:
        key = label + "_%d_%d" % (row[0] // 19200, row[1] // 19200)
        batches.setdefault(key, (k, []))[1].append(row)
required = set(anchors) | set(batches) | {"NEV_PQuay", "WP17_South_HeadA", "WP17_South_Semaphore"}


def wanted(k):
    return k in required or k.startswith(
        ("PA17_Row_", "PA17_Bed_", "PA17_Fence_", "PA17_GatePier_", "PA17_Rosette_")
    )


assert place.lv.load_level(place.main)
desc = [a for a in place.wp.get_actor_descs() if wanted(str(a.label))]
place.wp.load_actors([a.guid for a in desc])
rows = {a.get_actor_label(): a for a in place.ed.get_all_level_actors() if wanted(a.get_actor_label())}
assert len(rows) == len(desc) and required - set(batches) <= rows.keys()
assert all(k in batches for k in rows if k.startswith(("PA17_Fence_", "PA17_GatePier_")))


def comp(a):
    return a.get_component_by_class(u.StaticMeshComponent)


def ism(a):
    return a.get_component_by_class(u.InstancedStaticMeshComponent)


tower = ism(rows["WP17_South_Semaphore"]).get_instance_transform(0, True).translation
head = ism(rows["WP17_South_HeadA"])
assert (
    sum(
        (head.get_instance_transform(i, True).translation - tower).length() < 750
        for i in range(head.get_instance_count())
    )
    == 8
)
for label, k in anchors.items():
    a = rows[label]
    assert "NEV_ID_" + label[4:] in list(map(str, a.tags))
    if data[k]["pivot"]:
        assert (a.get_actor_location() - u.Vector(*data[k]["pivot"])).length() < 0.1
    assert comp(a).static_mesh.get_name() in ("SM_Nev_" + label[4:], data[k]["name"])


def touch(a):
    changed[a.get_actor_label()] = a
    a.modify()
    c = comp(a)
    c.modify()
    return c


def bind(c, k):
    c.set_static_mesh(models[k])
    c.set_editor_property("override_materials", [])
    for i, slot in enumerate(c.get_material_slot_names()):
        if str(slot) in finishes:
            c.set_material(i, finishes[str(slot)])
        assert c.get_material(i)
    assert c.static_mesh == models[k]
    c.set_collision_profile_name("BlockAll" if data[k]["collision"] else "NoCollision")


changed = {}


def transform(row):
    t = u.Transform()
    t.translation = u.Vector(*row[:3])
    t.rotation = u.Rotator(yaw=row[3]).quaternion()
    t.scale3d = u.Vector(*row[4:])
    return t


with u.ScopedEditorTransaction("Palace Square, December 1917"):
    for label, k in anchors.items():
        a = rows[label]
        if comp(a).static_mesh == models[k]:
            continue
        c = touch(a)
        n = c.get_instance_count() if k == "ParkElm" else 0
        bind(c, k)
        if k == "ParkElm":
            assert c.get_instance_count() == n and n > 0
        print("COURT_ANCHOR", label, n)
    for label, (k, pts) in batches.items():
        a = rows.get(label)
        if not a:
            a = place.ed.spawn_actor_from_class(place.bp, u.Vector(*pts[0][:3]), u.Rotator(), False)
            a.set_actor_label(label)
            a.set_folder_path("Petrograd/PalaceArt")
            a.set_editor_property("is_spatially_loaded", True)
            a.set_editor_property("enable_auto_lod_generation", False)
            a.root_component.set_mobility(u.ComponentMobility.STATIC)
            a.tags = [u.Name("Court1917")]
            rows[label] = a
        old = ism(a)
        if old.static_mesh == models[k] and old.get_instance_count() == len(pts):
            if all(
                (old.get_instance_transform(i, True).translation - u.Vector(*p[:3])).length() < 0.1
                and (old.get_instance_transform(i, True).scale3d - u.Vector(*p[4:])).length() < 0.001
                and abs((old.get_instance_transform(i, True).rotation.rotator().yaw - p[3] + 180) % 360 - 180)
                < 0.01
                for i, p in enumerate(pts)
            ):
                continue
        c = touch(a)
        assert c == ism(a)
        c.set_mobility(u.ComponentMobility.STATIC)
        if c.static_mesh != models[k]:
            bind(c, k)
        # Editor property changes on BP components can restore serialized instance data.
        c = ism(a)
        assert c.static_mesh == models[k], label
        print("COURT_BATCH", label, c.get_instance_count(), len(pts))
        c.clear_instances()
        assert c.get_instance_count() == 0, label
        c.set_cull_distances(31000, 34000) if k != "Hawthorn" else c.set_cull_distances(9500, 12000)
        c.add_instances([transform(p) for p in pts], False, True, True)
        assert c.get_instance_count() == len(pts), (label, len(pts), c.get_instance_count())
        for i, p in enumerate(pts):
            assert (c.get_instance_transform(i, True).translation - u.Vector(*p[:3])).length() < 0.1
    removed = 0
    for label, a in rows.items():
        if label == "NEV_PQuay":
            c = touch(a)
            names = list(map(str, c.get_material_slot_names()))
            c.set_material(names.index("Lime"), finishes["Square"])
        if label.startswith(("PA17_Row_", "PA17_Bed_")):
            c = touch(a)
            assert c.get_num_materials() == 1
            c.set_material(0, finishes["Sets" if label.startswith("PA17_Row_") else "Earth"])
        if label.startswith("PA17_Rosette_"):
            c = ism(a)
            for i in reversed(range(c.get_instance_count())):
                t = c.get_instance_transform(i, True).translation
                if abs(t.z - 555) < 0.3 and (t - rows["NEV_PAlexander"].get_actor_location()).length() < 1600:
                    touch(a)
                    assert c.remove_instance(i)
                    removed += 1
    assert removed in (0, 20), removed
    print("COURT_ROSETTES", removed)
    assert not place.save.get_dirty_content_packages(), place.save.get_dirty_content_packages()
    place.persist(changed)
print("COURT_DONE", len(changed))
