"""UE 5.9 Python, invoked under the coordinator's lock by integrate.py."""

from pathlib import Path
import hashlib, json, os, sys
import unreal as u

assert __debug__
src = Path(__file__).resolve().parent
project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
sys.path[:0] = [str(src), str(project / "Scripts/PalaceArt")]
from materials import asset, root, tools, lib, edit, save, palette
import place, ownership

lock = project / "Saved/Architecture/Integration.lock"
assert json.loads(lock.read_text())["token"] == os.environ["GS17_TOKEN"]
assert (
    not place.save.get_dirty_map_packages()
    and not place.save.get_dirty_content_packages()
)
assert not place.lv.is_in_play_in_editor()
out = src.parents[2] / "Saved/GeneralStaff"
data = json.loads((out / "layout.json").read_text())
models = data["models"]
dest = root + "/GeneralStaff"
st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
mode = os.environ.get("GS17_MODE", "import")
assert mode in ("import", "check", "place", "restore")
assert data["id"] == "GS17" and data["legacy"] == ownership.collect(project)
assert data["finishes"] == json.loads((src / "finishes.json").read_text())


def materials():
    means = json.loads((project / "Saved/Art/means.json").read_text())
    mats = {}
    for slot, config in data["finishes"].items():
        template, rgb, rough, metal, strength = config
        parent = asset(root + "/Finishes/MI_PA_" + template)
        assert parent, template
        tile = palette[template][0]
        stamp = hashlib.sha256(
            str(
                (config, means[tile], lib.get_metadata_tag(parent, "ArtPalette"))
            ).encode()
        ).hexdigest()[:10]
        name = "MI_GS17_" + slot + "_" + stamp
        path = dest + "/Materials"
        mat = asset(path + "/" + name)
        if not mat:
            mat = tools.create_asset(
                name,
                path,
                u.MaterialInstanceConstant,
                u.MaterialInstanceConstantFactoryNew(),
            )
            edit.set_material_instance_parent(mat, parent)
            color = [
                (int(rgb[i * 2 : i * 2 + 2], 16) / v) ** 2.2
                for i, v in enumerate(means[tile])
            ]
            assert edit.set_material_instance_vector_parameter_value(
                mat, "Paint", u.LinearColor(*color, 1)
            )
            for k, v in [("Rough", rough), ("Metal", metal), ("Strength", strength)]:
                assert edit.set_material_instance_scalar_parameter_value(
                    mat, k, float(v)
                )
            edit.update_material_instance(mat)
            save(mat)
        mats[slot] = mat
    return mats


def lods(key, mesh, m):
    if m["collision"] or m["triangles"] < 500:
        return
    settings = u.StaticMeshReductionOptions()
    settings.set_editor_property("auto_compute_lod_screen_size", False)
    levels = [(1.0, 1.0), (0.52, 0.14), (0.225, 0.064), (0.09, 0.023)]
    if key in (
        "Chariot",
        "GeniusR",
        "GeniusL",
        "SentinelL",
        "SentinelR",
        "Panoply",
        "Mask",
    ):
        levels = [(1.0, 1.0), (0.58, 0.095), (0.24, 0.044), (0.125, 0.018)]
    settings.set_editor_property(
        "reduction_settings",
        [
            u.StaticMeshReductionSettings(percent_triangles=n, screen_size=size)
            for n, size in levels
        ],
    )
    assert st.set_lods_with_notification(mesh, settings, True) == len(levels)


def load_assets():
    jobs = {}
    paths = {}
    for key, m in models.items():
        f = out / m["file"]
        assert f.resolve().is_relative_to(out) and f.stem == m["name"]
        assert hashlib.sha256(f.read_bytes()).hexdigest() == m["sha256"]
        folder = dest + "/Meshes/" + m["hash"]
        paths[key] = folder + "/" + m["name"]
        if asset(paths[key]):
            continue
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
            for slot, item in zip(slots, table):
                item.set_editor_property("material_interface", mats[slot])
            mesh.set_editor_property("static_materials", table)
            lods(key, mesh, m)
            lib.set_metadata_tag(mesh, "GS17", m["hash"])
        assert lib.get_metadata_tag(mesh, "GS17") == m["hash"]
        assert all(mesh.get_material(i) == mats[k] for i, k in enumerate(slots)), key
        counts = [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]
        assert abs(counts[0] - m["triangles"]) < max(3, m["triangles"] * 0.005), (
            key,
            counts,
        )
        if not count and m["triangles"] >= 500:
            assert len(counts) == 4 and min(counts) > 0 and counts[-1] < counts[0], (
                key,
                counts,
            )
        if key in jobs:
            save(mesh)
        result[key] = mesh
        print("GS17_ASSET", key, counts, count)
    print("GS17_IMPORT", len(result), len(jobs))
    return result


meshes = load_assets() if mode in ("import", "place") else {}
if mode != "import":
    from assemble import apply

    apply(data, meshes, mode)
print("GS17_OK", mode)
