"""Shared PF17 placement in world space. This module never saves a level."""

import unreal as u
from pf_common import *

lib = u.EditorAssetLibrary
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
es = u.get_editor_subsystem(u.UnrealEditorSubsystem)
folder = "Petrograd/PF17"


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
    return "PF17_" + k + "_" + str(i + 1).zfill(2)


def actors(rows):
    for k, item in rows.items():
        for i, p in enumerate(item["places"]):
            if len(item["places"]) > 1 and not k.startswith("A_") and i:
                continue
            yield k, item, i, p, ids(k, i)


def build_ensemble(data):
    assert es.get_editor_world().get_path_name().split(".")[0] in LEVELS.values()
    if rows_by_name():
        return list(verify(data).values())
    instance = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
    assert instance
    result = []
    for k, item, i, p, label in actors(data["models"]):
        mesh = load(item["path"])
        assert lib.get_metadata_tag(mesh, "PF17") == item["hash"]
        multi = len(item["places"]) > 1 and not k.startswith("A_")
        cls = instance if multi else u.StaticMeshActor
        a = spawn(cls, label, p[:3], 0 if multi else p[3], 0 if multi else p[4])
        c = a.get_component_by_class(u.InstancedStaticMeshComponent) if multi else a.static_mesh_component
        mob = u.ComponentMobility.MOVABLE if k.startswith("A_") else u.ComponentMobility.STATIC
        a.root_component.set_mobility(mob)
        c.set_mobility(mob)
        c.set_static_mesh(mesh)
        if k.startswith("Far_"):
            a.set_is_temporarily_hidden_in_editor(True)
        # Horizontal ground and snow tracks receive shadows. There is no visible
        # underside or occupied volume below either of these two sheets.
        if k in ("Snow", "Drive", "Smoke", "Steam", "I_Sparks", "I_Belt", "Track","I_Tools","I_Pendant","D_Pendant"):
            c.set_cast_shadow(False)
        c.set_collision_profile_name("BlockAll" if item["collision"] else "NoCollision")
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
            if k in ("Drift", "I_Tools", "I_Sparks","I_Pendant","I_Stock","I_Belt","I_Ladle","Cask"):
                c.set_cull_distances(9100, 14900)
            elif k.startswith("D_"):
                c.set_cull_distances(6000,9600)
            elif k in ("Track","StockIron","Cart","Crate","Coal"):
                c.set_cull_distances(32000,49000)
        elif p[5] != 1:
            a.set_actor_scale3d(u.Vector(p[5], 1, 1))
        a.set_editor_property(
            "enable_auto_lod_generation",
            k not in ("Snow", "Drive", "Smoke", "Drift", "Steam", "I_Sparks") and not k.startswith("A_"),
        )
        tags = ["PF17", "PF17_" + item["hash"]]
        tags.append("PF17_" + k)
        a.tags = [u.Name(v) for v in tags]
        result.append(a)
    return result


def rows_by_name():
    owned = [a for a in ed.get_all_level_actors() if "PF17" in set(map(str, a.tags))]
    by_name = {a.get_actor_label(): a for a in owned}
    assert len(by_name) == len(owned)
    return by_name


def verify(data):
    rows = rows_by_name()
    expected = {l for *_, l in actors(data["models"])}
    assert set(rows) == expected, set(rows) ^ expected
    for k, item, i, p, name in actors(data["models"]):
        a = rows[name]
        many = len(item["places"]) > 1 and not k.startswith("A_")
        c = a.get_component_by_class(u.InstancedStaticMeshComponent) if many else a.static_mesh_component
        assert item["path"] == c.static_mesh.get_path_name().split(".")[0], name
        assert "PF17_" + item["hash"] in map(str, a.tags)
        assert a.get_editor_property("enable_auto_lod_generation") == (
            k not in ("Snow", "Drive", "Smoke", "Drift", "Steam", "I_Sparks") and not k.startswith("A_")
        )
        if many:
            assert c.get_instance_count() == len(item["places"]), name
        for index, (x, y, h, yaw, pitch, scale) in enumerate(item["places"] if many else [p]):
            tm = c.get_instance_transform(index, True) if many else a.get_actor_transform()
            assert (tm.translation - u.Vector(x, y, h)).length() < 0.24, name
            assert (tm.scale3d - u.Vector(scale, 1, 1)).length() < 0.005, name
            target = u.Rotator(yaw=yaw, pitch=pitch).quaternion()
            q = tm.rotation
            assert abs(q.x * target.x + q.y * target.y + q.z * target.z + q.w * target.w) > 0.99999, name
        assert (a.get_actor_location() - u.Vector(*p[:3])).length() < 0.2, name
        if item["collision"]:
            assert (
                c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN)
                == u.CollisionResponseType.ECR_BLOCK
            ), name
    return rows
