"""UE Python. Operates exclusively in the populated VI17 checkout, never in the city."""

import json, sys, os, time
from pathlib import Path
import unreal as u

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
from site_data import repo, doc, out, base, level, sha
from scene import preview, validate, verify_map, append_groups
from materials import asset, save, tools, lib, edit

start = time.monotonic()
run = Path(os.environ["VI17_RUN"])
mode = os.environ["VI17_MODE"]
project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert (
    __debug__
    and mode in ("scene", "check")
    and repo == project
    and (repo / ".git").is_file()
)
assert not (project / "Content/Maps/Petrograd/Main/Petrograd_Blockout.umap").exists()
sv = u.EditorLoadingAndSavingUtils
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert (
    not lv.is_in_play_in_editor()
    and not sv.get_dirty_map_packages()
    and not sv.get_dirty_content_packages()
)
file = doc / "manifest.json"
data = json.loads(file.read_text())
assert data["id"] == "VI17" and level == data["level"]
for path, checksum in data["inputs"].items():
    assert sha(repo / path) == checksum, path
models = data["models"]
dest = base
stats = {}


def materials():
    mats = {}
    for slot, m in data["materials"].items():
        folder, name = m["path"].rsplit("/", 1)
        assert folder == base + "/Materials"
        parent = asset(m["parent"])
        assert parent, m
        mat = asset(m["path"])
        if not mat:
            assert mode == "scene"
            mat = tools.create_asset(
                name,
                folder,
                u.MaterialInstanceConstant,
                u.MaterialInstanceConstantFactoryNew(),
            )
            edit.set_material_instance_parent(mat, parent)
            assert edit.set_material_instance_vector_parameter_value(
                mat, "Paint", u.LinearColor(*m["Paint"], 1)
            )
            for key in ["Rough", "Metal", "Strength"]:
                assert edit.set_material_instance_scalar_parameter_value(
                    mat, key, float(m[key])
                )
            edit.update_material_instance(mat)
            save(mat)
        assert mat.get_editor_property("parent") == parent
        mats[slot] = mat
    return mats


def lods(key, mesh, m):
    if m["triangles"] < 500:
        return
    settings = u.StaticMeshReductionOptions()
    settings.set_editor_property("auto_compute_lod_screen_size", False)
    levels = (
        [(1.0, 1.0), (0.74, 0.21), (0.49, 0.093), (0.31, 0.034)]
        if key.endswith("Bay")
        else [(1.0, 1.0), (0.54, 0.18), (0.31, 0.085), (0.16, 0.033)]
    )
    settings.set_editor_property(
        "reduction_settings",
        [
            u.StaticMeshReductionSettings(percent_triangles=n, screen_size=s)
            for n, s in levels
        ],
    )
    assert st.set_lods_with_notification(mesh, settings, True) == len(levels)


# Same verified UE 5.9 legacy FBX import path as IC17, with local destinations only.
def load_assets():
    jobs = {}
    paths = {}
    for key, m in models.items():
        f = out / m["file"]
        assert f.resolve().is_relative_to(out) and f.stem == m["name"]
        if f.is_file():
            assert sha(f) == m["sha256"]
        folder = dest + "/Meshes/" + m["hash"]
        paths[key] = folder + "/" + m["name"]
        assert (
            m["path"] == paths[key]
            and m["name"] == "SM_VI17_" + key
            and len(m["hash"]) == 14
            and m["hash"].isalnum()
        )
        if asset(paths[key]):
            continue
        assert mode == "scene"
        ui = u.FbxImportUI()
        ui.automated_import_should_detect_type = False
        ui.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        ui.import_as_skeletal = ui.import_animations = ui.import_materials = (
            ui.import_textures
        ) = False
        ui.import_mesh = True
        cfg = ui.static_mesh_import_data
        cfg.combine_meshes = cfg.auto_generate_collision = (
            cfg.generate_lightmap_u_vs
        ) = False
        cfg.one_convex_hull_per_ucx = cfg.transform_vertex_to_absolute = (
            cfg.convert_scene
        ) = True
        cfg.normal_import_method = (
            u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
        )
        t = u.AssetImportTask()
        t.options = ui
        t.filename = str(f)
        t.destination_path = folder
        t.automated = True
        t.save = t.replace_existing = False
        jobs[key] = t
    mats = materials()
    if jobs:
        u.SystemLibrary.execute_console_command(
            None, "Interchange.FeatureFlags.Import.FBX 0"
        )
        tools.import_asset_tasks(list(jobs.values()))
    result = {}
    for key, m in models.items():
        mesh = asset(paths[key])
        assert mesh, paths[key]
        table = list(mesh.get_editor_property("static_materials"))
        slots = [str(s.get_editor_property("material_slot_name")) for s in table]
        assert sorted(slots) == m["slots"], (key, slots)
        assert st.get_num_uv_channels(mesh, 0) > 0
        count = len(
            mesh.get_editor_property("body_setup")
            .get_editor_property("agg_geom")
            .get_editor_property("convex_elems")
        )
        assert count == m["collision"], (key, count)
        bounds = mesh.get_bounds().box_extent
        assert all(
            abs(q * 2 - (hi - lo) * 100) < 1
            for q, lo, hi in zip((bounds.x, bounds.y, bounds.z), *m["bounds_m"])
        ), key
        if key in jobs:
            # Until a measured Metal A/B test approves the module on the target device.
            nanite = mesh.get_editor_property("nanite_settings")
            if nanite.get_editor_property("enabled"):
                nanite.set_editor_property("enabled", False)
                mesh.set_editor_property("nanite_settings", nanite)
            for slot, item in zip(slots, table):
                item.set_editor_property("material_interface", mats[slot])
            mesh.set_editor_property("static_materials", table)
            lods(key, mesh, m)
            lib.set_metadata_tag(mesh, "VI17", m["hash"])
        assert lib.get_metadata_tag(mesh, "VI17") == m["hash"]
        assert all(mesh.get_material(i) == mats[k] for i, k in enumerate(slots)), key
        counts = [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]
        assert abs(counts[0] - m["triangles"]) < max(3, m["triangles"] * 0.005), (
            key,
            counts,
        )
        if m["triangles"] >= 500:
            assert len(counts) == 4 and min(counts) > 0 and counts[-1] < counts[0], (
                key,
                counts,
            )
        if key in jobs:
            save(mesh)
        stats[key] = dict(
            lods=counts,
            collision=count,
            uv=st.get_num_uv_channels(mesh, 0),
            imported=key in jobs,
        )
        result[key] = mesh
        print("VI17_ASSET", key, counts, count)
    print("VI17_IMPORT", len(result), len(jobs))
    return result


meshes = load_assets()
# Loaded packages can precede their asynchronously built collision in the editor.
# Resolve all shared stand meshes before Map Load, as for the new VI17 meshes.
context = {}
for key, spec in data["preview_only"].items():
    m = context[key] = asset(spec["path"])
    assert m and m.get_num_triangles(0) > 0, key
    if key.startswith("FPad") or key == "FExtVBridgePalace":
        shapes = m.get_editor_property("body_setup").get_editor_property("agg_geom")
        assert len(shapes.get_editor_property("convex_elems")) > 0, key
if mode == "scene":
    assert not sv.get_dirty_map_packages() and not sv.get_dirty_content_packages()
    if lib.does_asset_exist(level):
        assert lv.load_level(level)
        if append_groups(data, meshes):
            verify_map(data, meshes)
            assert not sv.get_dirty_content_packages()
            assert lv.save_current_level()
    else:
        world = sv.new_blank_map(False)
        assert world
        preview(data, meshes)
        assert not sv.get_dirty_content_packages()
        assert sv.save_map(world, level)
else:
    assert lv.load_level(level)
# Wait for physics scene registration after loading the saved level, without
# blocking the game thread or reconstructing any actors or collision.
u.EditorPythonScripting.set_keep_python_script_alive(True)
ticks = 0


def after_load(dt):
    global ticks
    ticks += 1
    if ticks < 24:
        return
    u.unregister_slate_post_tick_callback(handle)
    try:
        verify_map(data, meshes)
        result = validate(data)
        result.update(
            meshes=stats,
            manifest=sha(file),
            elapsed_s=round(time.monotonic() - start, 3),
        )
        (run / "checks.json").write_text(json.dumps(result, indent=2))
        assert (
            not result["blocked"] and not result["unsupported"] and not result["missed"]
        ), str(result)[:650]
        print("VI17_OK", mode, result["probes"], result["elapsed_s"])
    finally:
        u.EditorPythonScripting.set_keep_python_script_alive(False)
        u.SystemLibrary.execute_console_command(
            u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(),
            "QUIT_EDITOR",
        )


handle = u.register_slate_post_tick_callback(after_load)
