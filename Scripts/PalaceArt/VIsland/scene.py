"""Shared component setup for the study and the coordinator's controlled substitutions."""

import math
from collections import defaultdict
import unreal as u
from site_data import level, keys, cm, v
from materials import asset, lib

ed = u.get_editor_subsystem(u.EditorActorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
bp = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
own = "VI17_191712"


def groups(data):
    groups = defaultdict(list)
    for k, m in data["models"].items():
        if k not in keys:
            for i in m["instances"]:
                groups[(k, i["owner"])].append(i["transform"])
    return groups


def transform(p):
    t = u.Transform()
    t.translation = u.Vector(*p[:3])
    t.rotation = u.Rotator(yaw=p[3]).quaternion()
    t.scale3d = u.Vector(*p[4:])
    return t


def matches(t, p):
    a = t.rotation.rotator()
    return (
        (t.translation - u.Vector(*p[:3])).length() < 0.24
        and (t.scale3d - u.Vector(*p[4:])).length() < 0.002
        and abs((a.yaw - p[3] + 180) % 360 - 180) < 0.15
        and abs(a.pitch) < 0.15
        and abs(a.roll) < 0.15
    )


def spawn(cls, label, p, rot=None):
    a = ed.spawn_actor_from_class(cls, u.Vector(*p[:3]), rot or u.Rotator(), False)
    assert a, label
    a.set_actor_label(label)
    a.tags = [u.Name(own)]
    a.set_folder_path(
        "VI17/" + ("Context" if label.startswith("REF_") else "Buildings")
    )
    return a


def label(k, owner):
    return "VI17_" + owner + "_" + k


def group_actor(data, k, owner, pts, mesh):
    a = spawn(bp, label(k, owner), pts[0])
    a.set_editor_property("enable_auto_lod_generation", False)
    a.root_component.set_mobility(u.ComponentMobility.STATIC)
    c = a.get_component_by_class(u.InstancedStaticMeshComponent)
    assert c and c.set_static_mesh(mesh)
    c.set_mobility(u.ComponentMobility.STATIC)
    c.set_collision_profile_name(
        "BlockAll" if data["models"][k]["collision"] else "NoCollision"
    )
    c.add_instances([transform(p) for p in pts], False, True, True)
    c.set_cull_distances(0, 48000 if k == "Chimney" else 0)
    a.tags = [u.Name(own), u.Name("VI17_" + data["models"][k]["hash"])]
    check_group(a, pts, mesh)
    return a


def check_group(a, pts, mesh):
    c = a.get_component_by_class(u.InstancedStaticMeshComponent)
    assert c and own in map(str, a.tags) and c.static_mesh == mesh
    assert len(pts) == c.get_instance_count() and all(
        matches(c.get_instance_transform(i, True), p) for i, p in enumerate(pts)
    ), a.get_actor_label()


def static(name, p, mesh, collision):
    a = spawn(u.StaticMeshActor, name, p)
    c = a.static_mesh_component
    c.set_mobility(u.ComponentMobility.STATIC)
    assert c.set_static_mesh(mesh)
    c.set_collision_profile_name("BlockAll" if collision else "NoCollision")
    return c


def preview(data, meshes):
    for id, m in data["preview_only"].items():
        mesh = asset(m["path"])
        assert mesh, m["path"]
        c = static("REF_" + id, m["location"], mesh, id != "FStreetExtVWater")
        table = dict(
            Street="Cobbles",
            Trim="Quay",
            Lime="Granite",
            Zinc="Quay",
            Paving="Sets",
            Earth="Earth",
            Water="River",
        )
        if id == "FExtVBridgePalace":
            table.update(Lime="Painted", Zinc="Rails", Paving="Deck")
        elif id.startswith("FExtV"):
            table.update(Lime="OldLime", Trim="Limestone", Zinc="Roof", Reveal="Glass")
        for i, slot in enumerate(c.get_material_slot_names()):
            m = asset("/Game/Environment/PalaceArt/Finishes/MI_PA_" + table[str(slot)])
            assert m
            c.set_material(i, m)
    for k in keys:
        static("VI17_" + k, data["legacy"]["FExtV" + k]["location"], meshes[k], True)
    for (k, owner), pts in groups(data).items():
        group_actor(data, k, owner, pts, meshes[k])
    p = cm((-335, 557), 1.18)
    spawn(u.PlayerStart, "REF_Start", p, u.Rotator(yaw=-35))
    sun = spawn(
        u.DirectionalLight, "REF_Sun", [0, 0, 5000], u.Rotator(pitch=-16, yaw=-31)
    )
    c = sun.get_component_by_class(u.DirectionalLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_intensity(6.7)
    c.set_light_color(u.LinearColor(1, 0.861, 0.71, 1))
    c.set_editor_property("atmosphere_sun_light", True)
    c.set_editor_property("light_source_angle", 2.5)
    spawn(u.SkyAtmosphere, "REF_Sky", [0, 0, 0])
    skylight = spawn(u.SkyLight, "REF_Ambient", [0, 0, 1000])
    c = skylight.get_component_by_class(u.SkyLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_editor_property("real_time_capture", True)
    c.set_intensity(1.2)
    haze = spawn(u.ExponentialHeightFog, "REF_Haze", [0, 0, 0])
    fog = haze.get_component_by_class(u.ExponentialHeightFogComponent)
    fog.set_fog_density(0.009)
    fog.set_start_distance(2800.0)


def verify_map(data, meshes):
    assert editor.get_editor_world().get_path_name().startswith(level + ".")
    actors = [a for a in ed.get_all_level_actors() if own in map(str, a.tags)]
    rows = {a.get_actor_label(): a for a in actors}
    assert (
        len(rows)
        == len(actors)
        == len(data["preview_only"]) + len(keys) + len(groups(data)) + 5
    )
    for id, m in data["preview_only"].items():
        a = rows["REF_" + id]
        assert a.static_mesh_component.static_mesh == asset(m["path"]) and matches(
            a.get_actor_transform(), m["location"] + [0, 1, 1, 1]
        ), id
    for k in keys:
        a = rows["VI17_" + k]
        assert a.static_mesh_component.static_mesh == meshes[k] and matches(
            a.get_actor_transform(), data["models"][k]["instances"][0]["transform"]
        ), k
    for (k, owner), pts in groups(data).items():
        check_group(rows[label(k, owner)], pts, meshes[k])
    print("VI17_ACTORS", len(actors), len(groups(data)))


def validate(data):
    world = editor.get_editor_world()
    opts = [u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, False]

    def trace(p, q):
        return u.SystemLibrary.line_trace_single(
            world, u.Vector(*p), u.Vector(*q), *opts
        )

    result = dict(
        blocked=[],
        unsupported=[],
        missed=[],
        probes=0,
        segments=0,
        metres=0,
        stair_treads=0,
    )

    def walk(p, q):
        a, b = p[:2], q[:2]
        length = math.dist(a, b)
        n = math.ceil(length / 50)
        for i in range(n + 1):
            for off in (-85, 0, 85):
                x = a[0] + (b[0] - a[0]) * i / n - off * (b[1] - a[1]) / length
                y = a[1] + (b[1] - a[1]) * i / n + off * (b[0] - a[0]) / length
                if not trace((x, y, 42), (x, y, -35)):
                    result["unsupported"].append([x, y])
                result["probes"] += 1
        hit = u.SystemLibrary.capsule_trace_single(
            world, u.Vector(*a, 115), u.Vector(*b, 115), 42, 90, *opts
        )
        if hit:
            result["blocked"].append([a, b, hit.export_text()])
        result["metres"] += length / 100
        result["segments"] += 1

    join = data["joints"]["Palace"]
    p, q = join["ends_cm"]
    walk([(a + b) / 2 for a, b in zip(p, q)], q)
    walk(q, join["FPadExtVN2_2"])
    for road, end in [(1, 10), (3, 10)]:
        line = list(map(cm, v.ROADS[road][1][:end]))
        for p, q in zip(line, line[1:]):
            walk(p, q)
    # Check all stair flights and the four open galleries, including each corner column.
    center = cm(v.centre("Exchange"))
    a, b = v.rings("FExtVExchange")[0][4:6]
    for j in range(4):
        t = math.atan2(b[0] - a[0], b[1] - a[1]) + j * math.pi / 2

        def pos(x, y, z):
            return [
                center[0] + 100 * (math.cos(t) * x - math.sin(t) * y),
                center[1] + 100 * (math.sin(t) * x + math.cos(t) * y),
                z * 100,
            ]

        d = 47.9 if j % 2 else 35.63
        for i in range(22):
            y = d + 0.306 * (i + 0.5)
            z = 3.92 * (22 - i) / 22
            if not trace(pos(0, y, z + 0.065), pos(0, y, z - 0.065)):
                result["missed"].append(["tread", j, i])
            result["stair_treads"] += 1
        a1, b1 = (32.61, 44.92) if j % 2 else (44.92, 32.61)
        if not trace(pos(a1, b1 + 2, 5), pos(a1, b1 - 2, 5)):
            result["missed"].append(["column", j])
        y = b1 - 3.42
        if trace(pos(-a1 + 4, y, 5), pos(a1 - 4, y, 5)):
            result["blocked"].append(["gallery", j])
    for key in ["RostralNorth", "RostralSouth"]:
        if not trace(cm(v.centre(key), 6.8), cm(v.centre(key), 4)):
            result["missed"].append(key)
    print("VI17_COLLISION", str(result)[:700])
    return result


def append_groups(data, meshes):
    # Only add genuinely new ISM modules in the owned study. Abort on moved/edited content.
    assert editor.get_editor_world().get_path_name().startswith(level + ".")
    actors = ed.get_all_level_actors()
    rows = {a.get_actor_label(): a for a in actors}
    new = []
    for (k, owner), pts in groups(data).items():
        a = rows.get(label(k, owner))
        if a:
            check_group(a, pts, meshes[k])
        else:
            new.append((k, owner, pts))
    for k, owner, pts in new:
        group_actor(data, k, owner, pts, meshes[k])
    return len(new)
