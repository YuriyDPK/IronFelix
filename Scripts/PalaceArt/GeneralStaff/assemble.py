"""Coordinator-only WP placement. Preserve stable actor GUIDs and other PA17 cuts."""

from collections import defaultdict
import math
import unreal as u
import place
from materials import asset, root, overrides

PREFIX = "GS17_"
OWNED = "GeneralStaff1917"
SHELL = {
    "PStaffWest": "ShellWest",
    "PStaffEast": "ShellEast",
    "PStaffReturn": "ShellReturn",
    "PArch": "ShellArch",
}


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


def desired(full, indices, current, restore):
    # Existing order must be a subsequence of the original. Never reconstruct
    # another building's omitted entries when installing or rolling back GS17.
    present = set()
    i = 0
    for t in current:
        while i < len(full) and not matches(t, full[i]):
            i += 1
        assert i < len(full), "PA17 transform or order changed"
        present.add(i)
        i += 1
    owned = set(indices)
    assert not (owned & present) or owned <= present, "partial GS17 edit"
    target = (present | owned) if restore else (present - owned)
    return [full[i] for i in sorted(target)], present != target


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
            label = f"GS17_Rossi_{k}_{math.floor(p[0]/8000)}_{math.floor(p[1]/8000)}"
            groups[label].append(p)
            kinds[label] = k
    targets = {"NEV_" + k for k in SHELL}
    cuts = data["legacy"]["indices"]
    assert place.lv.load_level(place.main)
    world = place.editor.get_editor_world()
    assert (
        world.get_path_name().startswith(place.main + ".")
        and not place.lv.is_in_play_in_editor()
    )
    wanted = targets | set(cuts)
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
    pending = {}
    baseline = place.make_batches()
    for label, idx in cuts.items():
        a = rows[label]
        c = component(a)
        key, m, col, full = baseline[label]
        assert not col and "PalaceArt1917" in map(str, a.tags) and c.static_mesh == m
        pts, changed = desired(
            full,
            idx,
            [c.get_instance_transform(i, True) for i in range(c.get_instance_count())],
            undo,
        )
        if changed:
            pending[label] = (m, pts)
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
            for i, slot in enumerate(c.get_material_slot_names()):
                assert c.get_material(i) == asset(
                    root + "/Finishes/MI_PA_" + overrides[k][str(slot)]
                ), k
        else:
            assert OWNED in tags and c.static_mesh.get_path_name().startswith(
                root + "/GeneralStaff/Meshes/"
            )
            assert all(
                c.get_material(i) == c.static_mesh.get_material(i)
                for i in range(len(c.get_material_slot_names()))
            )
        before[k] = old
    for label in set(rows) & set(groups):
        assert OWNED in map(str, rows[label].tags) and component(rows[label])
    assert (
        not place.save.get_dirty_map_packages()
        and not place.save.get_dirty_content_packages()
    )
    print("GS17_PREFLIGHT", len(groups), len(pending), len(desc))
    if mode == "check":
        return
    changed = {}
    with u.ScopedEditorTransaction("GS17 General Staff exterior"):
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
            if undo:
                for i, slot in enumerate(c.get_material_slot_names()):
                    c.set_material(
                        i, asset(root + "/Finishes/MI_PA_" + overrides[k][str(slot)])
                    )
            a.tags = [t for t in a.tags if str(t) != OWNED] + (
                [] if undo else [u.Name(OWNED)]
            )
            changed[a.get_actor_label()] = a
        for label, (m, pts) in pending.items():
            update(rows[label], m, pts)
            changed[label] = rows[label]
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
                a.set_folder_path("Petrograd/PalaceArt")
            a.modify()
            a.set_editor_property("enable_auto_lod_generation", False)
            a.set_editor_property(
                "is_spatially_loaded",
                k
                not in (
                    "Chariot",
                    "Standard",
                    "Corinthian",
                    "GeniusR",
                    "GeniusL",
                    "SentinelL",
                    "SentinelR",
                    "Bay",
                    "ArcBay",
                    "Gateway",
                ),
            )
            a.root_component.set_mobility(u.ComponentMobility.STATIC)
            c = update(a, meshes[k], pts)
            c.set_mobility(u.ComponentMobility.STATIC)
            c.set_collision_profile_name("NoCollision")
            c.set_cull_distances(0, 0)
            a.tags = [u.Name(OWNED), u.Name(PREFIX + models[k]["hash"])]
            changed[label] = a
        if not undo:
            cx, cy, _ = data["center"]
            ang = math.radians(data["yaw"])

            def point(x, y, z):
                return u.Vector(
                    cx + 100 * (x * math.cos(ang) + y * math.sin(ang)),
                    cy + 100 * (x * math.sin(ang) - y * math.cos(ang)),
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
                    False,
                )

            path = [(0, -5), (-0.32, 10), (-1, 32), (-1.1, 41), (1.2, 50), (7.7, 59)]
            for (x, y), (xx, yy) in zip(path, path[1:]):
                for z in (0.54, 2.1):
                    for dx in (-1.1, 0, 1.1):
                        assert not hit((x + dx, y, z), (xx + dx, yy, z)), (x, y, z, dx)
            for x in (-12, -9, 9, 12):
                assert hit((x, -6, 1.2), (x, 3, 1.2)), x
            print("GS17_PASSAGE_OK")
        allowed = {a.get_package() for a in changed.values()}
        dirty = set(place.save.get_dirty_map_packages()) | set(
            place.save.get_dirty_content_packages()
        )
        assert not dirty - allowed, dirty - allowed
        if changed:
            place.persist(changed)
        print("GS17_SAVED", len(changed))
