"""Build Nanite clusters on generated architecture. Keep source triangles, UVs and UCX."""
import json
from pathlib import Path
import unreal as u

folder = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / "Palace/Build"
editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
lib = u.EditorAssetLibrary
assets = json.loads((folder / "imported.json").read_text())
pending = []
for name, record in assets.items():
    if name == 'PTrees' or record['triangles'] < 9000:
        continue
    mesh = lib.load_asset(record["path"])
    if not mesh or lib.get_metadata_tag(mesh, "NevskySource") != record["hash"]:
        raise RuntimeError("Unexpected revision " + name)
    cfg = editor.get_nanite_settings(mesh)
    if not cfg.enabled:
        cfg.enabled = True
        cfg.keep_percent_triangles = 1.0
        cfg.trim_relative_error = 0.0
        cfg.fallback_relative_error = 0.0
        cfg.fallback_percent_triangles = 1.0
        cfg.position_precision = 4
        pending.append((mesh, cfg, record))

for mesh, cfg, record in pending:
    editor.set_nanite_settings(mesh, cfg, True)
    if not editor.get_nanite_settings(mesh).enabled or editor.get_convex_collision_count(mesh) != record['hulls']:
        raise RuntimeError(mesh.get_name())
    if not lib.save_loaded_asset(mesh, False):
        raise RuntimeError("Cannot save " + mesh.get_name())
    print('PAL_CLUSTER',mesh.get_name(),mesh.get_num_lods())
print("PAL_CLUSTER_DONE",len(pending))
