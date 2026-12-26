"""Wire the Street clips and repair eight misplaced instances in the live WP actor."""

import json, runpy
import unreal as u
import place

motion = runpy.run_path(str(project / "Scripts/retime_locomotion.py"))
path = motion["FOLDER"]
space = u.load_asset(path + "/BS_Dzerzhinsky_Locomotion")
bp = u.load_asset(path + "/ABP_Dzerzhinsky_Locomotion")
assert space and bp
motion["set_samples"](space, None, None, True)
u.SystemLibrary.execute_console_command(None, "IronFelix.BakeLocomotion")
assert bp.get_editor_property("status") != u.BlueprintStatus.BS_ERROR
assert u.get_editor_subsystem(u.EditorAssetSubsystem).save_loaded_assets([space, bp], False)
u.AssetRegistryHelpers.get_asset_registry().scan_modified_asset_files(
    [str(project / "Content/Characters/Dzerzhinsky/Animation/ABP_Dzerzhinsky_Locomotion.uasset")]
)
deps = u.AssetRegistryHelpers.get_asset_registry().get_dependencies(
    path + "/ABP_Dzerzhinsky_Locomotion",
    u.AssetRegistryDependencyOptions(include_hard_package_references=True),
)
assert path + "/Street/A_Street_Jump" in list(map(str, deps)), deps
print("REFRESH_GRAPH", deps)

assert place.lv.load_level(place.main)


def wanted(label):
    return label in (
        "NEV_PAlexander",
        "NEV_PQuay",
        "NEV_PGarden",
        "NEV_PTrees",
        "WP17_South_HeadA",
        "WP17_South_Semaphore",
    ) or label.startswith(("PA17_Fence_", "PA17_GatePier_", "PA17_Row_", "PA17_Rosette_"))


desc = [a for a in place.wp.get_actor_descs() if wanted(str(a.label))]
place.wp.load_actors([a.guid for a in desc])
rows = {a.get_actor_label(): a for a in place.ed.get_all_level_actors() if wanted(a.get_actor_label())}
assert len(rows) == len(desc)
for name, a in rows.items():
    c = a.get_component_by_class(u.StaticMeshComponent)
    print(
        "REFRESH_SOURCE",
        name,
        a.get_actor_location(),
        a.get_actor_rotation().yaw,
        c.static_mesh.get_name(),
        a.get_editor_property("enable_auto_lod_generation"),
        c.get_collision_profile_name(),
    )


def ism(name):
    return rows["WP17_South_" + name].get_component_by_class(u.InstancedStaticMeshComponent)


heads = ism("HeadA")
tower = ism("Semaphore").get_instance_transform(0, True).translation
assert abs(tower.z - 2120) < 0.1
origin = u.Vector(*json.loads((project / "Saved/WinterPalace/Exterior/layout.json").read_text())["center"])


def near(p):
    return abs(p.z - 537.2) < 0.5 and abs((p.x * p.x + p.y * p.y) ** 0.5 - 396) < 1


fix = []
for i in range(heads.get_instance_count()):
    t = heads.get_instance_transform(i, True)
    if near(t.translation - origin):
        t.translation = t.translation - origin + tower
        fix.append((i, t))
assert len(fix) in (0, 8)
if fix:
    a = heads.get_owner()
    a.modify()
    heads.modify()
    for i, t in fix:
        assert heads.update_instance_transform(i, t, True, True, True)
    place.persist({"Heads": a})
all_pos = [heads.get_instance_transform(i, True).translation for i in range(heads.get_instance_count())]
assert sum(near(p - tower) for p in all_pos) == 8 and not any(near(p - origin) for p in all_pos)
print("REFRESH_TOWER", tower, len(fix), len(all_pos))
