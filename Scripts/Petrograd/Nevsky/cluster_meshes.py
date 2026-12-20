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
        cfg.enabled = True
        cfg.keep_percent_triangles = 1.0
        cfg.trim_relative_error = 0.0
        cfg.fallback_relative_error = 0.0
        cfg.fallback_percent_triangles = 1.0
        cfg.position_precision = 4
        meshes.set_nanite_settings(mesh, cfg, True)
        return True
    return False
