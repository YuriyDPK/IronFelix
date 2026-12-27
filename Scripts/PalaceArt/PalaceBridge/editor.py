"""Only the private PB17 package tree is writable in this editor entry point."""

from pathlib import Path
import sys, time
import unreal as u

sys.path.insert(0, str(Path(__file__).parent))
from bridge import *

stage = os.environ["PB17_MODE"]
logdir = OUT / os.environ["PB17_RUN"]
assert (PROJECT / "Saved/Architecture/Integration.lock").read_text() == os.environ["PB17_TAG"]
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == PROJECT
assert (PROJECT / "Content" / BASE[6:]).samefile(ROOT / "Content" / BASE[6:])
data = read(DOC / "layout.json")
lib = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
mat = u.MaterialEditingLibrary
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
es = u.get_editor_subsystem(u.UnrealEditorSubsystem)


def asset(path):
    return lib.load_asset(path) if lib.does_asset_exist(path) else None


def save(x):
    assert x.get_path_name().startswith(BASE + "/")
    assert lib.save_loaded_asset(x, False), x


def task(file, folder):
    t = u.AssetImportTask()
    t.filename = str(file)
    t.destination_path = folder
    t.automated = True
    t.save = False
    return t


def finishes():
    # Keep the parent and library textures immutable. All new instances belong to PB17.
    src = read(OUT / "tiles.json")
    folder = BASE + "/Tiles/" + src["version"]
    pending = []
    for name, digest in src["files"].items():
        file = OUT / "Tiles" / src["version"] / name
        assert sha(file) == digest
        if not asset(folder + "/" + file.stem):
            pending.append(task(file, folder))
    if pending:
        tools.import_asset_tasks(pending)
    for t in pending:
        tex = asset(folder + "/" + Path(t.filename).stem)
        assert tex, t.imported_object_paths
        role = tex.get_name().split("_")[-1]
        cfg = u.TextureCompressionSettings
        tex.set_editor_property(
            "compression_settings", dict(C=cfg.TC_DEFAULT, N=cfg.TC_NORMALMAP, ORM=cfg.TC_MASKS)[role]
        )
        tex.set_editor_property("srgb", role == "C")
        save(tex)
    parent = asset(ART + "/M_PA_Masonry")
    assert parent
    specs = {
        "EndGrain": (None, (0.83, 0.81, 0.76), 0.68, 0, 0.54, 9),
        "Plank": (None, (0.83, 0.85, 0.82), 0.73, 0, 0.62, 9),
        "Oak": ("dark_wooden_planks", (1.03, 0.96, 0.87), 0.71, 0, 0.4, 0),
        "Post": ("dark_wooden_planks", (0.65, 0.62, 0.56), 0.76, 0, 0.36, 0),
        "Ply": ("dark_wooden_planks", (1.32, 1.26, 1.14), 0.75, 0, 0.13, 0),
        "Polished": ("Cast", (0.55, 0.53, 0.49), 0.30, 0.72, 0.10, 0),
        "Porcelain": ("Cast", (1.6, 1.49, 1.28), 0.35, 0.03, 0.12, 0),
        "Green": ("Cast", (0.081, 0.137, 0.126), 0.53, 0.37, 0.31, 0),
        "Edge": ("Cast", (0.133, 0.192, 0.172), 0.43, 0.57, 0.28, 0),
    }
    result = {k: asset(ART + "/Finishes/MI_PA_" + k) for k in ("Iron", "Granite", "Quay", "Bronze")}
    for k, (tile, col, rough, met, relief, mode) in specs.items():
        key = hashlib.sha256(str((specs[k], src["version"] if not tile else tile)).encode()).hexdigest()[
            :10
        ]
        name = "MI_PB17_" + k + "_" + key
        path = BASE + "/Materials"
        mi = asset(path + "/" + name)
        if not mi:
            mi = tools.create_asset(
                name, path, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()
            )
            mat.set_material_instance_parent(mi, parent)
            for pin, role in [("Tile", "C"), ("Bump", "N"), ("Packed", "ORM")]:
                prefix = ART + "/Tiles/T_PA_" + tile if tile else folder + "/T_PB17_" + k
                texture = asset(prefix + "_" + role)
                assert texture and mat.set_material_instance_texture_parameter_value(mi, pin, texture), (
                    prefix
                )
            assert mat.set_material_instance_vector_parameter_value(mi, "Paint", u.LinearColor(*col, 1))
            for pin, num in dict(
                Rough=rough, Metal=met, Strength=relief, Kind=mode, Metres=1.94, Limit=0
            ).items():
                assert mat.set_material_instance_scalar_parameter_value(mi, pin, float(num)), pin
            mat.update_material_instance(mi)
            save(mi)
        result[k] = mi
    print("PB17_MATERIALS", len(pending), len(result))
    return result


def meshes():
    finishes_by_slot = finishes()
    pending = []
    for k, s in data["models"].items():
        if asset(s["path"]):
            continue
        file = OUT / "FBX" / s["file"]
        assert sha(file) == s["sha256"]
        t = task(file, s["path"].rsplit("/", 1)[0])
        t.destination_name = s["name"]
        ui = u.FbxImportUI()
        ui.automated_import_should_detect_type = False
        ui.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        ui.import_as_skeletal = ui.import_animations = ui.import_textures = ui.import_materials = False
        ui.import_mesh = True
        cfg = ui.static_mesh_import_data
        cfg.combine_meshes = False
        cfg.auto_generate_collision = False
        cfg.generate_lightmap_u_vs = False
        cfg.one_convex_hull_per_ucx = True
        cfg.transform_vertex_to_absolute = True
        cfg.convert_scene = True
        cfg.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
        t.options = ui
        pending.append(t)
    print("PB17_IMPORT", len(pending))
    if pending:
        u.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    if pending:
        tools.import_asset_tasks(pending)
    stats = {}
    for k, s in data["models"].items():
        mesh = asset(s["path"])
        assert mesh, (k, s["path"])
        slots = [
            str(i.get_editor_property("material_slot_name"))
            for i in mesh.get_editor_property("static_materials")
        ]
        assert sorted(slots) == s["slots"], (k, slots, s["slots"])
        assert st.get_convex_collision_count(mesh) == s["collision"], (
            k,
            st.get_convex_collision_count(mesh),
            s["collision"],
        )
        if lib.get_metadata_tag(mesh, "PB17") != s["hash"]:
            table = list(mesh.get_editor_property("static_materials"))
            for entry, label in zip(table, slots):
                entry.set_editor_property("material_interface", finishes_by_slot[label])
            mesh.set_editor_property("static_materials", table)
            if s["triangles"] >= 180 and mesh.get_num_lods() == 1:
                red = u.StaticMeshReductionOptions()
                red.set_editor_property("auto_compute_lod_screen_size", False)
                cuts = [(1, 1), (0.62, 0.27), (0.32, 0.08)]
                red.set_editor_property(
                    "reduction_settings",
                    [
                        u.StaticMeshReductionSettings(percent_triangles=float(v), screen_size=float(size))
                        for v, size in cuts
                    ],
                )
                assert st.set_lods_with_notification(mesh, red, True) == 3, k
            lib.set_metadata_tag(mesh, "PB17", s["hash"])
            save(mesh)
        counts = [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]
        print("PB17_MESH", k, counts, s["collision"], mesh.get_bounds().origin)
        stats[k] = dict(
            lods=counts,
            hulls=st.get_convex_collision_count(mesh),
            materials=[mesh.get_material(i).get_path_name().split(".")[0] for i in range(len(slots))],
        )
    write(DOC / "mesh_stats.json", stats)
    name = "BP_PB17_Leaf"
    if not asset(BASE + "/" + name):
        factory = u.BlueprintFactory()
        factory.set_editor_property("parent_class", u.StaticMeshActor)
        bp = tools.create_asset(name, BASE, u.Blueprint, factory)
        assert bp
        u.BlueprintEditorLibrary.compile_blueprint(bp)
        save(bp)


if stage == "import":
    meshes()
else:
    import study

    if stage == "study" and any(not asset(m["path"]) for m in data["models"].values()):
        meshes()
    study.build(data, stage, logdir)
    if stage == "verify":
        import rehearsal, traceback

        # The map is loaded, but the physics scene is registered across editor ticks.
        u.EditorPythonScripting.set_keep_python_script_alive(True)
        started = time.monotonic()
        frames = 0

        def ready(dt):
            global frames
            frames += 1
            if frames < 8:
                return
            level = es.get_editor_world()

            def surface(x):
                return u.SystemLibrary.line_trace_single(
                    level,
                    u.Vector(*world(x, 4, z(x) + 0.4)),
                    u.Vector(*world(x, 4, z(x) - 0.3)),
                    u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                    False,
                    [],
                    u.DrawDebugTrace.NONE,
                    False,
                )

            if time.monotonic() - started < 180 and not all(
                surface(x) for x in (-129, -53, -10, 10, 53, 129)
            ):
                return
            u.unregister_slate_post_tick_callback(handle)
            try:
                print("PB17_PHYSICS_READY", frames, round(time.monotonic() - started, 3))
                study.inspect_level(data, stage, logdir)
                rehearsal.rehearse(data)
                study.collision(level, logdir / "Staged")
                print("PB17_OK verify")
            except Exception:
                u.log_error("PB17_CHECK_FAILED " + traceback.format_exc())
            finally:
                u.EditorPythonScripting.set_keep_python_script_alive(False)

        handle = u.register_slate_post_tick_callback(ready)
if stage != "verify":
    print("PB17_OK " + stage)
