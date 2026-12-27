"""UE 5.9 Editor Python. Only writes owned AP17 assets and the isolated demo level."""

from pathlib import Path
import unreal as u
import sys, json, hashlib, time

start = time.monotonic()
project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
src = project / "Scripts/PalaceArt/AnichkovPalace"
sys.path.insert(0, str(src))
out = project / "Saved/AnichkovPalace"
dest = "/Game/Environment/PalaceArt/AnichkovPalace"
lib = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
edit = u.MaterialEditingLibrary
sub = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
worlds = u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert (
    worlds.get_editor_world().get_path_name().startswith("/Engine/Maps/Entry.")
), "Start in /Engine/Maps/Entry only"
models = json.loads((out / "source.json").read_text())


def sha(b):
    return hashlib.sha256(b).hexdigest()


def stamp(v):
    return sha(json.dumps(v, sort_keys=True).encode())


def setp(obj, **fields):
    for k, v in fields.items():
        obj.set_editor_property(k, v)
    return obj


def asset(path):
    assert path.startswith(dest + "/")
    return lib.load_asset(path) if lib.does_asset_exist(path) else None


def check(path, key):
    ob = asset(path)
    if not ob:
        return None
    old = lib.get_metadata_tag(ob, "AP17")
    assert old, ("Asset without AP17 signature", path)
    return ob if old == key else None


def save(ob, key):
    assert ob.get_path_name().startswith(dest + "/")
    lib.set_metadata_tag(ob, "AP17", key)
    assert lib.save_loaded_asset(ob, False)


def task(path, file):
    job = u.AssetImportTask()
    job.filename = str(file)
    job.automated = True
    job.destination_path = path.rsplit("/", 1)[0]
    job.save = False
    job.replace_existing = bool(asset(path))
    job.replace_existing_settings = True
    return job


def textures():
    tex = {}
    jobs = {}
    info = json.loads((out / "textures.json").read_text())
    for fname, key in info["files"].items():
        assert sha((out / fname).read_bytes()) == key
        path = dest + "/Materials/" + Path(fname).stem
        if not check(path, key):
            jobs[path] = task(path, out / fname)
    if jobs:
        tools.import_asset_tasks(list(jobs.values()))
    types = u.TextureCompressionSettings
    for fname, key in info["files"].items():
        path = dest + "/Materials/" + Path(fname).stem
        t = asset(path)
        k = Path(fname).stem.split("_")[-1]
        assert isinstance(t, u.Texture2D), path
        if path in jobs:
            setp(
                t,
                compression_settings=dict(
                    C=types.TC_DEFAULT, N=types.TC_NORMALMAP, ORM=types.TC_MASKS
                )[k],
                srgb=k == "C",
            )
            save(t, key)
        tex[Path(fname).stem.split("_")[-2], k] = t
    print("AP17 textures", len(jobs))
    return tex, info


def materials():
    tex, info = textures()
    path = "/Game/Environment/PalaceArt/M_PA_Masonry"
    mat = lib.load_asset(path)
    assert mat
    result = {}
    for name, params in info["spec"].items():
        tile, color, size, rough, metal, depth, kind = params
        key = stamp(
            [
                path,
                lib.get_metadata_tag(mat, "ArtShader"),
                params,
                [v for f, v in info["files"].items() if "_" + tile + "_" in f],
            ]
        )
        n = "MI_AP17_" + name + "_" + key[:10]
        p = dest + "/Materials/" + n
        if not check(p, key):
            assert not asset(p)
            mi = tools.create_asset(
                n,
                dest + "/Materials",
                u.MaterialInstanceConstant,
                u.MaterialInstanceConstantFactoryNew(),
            )
            edit.set_material_instance_parent(mi, mat)
            rgb = [(int(color[i : i + 2], 16) / 255.0) ** 2.2 for i in [0, 2, 4]]
            assert edit.set_material_instance_vector_parameter_value(
                mi, "Paint", u.LinearColor(*rgb, 1)
            )
            for k, v in dict(
                Metres=size,
                Rough=rough,
                Metal=metal,
                Strength=depth,
                Kind=kind,
                Limit=0,
            ).items():
                assert edit.set_material_instance_scalar_parameter_value(
                    mi, k, float(v)
                ), k
            for k, c in dict(Tile="C", Bump="N", Packed="ORM").items():
                assert edit.set_material_instance_texture_parameter_value(
                    mi, k, tex[tile, c]
                ), k
            edit.update_material_instance(mi)
            save(mi, key)
        result[name] = asset(p)
        assert result[name].get_editor_property("parent") == mat
    return result


def lod_spec(k):
    # Automatic reduction at 22% removed roof stacks and deformed the court ranges.
    # Limit the exception to the affected shells. Repeated small details stay inexpensive.
    silhouette = {
        "NorthOffice",
        "SouthOffice",
        "Residence",
        "Stables",
        "Power",
        "RearWing",
        "ServiceArc",
        "Laundry",
    }
    return [(1.0, 1.0), (0.52, 0.22), (0.425 if k in silhouette else 0.22, 0.066)]


def import_meshes(mats):
    jobs = {}
    paths = {}
    hashes = {}
    for k, row in models.items():
        hashes[k] = stamp(
            [
                row["geometry"],
                "FBX-UCX-LOD-v2",
                [mats[t].get_path_name() for t in row["slots"]],
            ]
        )
        p = dest + "/Meshes/" + hashes[k][:12] + "/" + row["mesh"]
        paths[k] = p
        file = out / (row["mesh"] + ".fbx")
        assert sha(file.read_bytes()) == row["fbx"]
        if check(p, hashes[k]):
            continue
        ui = u.FbxImportUI()
        ui.automated_import_should_detect_type = False
        ui.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        ui.import_as_skeletal = ui.import_animations = ui.import_textures = (
            ui.import_materials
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
        jobs[k] = task(p, file)
        jobs[k].options = ui
    if jobs:
        u.SystemLibrary.execute_console_command(
            None, "Interchange.FeatureFlags.Import.FBX 0"
        )
        tools.import_asset_tasks(list(jobs.values()))
    pending = []
    result = {}
    for k, row in models.items():
        mesh = asset(paths[k])
        assert isinstance(mesh, u.StaticMesh), paths[k]
        box = mesh.get_bounding_box()
        error = max(
            abs(a - b)
            for pt, bound in zip([box.min, box.max], row["bounds"])
            for a, b in zip([pt.x, pt.y, pt.z], bound)
        )
        count = sub.get_convex_collision_count(mesh)
        assert count == len(row["ucx"]), (k, count, len(row["ucx"]))
        slots = [
            str(s.get_editor_property("material_slot_name"))
            for s in mesh.get_editor_property("static_materials")
        ]
        assert sorted(slots) == sorted(row["slots"]), (k, slots, row["slots"])
        if k in jobs:
            assert error < 1, (k, error, box, row["bounds"])
            assert abs(mesh.get_num_triangles(0) - row["triangles"]) <= max(
                2, 0.005 * row["triangles"]
            ), k
            # Commit the whole slot array in one editor notification, not one build per material.
            assigned = list(mesh.get_editor_property("static_materials"))
            for entry, t in zip(assigned, slots):
                entry.set_editor_property("material_interface", mats[t])
            mesh.set_editor_property("static_materials", assigned)
        settings = lod_spec(k)
        reduction_key = stamp(settings)
        # Earlier AP17 meshes used a uniform 22% at LOD2. Geometry and UCX are independent.
        current_reduction = lib.get_metadata_tag(mesh, "AP17Reduction") or stamp(
            lod_spec("Default")
        )
        if k in jobs or current_reduction != reduction_key:
            assert k in jobs or check(paths[k], hashes[k])
            mesh.modify()
            opts = u.StaticMeshReductionOptions()
            opts.auto_compute_lod_screen_size = False
            opts.reduction_settings = [
                u.StaticMeshReductionSettings(percent_triangles=f, screen_size=s)
                for f, s in settings
            ]
            assert sub.set_lods_with_notification(mesh, opts, True) == 3, k
            lib.set_metadata_tag(mesh, "AP17", hashes[k])
            lib.set_metadata_tag(mesh, "AP17Reduction", reduction_key)
            pending.append(mesh)
        assert all(mesh.get_material(i) == mats[t] for i, t in enumerate(slots)), k
        assert mesh.get_num_lods() == 3, k
        lod = [mesh.get_num_triangles(i) for i in range(3)]
        assert 0 < lod[2] <= lod[1] <= lod[0], (k, lod)
        assert sub.get_convex_collision_count(mesh) == count
        result[k] = dict(
            bounds_error_cm=error,
            path=paths[k],
            lod=lod,
            lod_parameters=settings,
            reduction_revision=reduction_key,
            materials=[mats[t].get_path_name().split(".")[0] for t in slots],
            ucx=count,
            revision=hashes[k],
            vertices=[mesh.get_num_vertices(i) for i in range(3)],
        )
        print("AP17 mesh", k, lod, count, error)
    if pending:
        assert lib.save_loaded_assets(pending, False)
    print(
        "AP17 meshes saved",
        len(pending),
        "new FBX",
        len(jobs),
        "cache hits",
        len(models) - len(jobs),
        "seconds",
        time.monotonic() - start,
    )
    return result


def template():
    name = "BP_AP17_Instances"
    p = dest + "/" + name
    version = stamp(name)
    if not check(p, version):
        assert not asset(p)
        bp = tools.create_asset(
            name, dest, u.Blueprint, setp(u.BlueprintFactory(), parent_class=u.Actor)
        )
        subs = u.get_engine_subsystem(u.SubobjectDataSubsystem)
        handles = subs.k2_gather_subobject_data_for_blueprint(bp)
        _, err = subs.add_new_subobject(
            u.AddNewSubobjectParams(
                parent_handle=handles[0],
                new_class=u.InstancedStaticMeshComponent,
                blueprint_context=bp,
            )
        )
        assert not str(err), err
        u.BlueprintEditorLibrary.compile_blueprint(bp)
        save(bp, version)
    return lib.load_blueprint_class(p)


mats = materials()
inventory = import_meshes(mats)
bp = template()
(out / "import.json").write_text(json.dumps(inventory, indent=2))
print("AP17 IMPORT OK", len(inventory), bp)
if (src / "ap17_demo.py").is_file():
    from ap17_demo import assemble

    assemble(inventory, mats, bp)
print("AP17 FINISH", time.monotonic() - start)
