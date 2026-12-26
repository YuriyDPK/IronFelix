"""Coordinator-only WP placement. Preserve stable actor GUIDs and the unchanged Palace overlays."""

from collections import defaultdict
import math
import unreal as u
import place
from materials import asset, root

PREFIX = "IC17_"
OWNED = "IsaacCathedral1917"
SHELL = {"I01": "Shell"}


def component(a):
    return a.get_component_by_class(u.InstancedStaticMeshComponent)


def transform(p):
    t = u.Transform()
    t.translation = u.Vector(*p[:3])
    t.rotation = u.Rotator(yaw=p[3]).quaternion()
    t.scale3d = u.Vector(*p[4:])
    return t


def matches(t, p):
    return (
        (t.translation - u.Vector(*p[:3])).length() < 0.24
        and (t.scale3d - u.Vector(*p[4:])).length() < 0.015
        and abs((t.rotation.rotator().yaw - p[3] + 180) % 360 - 180) < 0.15
        and abs(t.rotation.rotator().pitch) < 0.15
        and abs(t.rotation.rotator().roll) < 0.15
    )


def update(a, m, pts):
    c = component(a)
    a.modify()
    c.modify()
    c.clear_instances()
    if c.static_mesh != m:
        c.set_static_mesh(m)
    if pts:
        c.add_instances([transform(p) for p in pts], False, True, True)
    assert c.get_instance_count() == len(pts)
    assert all(matches(c.get_instance_transform(i, True), p) for i, p in enumerate(pts))
    return c


def apply(data, meshes, mode):
    undo = mode == "restore"
    assert set(SHELL) == set(data["originals"])
    models = data["models"]
    groups = defaultdict(list)
    kinds = {}
    for k, m in models.items():
        if k in SHELL.values():
            continue
        for p in m["places"]:
            label = f"IC17_I01_{k}"
            groups[label].append(p)
            kinds[label] = k
    targets = {"NEV_" + k for k in SHELL}
    assert place.lv.load_level(place.main)
    world = place.editor.get_editor_world()
    assert (
        world.get_path_name().startswith(place.main + ".")
        and not place.lv.is_in_play_in_editor()
    )
    wanted = targets
    desc = [
        a
        for a in place.wp.get_actor_descs()
        if str(a.label) in wanted or str(a.label).startswith(PREFIX)
    ]
    place.wp.load_actors([a.guid for a in desc])
    labels = {str(a.label) for a in desc}
    rows = {
        a.get_actor_label(): a
        for a in place.ed.get_all_level_actors()
        if a.get_actor_label() in labels
    }
    assert (
        len(desc) == len(rows)
        and wanted <= set(rows)
        and not set(rows) - wanted - set(groups)
    )
    before = {}
    for k, sub in SHELL.items():
        rev = data["originals"][k]
        a = rows["NEV_" + k]
        c = a.static_mesh_component
        tags = set(map(str, a.tags))
        assert {
            "NEV_ID_" + k,
            "NEV_HASH_" + rev,
        } <= tags and "Nevsky_Manual" not in tags
        assert matches(a.get_actor_transform(), models[sub]["places"][0]), k
        old = asset(f"/Game/Environment/Nevsky/Meshes/{rev}/SM_Nev_{k}")
        assert old and c.static_mesh
        if c.static_mesh == old:
            assert not c.get_editor_property("override_materials"), k
            assert all(
                c.get_material(i) == old.get_material(i)
                for i in range(len(c.get_material_slot_names()))
            ), k
        else:
            assert OWNED in tags and c.static_mesh.get_path_name().startswith(
                root + "/IsaacCathedral/Meshes/"
            )
            assert all(
                c.get_material(i) == c.static_mesh.get_material(i)
                for i in range(len(c.get_material_slot_names()))
            )
        before[k] = old
    for label in set(rows) & set(groups):
        obj = rows[label]
        c = component(obj)
        assert OWNED in map(str, obj.tags) and c
        assert c.static_mesh and c.static_mesh.get_path_name().startswith(
            root + "/IsaacCathedral/Meshes/"
        )
        assert not c.get_editor_property("override_materials")
        # A manual edit must not be silently erased on reinstall.
        if c.get_instance_count():
            assert len(groups[label]) == c.get_instance_count() and all(
                matches(c.get_instance_transform(i, True), p)
                for i, p in enumerate(groups[label])
            ), label
    assert (
        not place.save.get_dirty_map_packages()
        and not place.save.get_dirty_content_packages()
    )
    print("IC17_PREFLIGHT", len(groups), len(desc))
    if mode == "check":
        return
    changed = {}
    with u.ScopedEditorTransaction("IC17 Cathedral exterior"):
        for k, sub in SHELL.items():
            a = rows["NEV_" + k]
            c = a.static_mesh_component
            target = before[k] if undo else meshes[sub]
            if c.static_mesh == target:
                continue
            a.modify()
            c.modify()
            c.set_editor_property("override_materials", [])
            assert c.set_static_mesh(target)
            a.tags = [t for t in a.tags if str(t) != OWNED] + (
                [] if undo else [u.Name(OWNED)]
            )
            changed[a.get_actor_label()] = a
        for label, pts in groups.items():
            k = kinds[label]
            a = rows.get(label)
            if undo:
                if a and component(a).get_instance_count():
                    update(a, component(a).static_mesh, [])
                    changed[label] = a
                continue
            if a:
                c = component(a)
                if (
                    c.static_mesh == meshes[k]
                    and c.get_instance_count() == len(pts)
                    and all(
                        matches(c.get_instance_transform(i, True), p)
                        for i, p in enumerate(pts)
                    )
                ):
                    continue
            else:
                a = place.ed.spawn_actor_from_class(
                    place.bp, u.Vector(*pts[0][:3]), u.Rotator(), False
                )
                a.set_actor_label(label)
                a.set_folder_path("Petrograd/Isaac")
            a.modify()
            a.set_editor_property("enable_auto_lod_generation", False)
            # Keep silhouette pieces co-resident with the I01 landmark.
            a.set_editor_property(
                "is_spatially_loaded",
                rows["NEV_I01"].get_editor_property("is_spatially_loaded"),
            )
            a.root_component.set_mobility(u.ComponentMobility.STATIC)
            c = update(a, meshes[k], pts)
            c.set_mobility(u.ComponentMobility.STATIC)
            c.set_collision_profile_name(
                "BlockAll" if models[k]["collision"] else "NoCollision"
            )
            c.set_cull_distances(
                0,
                0
                if models[k]["collision"]
                or k
                in (
                    "Gable",
                    "Drum",
                    "CrownCross",
                    "Cupola",
                    "Campanile",
                    "DrumOrder",
                    "DomeRail",
                    "Aisle",
                    "Altar",
                    "Portal",
                    "WestPortal",
                    "Niche",
                    "DrumLight",
                    "AtticLight",
                )
                else 55000,
            )
            a.tags = [u.Name(OWNED), u.Name(PREFIX + models[k]["hash"])]
            changed[label] = a
        if not undo:
            cx, cy, _ = data["center"]
            ang = math.radians(data["yaw"])

            def point(x, y, z):
                return u.Vector(
                    cx + 100 * (x * math.cos(ang) - y * math.sin(ang)),
                    cy + 100 * (x * math.sin(ang) + y * math.cos(ang)),
                    100 * z,
                )

            def hit(p, q):
                return u.SystemLibrary.line_trace_single(
                    world,
                    point(*p),
                    point(*q),
                    u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                    False,
                    [],
                    u.DrawDebugTrace.NONE,
                    True,
                )

            for side in range(4):
                t = math.radians(side * 90)

                def pos(x, y, z):
                    return (
                        x * math.cos(t) - y * math.sin(t),
                        x * math.sin(t) + y * math.cos(t),
                        z,
                    )

                d = 44.95 if side % 2 else 26.65
                front = 49.46 if side % 2 else 42.91
                assert hit(pos(0, d + 2, 4), pos(0, d - 1, 4)), side
                assert hit(pos(2.65, front + 2, 4), pos(2.65, front - 2, 4)), side
                assert not hit(pos(0, d + 1, 4), pos(0, front + 3, 4)), side
                assert hit(pos(0, front, 3.8), pos(0, front, 2.38)), side
            print("IC17_STEPS_OK")
        allowed = {a.get_package() for a in changed.values()}
        dirty = set(place.save.get_dirty_map_packages()) | set(
            place.save.get_dirty_content_packages()
        )
        assert not dirty - allowed, dirty - allowed
        if changed:
            place.persist(changed)
        print("IC17_SAVED", len(changed))
