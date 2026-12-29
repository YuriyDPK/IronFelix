"""Only the private PF17 package tree is writable in this editor entry point."""

from pathlib import Path
import sys, time
import unreal as u

sys.path.insert(0, str(Path(__file__).parent))
from pf_common import *

stage = os.environ["PF17_MODE"]
logdir = OUT / os.environ["PF17_RUN"]
assert (PROJECT / "Saved/Architecture/Integration.lock").read_text() == os.environ["PF17_TAG"]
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
    parent = asset(ART + "/M_PA_Masonry")
    from effects import build_effects
    from finishes import specs

    result = build_effects(stage, asset, save)
    for k in (
        "Iron",
        "Granite",
        "Glass",
        "Wood",
        "Bronze",
        "Brick",
        "Cobbles",
        "Earth",
        "Rails",
        "Roof",
        "Painted",
    ):
        result[k] = asset(ART + "/Finishes/MI_PA_" + k)
    assert parent and all(result.values())
    for k, (tile, col, rough, met, relief, mode) in specs.items():
        key = hashlib.sha256(str((specs[k], tile)).encode()).hexdigest()[:10]
        name = "MI_PF17_" + k + "_" + key
        path = BASE + "/Materials"
        mi = asset(path + "/" + name)
        if not mi:
            assert stage != "verify", name
            mi = tools.create_asset(
                name, path, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()
            )
            mat.set_material_instance_parent(mi, parent)
            for pin, role in [("Tile", "C"), ("Bump", "N"), ("Packed", "ORM")]:
                prefix = ART + "/Tiles/T_PA_" + tile
                texture = asset(prefix + "_" + role)
                assert texture and mat.set_material_instance_texture_parameter_value(mi, pin, texture), prefix
            assert mat.set_material_instance_vector_parameter_value(mi, "Paint", u.LinearColor(*col, 1))
            for pin, num in dict(
                Rough=rough, Metal=met, Strength=relief, Kind=mode, Metres=1.94, Limit=0
            ).items():
                assert mat.set_material_instance_scalar_parameter_value(mi, pin, float(num)), pin
            mat.update_material_instance(mi)
            save(mi)
        result[k] = mi
    print("PF17_MATERIALS", len(result))
    return result


def meshes():
    finishes_by_slot = finishes()
    pending = []
    for k, s in data["models"].items():
        if asset(s["path"]):
            continue
        assert stage != "verify", s["path"]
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
    print("PF17_IMPORT", len(pending))
    if pending:
        u.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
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
        nanite = k == "Bay"
        if (
            lib.get_metadata_tag(mesh, "PF17") != s["hash"]
            or st.get_nanite_settings(mesh).enabled != nanite
            or any(mesh.get_material(i) != finishes_by_slot[slot] for i, slot in enumerate(slots))
        ):
            assert stage != "verify", k
            table = list(mesh.get_editor_property("static_materials"))
            for entry, label in zip(table, slots):
                entry.set_editor_property("material_interface", finishes_by_slot[label])
            mesh.set_editor_property("static_materials", table)
            if st.get_nanite_settings(mesh).enabled != nanite:
                settings = st.get_nanite_settings(mesh)
                settings.enabled = nanite
                settings.keep_percent_triangles = 1.0
                settings.trim_relative_error = 0.0
                settings.position_precision = 4
                st.set_nanite_settings(mesh, settings, True)
            if (
                not nanite
                and k not in ("Smoke", "Steam", "I_Sparks", "Far_Industry")
                and s["triangles"] >= 180
                and mesh.get_num_lods() == 1
            ):
                red = u.StaticMeshReductionOptions()
                red.set_editor_property("auto_compute_lod_screen_size", False)
                cuts = [(1, 1), (0.53, 0.23), (0.205, 0.077)]
                if k.startswith("W_Birch"):
                    cuts = [(1, 1), (0.37, 0.26), (0.113, 0.125)]
                if k in ("Drive", "Snow"):
                    # Polygon boundaries and shorelines must survive distance.
                    cuts = [(1, 1), (0.91, 0.18), (0.77, 0.054)]
                red.set_editor_property(
                    "reduction_settings",
                    [
                        u.StaticMeshReductionSettings(percent_triangles=float(v), screen_size=float(size))
                        for v, size in cuts
                    ],
                )
                assert st.set_lods_with_notification(mesh, red, True) == 3, k
            lib.set_metadata_tag(mesh, "PF17", s["hash"])
            save(mesh)
        assert all(mesh.get_material(i) == finishes_by_slot[slot] for i, slot in enumerate(slots)), k
        counts = [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]
        print("PF17_MESH", k, counts, s["collision"], mesh.get_bounds().origin)
        stats[k] = dict(
            lods=counts,
            nanite=st.get_nanite_settings(mesh).enabled,
            hulls=st.get_convex_collision_count(mesh),
            materials=[mesh.get_material(i).get_path_name().split(".")[0] for i in range(len(slots))],
        )
    if stage == "verify":
        assert stats == read(DOC / "mesh_stats.json")
        print("PF17_RELOADED", len(stats))
    else:
        write(DOC / "mesh_stats.json", stats)


if stage == "import":
    meshes()
else:
    import study

    meshes()
    study.build(data, stage, logdir)
    if stage in ("verify", "study"):
        import traceback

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
                    u.Vector(*world(x, 36, 0.83)),
                    u.Vector(*world(x, 36, -0.42)),
                    u.TraceTypeQuery.ECC_VISIBILITY,
                    False,
                    [],
                    u.DrawDebugTrace.NONE,
                    False,
                )

            if time.monotonic() - started < 180 and not all(surface(x) for x in (-52, -10, 10, 52)):
                return
            u.unregister_slate_post_tick_callback(handle)
            try:
                print("PF17_PHYSICS_READY", frames, round(time.monotonic() - started, 3))
                study.inspect_level(data, stage, logdir)
                print("PF17_OK " + stage)
            except Exception:
                u.log_error("PF17_CHECK_FAILED " + traceback.format_exc())
            finally:
                u.EditorPythonScripting.set_keep_python_script_alive(False)

        handle = u.register_slate_post_tick_callback(ready)
if stage == "import":
    print("PF17_OK " + stage)
