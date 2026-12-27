"""UE 5.9. Only saves packages mounted from the PE17 content plugin."""

from pathlib import Path
import hashlib, json, os, sys, traceback
import unreal as u

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
from blocks import transform

main = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
out = src.parents[2] / "Saved/PalaceEmbankment"
sys.path.insert(0, str(main / "Scripts/PalaceArt"))
from palette import overrides, palette

bundle = json.loads((out / "layout.json").read_text())
models = bundle["models"]
rows = bundle["rows"]
root = "/PalaceEmbankment"
library = "/Game/Environment/PalaceArt/Finishes/MI_PA_"
lib = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
edit = u.MaterialEditingLibrary


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def stamp(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()[:14]


def load(path):
    ob = lib.load_asset(path)
    assert ob, path
    return ob


def save(ob):
    assert ob.get_path_name().startswith(root + "/")
    assert lib.save_loaded_asset(ob, False), ob.get_path_name()


def finishes():
    recipes = {
        "Club": ("OldLime", "b9b29b", 0.77),
        "Milk": ("Glass", "cfbf93", 0.34),
        "Pearl": ("Limestone", "d4c7b1", 0.72),
        "Butter": ("Pavilion", "d3b88a", 0.73),
        "Ashlar": ("Quay", "936e57", 0.8),
        "Grey": ("Granite", "9d9391", 0.55),
        "Blush": ("OldLime", "c29884", 0.76),
        "Theatre": ("Museum", "c7aa7a", 0.77),
    }
    means = json.loads((main / "Saved/Art/means.json").read_text())
    mats = {}
    for s in sorted({i for m in models.values() for i in m["slots"]}):
        if s not in recipes:
            mats[s] = load(library + s)
            continue
        parent, color, rough = recipes[s]
        ref = load(library + parent)
        mean = means[palette[parent][0]]
        rev = stamp(
            [parent, color, rough, mean, lib.get_metadata_tag(ref, "ArtPalette")]
        )
        name = "MI_PE17_" + s + "_" + rev
        folder = root + "/Materials"
        if lib.does_asset_exist(folder + "/" + name):
            mat = load(folder + "/" + name)
        else:
            mat = tools.create_asset(
                name,
                folder,
                u.MaterialInstanceConstant,
                u.MaterialInstanceConstantFactoryNew(),
            )
            assert mat
            edit.set_material_instance_parent(mat, ref)
            v = [
                (int(color[i * 2 : i * 2 + 2], 16) / x) ** 2.2
                for i, x in enumerate(mean)
            ]
            assert edit.set_material_instance_vector_parameter_value(
                mat, "Paint", u.LinearColor(*v, 1.0)
            )
            for key, val in {
                "Rough": rough,
                "Metal": 0.0,
                "Strength": 0.31,
                "Limit": 0.0,
            }.items():
                assert edit.set_material_instance_scalar_parameter_value(mat, key, val)
            edit.update_material_instance(mat)
            lib.set_metadata_tag(mat, "PE17", rev)
            save(mat)
        assert lib.get_metadata_tag(mat, "PE17") == rev
        mats[s] = mat
    bundle["materials"] = {s: m.get_path_name() for s, m in mats.items()}
    return mats


def import_models():
    mats = finishes()
    jobs = {}
    for k, m in models.items():
        rev = stamp(
            [
                m["signature"],
                m["nanite"],
                [bundle["materials"][s] for s in m["slots"]],
                "fbx-v1",
            ]
        )
        folder = root + "/Meshes/" + rev
        m.update(path=folder + "/" + m["name"], rev=rev)
        if lib.does_asset_exist(m["path"]):
            continue
        assert sha(out / m["file"]) == m["hash"]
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
    u.log("PE17 jobs " + str(len(jobs)))
    if jobs:
        u.SystemLibrary.execute_console_command(
            None, "Interchange.FeatureFlags.Import.FBX 0"
        )
        tools.import_asset_tasks(list(jobs.values()))
    for k, m in models.items():
        mesh = load(m["path"])
        table = list(mesh.get_editor_property("static_materials"))
        slots = [str(s.get_editor_property("material_slot_name")) for s in table]
        assert sorted(slots) == m["slots"], (k, slots, m["slots"])
        assert st.get_convex_collision_count(mesh) == m["collision"], (
            k,
            st.get_convex_collision_count(mesh),
            m["collision"],
        )
        if k in jobs:
            for entry, s in zip(table, slots):
                entry.set_editor_property("material_interface", mats[s])
            mesh.set_editor_property("static_materials", table)
            cfg = st.get_nanite_settings(mesh)
            if m["nanite"]:
                cfg.enabled = True
                cfg.keep_percent_triangles = 1.0
                cfg.trim_relative_error = 0.0
                cfg.position_precision = 4
                st.set_nanite_settings(mesh, cfg, True)
            else:
                if cfg.enabled:
                    cfg.enabled = False
                    st.set_nanite_settings(mesh, cfg, True)
                if m["triangles"] >= 140:
                    lod = u.StaticMeshReductionOptions()
                    lod.set_editor_property("auto_compute_lod_screen_size", False)
                    lod.set_editor_property(
                        "reduction_settings",
                        [
                            u.StaticMeshReductionSettings(
                                percent_triangles=f, screen_size=s
                            )
                            for f, s in [(1.0, 1.0), (0.56, 0.048), (0.24, 0.016)]
                        ],
                    )
                    assert st.set_lods_with_notification(mesh, lod, True) == 3
            lib.set_metadata_tag(mesh, "PE17", m["rev"])
            save(mesh)
        assert all(mesh.get_material(i) == mats[s] for i, s in enumerate(slots))
        assert lib.get_metadata_tag(mesh, "PE17") == m["rev"]
        m["ue_lods"] = [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]
        assert (
            m["ue_lods"][0] > 0 and st.get_nanite_settings(mesh).enabled == m["nanite"]
        )
        u.log("PE17 checked " + str((k, m["ue_lods"], m["collision"])))
    (out / "imported.json").write_text(json.dumps(bundle, ensure_ascii=False))


def spawn(cls, label, p, rot=None):
    assert editor.get_editor_world().get_path_name().startswith(root + "/")
    a = actors.spawn_actor_from_class(cls, u.Vector(*p), rot or u.Rotator())
    assert a, label
    a.set_actor_label("PE17_" + label)
    a.set_folder_path("PE17/" + label.split("_")[0])
    a.set_editor_property("tags", ["PE17", label])
    return a


def geo(label, p, yaw, mesh):
    a = spawn(u.StaticMeshActor, label, p, u.Rotator(yaw=yaw))
    c = a.static_mesh_component
    c.set_mobility(u.ComponentMobility.STATIC)
    c.set_static_mesh(mesh)
    c.set_collision_profile_name("BlockAll")
    return a, c


def place(preview):
    bp = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
    assert bp
    for key, r in rows.items():
        if not preview and r["mode"] != "candidate":
            continue
        if "asset" in r:
            a, c = geo("Ref_" + key, r["pivot_cm"], 0, load(r["asset"]))
            lookup = overrides[r["NEV_ID"]]
            for i, slot in enumerate(c.get_material_slot_names()):
                if str(slot) in lookup:
                    c.set_material(i, load(library + lookup[str(slot)]))
            continue
        a, c = geo(
            key + "_Shell", r["pivot_cm"], r["yaw"], load(models[r["model"]]["path"])
        )
        for part, instances in r["groups"].items():
            b = spawn(bp, key + "_" + part, r["pivot_cm"], u.Rotator(yaw=r["yaw"]))
            b.root_component.set_mobility(u.ComponentMobility.STATIC)
            ism = b.get_component_by_class(u.InstancedStaticMeshComponent)
            ism.modify()
            ism.set_mobility(u.ComponentMobility.STATIC)
            ism.set_static_mesh(load(models[part]["path"]))
            ism.set_collision_profile_name("NoCollision")
            stop = (
                52000
                if part in ("Sash", "Fan")
                else 19000 if part in ("Urn", "Muse", "Scroll") else 12500
            )
            ism.set_cull_distances(stop - 2100, stop)
            ts = []
            for x, y, z, yaw, sx, sy, sz in instances:
                t = u.Transform()
                t.translation = u.Vector(*transform(r, (x, y, z)))
                t.rotation = u.Rotator(yaw=yaw + r["yaw"]).quaternion()
                t.scale3d = u.Vector(sx, sy, sz)
                ts.append(t)
            ism.add_instances(ts, False, True, False)
            assert ism.get_instance_count() == len(ts)
    if preview:
        a, c = geo(
            "Studio_Floor", [75500, 34500, -52], 60, load("/Engine/BasicShapes/Cube")
        )
        a.set_actor_scale3d(u.Vector(1660, 940, 1.04))
        c.set_material(0, load(library + "Square"))
        a = spawn(
            u.DirectionalLight,
            "Studio_Sun",
            [79100, 31900, 5000],
            u.Rotator(pitch=-31, yaw=119),
        )
        sun = a.get_component_by_class(u.DirectionalLightComponent)
        sun.set_mobility(u.ComponentMobility.MOVABLE)
        sun.set_editor_property("atmosphere_sun_light", True)
        sun.set_intensity(8.7)
        spawn(u.SkyAtmosphere, "Studio_Air", [0, 0, 0])
        a = spawn(u.SkyLight, "Studio_Sky", [80300, 31000, 6000])
        sky = a.get_component_by_class(u.SkyLightComponent)
        sky.set_mobility(u.ComponentMobility.MOVABLE)
        sky.set_editor_property("real_time_capture", True)
        sky.set_intensity(1.13)
        r = rows["18"]
        spawn(
            u.PlayerStart,
            "Studio_Start",
            transform(r, (31, -19, 1.12)),
            u.Rotator(yaw=r["yaw"] + 65),
        )


def check():
    world = editor.get_editor_world()
    assert world.get_path_name().startswith(root + "/")
    args = [u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, False]

    def capsule(a, b):
        return bool(
            u.SystemLibrary.capsule_trace_single(
                world, u.Vector(*a), u.Vector(*b), 42, 90, *args
            )
        )

    report = {}
    for k, r in rows.items():
        if r["mode"] != "candidate":
            continue
        tests = {}
        if k != "06G":
            for j, fraction in enumerate((0.18, 0.5, 0.89)):
                x = fraction * r["width_m"]
                tests["wall" + str(j)] = capsule(
                    transform(r, (x, -5, 1.1)), transform(r, (x, 3.8, 1.1))
                )
            tests["frontage"] = not capsule(
                transform(r, (0.2, -6, 1.15)),
                transform(r, (r["width_m"] - 0.2, -6, 1.15)),
            )
        if r.get("passage_cm"):
            a, b = r["passage_cm"]
            dx = b[0] - a[0]
            dy = b[1] - a[1]
            m = (dx**2 + dy**2) ** 0.5
            for offset in [-89, 0, 89]:

                def point(f):
                    return [
                        a[0] + (f * dx - offset * dy) / m,
                        a[1] + (f * dy + offset * dx) / m,
                        112,
                    ]

                tests["gate" + str(offset)] = not capsule(point(-110), point(m + 110))
        report[k] = tests
    result = {
        a.get_actor_label(): a
        for a in actors.get_all_level_actors()
        if a.get_actor_label().startswith("PE17_")
    }
    total = 0
    for k, r in rows.items():
        for part, poses in r.get("groups", {}).items():
            c = result["PE17_" + k + "_" + part].get_component_by_class(
                u.InstancedStaticMeshComponent
            )
            assert c.get_instance_count() == len(poses)
            total += len(poses)
    (out / "probes.json").write_text(
        json.dumps(dict(actors=len(result), instances=total, checks=report), indent=2)
    )
    u.log(
        "PE17 physics "
        + str([(k, f) for k, v in report.items() for f, x in v.items() if not x])
    )


def run():
    assert main == Path(os.environ["PE_MAIN"]).resolve()
    assert (
        json.loads((main / "Saved/Architecture/Integration.lock").read_text())["owner"]
        == "PE17"
    )
    assert (
        st and actors and editor and lv
    ), "Use -ExecutePythonScript with editor subsystems"
    import_models()
    for name in ["Buildings", "Review"]:
        target = root + "/Levels/L_PE17_" + name
        if lib.does_asset_exist(target):
            assert lv.load_level(target)
        else:
            assert lv.new_level(target, False)
        current = editor.get_editor_world()
        assert current.get_path_name().startswith(target + ".")
        present = [
            a
            for a in actors.get_all_level_actors()
            if a.get_actor_label().startswith("PE17_")
        ]
        version = stamp(
            ["placement-v1", rows, {k: m["rev"] for k, m in models.items()}]
        )
        if present:
            assert any(
                "PE17_" + version == a.get_actor_label() for a in present
            ), "Existing level differs. Use a new versioned level."
        else:
            place(name == "Review")
            spawn(u.TargetPoint, version, rows["32"]["pivot_cm"])
            assert lv.save_current_level()
        u.log("PE17 saved " + target)
    check()
    u.log("PE17 DONE")


try:
    run()
except Exception:
    u.log_error("PE17 FAILED " + traceback.format_exc())
    raise
