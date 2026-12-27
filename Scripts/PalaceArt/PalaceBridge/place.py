"""Shared PB17 placement in world space. This module never saves a level."""

import unreal as u
from bridge import *

lib = u.EditorAssetLibrary
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
es = u.get_editor_subsystem(u.UnrealEditorSubsystem)
folder = "Petrograd/PB17"


def load(path):
    ob = lib.load_asset(path)
    assert ob, path
    return ob


def spawn(cls, name, pos, yaw=0, pitch=0, group=folder):
    a = ed.spawn_actor_from_class(cls, u.Vector(*pos), u.Rotator(yaw=yaw, pitch=pitch), False)
    assert a, name
    a.set_actor_label(name)
    a.set_folder_path(group)
    return a


def ids(k, i):
    return "PB17_" + k + "_" + str(i + 1).zfill(2)


def actors(rows):
    for k, item in rows.items():
        for i, p in enumerate(item["places"]):
            if len(item["places"]) > 4 and i:
                continue
            yield k, item, i, p, ids(k, i)


def build_bridge(data):
    instance = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
    wing = lib.load_blueprint_class(BASE + "/BP_PB17_Leaf")
    assert instance and wing
    result = []
    for k, item, i, p, label in actors(data["models"]):
        mesh = load(item["path"])
        assert lib.get_metadata_tag(mesh, "PB17") == item["hash"]
        multi = len(item["places"]) > 4
        cls = instance if multi else (wing if k == "Leaf" else u.StaticMeshActor)
        a = spawn(cls, label, p[:3], 0 if multi else p[3], 0 if multi else p[4])
        c = a.get_component_by_class(u.InstancedStaticMeshComponent) if multi else a.static_mesh_component
        movable = k == "Leaf"
        mob = u.ComponentMobility.MOVABLE if movable else u.ComponentMobility.STATIC
        a.root_component.set_mobility(mob)
        c.set_mobility(mob)
        c.set_static_mesh(mesh)
        c.set_collision_profile_name(
            "BlockAllDynamic" if movable else ("BlockAll" if item["collision"] else "NoCollision")
        )
        if multi:
            tm = []
            for x, y, z0, yaw, pitch, scale in item["places"]:
                t = u.Transform()
                t.translation = u.Vector(x, y, z0)
                t.rotation = u.Rotator(yaw=yaw, pitch=pitch).quaternion()
                t.scale3d = u.Vector(scale, 1, 1)
                tm.append(t)
            c.add_instances(tm, False, True, True)
            assert c.get_instance_count() == len(tm)
        elif p[5] != 1:
            a.set_actor_scale3d(u.Vector(p[5], 1, 1))
        a.set_editor_property("enable_auto_lod_generation", False)
        if es.get_editor_world().get_path_name().startswith(MAIN + "."):
            a.set_editor_property("is_spatially_loaded", False)
        tags = ["PB17", "PB17_" + item["hash"]]
        if k.endswith(("Walk", "Deck")) or movable:
            tags.append("NEV_ID_FExtVBridgePalace_" + label)
        if movable:
            tags.append(("PB17_SouthLeaf", "PB17_NorthLeaf")[i])
        a.tags = [u.Name(v) for v in tags]
        result.append(a)
    return result


def rows_by_name():
    owned = [a for a in ed.get_all_level_actors() if "PB17" in set(map(str, a.tags))]
    by_name = {a.get_actor_label(): a for a in owned}
    assert len(by_name) == len(owned)
    return by_name


def verify(data):
    rows = rows_by_name()
    expected = {l for *_, l in actors(data["models"])}
    assert set(rows) == expected, set(rows) ^ expected
    for k, item, i, p, name in actors(data["models"]):
        a = rows[name]
        many = len(item["places"]) > 4
        c = a.get_component_by_class(u.InstancedStaticMeshComponent) if many else a.static_mesh_component
        assert item["path"] == c.static_mesh.get_path_name().split(".")[0], name
        assert "PB17_" + item["hash"] in map(str, a.tags)
        assert not a.get_editor_property("enable_auto_lod_generation")
        if es.get_editor_world().get_path_name().startswith(MAIN + "."):
            assert not a.get_editor_property("is_spatially_loaded")
        if many:
            assert c.get_instance_count() == len(item["places"]), name
        for index, (x, y, h, yaw, pitch, scale) in enumerate(item["places"] if many else [p]):
            tm = c.get_instance_transform(index, True) if many else a.get_actor_transform()
            assert (tm.translation - u.Vector(x, y, h)).length() < 0.24, name
            assert (tm.scale3d - u.Vector(scale, 1, 1)).length() < 0.005, name
            target = u.Rotator(yaw=yaw, pitch=pitch).quaternion()
            q = tm.rotation
            assert abs(q.x * target.x + q.y * target.y + q.z * target.z + q.w * target.w) > 0.99999, name
        if k == "Leaf":
            assert c.get_editor_property("mobility") == u.ComponentMobility.MOVABLE, name
        assert (a.get_actor_location() - u.Vector(*p[:3])).length() < 0.2, name
        if item["collision"]:
            assert (
                c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN)
                == u.CollisionResponseType.ECR_BLOCK
            ), name
    return rows
