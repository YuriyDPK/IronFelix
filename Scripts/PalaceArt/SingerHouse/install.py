"""UE 5.9. Only saves packages mounted from the SG17 content plugin."""

from pathlib import Path
import hashlib, json, os, sys, traceback
import unreal as u

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
from blocks import transform

main = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
out = src.parents[2] / "Saved/SingerHouse"
sys.path.insert(0, str(main / "Scripts/PalaceArt"))
from palette import palette

bundle = json.loads((out / "layout.json").read_text())
models = bundle["models"]
rows = bundle["rows"]
root = "/SingerHouse"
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


def show_glass():
    folder = root + "/Materials"
    name = "M_SG17_ShowGlass_01"

    def persist(mat):
        edit.set_material_usage(mat, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
        edit.recompile_material(mat)
        lib.set_metadata_tag(mat, "SG17", "storefront-ism-01")
        save(mat)
        return mat

    if lib.does_asset_exist(folder + "/" + name):
        mat = load(folder + "/" + name)
        if lib.get_metadata_tag(mat, "SG17") == "storefront-ism-01":
            return mat
        assert "-SG17StageTest" not in u.SystemLibrary.get_command_line()
        return persist(mat)
    mat = tools.create_asset(name, folder, u.Material, u.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", u.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property(
        "translucency_lighting_mode",
        u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING,
    )

    def prop(expr, name):
        assert edit.connect_material_property(
            expr, "", getattr(u.MaterialProperty, "MP_" + name)
        )

    tint = edit.create_material_expression(
        mat, u.MaterialExpressionConstant3Vector, -470, -250
    )
    tint.set_editor_property("constant", u.LinearColor(0.146, 0.224, 0.251, 1))
    prop(tint, "BASE_COLOR")
    rough = edit.create_material_expression(mat, u.MaterialExpressionConstant, -320, 40)
    rough.set_editor_property("r", 0.114)
    prop(rough, "ROUGHNESS")
    fr = edit.create_material_expression(mat, u.MaterialExpressionFresnel, -470, 231)
    fr.set_editor_property("base_reflect_fraction", 0.195)
    fr.set_editor_property("exponent", 3.49)
    prop(fr, "OPACITY")
    return persist(mat)


def finishes():
    recipes = json.loads((src / "finishes.json").read_text())
    means = json.loads((main / "Saved/Art/means.json").read_text())
    mats = {}
    for s in sorted({i for m in models.values() for i in m["slots"]}):
        if s == "ShowGlass":
            mats[s] = show_glass()
            continue
        if s not in recipes:
            mats[s] = load(library + s)
            continue
        parent, color, rough, metal, strength = recipes[s]
        ref = load(library + parent)
        mean = means[palette[parent][0]]
        rev = stamp(
            [
                parent,
                color,
                rough,
                metal,
                strength,
                mean,
                lib.get_metadata_tag(ref, "ArtPalette"),
            ]
        )
        name = "MI_SG17_" + s + "_" + rev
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
                "Metal": metal,
                "Strength": strength,
                "Limit": 0.0,
            }.items():
                assert edit.set_material_instance_scalar_parameter_value(mat, key, val)
            edit.update_material_instance(mat)
            lib.set_metadata_tag(mat, "SG17", rev)
            save(mat)
        assert lib.get_metadata_tag(mat, "SG17") == rev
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
    u.log("SG17 jobs " + str(len(jobs)))
    if "-SG17StageTest" in u.SystemLibrary.get_command_line():
        assert not jobs, "Verification may not import assets"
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
            lib.set_metadata_tag(mesh, "SG17", m["rev"])
            save(mesh)
        assert all(mesh.get_material(i) == mats[s] for i, s in enumerate(slots))
        assert lib.get_metadata_tag(mesh, "SG17") == m["rev"]
        m["ue_lods"] = [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]
        assert (
            m["ue_lods"][0] > 0 and st.get_nanite_settings(mesh).enabled == m["nanite"]
        )
        u.log("SG17 checked " + str((k, m["ue_lods"], m["collision"])))
    (out / "imported.json").write_text(json.dumps(bundle, ensure_ascii=False))


def spawn(cls, label, p, rot=None):
    assert editor.get_editor_world().get_path_name().startswith(root + "/")
    a = actors.spawn_actor_from_class(cls, u.Vector(*p), rot or u.Rotator())
    assert a, label
    a.set_actor_label("SG17_" + label)
    a.set_folder_path("SG17/" + label.split("_")[0])
    a.set_editor_property("tags", ["SG17", label])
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
            if part in ("Machine", "Mask", "Lantern", "Company"):
                ism.set_cull_distances(12500, 15000)
            if part == "Pane":
                ism.set_cast_shadow(False)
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
            "Studio_Floor", [-9850, 56500, -35.5], 60, load("/Engine/BasicShapes/Cube")
        )
        a.set_actor_scale3d(u.Vector(360, 360, 1.04))
        c.set_material(0, load(library + "Square"))
        a = spawn(
            u.DirectionalLight,
            "Studio_Sun",
            [-13700, 60700, 5000],
            u.Rotator(pitch=-29, yaw=-38),
        )
        sun = a.get_component_by_class(u.DirectionalLightComponent)
        sun.set_mobility(u.ComponentMobility.MOVABLE)
        sun.set_editor_property("atmosphere_sun_light", True)
        sun.set_intensity(8.7)
        spawn(u.SkyAtmosphere, "Studio_Air", [0, 0, 0])
        a = spawn(u.SkyLight, "Studio_Sky", [-9320, 58700, 6000])
        sky = a.get_component_by_class(u.SkyLightComponent)
        sky.set_mobility(u.ComponentMobility.MOVABLE)
        sky.set_editor_property("real_time_capture", True)
        sky.set_intensity(1.13)
        r = rows["E28"]
        spawn(
            u.PlayerStart,
            "Studio_Start",
            transform(r, (33, 35, 1.36)),
            u.Rotator(yaw=r["yaw"] - 111, pitch=19),
        )


def check():
    world = editor.get_editor_world()
    assert world.get_path_name().startswith(root + "/")
    args = [u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE, False]

    def capsule(a, b):
        return bool(
            u.SystemLibrary.capsule_trace_single(
                world, u.Vector(*a), u.Vector(*b), 42, 90, *args
            )
        )

    r = rows["E28"]

    def hit(a, b):
        return capsule(transform(r, (*a, 1.195)), transform(r, (*b, 1.195)))

    tests = {
        "SouthL": hit((12.79, 3), (12.79, -1.7)),
        "SouthR": hit((13.81, 3), (13.81, -1.7)),
        "Corner": hit((31, 1.37), (27, -2.61)),
        "OutsideNevsky": not hit((0.3, 1.39), (31.11, 1.39)),
        "OutsideCanal": not hit((31.11, 1.39), (29, -53.7)),
        "GateNorthPier": hit((30, -50.73), (26, -50.73)),
        "GateSouthPier": hit((30, -45.52), (26, -45.52)),
        "Court": not hit((12, -42.08), (12, -51.35)),
        "CourtWest": hit((10, -51), (5, -51)),
        "GateHeader": capsule(
            transform(r, (31, -48.18, 5.64)), transform(r, (25, -48.18, 5.64))
        ),
    }
    for i, axis in enumerate(r["axes"]):
        if axis["kind"] != "Shop":
            continue
        x, y, _ = axis["center_cm"]
        tests["Glass" + str(i)] = (
            capsule((x - 280, y + 129, 119), (x + 206, y - 150, 119))
            if axis["facade"] == "Nevsky"
            else capsule((x - 99, y + 216, 119), (x + 88, y - 210, 119))
        )
    for j in [-1, 0, 1]:
        tests["Passage" + str(j)] = not hit(
            (30.23, -48.302 + j * 0.8), (16.65, -47.722 + j * 0.8)
        )

    def supported(x, y):
        return capsule(transform(r, (x, y, 1.594)), transform(r, (x, y, 0.594)))

    for i, (x, y) in enumerate([(12.98, 0.96), (30.5, 0.4), (24, -48), (14, -47)]):
        tests["Floor" + str(i)] = supported(x, y)
    report = {"E28": tests}
    result = {
        a.get_actor_label(): a
        for a in actors.get_all_level_actors()
        if a.get_actor_label().startswith("SG17_")
    }
    leaves = [result["SG17_" + key + "_Shell"] for key in ["BankL", "BankR", "CornerL"]]
    try:
        for actor in leaves:
            actor.set_actor_enable_collision(False)
        tests["BankSocketClear"] = not hit((13.264, 1.21), (13.264, -2.46))
        tests["CornerSocketClear"] = not hit((30.3, 0.764), (27.28, -2.301))
    finally:
        for actor in leaves:
            actor.set_actor_enable_collision(True)
    tests["Restored"] = hit((13.264, 1.21), (13.264, -2.46)) and hit(
        (30.3, 0.764), (27.28, -2.301)
    )
    total = 0
    for k, r in rows.items():
        for part, poses in r.get("groups", {}).items():
            c = result["SG17_" + k + "_" + part].get_component_by_class(
                u.InstancedStaticMeshComponent
            )
            assert c.get_instance_count() == len(poses)
            total += len(poses)
    (out / "probes.json").write_text(
        json.dumps(dict(actors=len(result), instances=total, checks=report), indent=2)
    )
    u.log(
        "SG17 physics "
        + str([(k, f) for k, v in report.items() for f, x in v.items() if not x])
    )


def run():
    assert main == Path(os.environ["PE_MAIN"]).resolve()
    assert (
        json.loads((main / "Saved/Architecture/Integration.lock").read_text())["owner"]
        == "SG17"
    )
    assert (
        st and actors and editor and lv
    ), "Use -ExecutePythonScript with editor subsystems"
    import_models()
    for name in ["Buildings", "Review"]:
        target = root + "/Levels/L_SG17_" + name
        if lib.does_asset_exist(target):
            assert lv.load_level(target)
        else:
            assert "-SG17StageTest" not in u.SystemLibrary.get_command_line()
            assert lv.new_level(target, False)
        current = editor.get_editor_world()
        assert current.get_path_name().startswith(target + ".")
        present = [
            a
            for a in actors.get_all_level_actors()
            if a.get_actor_label().startswith("SG17_")
        ]
        version = stamp(
            ["placement-v1", rows, {k: m["rev"] for k, m in models.items()}]
        )
        if present:
            assert any(
                "SG17_" + version == a.get_actor_label() for a in present
            ), "Existing level differs. Use a new versioned level."
        else:
            assert "-SG17StageTest" not in u.SystemLibrary.get_command_line()
            place(name == "Review")
            spawn(u.TargetPoint, version, rows["E28"]["pivot_cm"])
            assert lv.save_current_level()
        u.log("SG17 validated " + target)
    check()
    assert all(json.loads((out / "probes.json").read_text())["checks"]["E28"].values())
    u.log("SG17 DONE")


try:
    run()
except Exception:
    u.log_error("SG17 FAILED " + traceback.format_exc())
    raise
