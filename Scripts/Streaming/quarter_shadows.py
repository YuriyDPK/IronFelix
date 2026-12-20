"""One-off migration of generated, opaque city meshes in the loaded main world."""
from pathlib import Path
import runpy
import json
import traceback
import unreal as u

project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
lib = u.EditorAssetLibrary
meshes = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
enable = runpy.run_path(str(project / "Scripts/Petrograd/Nevsky/cluster_meshes.py"))["enable_clusters"]
policy = runpy.run_path(str(project / "Scripts/Streaming/infill_policy.py"))


def migrate():
    assert editor.get_editor_world().get_path_name().split(".")[0] == "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
    assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    assert not u.EditorLoadingAndSavingUtils.get_dirty_content_packages()
    wp = u.WorldPartitionBlueprintLibrary
    descriptors = wp.get_actor_descs()
    assert descriptors
    wp.load_actors([a.guid for a in descriptors])
    todo = {}
    for key, actor in policy["preflight"]().items():
        if not isinstance(actor, u.StaticMeshActor) or "Nevsky_Manual" in map(str, actor.tags):
            continue
        mesh = actor.static_mesh_component.static_mesh
        cfg = meshes.get_nanite_settings(mesh)
        if cfg.enabled or key.endswith("Trees"):
            continue
        box = mesh.get_bounding_box()
        size = box.max - box.min
        # Large page footprints on near buildings and long, low strips of terrain.
        if max(size.x, size.y) < 2600 and not key.startswith(("FStreet", "DGround")):
            continue
        digest = lib.get_metadata_tag(mesh, "NevskySource")
        assert digest and "/Game/Environment/Nevsky/Meshes/" + digest[:12] + "/" in mesh.get_path_name(), key
        assert "NEV_HASH_" + digest[:12] in map(str, actor.tags), key
        todo[key] = (mesh, meshes.get_convex_collision_count(mesh), mesh.get_num_lods(), digest, str(cfg))
    if todo:
        path = project / "Saved/Infill/ShadowSettings.json"
        old = json.loads(path.read_text()) if path.exists() else {}
        for k, (mesh, _, _, _, cfg) in todo.items():
            old.setdefault(mesh.get_path_name(), cfg)
        path.write_text(json.dumps(old, indent=2))
    for k, (mesh, hulls, lods, digest, _) in sorted(todo.items()):
        enable(meshes, mesh)
        assert meshes.get_convex_collision_count(mesh) == hulls, k
        assert mesh.get_num_lods() == lods and lib.get_metadata_tag(mesh, "NevskySource") == digest, k
        print("QUARTER_CLUSTER", k, hulls, lods)
    print("QUARTER_SHADOWS_DONE", len(todo))


try:
    migrate()
except Exception:
    u.log_error(traceback.format_exc())
finally:
    u.SystemLibrary.execute_console_command(editor.get_editor_world(), "QUIT_EDITOR")
