"""Coordinator-only NH17 placement. Preserve PNew, and edit only its PA17 rows."""

import json
import math
import sys
from collections import defaultdict

import unreal as u
import place
from materials import asset, overrides, project, root
from handoff import groups, require, src, stamp


def component(actor):
    parts = actor.get_components_by_class(u.InstancedStaticMeshComponent)
    require(len(parts) == 1, (actor.get_actor_label(), "single ISM expected"))
    return parts[0]


def transform(p):
    t = u.Transform()
    t.translation = u.Vector(*p[:3])
    t.rotation = u.Rotator(yaw=p[3]).quaternion()
    t.scale3d = u.Vector(*p[4:])
    return t


def matches(t, p):
    rot = t.rotation.rotator()
    return (
        (t.translation - u.Vector(*p[:3])).length() < 0.1
        and (t.scale3d - u.Vector(*p[4:])).length() < 0.001
        and max(abs(rot.pitch), abs(rot.roll), abs((rot.yaw - p[3] + 180) % 360 - 180))
        < 0.02
    )


def pack(t):
    v, q, s = t.translation, t.rotation, t.scale3d
    return [v.x, v.y, v.z, q.x, q.y, q.z, q.w, s.x, s.y, s.z]


def unpack(row):
    t = u.Transform()
    t.translation = u.Vector(*row[:3])
    t.rotation = u.Quat(x=row[3], y=row[4], z=row[5], w=row[6])
    t.scale3d = u.Vector(*row[7:])
    return t


def check(actor, row):
    comp = component(actor)
    tags = set(map(str, actor.tags))
    require(
        marker in tags and prefix + stamp(row) in tags and "Nevsky_Manual" not in tags,
        "ISM ownership",
    )
    require(
        comp.static_mesh
        and comp.static_mesh.get_path_name() == row["path"]
        and comp.get_instance_count() == len(row["points"]),
        actor.get_actor_label(),
    )
    for i, p in enumerate(row["points"]):
        require(
            matches(comp.get_instance_transform(i, True), p),
            (actor.get_actor_label(), i),
        )
    require(
        actor.get_editor_property("is_spatially_loaded") == row["spatial"],
        "ISM loading flag",
    )


def pa_label(key, p):
    return f"PA17_{key}_{int(p[0] // 19200)}_{int(p[1] // 19200)}"


def catalogue(emissions):
    """Match the independent PNew ledger against the uncut pilot in original order."""
    sys.path.insert(0, str(src.parents[1] / "Petrograd/Nevsky"))
    try:
        from ledger import cut

        reference = cut()
        # The Blender and UE Python runtimes may differ by the last bits of doubles.
        require(
            reference.keys() == emissions.keys()
            and all(
                len(rows) == len(emissions[key])
                and all(
                    len(p) == 7 and math.dist(p, q) < 1e-6
                    for p, q in zip(emissions[key], rows)
                )
                for key, rows in reference.items()
            ),
            "PNew ownership differs from ledger.cut()",
        )
    finally:
        sys.path.pop(0)
    require(sum(map(len, emissions.values())) == 566, "Unexpected PNew instance count")
    pilot = json.loads((project / "Saved/Art/Fbx/layout.json").read_text())
    batches = {}
    for key, wanted in emissions.items():
        spec = pilot[key]
        require(bool(spec["collision"]) == (key == "Walk"), (key, "pilot collision"))
        path = root + "/Kits/" + spec["hash"] + "/" + spec["name"]
        mesh = asset(path)
        require(
            mesh and place.lib.get_metadata_tag(mesh, "PARecipe") == spec["hash"], path
        )
        labels = {pa_label(key, p) for p in wanted}
        # Only the affected cells are read. An identifier is the complete authored
        # transform in its source kit, never a proximity test against the building.
        by_point = defaultdict(list)
        for p in spec["placements"]:
            label = pa_label(key, p)
            if label in labels:
                row = batches.setdefault(label, dict(mesh=mesh, full=[], indices=[]))
                by_point[tuple(round(x, 5) for x in p)].append(
                    (label, len(row["full"]))
                )
                row["full"].append(p)
        for p in wanted:
            found = by_point[tuple(round(x, 5) for x in p)]
            require(len(found) == 1, (key, p, "missing or ambiguous pilot entry"))
            label, index = found[0]
            require(
                label == pa_label(key, p) and index not in batches[label]["indices"],
                label,
            )
            batches[label]["indices"].append(index)
    for row in batches.values():
        row["indices"].sort()
    return batches


def live_indices(label, comp, full):
    """The other buildings may already have omitted their own PA17 entries."""
    live = {}
    i = 0
    for pos in range(comp.get_instance_count()):
        world_tm = comp.get_instance_transform(pos, True)
        while i < len(full) and not matches(world_tm, full[i]):
            i += 1
        require(
            i < len(full),
            (label, pos, "unknown, duplicate or reordered PA17 transform"),
        )
        live[i] = comp.get_instance_transform(pos, False)
        i += 1
    return live


def shared_transition(label, actor, guid, row, was_active, undo, prior):
    comp = component(actor)
    tags = list(map(str, actor.tags))
    require(
        "PalaceArt1917" in tags
        and "Nevsky_Manual" not in tags
        and comp.static_mesh == row["mesh"]
        and actor.get_editor_property("is_spatially_loaded")
        and comp.get_editor_property("num_custom_data_floats") == 0,
        (label, "PA17 ownership, mesh or custom data"),
    )
    full, indices = row["full"], row["indices"]
    saved_row = dict(
        guid=guid,
        mesh=row["mesh"].get_path_name(),
        baseline=stamp(full),
        indices=indices,
    )
    if prior is not None:
        require(
            all(prior[k] == v for k, v in saved_row.items()),
            (label, "PA17 baseline changed"),
        )
    live = live_indices(label, comp, full)
    owned = set(indices)
    require(
        owned.intersection(live) == (set() if was_active else owned),
        (label, "partial or unrecorded PNew cut"),
    )
    if was_active or undo:
        saved_row["local"] = prior["local"]
    else:
        saved_row["local"] = [pack(live[i]) for i in indices]
    require(len(saved_row["local"]) == len(indices), (label, "restore snapshot"))
    if was_active == (not undo):
        return saved_row, None
    if undo:
        live.update((i, unpack(t)) for i, t in zip(indices, saved_row["local"]))
    else:
        for i in indices:
            del live[i]
    # Keep actual local matrices of all survivors, even when they differ slightly
    # from the pilot due to UE precision. Only the missing owned rows are inserted.
    return saved_row, (sorted(live.items()), tags)


def apply_shared(label, actor, row, transition):
    entries, tags = transition
    comp = component(actor)
    actor.modify()
    comp.modify()
    comp.clear_instances()
    if entries:
        comp.add_instances([t for _, t in entries], False, False, True)
    require(
        list(map(str, actor.tags)) == tags
        and comp.static_mesh == row["mesh"]
        and comp.get_instance_count() == len(entries),
        label,
    )
    for pos, (index, expected) in enumerate(entries):
        actual = comp.get_instance_transform(pos, False)
        # q and -q represent the same orientation.
        a, b = pack(actual), pack(expected)
        require(
            math.dist(a[:3], b[:3]) < 0.01
            and math.dist(a[7:], b[7:]) < 0.0001
            and abs(abs(sum(x * y for x, y in zip(a[3:7], b[3:7]))) - 1) < 0.00001
            and matches(comp.get_instance_transform(pos, True), row["full"][index]),
            (label, index, "PA17 verification"),
        )


def check_carrier(comp, path, finishes):
    require(
        comp.static_mesh and comp.static_mesh.get_path_name() == path,
        "Unexpected PNew mesh",
    )
    slots = list(map(str, comp.get_material_slot_names()))
    if comp.static_mesh == old:
        require(
            sorted(slots) == sorted(finishes)
            and len(comp.get_editor_property("override_materials")) <= len(slots),
            ("PNew slots", slots),
        )
        for i, slot in enumerate(slots):
            require(
                comp.get_material(i) == finishes[slot],
                ("Unexpected PNew override", slot),
            )
    else:
        require(
            path.startswith(root + "/NewHermitage/Meshes/")
            and not any(comp.get_editor_property("override_materials")),
            "Unexpected NH17 mesh or override",
        )


def find(catalog, finishes):
    require(
        not place.lv.is_in_play_in_editor()
        and not place.save.get_dirty_map_packages()
        and not place.save.get_dirty_content_packages()
        and place.lv.load_level(place.main),
        "Main level unavailable or dirty editor",
    )
    world = place.editor.get_editor_world()
    require(world.get_path_name().startswith(place.main + "."), "Unexpected world")

    def wanted(label):
        return label == target or label in catalog or label.startswith(prefix)

    desc = [d for d in place.wp.get_actor_descs() if wanted(str(d.label))]
    guids = {str(d.label): str(d.guid) for d in desc}
    require(
        len(desc) == len(guids) and set(guids) == {target, *previous, *catalog},
        "Missing, duplicate or unexpected WP descriptor",
    )
    place.wp.load_actors([d.guid for d in desc])
    loaded = [a for a in place.ed.get_all_level_actors() if wanted(a.get_actor_label())]
    rows = {a.get_actor_label(): a for a in loaded}
    require(
        len(loaded) == len(rows) and rows.keys() == guids.keys(), "WP load mismatch"
    )
    anchor = rows[target]
    tags = set(map(str, anchor.tags))
    require(
        {"NEV_ID_PNew", "NEV_HASH_" + data["original"]["sha256"][:12]} <= tags
        and "Nevsky_Manual" not in tags,
        tags,
    )
    require(anchor.get_editor_property("is_spatially_loaded"), "PNew streaming changed")
    require(
        matches(
            anchor.get_actor_transform(), [*data["original"]["xyz_cm"], 0, 1, 1, 1]
        ),
        "PNew transform changed",
    )
    require(guids[target] == saved.get("guid", guids[target]), "Anchor GUID changed")
    check_carrier(
        anchor.static_mesh_component, saved.get("shell", old.get_path_name()), finishes
    )
    for label, row in previous.items():
        check(rows[label], row)
    return world, rows, guids


def verify_passages(world, anchor):
    angle = math.radians(data["yaw"])
    c, s = math.cos(angle), math.sin(angle)
    cx, cy, cz = data["center_cm"]

    def point(x, y, z):
        return u.Vector(
            cx + 100 * (x * c - y * s), cy + 100 * (x * s + y * c), cz + 100 * z
        )

    def hit(a, b):
        return u.SystemLibrary.line_trace_single(
            world,
            point(*a),
            point(*b),
            u.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False,
            [],
            u.DrawDebugTrace.NONE,
            False,
        )

    checks = data["checks"]
    routes = checks["passages_m"]
    require(
        set(routes) == {"electric", "traverse", "canal", "west", "road", "entrance"}
        and checks["solid_rays_m"],
        "Missing NH17 collision controls",
    )
    for name, (xs, ys, zs) in routes.items():
        dx, dy = xs[1] - xs[0], ys[1] - ys[0]
        require(min(dx, dy) > 0 and zs[1] > zs[0], (name, "invalid passage"))
        # Use the same interior rays as verify.py, with the UE wall frame (+Y out).
        offset = 0.44 * min(dx, dy)
        for z in (zs[0] + 0.23, zs[0] + 1.56, zs[1] - 0.12):
            for across in (-offset, 0, offset):
                if dx > dy:
                    y = sum(ys) / 2 + across
                    a, b = (xs[0], y, z), (xs[1], y, z)
                else:
                    x = sum(xs) / 2 + across
                    a, b = (x, ys[0], z), (x, ys[1], z)
                require(hit(a, b) is None, (name, a, b, "passage blocked"))
    for a, b in checks["solid_rays_m"]:
        result = hit(a, b)
        require(
            result is not None
            and u.GameplayStatics.break_hit_result(result)[9] == anchor,
            (a, b, "missing NH17 collision or unexpected obstacle"),
        )
    print("NH17_TRACE_OK", 9 * len(routes), len(checks["solid_rays_m"]))


def apply_group(label, row, actor, previous_row):
    if not actor:
        actor = place.ed.spawn_actor_from_class(
            place.bp, u.Vector(*row["points"][0][:3]), u.Rotator(), False
        )
        require(actor, (label, "spawn failed"))
        actor.set_actor_label(label)
        actor.set_folder_path("Petrograd/PalaceArt/NewHermitage")
    actor.modify()
    actor.set_editor_property("enable_auto_lod_generation", False)
    actor.set_editor_property("is_spatially_loaded", row["spatial"])
    actor.root_component.set_mobility(u.ComponentMobility.STATIC)
    parts = component(actor)
    parts.modify()
    parts.set_mobility(u.ComponentMobility.STATIC)
    parts.clear_instances()
    if row["points"]:
        parts.set_static_mesh(meshes[row["key"]])
        parts.add_instances([transform(p) for p in row["points"]], False, True, True)
    parts.set_collision_profile_name("NoCollision")
    parts.set_cull_distances(max(0, row["cull"] - 2500), row["cull"])
    old_rev = prefix + stamp(previous_row) if previous_row else None
    tags = [t for t in actor.tags if str(t) != old_rev]
    if marker not in map(str, tags):
        tags.append(u.Name(marker))
    actor.tags = [*tags, u.Name(prefix + stamp(row))]
    require(actor.get_actor_label() == label, label)
    check(actor, row)
    return actor


def persist(changes, state, spawned):
    packages = {a.get_package() for a in changes.values()}
    require(
        len(packages) == len(changes)
        and all(
            "/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout/"
            in p.get_path_name()
            for p in packages
        ),
        "Outside scope",
    )
    dirty = set(place.save.get_dirty_map_packages())
    extra = dirty - packages
    require(
        not place.save.get_dirty_content_packages()
        and len(extra) <= int(spawned)
        and all(
            "/__ExternalObjects__/Maps/Petrograd/Main/Petrograd_Blockout/"
            in p.get_path_name()
            for p in extra
        ),
        "External package changed",
    )
    if not changes:
        require(state == saved, "No package changes but inconsistent NH17 state")
        return
    # Crash recovery journal. Commit the new state only after UE confirms all packages.
    payload = json.dumps(dict(state, checksum=stamp(state)), sort_keys=True)
    (history / f"plan-{stamp(state)}.json").write_text(payload)
    require(
        place.save.save_packages(list(packages | extra), True), "Package save failed"
    )
    require(
        not place.save.get_dirty_map_packages()
        and not place.save.get_dirty_content_packages(),
        "Unsaved external actors",
    )
    pending = record.with_suffix(".tmp")
    pending.write_text(payload)
    pending.replace(record)


def apply():
    require(place.bp, "BP_NevskyInstances missing")
    table = overrides["PNew"]
    require(
        table == dict(Lime="Museum", Trim="Limestone", Reveal="Glass", Zinc="Roof"),
        ("PA17 material contract changed", table),
    )
    finishes = {k: asset(root + "/Finishes/MI_PA_" + v) for k, v in table.items()}
    require(all(finishes.values()), "Missing PNew finishes")
    material_paths = {k: v.get_path_name() for k, v in finishes.items()}
    require(
        material_paths == saved.get("materials", material_paths),
        "PA17 materials changed",
    )
    catalog = catalogue(data["shared_PA17_instances"])
    require(
        not saved or saved["shared"].keys() == catalog.keys(),
        "PNew pilot groups changed",
    )
    world, rows, guids = find(catalog, finishes)
    anchor = rows[target]
    carrier = anchor.static_mesh_component
    was_active = saved.get("active", False)
    require(was_active == (carrier.static_mesh != old), "PNew state and shell disagree")
    want = old if undo else meshes["Shell"]
    planned, shared, pending = {}, {}, {}
    for label, item in catalog.items():
        snap, transition = shared_transition(
            label,
            rows[label],
            guids[label],
            item,
            was_active,
            undo,
            saved.get("shared", {}).get(label),
        )
        shared[label] = snap
        if transition is not None:
            pending[label] = transition
    desired = {} if undo else groups(data)
    for label in sorted(previous.keys() | desired.keys()):
        if label in desired:
            row = desired[label]
            spec = data["models"][row["key"]]
            planned[label] = dict(
                **row,
                path=meshes[row["key"]].get_path_name(),
                spatial=not spec["pinned"],
                cull=100 * spec["cull_m"],
            )
        else:
            # Empty only our own ISM, retaining the WP actor GUID for the next install.
            planned[label] = dict(previous[label], points=[])
    state = dict(
        owner=marker,
        active=not undo,
        guid=guids[target],
        shell=want.get_path_name(),
        materials=material_paths,
        shared=shared,
        groups=planned,
    )
    require(
        not place.save.get_dirty_map_packages()
        and not place.save.get_dirty_content_packages(),
        "Dirty editor after load",
    )
    print(
        "NH17_PREFLIGHT",
        mode,
        len(planned),
        len(pending),
        sum(len(catalog[k]["indices"]) for k in pending),
    )
    changes = {}
    with u.ScopedEditorTransaction("NH17 NewHermitage exterior"):
        if carrier.static_mesh != want:
            anchor.modify()
            carrier.modify()
            carrier.set_editor_property("override_materials", [])
            carrier.set_static_mesh(want)
            if undo:
                for i, slot in enumerate(carrier.get_material_slot_names()):
                    carrier.set_material(i, finishes[str(slot)])
            check_carrier(carrier, want.get_path_name(), finishes)
            changes[target] = anchor
        for label, transition in pending.items():
            apply_shared(label, rows[label], catalog[label], transition)
            changes[label] = rows[label]
        for label, row in planned.items():
            if row != previous.get(label):
                changes[label] = apply_group(
                    label, row, rows.get(label), previous.get(label)
                )
        if not undo:
            verify_passages(world, anchor)
        persist(changes, state, bool(set(planned) - rows.keys()))
    print("NH17_PLACED", mode, len(changes), guids[target])


if not all(k in globals() for k in ("data", "mode", "old", "meshes", "history")):
    raise RuntimeError("Run the coordinator launcher")
data, mode, old, meshes, history = (
    globals()[k] for k in ("data", "mode", "old", "meshes", "history")
)
target = "NEV_PNew"
prefix = "NH17_"
marker = "NewHermitage1917"
record = history / "state.json"
undo = mode == "restore"
require(
    mode in ("place", "restore") and (not undo or record.is_file()),
    "Missing NH17 rollback state or invalid mode",
)
saved = {}
if record.is_file():
    saved = json.loads(record.read_text())
    checksum = saved.pop("checksum")
    require(
        saved.get("owner") == marker and checksum == stamp(saved), "Damaged NH17 state"
    )
previous = saved.get("groups", {})
apply()
