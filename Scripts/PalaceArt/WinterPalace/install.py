"""Run in a dedicated editor. Import versioned resources, then apply the local override."""

from pathlib import Path
import json, sys, hashlib, os, time
import unreal as u

src = Path(__file__).resolve().parent
sys.path[:0] = [str(src), str(src.parent)]
from materials import asset, root, project, tools, lib, edit, save, palette
from winter_finishes import load_finishes
import place

start = time.monotonic()
out = project / "Saved/WinterPalace"
lock = project / "Saved/Architecture/Integration.lock"
if not (project / ".git").is_dir() or not lock.is_file():
    raise RuntimeError("Run integrate.py from the main checkout")
owner = json.loads(lock.read_text())
if owner.get("owner") != "WP17" or owner.get("pid") != os.getppid():
    raise RuntimeError("This editor is not owned by the active WP17 coordinator")
full = os.getenv("WINTER_EXTERIOR") == "1"
if full:
    out = out / "Exterior"
data = json.loads((out / "layout.json").read_text())
models = data["models"]
dest = root + "/WinterPalace"
st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
seed = "/Game/Environment/Nevsky/Meshes/" + data["original"] + "/SM_Nev_PWinter"
old = asset(seed)


def convex_count(mesh):
    return len(
        mesh.get_editor_property("body_setup")
        .get_editor_property("agg_geom")
        .get_editor_property("convex_elems")
    )


assert old and convex_count(old) == 233, convex_count(old)
pending = (
    dest + "/Meshes/" + models["Shell"]["hash"] + "_UCX/" + models["Shell"]["name"]
)
assert not place.save.get_dirty_map_packages()
dirty = [pkg.get_path_name() for pkg in place.save.get_dirty_content_packages()]
assert not dirty or dirty == [pending], dirty
undo = os.getenv("WINTER_RESTORE") == "1"


def finishes():
    means = json.loads((project / "Saved/Art/means.json").read_text())
    cfg = (
        load_finishes(palette, means)
        if full
        else json.loads((src / "finishes.json").read_text())
    )
    mats = {}
    for slot, (template, rgb, rough, metal, strength) in cfg.items():
        parent = asset(root + "/Finishes/MI_PA_" + template)
        assert parent
        tile = palette[template][0]
        stamp = hashlib.sha256(
            str(
                (cfg[slot], means[tile], lib.get_metadata_tag(parent, "ArtPalette"))
            ).encode()
        ).hexdigest()[:10]
        name = "MI_WP17_" + slot + "_" + stamp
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
            for key, v in [("Rough", rough), ("Metal", metal), ("Strength", strength)]:
                assert edit.set_material_instance_scalar_parameter_value(
                    mat, key, float(v)
                )
            edit.update_material_instance(mat)
            save(mat)
        mats[slot] = mat
    return mats


def reduced(key, mesh, info, source):
    """Keep immutable LOD0, including previously accepted art. Only reduce copies."""
    if not full or len(info["places"]) < 6 or info["triangles"] < 850:
        return mesh
    path = source.replace("/Meshes/", "/Distance/v1/")
    target = asset(path)
    if not target:
        target = lib.duplicate_asset(source, path)
        assert target and target != mesh
    if lib.get_metadata_tag(target, "WP17Levels") != info["hash"]:
        settings = u.StaticMeshReductionOptions()
        settings.set_editor_property("auto_compute_lod_screen_size", False)
        steps = [(1, 1.0), (0.46, 0.13), (0.182, 0.063), (0.075, 0.026)]
        if key in (
            "StatueA",
            "StatueB",
            "StatueC",
            "Armature",
            "CrestVase",
            "Composite",
        ):
            steps = [(1, 1.0), (0.55, 0.085), (0.227, 0.043), (0.092, 0.021)]
        settings.set_editor_property(
            "reduction_settings",
            [
                u.StaticMeshReductionSettings(
                    percent_triangles=float(n), screen_size=size
                )
                for n, size in steps
            ],
        )
        assert st.set_lods_with_notification(target, settings, True) == len(steps), key
        assert target.get_num_lods() == len(steps)
        lib.set_metadata_tag(target, "WP17Levels", info["hash"])
        save(target)
    counts = [target.get_num_triangles(i) for i in range(target.get_num_lods())]
    assert (
        len(counts) == 4
        and counts[0] == mesh.get_num_triangles(0)
        and 0 < counts[-1] < counts[0]
    ), (key, counts)
    print("WP17_LEVELS", key, counts)
    if key in {"Street", "Piano", "Composite", "Attic", "Rect", "Segmental", "Rail"}:
        # Reuse the district's full-precision cluster policy, including the
        # non-Nanite fallback. Neither the accepted art nor v1 is overwritten.
        sys.path.insert(0, str(project / "Scripts/Petrograd/Nevsky"))
        from cluster_meshes import enable_clusters

        clustered = source.replace("/Meshes/", "/Distance/Clusters1/")
        variant = asset(clustered) or lib.duplicate_asset(path, clustered)
        assert variant and variant != target
        enable_clusters(st, variant)
        assert convex_count(variant) == 0
        assert variant.get_num_lods() == 4
        assert st.get_nanite_settings(variant).keep_percent_triangles == 1
        assert variant.get_num_triangles(0) == counts[0]
        print("WP17_CLUSTERS", key, counts[0])
        return variant
    return target


def load_assets():
    mats = finishes()
    jobs = {}
    paths = {}
    for key, m in models.items():
        folder = dest + "/Meshes/" + m["hash"] + ("_UCX" if key == "Shell" else "")
        name = m["name"]
        paths[key] = folder + "/" + name
        if asset(paths[key]):
            continue
        f = out / m["hash"] / (name + ".fbx")
        f.parent.mkdir(exist_ok=True)
        if not f.exists():
            os.link(out / m["file"], f)
        assert os.path.samefile(out / m["file"], f)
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
    if jobs:
        detail = [t for k, t in jobs.items() if k != "Shell"]
        if detail:
            tools.import_asset_tasks(detail)
        if "Shell" in jobs:
            # Use the same native FBX path as Nevsky/import_assets for multi-hull collision.
            u.SystemLibrary.execute_console_command(
                None, "Interchange.FeatureFlags.Import.FBX 0"
            )
            tools.import_asset_tasks([jobs["Shell"]])
    result = {}
    for key, m in models.items():
        mesh = asset(paths[key])
        assert mesh, (key, paths[key])
        slots = [
            str(s.get_editor_property("material_slot_name"))
            for s in mesh.get_editor_property("static_materials")
        ]
        assert sorted(slots) == m["slots"], (key, slots)
        ct = convex_count(mesh)
        nt = mesh.get_num_triangles(0)
        print("WP17_IMPORT", key, nt, ct, mesh.get_bounds().box_extent)
        assert ct == m["collision"], (key, ct)
        if key in jobs or not mesh.get_editor_property("nanite_settings").enabled:
            assert abs(nt - m["triangles"]) < max(2, m["triangles"] * 0.005), (key, nt)
        else:
            assert nt > 0 and lib.get_metadata_tag(mesh, "WP17") == m["hash"]

        if key in jobs or (
            key == "Shell"
            and pending in dirty
            and not lib.get_metadata_tag(mesh, "WP17")
        ):
            if key == "Shell":
                original_slots = [
                    str(s.get_editor_property("material_slot_name"))
                    for s in old.get_editor_property("static_materials")
                ]
                assert sorted(slots) == sorted(original_slots)
                bindings = [
                    old.get_material(original_slots.index(slot)) for slot in slots
                ]
            else:
                bindings = [mats[slot] for slot in slots]
            # One editor change instead of invalidating the distance field per slot.
            table = list(mesh.get_editor_property("static_materials"))
            for entry, material in zip(table, bindings):
                entry.set_editor_property("material_interface", material)
            mesh.set_editor_property("static_materials", table)
            assert all(mesh.get_material(i) == m for i, m in enumerate(bindings))
            if key == "Shell":
                mesh.set_editor_property(
                    "nanite_settings", old.get_editor_property("nanite_settings")
                )
            lib.set_metadata_tag(mesh, "WP17", m["hash"])
            save(mesh)
        assert lib.get_metadata_tag(mesh, "WP17") == m["hash"]
        result[key] = reduced(key, mesh, m, paths[key])
    print(
        "WP17_RESOURCES",
        len(result),
        "new",
        len(jobs),
        "seconds",
        round(time.monotonic() - start, 2),
    )
    return result, mats


meshes, mats = ({}, {}) if undo else load_assets()
if os.getenv("WINTER_IMPORT_ONLY") != "1":
    import runpy

    runpy.run_path(
        str(src / "assemble.py"),
        init_globals=dict(
            data=data, meshes=meshes, undo=undo, old=old, out=out, mats=mats, full=full
        ),
    )
