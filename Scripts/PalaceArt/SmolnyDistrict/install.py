"""UE 5.9. Only saves packages mounted from the SMI17 content plugin."""

from pathlib import Path
import hashlib, json, os, sys, traceback
import unreal as u

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
from base import ue, transform
from routes import checks, stairpoints, anchors, sources, entry, cm, I

main = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
out = src.parents[2] / "Saved/SmolnyDistrict"
sys.path.insert(0, str(main / "Scripts/PalaceArt"))
from palette import palette

bundle = json.loads((out / "layout.json").read_text())
models = bundle["models"]
rows = bundle["rows"]
root = "/SmolnyDistrict"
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
    recipes = json.loads((src / "finishes.json").read_text())
    means = json.loads((main / "Saved/Art/means.json").read_text())
    mats = {}
    for s in sorted({i for m in models.values() for i in m["slots"]}):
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
        name = "MI_SMI17_" + s + "_" + rev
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
            lib.set_metadata_tag(mat, "SMI17", rev)
            save(mat)
        assert lib.get_metadata_tag(mat, "SMI17") == rev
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
    u.log("SMI17 jobs " + str(len(jobs)))
    if "-SMI17StageTest" in u.SystemLibrary.get_command_line():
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
            lib.set_metadata_tag(mesh, "SMI17", m["rev"])
            save(mesh)
        assert all(mesh.get_material(i) == mats[s] for i, s in enumerate(slots))
        assert lib.get_metadata_tag(mesh, "SMI17") == m["rev"]
        m["ue_lods"] = [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]
        assert (
            m["ue_lods"][0] > 0 and st.get_nanite_settings(mesh).enabled == m["nanite"]
        )
        u.log("SMI17 checked " + str((k, m["ue_lods"], m["collision"])))
    (out / "imported.json").write_text(json.dumps(bundle, ensure_ascii=False))


def spawn(cls, label, p, rot=None):
    assert editor.get_editor_world().get_path_name().startswith(root + "/")
    a = actors.spawn_actor_from_class(cls, u.Vector(*p), rot or u.Rotator())
    assert a, label
    a.set_actor_label("SMI17_" + label)
    a.set_folder_path("SMI17/" + label.split("_")[0])
    a.set_editor_property("tags", ["SMI17", label])
    return a


def geo(label, p, yaw, mesh):
    a = spawn(u.StaticMeshActor, label, p, u.Rotator(yaw=yaw))
    c = a.static_mesh_component
    c.set_mobility(u.ComponentMobility.STATIC)
    c.set_static_mesh(mesh)
    c.set_collision_profile_name("BlockAll")
    return a, c


def place(group, name):
    bp = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
    assert bp
    for key, r in group.items():
        a, c = geo(
            key + "_Shell", r["pivot_cm"], r["yaw"], load(models[r["model"]]["path"])
        )
        if not models[r["model"]]["collision"]:
            c.set_collision_profile_name("NoCollision")
        for part, instances in r["groups"].items():
            b = spawn(bp, key + "_" + part, r["pivot_cm"], u.Rotator(yaw=r["yaw"]))
            b.root_component.set_mobility(u.ComponentMobility.STATIC)
            ism = b.get_component_by_class(u.InstancedStaticMeshComponent)
            ism.modify()
            ism.set_mobility(u.ComponentMobility.STATIC)
            ism.set_static_mesh(load(models[part]["path"]))
            ism.set_collision_profile_name("NoCollision")
            if part in ("Campanile", "CornerChurch"):
                ism.set_cull_distances(150000, 170000)
            elif part not in ["Linden0", "Linden1"]:
                ism.set_cull_distances(23000, 28500)
            else:
                ism.set_cull_distances(46000, 51000)
            ts = []
            for x, y, z, yaw, sx, sy, sz in instances:
                t = u.Transform()
                t.translation = u.Vector(*transform(r, (x, y, z)))
                t.rotation = u.Rotator(yaw=yaw + r["yaw"]).quaternion()
                t.scale3d = u.Vector(sx, sy, sz)
                ts.append(t)
            ism.add_instances(ts, False, True, False)
            assert ism.get_instance_count() == len(ts)
    for label, item in anchors(name).items():
        spawn(
            u.TargetPoint,
            "Anchor_" + label,
            item["location_cm"],
            u.Rotator(yaw=item["yaw"]),
        )
    for i, (x, y, z, reach, cd) in enumerate(sources(name)):
        a = spawn(u.PointLight, "Practical_%03d" % i, cm(I, x, y, z))
        bulb = a.get_component_by_class(u.PointLightComponent)
        bulb.set_mobility(u.ComponentMobility.MOVABLE)
        bulb.set_cast_shadows(False)
        bulb.set_editor_property("intensity_units", u.LightUnits.CANDELAS)
        bulb.set_intensity(cd)
        bulb.set_attenuation_radius(reach * 100)
        bulb.set_light_color(u.LinearColor(1, 0.79, 0.55, 1))
    if name in PLAY:
        cube = load("/Engine/BasicShapes/Cube")
        if name in ("Exterior", "Interior"):
            for j, (x, y, l, d) in enumerate(
                [
                    (4389.95, 1131, 660, 0.3),
                    (4786.05, 1131, 660, 0.3),
                    (4588, 801, 0.3, 396),
                    (4588, 1461, 0.3, 396),
                ]
            ):
                a, comp = geo("Studio_Limit_%03d" % j, ue(x, y, 4.6), 0, cube)
                a.set_actor_scale3d(u.Vector(l, d, 10))
                comp.set_cast_shadow(False)
                comp.set_visibility(False, True)
                a.set_actor_hidden_in_game(True)
        a = spawn(
            u.DirectionalLight,
            "Studio_Sun",
            ue(4610, 1100, 61),
            u.Rotator(pitch=-31, yaw=51),
        )
        sun = a.get_component_by_class(u.DirectionalLightComponent)
        sun.set_mobility(u.ComponentMobility.MOVABLE)
        sun.set_editor_property("atmosphere_sun_light", True)
        sun.set_intensity(8.7)
        spawn(u.SkyAtmosphere, "Studio_Air", [0, 0, 0])
        a = spawn(u.SkyLight, "Studio_Sky", ue(4650, 1160, 65))
        sky = a.get_component_by_class(u.SkyLightComponent)
        sky.set_mobility(u.ComponentMobility.MOVABLE)
        sky.set_editor_property("real_time_capture", True)
        sky.set_intensity(1.13)
        loc, yaw = entry(name)
        spawn(u.PlayerStart, "Studio_Start", loc, u.Rotator(yaw=yaw))


PLAY = ["Exterior", "Interior", "Guard", "VRC"]
REPORT = {}


def check(name, group):
    world = editor.get_editor_world()
    assert world.get_path_name().startswith(root + "/")
    args = [u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE, False]

    def capsule(a, b):
        return bool(
            u.SystemLibrary.capsule_trace_single(
                world, u.Vector(*a), u.Vector(*b), 42, 90, *args
            )
        )

    paths, supports = checks(name)
    tests = {
        k: bool(capsule(a, b)) != expected for k, (expected, a, b) in paths.items()
    }
    for k, (x, y, z) in supports.items():
        tests["Ground_" + k] = capsule((x, y, z + 132), (x, y, z + 64))
    for k, stations in stairpoints(name).items():
        for i, (x, y, z) in enumerate(stations):
            tests[k + "_tread_" + str(i)] = bool(
                u.SystemLibrary.line_trace_single(
                    world, u.Vector(x, y, z + 6), u.Vector(x, y, z - 6), *args
                )
            )
            tests[k + "_clear_" + str(i)] = not capsule(
                (x, y, z + 125), (x, y, z + 131)
            )
    report = {name: tests}
    result = {
        a.get_actor_label(): a
        for a in actors.get_all_level_actors()
        if a.get_actor_label().startswith("SMI17_")
    }
    total = 0
    for k, r in group.items():
        for part, poses in r.get("groups", {}).items():
            c = result["SMI17_" + k + "_" + part].get_component_by_class(
                u.InstancedStaticMeshComponent
            )
            assert c.get_instance_count() == len(poses)
            total += len(poses)
    REPORT[name] = dict(actors=len(result), instances=total, checks=tests)
    (out / "probes.json").write_text(json.dumps(REPORT, indent=2))
    u.log(
        "SMI17 physics "
        + str([(k, f) for k, v in report.items() for f, x in v.items() if not x])
    )


def run():
    assert main == Path(os.environ["PE_MAIN"]).resolve()
    assert (
        json.loads((main / "Saved/Architecture/Integration.lock").read_text())["owner"]
        == "SMI17"
    )
    assert (
        st and actors and editor and lv
    ), "Use -ExecutePythonScript with editor subsystems"
    import_models()
    layers = {
        a: [a]
        for a in (
            "Cathedral",
            "Monastery",
            "Institute",
            "Grounds",
            "Closure",
            "Guard",
            "VRC",
        )
    }
    layers.update(
        Story=["Interior"],
        Exterior=[
            "Review",
            "Institute",
            "Cathedral",
            "Monastery",
            "Grounds",
            "Closure",
        ],
        Interior=[
            "Review",
            "Institute",
            "Cathedral",
            "Monastery",
            "Grounds",
            "Interior",
        ],
    )
    for name, lst in layers.items():
        group = {k: r for k, r in rows.items() if r["section"] in lst}
        target = root + "/Levels/L_SMI17_" + name
        if lib.does_asset_exist(target):
            assert lv.load_level(target)
        else:
            assert "-SMI17StageTest" not in u.SystemLibrary.get_command_line()
            assert lv.new_level(target, False)
        current = editor.get_editor_world()
        assert current.get_path_name().startswith(target + ".")
        present = [
            a
            for a in actors.get_all_level_actors()
            if a.get_actor_label().startswith("SMI17_")
        ]
        version = stamp(
            [
                "placement-v1",
                anchors(name),
                list(sources(name)),
                entry(name) if name in PLAY else None,
                name,
                group,
                {
                    k: models[k]["rev"]
                    for k in sorted(
                        set(group) | {p for r in group.values() for p in r["groups"]}
                    )
                },
            ]
        )
        if present:
            assert any(
                "SMI17_" + version == a.get_actor_label() for a in present
            ), "Existing level differs. Use a new versioned level."
        else:
            assert "-SMI17StageTest" not in u.SystemLibrary.get_command_line()
            place(group, name)
            spawn(u.TargetPoint, version, next(iter(group.values()))["pivot_cm"])
            assert lv.save_current_level()
        u.log("SMI17 validated " + target)
        if name in PLAY:
            check(name, group)
    assert set(REPORT) == set(PLAY)
    assert all(
        all(v["checks"].values()) for v in REPORT.values()
    ), "Failed probes, see probes.json"
    u.log("SMI17 DONE")


try:
    run()
except Exception:
    u.log_error("SMI17 FAILED " + traceback.format_exc())
    raise
