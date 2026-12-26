"""UE 5.9 Python, coordinator only. Use integrate.py to own the shared session lock."""

import json
import os
from pathlib import Path
import sys
import time
import unreal as u

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
from handoff import audit, stamp, out, require

project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
require(project == Path(os.environ["NH17_MAIN"]), "Wrong editor project")
owner = (project / "Saved/Architecture/Integration.lock").read_text()
require(owner == os.environ["NH17_OWNER"], "Not the lock owner")
session = json.loads(owner)
mode = session["mode"]
require(session["owner"] == "NH17" and mode in ("import", "place", "restore"), mode)
require(__debug__, "Requires runtime checks")
started = time.monotonic()
data, summary = audit(project)
models = data["models"]
sys.path.insert(0, str(project / "Scripts/PalaceArt"))
from materials import asset, root, tools, lib, edit, palette

dest = root + "/NewHermitage"
st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
saving = u.EditorLoadingAndSavingUtils
require(
    not saving.get_dirty_map_packages() and not saving.get_dirty_content_packages(),
    "Dirty editor",
)
old = asset(data["original"]["path"])
require(
    old and st.get_convex_collision_count(old) == data["original"]["ucx"],
    "Previous UCX",
)
require(
    lib.get_metadata_tag(old, "NevskySource") == data["original"]["sha256"],
    "Previous NEV hash",
)
history = project / "Saved/NewHermitage/Integration"
history.mkdir(exist_ok=True, parents=True)


def polished_maps(created):
    modes = dict(
        C=u.TextureCompressionSettings.TC_DEFAULT,
        N=u.TextureCompressionSettings.TC_NORMALMAP,
        ORM=u.TextureCompressionSettings.TC_MASKS,
    )
    result = {}
    jobs = []
    records = {}
    for mode in modes:
        name = "T_NH17_Polished_" + mode
        key = name + ".png"
        require(key in data["shared_tiles"], "Use NH17_PA_ROOT for the release build")
        digest = data["shared_tiles"][key]
        folder = dest + "/Tiles/" + digest[:16]
        path = folder + "/" + name
        records[mode] = (path, digest)
        if not lib.does_asset_exist(path):
            task = u.AssetImportTask()
            task.filename = str(out / "Tiles" / key)
            task.destination_path = folder
            task.automated = True
            task.save = task.replace_existing = False
            jobs.append(task)
    if jobs:
        tools.import_asset_tasks(jobs)
    for mode, (path, digest) in records.items():
        image = asset(path)
        require(image, path)
        if any(path.startswith(task.destination_path + "/") for task in jobs):
            image.set_editor_property("compression_settings", modes[mode])
            image.set_editor_property("srgb", mode == "C")
            image.set_editor_property("never_stream", False)
            lib.set_metadata_tag(image, "NH17", digest)
            created.append(image)
        require(
            lib.get_metadata_tag(image, "NH17") == digest
            and image.get_editor_property("srgb") == (mode == "C")
            and image.get_editor_property("compression_settings") == modes[mode],
            path,
        )
        result[mode] = image
    return result


def finishes(created):
    polish = polished_maps(created)
    means = json.loads((project / "Saved/Art/means.json").read_text())
    master = asset(root + "/M_PA_Masonry")
    require(master, "Missing masonry master")
    result = {}
    for slot, recipe in data["materials"].items():
        template, rgb, rough, metal, strength = recipe
        parent = asset(root + "/Finishes/MI_PA_" + template)
        tile = palette[template][0]
        if slot == "GraniteDark":
            tile = "NH17_Polished"
            means[tile] = [128] * 3
        require(parent and all(v > 0 for v in means[tile]), template)
        rev = stamp(
            [
                recipe,
                lib.get_metadata_tag(parent, "ArtPalette"),
                lib.get_metadata_tag(master, "ArtShader"),
                means[tile],
                [image.get_path_name() for image in polish.values()]
                if slot == "GraniteDark"
                else [],
            ]
        )
        name = "MI_NH17_" + slot + "_" + rev
        folder = dest + "/Materials"
        mat = asset(folder + "/" + name)
        if not mat:
            mat = tools.create_asset(
                name,
                folder,
                u.MaterialInstanceConstant,
                u.MaterialInstanceConstantFactoryNew(),
            )
            require(mat, name)
            edit.set_material_instance_parent(mat, parent)
            color = [
                (int(rgb[i * 2 : i * 2 + 2], 16) / v) ** 2.2
                for i, v in enumerate(means[tile])
            ]
            require(
                edit.set_material_instance_vector_parameter_value(
                    mat, "Paint", u.LinearColor(*color, 1)
                ),
                slot,
            )
            for k, v in dict(
                Rough=rough, Metal=metal, Strength=strength, Limit=0
            ).items():
                require(
                    edit.set_material_instance_scalar_parameter_value(mat, k, float(v)),
                    k,
                )
            if slot == "GraniteDark":
                for param, key in [("Tile", "C"), ("Bump", "N"), ("Packed", "ORM")]:
                    require(
                        edit.set_material_instance_texture_parameter_value(
                            mat, param, polish[key]
                        ),
                        param,
                    )
            edit.update_material_instance(mat)
            lib.set_metadata_tag(mat, "NH17", rev)
            created.append(mat)
        require(lib.get_metadata_tag(mat, "NH17") == rev, name)
        result[slot] = mat
    return result


def import_models():
    created = []
    mats = finishes(created)
    jobs = {}
    paths = {}
    ids = {}
    for k, m in models.items():
        rev = stamp(
            [
                m["hash"],
                m.get("detail", []),
                [mats[s].get_path_name() for s in m["slots"]],
            ]
        )
        ids[k] = rev
        folder = dest + "/Meshes/" + rev
        paths[k] = folder + "/" + m["name"]
        if lib.does_asset_exist(paths[k]):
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
        job = u.AssetImportTask()
        job.options = ui
        job.filename = str(out / m["file"])
        job.destination_path = folder
        job.automated = True
        job.save = job.replace_existing = False
        jobs[k] = job
    if jobs:
        # Legacy FBX path respects all individually named UCX bodies in the pilot.
        u.SystemLibrary.execute_console_command(
            None, "Interchange.FeatureFlags.Import.FBX 0"
        )
        tools.import_asset_tasks(list(jobs.values()))
    result = {}
    for k, m in models.items():
        mesh = asset(paths[k])
        require(mesh, paths[k])
        table = list(mesh.get_editor_property("static_materials"))
        slots = [str(s.get_editor_property("material_slot_name")) for s in table]
        require(sorted(slots) == m["slots"], (k, slots))
        require(st.get_convex_collision_count(mesh) == m["collision"], (k, "UCX"))
        if k in jobs:
            require(
                abs(mesh.get_num_triangles(0) - m["triangles"])
                < max(2, m["triangles"] * 0.005),
                (k, "LOD0"),
            )
            for entry, slot in zip(table, slots):
                entry.set_editor_property("material_interface", mats[slot])
            mesh.set_editor_property("static_materials", table)
            cfg = st.get_nanite_settings(mesh)
            if m["nanite"]:
                cfg.enabled = True
                cfg.keep_percent_triangles = 1.0
                cfg.trim_relative_error = 0.0
                cfg.position_precision = 4
                st.set_nanite_settings(mesh, cfg, True)
            elif "detail" in m:
                if cfg.enabled:
                    cfg.enabled = False
                    st.set_nanite_settings(mesh, cfg, True)
                for idx, level in enumerate(m["detail"], 1):
                    require(
                        st.import_lod(mesh, idx, str(out / level["file"])) == idx,
                        (k, idx),
                    )
                    require(
                        abs(mesh.get_num_triangles(idx) - level["triangles"])
                        < max(2, 0.005 * level["triangles"]),
                        (k, idx),
                    )
                require(st.set_lod_screen_sizes(mesh, [s for f, s in m["lod"]]), k)
            else:
                if cfg.enabled:
                    cfg.enabled = False
                    st.set_nanite_settings(mesh, cfg, True)
                lod = u.StaticMeshReductionOptions()
                lod.set_editor_property("auto_compute_lod_screen_size", False)
                lod.set_editor_property(
                    "reduction_settings",
                    [
                        u.StaticMeshReductionSettings(
                            percent_triangles=f, screen_size=s
                        )
                        for f, s in m["lod"]
                    ],
                )
                require(
                    st.set_lods_with_notification(mesh, lod, True) == len(m["lod"]), k
                )
            lib.set_metadata_tag(mesh, "NH17", ids[k])
            created.append(mesh)
        require(
            lib.get_metadata_tag(mesh, "NH17") == ids[k]
            and st.get_nanite_settings(mesh).enabled == m["nanite"],
            k,
        )
        require(all(mesh.get_material(i) == mats[s] for i, s in enumerate(slots)), k)
        require(st.get_convex_collision_count(mesh) == m["collision"], k)
        if m["lod"]:
            require(
                mesh.get_num_lods() == len(m["lod"]) and mesh.get_num_triangles(2) > 0,
                k,
            )
        ext = mesh.get_bounds().box_extent
        require(
            all(
                abs(50 * (hi - lo) - measured) < 0.55
                for lo, hi, measured in zip(
                    *m["bounds_blender_m"], (ext.x, ext.y, ext.z)
                )
            ),
            (k, "scale", ext),
        )
        result[k] = mesh
    if created:
        require(
            all(a.get_path_name().startswith(dest + "/") for a in created),
            "Resource scope",
        )
        require(
            saving.save_packages([a.get_package() for a in created], True),
            "Saving NH17 assets",
        )
    require(
        not saving.get_dirty_content_packages() and not saving.get_dirty_map_packages(),
        "External dirty packages",
    )
    print(
        "NH17_RESOURCES",
        len(created),
        len(models) - len(jobs),
        round(time.monotonic() - started, 2),
    )
    return result


meshes = {} if mode == "restore" else import_models()
if mode in ("place", "restore"):
    import runpy

    runpy.run_path(
        str(src / "assemble.py"),
        init_globals=dict(
            data=data, old=old, meshes=meshes, history=history, mode=mode
        ),
    )
u.log(f"NH17_EDITOR_OK {mode} {session['pid']}")
