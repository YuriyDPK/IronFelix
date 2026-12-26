"""Private editor stage. Preserve the pinned NEV actor and every shared PA17 component."""

import math
import json
import unreal as u
import place
from handoff import stamp, require, groups

if not all(k in globals() for k in ("data", "mode", "old", "meshes", "history")):
    raise RuntimeError("Run the coordinator launcher")
data, mode, old, meshes, history = (
    globals()[k] for k in ("data", "mode", "old", "meshes", "history")
)
target = "NEV_PAdmiralty"
prefix = "AD17_"
marker = "Admiralty1917"
record = history / "state.json"
undo = mode == "restore"
saved = json.loads(record.read_text()) if record.is_file() else {}
desired = {} if undo else groups(data)
previous = saved.get("groups", {})


def component(actor):
    return actor.get_component_by_class(u.InstancedStaticMeshComponent)


def transform(p):
    t = u.Transform()
    t.translation = u.Vector(*p[:3])
    t.rotation = u.Rotator(yaw=p[3]).quaternion()
    t.scale3d = u.Vector(*p[4:])
    return t


def check(actor, row):
    comp = component(actor)
    require(
        marker in map(str, actor.tags) and prefix + stamp(row) in map(str, actor.tags),
        "ISM ownership",
    )
    require(
        comp.static_mesh.get_path_name() == row["path"]
        and comp.get_instance_count() == len(row["points"]),
        actor.get_actor_label(),
    )
    for i, p in enumerate(row["points"]):
        t = comp.get_instance_transform(i, True)
        want = transform(p)
        require(
            (t.translation - want.translation).length() < 0.24
            and (t.scale3d - want.scale3d).length() < 0.015,
            (actor.get_actor_label(), i),
        )
        require(
            abs((t.rotation.rotator().yaw - p[3] + 180) % 360 - 180) < 0.15,
            (actor.get_actor_label(), i, "yaw"),
        )
    require(
        actor.get_editor_property("is_spatially_loaded") == row["spatial"],
        "ISM loading flag",
    )


def find():
    require(
        not place.lv.is_in_play_in_editor() and place.lv.load_level(place.main),
        "Main level unavailable",
    )
    world = place.editor.get_editor_world()
    require(world.get_path_name().startswith(place.main + "."), "Unexpected world")
    desc = [
        d
        for d in place.wp.get_actor_descs()
        if str(d.label) == target or str(d.label).startswith(prefix)
    ]
    place.wp.load_actors([d.guid for d in desc])
    labels = {str(d.label) for d in desc}
    loaded = [
        a for a in place.ed.get_all_level_actors() if a.get_actor_label() in labels
    ]
    rows = {a.get_actor_label(): a for a in loaded}
    require(
        len(desc) == len(rows) == len(loaded) and set(rows) == {target, *previous},
        "Descriptor or revision mismatch",
    )
    anchor = rows[target]
    tags = set(map(str, anchor.tags))
    require(
        {"NEV_ID_PAdmiralty", "NEV_HASH_" + data["original"]["sha256"][:12]} <= tags
        and "Nevsky_Manual" not in tags,
        tags,
    )
    require(not anchor.get_editor_property("is_spatially_loaded"), "Lost skyline pin")
    loc = anchor.get_actor_location()
    rot = anchor.get_actor_rotation()
    require(
        (loc - u.Vector(*data["original"]["xyz_cm"])).length() < 0.1
        and max(abs(rot.yaw), abs(rot.pitch), abs(rot.roll)) < 0.001,
        "Anchor moved",
    )
    require(
        (anchor.get_actor_scale3d() - u.Vector(1, 1, 1)).length() < 0.001,
        "Anchor scaled",
    )
    guid = str(next(d.guid for d in desc if str(d.label) == target))
    require(guid == saved.get("guid", guid), "Anchor GUID changed")
    comp = anchor.static_mesh_component
    require(
        comp.static_mesh.get_path_name() == saved.get("shell", old.get_path_name()),
        "Unexpected live mesh",
    )
    require(
        not any(comp.get_editor_property("override_materials")),
        "Custom NEV materials, review before placement",
    )
    for label, row in previous.items():
        check(rows[label], row)
    require(
        not place.save.get_dirty_map_packages()
        and not place.save.get_dirty_content_packages(),
        "Dirty editor after load",
    )
    return world, rows, guid


def verify_passages(world):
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

    for name, (xs, ys, zs) in data["checks"]["passages_m"].items():
        for z in (0.54, 1.9):
            if name == "west":
                y = sum(ys) / 2
                a, b = (xs[0], y, z), (xs[1], y, z)
            else:
                x = sum(xs) / 2
                a, b = (x, ys[0], z), (x, ys[1], z)
            require(hit(a, b) is None, (name, "passage blocked"))
    for x in (-82, -8, 8, 82):
        require(hit((x, 18, 1.5), (x, 2, 1.5)), (x, "missing carrier collision"))


world, rows, guid = find()
anchor = rows[target]
carrier = anchor.static_mesh_component
want = old if undo else meshes["Shell"]
require(place.bp, "BP_NevskyInstances missing")
planned = {}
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
        planned[label] = dict(previous[label], points=[])
state = dict(guid=guid, shell=want.get_path_name(), groups=planned)
changes = {}
with u.ScopedEditorTransaction("AD17 Admiralty exterior"):
    if carrier.static_mesh != want:
        anchor.modify()
        carrier.modify()
        carrier.set_static_mesh(want)
        require(
            carrier.static_mesh == want
            and not any(carrier.get_editor_property("override_materials")),
            "Shell assignment",
        )
        changes[target] = anchor
    for label, row in planned.items():
        if row == previous.get(label):
            continue
        actor = rows.get(label)
        if not actor:
            actor = place.ed.spawn_actor_from_class(
                place.bp, u.Vector(*row["points"][0][:3]), u.Rotator(), False
            )
            actor.set_actor_label(label)
            actor.set_folder_path("Petrograd/PalaceArt/Admiralty")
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
            parts.add_instances(
                [transform(p) for p in row["points"]], False, True, True
            )
        parts.set_collision_profile_name("NoCollision")
        parts.set_cull_distances(max(0, row["cull"] - 2500), row["cull"])
        actor.tags = [u.Name(marker), u.Name(prefix + stamp(row))]
        check(actor, row)
        changes[label] = actor
    if not undo:
        verify_passages(world)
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
        and len(extra) <= 1
        and all(
            "/__ExternalObjects__/Maps/Petrograd/Main/Petrograd_Blockout/"
            in p.get_path_name()
            for p in extra
        ),
        "External package changed",
    )
    if packages:
        # Keep the transition record even if the editor stops before saving all actors.
        (history / f"plan-{stamp(state)}.json").write_text(json.dumps(state))
        require(
            place.save.save_packages(list(packages | extra), True),
            "Package save failed",
        )
        require(not place.save.get_dirty_map_packages(), "Unsaved external actors")
        pending = record.with_suffix(".tmp")
        pending.write_text(json.dumps(state))
        pending.replace(record)
print("AD17_PLACED", mode, len(changes), guid)
