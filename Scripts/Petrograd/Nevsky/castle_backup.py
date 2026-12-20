"""Create and verify independent World Partition copies with Unreal Editor APIs."""

import json
import os
from pathlib import Path
import unreal as u

MAIN = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
north = os.getenv("NEV_BACKUP") == "north"
infill = os.getenv("NEV_BACKUP") == "infill"
BACKUPS = ("/Game/Maps/Petrograd/Tests/Petrograd_BeforeNorth",) if north else (
    "/Game/Maps/Petrograd/Tests/Petrograd_BeforeCastle",
    "/Game/Maps/Petrograd/Tests/Castle_Sandbox",
)
if infill:
    BACKUPS = ("/Game/Maps/Petrograd/Tests/Petrograd_BeforeInfill",)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
lib = u.EditorAssetLibrary
save = u.EditorLoadingAndSavingUtils
wp = u.WorldPartitionBlueprintLibrary


def load(path):
    assert levels.load_level(path), path
    descriptors = wp.get_actor_descs()
    assert descriptors
    wp.load_actors([d.guid for d in descriptors])


def snapshot():
    result = {}
    for actor in actors.get_all_level_actors():
        tags = list(map(str, actor.tags))
        keys = [tag[7:] for tag in tags if tag.startswith("NEV_ID_")]
        if not keys:
            continue
        key, = keys
        assert key not in result, key
        if isinstance(actor, u.StaticMeshActor):
            comp = actor.static_mesh_component
        else:
            comp = actor.get_component_by_class(u.InstancedStaticMeshComponent)
        assert comp and comp.static_mesh, key
        p = actor.get_actor_location()
        r = actor.get_actor_rotation()
        s = actor.get_actor_scale3d()
        result[key] = (comp.static_mesh.get_path_name(),
                       tuple(round(v, 2) for v in (p.x, p.y, p.z, r.pitch, r.yaw, r.roll, s.x, s.y, s.z)),
                       comp.get_instance_count() if isinstance(comp, u.InstancedStaticMeshComponent) else 1)
    return result


assert not editor.get_game_world()
assert not save.get_dirty_content_packages() and not save.get_dirty_map_packages()
load(MAIN)
baseline = snapshot()
assert len(baseline) == (517 if infill else 272 if north else 231), len(baseline)
audit_path = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / "Completion/audit.json"
audit = json.loads(audit_path.read_text())
if north or infill:
    castle = json.loads((audit_path.parents[1] / "Castle/Build/imported.json").read_text())
    surveyed = {k for k,v in audit.items() if v["parts"] and v["parts"][0]["name"].startswith("SM_Nev_")}
    assert len(surveyed) == 231 and set(baseline) == surveyed | set(castle)
for key, (mesh, transform, count) in baseline.items():
    if (north or infill) and key not in audit:
        record = castle[key]
        assert mesh.split(".")[0] == record["path"] and count == len(record.get("instances", [None])), key
        assert max(abs(a - b) for a,b in zip(transform[:3],record["location"])) < 0.5, key
        continue
    expected = audit[key]
    assert mesh == expected["parts"][0]["path"], (key, "mesh changed since terrain audit")
    assert count == expected["parts"][0]["instances"], (key, "instances changed since terrain audit")
    assert max(abs(a - b) for a, b in zip(transform[:3], expected["pivot"])) < 0.5, (key, "moved since terrain audit")
for path in BACKUPS:
    # A previous backup is never overwritten or silently accepted.
    assert not lib.does_asset_exist(path), "Backup already exists: " + path
    load(MAIN)
    assert snapshot() == baseline
    assert save.save_map(editor.get_editor_world(), path), path
    load(path)
    actual = snapshot()
    assert actual == baseline, (path, len(actual), set(baseline) ^ set(actual))
    print("CASTLE_BACKUP", path, len(actual))
load(MAIN)
assert snapshot() == baseline
print("CASTLE_BACKUP_DONE")
