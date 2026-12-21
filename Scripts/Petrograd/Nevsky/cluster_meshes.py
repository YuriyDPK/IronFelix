"""Apply the district Nanite policy without reducing the original or fallback geometry."""

import unreal as u


def configure(data, changed_meshes):
    meshes = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    assert meshes, "Nanite editing requires a full Unreal Editor session"
    for key, mesh in changed_meshes.items():
        if (
            key in ("CEast", "CWest", "CTrees", "CWater")
            or key.startswith(("DGround", "DWater", "DApproach"))
            or (not key.startswith(("FPad", "FStreet", "FBlock", "FExt")) and data[key]["triangles"] < (4000 if key.startswith("F") else 9000))
        ):
            continue
        enable_clusters(meshes, mesh)
        assert meshes.get_convex_collision_count(mesh) == data[key]["hulls"]
        print("NEV_CLUSTER", key)


def enable_clusters(meshes, mesh):
    if request_clusters(meshes, mesh):
        assert u.EditorAssetLibrary.save_loaded_asset(mesh, False)
    assert meshes.get_nanite_settings(mesh).enabled


def request_clusters(meshes, mesh):
    cfg = meshes.get_nanite_settings(mesh)
    if not cfg.enabled:
        full_detail(cfg)
        meshes.set_nanite_settings(mesh, cfg, True)
        return True
    return False


def full_detail(cfg):
    cfg.enabled = True
    cfg.keep_percent_triangles = 1.0
    cfg.trim_relative_error = 0.0
    cfg.fallback_relative_error = 0.0
    cfg.fallback_percent_triangles = 1.0
    cfg.fallback_target = u.NaniteFallbackTarget.PERCENT_TRIANGLES
    cfg.position_precision = 4


def defer_field(data):
    # Transient FBX task only. The first mesh is discarded after material assignment.
    assert data.get_editor_property("distance_field_resolution_scale") == 1.0
    data.set_editor_property("distance_field_resolution_scale", 0.0)


def finish_import(mesh):
    # Apply full Nanite and LOD0 settings together. A failed check prevents batch save.
    u.SystemLibrary.execute_console_command(None, 'IronFelix.PrepareCityBasis '+mesh.get_path_name())
    assert u.EditorAssetLibrary.get_metadata_tag(mesh,'IronBasisPrepared') == '1', mesh.get_name()
    editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    lod = editor.get_lod_build_settings(mesh, 0)
    assert lod.distance_field_resolution_scale == 0.0, mesh.get_name()
    lod.recompute_tangents = False
    source = mesh.get_editor_property("asset_import_data")
    source.set_editor_property("distance_field_resolution_scale", 1.0)
    cfg = editor.get_nanite_settings(mesh)
    full_detail(cfg)
    editor.set_nanite_settings(mesh, cfg, False)
    lod.distance_field_resolution_scale = 1.0
    editor.set_lod_build_settings(mesh, 0, lod)
    assert editor.get_lod_build_settings(mesh, 0).distance_field_resolution_scale == 1.0
    assert source.get_editor_property("distance_field_resolution_scale") == 1.0
    saved = editor.get_nanite_settings(mesh)
    assert saved.enabled and saved.position_precision == 4
    assert saved.fallback_target == u.NaniteFallbackTarget.PERCENT_TRIANGLES
    assert saved.keep_percent_triangles == saved.fallback_percent_triangles == 1.0
    assert saved.trim_relative_error == saved.fallback_relative_error == 0.0
