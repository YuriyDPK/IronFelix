"""Build the isolated level with stock UE 5.9. Never opens a city map."""

from pathlib import Path
import os, json, sys, hashlib, time
from collections import defaultdict
import unreal as u

src = Path(__file__).resolve().parent
project = Path(os.environ["NW17_PROJECT"]).resolve()
out = src.parents[2] / "Saved/NevskyWest"
host = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert __debug__
standalone = (
    host == out / "Stage" and host != project and (host / "NW17.uproject").is_file()
)
if not standalone:
    # Only the coordinator's locked import process may target its project.
    assert host == project and (host / "IronFelix.uproject").is_file()
    token = os.environ.get("NW17_INTEGRATOR_TOKEN")
    assert (
        token
        and token
        == json.loads((host / "Saved/Architecture/Integration.lock").read_text())[
            "token"
        ]
    )
    assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    assert not u.EditorLoadingAndSavingUtils.get_dirty_content_packages()
    assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
    # Restrict the entry point to a fresh commandlet. Do not leave an editor session on the new level.
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower()
    for rel, expected in json.loads((out / "parents.json").read_text()).items():
        fp = host / "Content" / rel
        assert (
            fp.resolve().is_relative_to(host / "Content")
            and hashlib.sha256(fp.read_bytes()).hexdigest() == expected
        ), rel
assert not json.loads((out / "checks.json").read_text())["errors"]
assert (
    hashlib.sha256((out / "layout.json").read_bytes()).hexdigest()
    == json.loads((out / "checks.json").read_text())["layout_sha256"]
)
sys.path[:0] = [str(src), str(project / "Scripts/PalaceArt")]
from materials import asset, root, tools, lib, edit, save, palette

data = json.loads((out / "layout.json").read_text())
assert data["id"] == "NW17"
models = data["models"]
assert (
    data["inputs"]["install.py"]
    == hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
)
if not standalone:
    for key, ref in data["legacy"].items():
        assert key in (
            "03",
            "04",
            "05",
            "06",
            "07-09",
            "08",
            "10",
            "11",
            "12",
            "13",
            "15",
            "16",
            "18",
        ) and asset(ref["path"]), key
dest = root + "/NevskyWest"
# The stock commandlet loads StaticMeshEditor late. UV queries and LOD reduction use
# only the provided mesh and explicit options (StaticMeshEditorSubsystem.cpp).
st = u.get_default_object(u.StaticMeshEditorSubsystem)
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
start = time.monotonic()
records = {}
instances = []
material_paths = {}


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
        name = "MI_NW17_" + slot + "_" + stamp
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
        material_paths[slot] = mat.get_path_name()
    return mats


def lods(key, mesh, m):
    if m["triangles"] < 125:
        return
    settings = u.StaticMeshReductionOptions()
    settings.set_editor_property("auto_compute_lod_screen_size", False)
    levels = [(1.0, 1.0), (0.52, 0.14), (0.225, 0.064), (0.09, 0.023)]
    if key.startswith(
        (
            "WA",
            "WB",
            "WC",
            "WCapital",
            "Junker",
            "Muse",
            "Board",
            "Case",
            "Portal",
            "Door",
            "Chicherin",
            "Masque",
        )
    ):
        levels = [(1, 1), (0.72, 0.134), (0.49, 0.062), (0.31, 0.031)]
    if key.startswith("Shell"):
        levels = [(1.0, 1.0), (0.72, 0.183), (0.47, 0.092), (0.26, 0.04)]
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
            # Until a measured Metal A/B test approves the module on the target device.
            nanite = mesh.get_editor_property("nanite_settings")
            if nanite.get_editor_property("enabled"):
                nanite.set_editor_property("enabled", False)
                mesh.set_editor_property("nanite_settings", nanite)
            for slot, item in zip(slots, table):
                item.set_editor_property("material_interface", mats[slot])
            mesh.set_editor_property("static_materials", table)
            lods(key, mesh, m)
            lib.set_metadata_tag(mesh, "NW17", m["hash"])
        assert lib.get_metadata_tag(mesh, "NW17") == m["hash"]
        assert all(mesh.get_material(i) == mats[k] for i, k in enumerate(slots)), key
        counts = [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]
        assert abs(counts[0] - m["triangles"]) < max(3, m["triangles"] * 0.005), (
            key,
            counts,
        )
        if m["triangles"] >= 125:
            assert len(counts) == 4 and min(counts) > 0 and counts[-1] < counts[0], (
                key,
                counts,
            )
        if key in jobs:
            save(mesh)
        result[key] = mesh
        records[key] = dict(
            path=paths[key],
            lod_triangles=counts,
            ucx=count,
            cached=key not in jobs,
            slots=slots,
            sha256=m["sha256"],
        )
        print("NW17_ASSET", key, counts, count)
    print("NW17_IMPORT", len(result), len(jobs))
    return result


def tr(p):
    t = u.Transform()
    t.translation = u.Vector(*p[:3])
    t.rotation = u.Rotator(yaw=p[3]).quaternion()
    t.scale3d = u.Vector(*p[4:])
    return t


def cells():
    for k, m in models.items():
        g = defaultdict(list)
        for p in m["places"]:
            g[(int(p[0] // 12800), int(p[1] // 12800))].append(p)
        for cell, pts in g.items():
            yield k, "NW17_" + k + "_" + "_".join(map(str, cell)), pts


def populate(meshes):
    bp = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
    assert bp
    for k, label, pts in cells():
        single = k.startswith("Shell")
        a = ed.spawn_actor_from_class(
            u.StaticMeshActor if single else bp,
            u.Vector(*pts[0][:3]),
            u.Rotator(yaw=pts[0][3]) if single else u.Rotator(),
            False,
        )
        assert a
        a.set_actor_label(label)
        a.set_editor_property("tags", ["NW17", k])
        a.root_component.set_mobility(u.ComponentMobility.STATIC)
        c = (
            a.static_mesh_component
            if single
            else a.get_component_by_class(u.InstancedStaticMeshComponent)
        )
        c.set_mobility(u.ComponentMobility.STATIC)
        c.set_static_mesh(meshes[k])
        c.set_collision_profile_name(
            "BlockAll" if models[k]["collision"] else "NoCollision"
        )
        if single:
            assert len(pts) == 1 and pts[0][4:] == [1, 1, 1]
        else:
            c.clear_instances()
            c.add_instances([tr(p) for p in pts], False, True, True)
            c.set_cull_distances(0, 0)
        # Each streamable level retains asset material slots even at maximum reduction.
        a.set_actor_tick_enabled(False)
    assert lv.save_current_level()


def check():
    actors = {
        a.get_actor_label(): a
        for a in ed.get_all_level_actors()
        if "NW17" in [str(s) for s in a.tags]
    }
    assert len(actors) == len(list(cells()))
    for k, label, pts in cells():
        a = actors[label]
        c = a.get_component_by_class(u.StaticMeshComponent)
        assert c and c.static_mesh == meshes[k], label
        for i in range(len(models[k]["slots"])):
            assert c.get_material(i) == meshes[k].get_material(i), (label, i)
            assert (
                c.get_material(i)
                .get_path_name()
                .startswith(dest + "/Materials/MI_NW17_")
            )
        if k.startswith("Shell"):
            assert abs(a.get_actor_rotation().yaw - pts[0][3]) < 0.1
            assert (a.get_actor_location() - u.Vector(*pts[0][:3])).length() < 0.24
        else:
            assert c.get_instance_count() == len(pts)
            for i, p in enumerate(pts):
                t = c.get_instance_transform(i, True)
                assert (t.translation - u.Vector(*p[:3])).length() < 0.24 and (
                    t.scale3d - u.Vector(*p[4:])
                ).length() < 0.01, label
                assert (
                    abs((t.rotation.rotator().yaw - p[3] + 180) % 360 - 180) < 0.15
                ), label
        instances.append([k, label, len(pts)])
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()

    def trace(a, b):
        return u.SystemLibrary.line_trace_single(
            world,
            u.Vector(*a),
            u.Vector(*b),
            u.TraceTypeQuery.ECC_VISIBILITY,
            False,
            [],
            u.DrawDebugTrace.NONE,
            False,
        )

    from walk import probes, world as coords

    n = floors = 0
    for route, a, b in probes():
        pa, pb = [coords(data, p) for p in (a, b)]
        z = max(pa[2], pb[2]) + 100
        hit = u.SystemLibrary.capsule_trace_single(
            world,
            u.Vector(*pa[:2], z),
            u.Vector(*pb[:2], z),
            43,
            91,
            u.TraceTypeQuery.ECC_VISIBILITY,
            False,
            [],
            u.DrawDebugTrace.NONE,
            False,
        )
        assert not hit, (route, a, b, hit)
        if b[2] > 0.1:
            ground = trace([*pb[:2], pb[2] + 7], [*pb[:2], pb[2] - 7])
            assert ground, (route, b, "floor")
            floors += 1
        n += 1
    for label, door in data["lots"]["entries"].items():
        from math import radians, cos, sin

        theta = radians(door["normal_yaw_deg"] - data["yaw"])
        x, y, _ = door["local_m"]
        assert trace(
            coords(data, (x + cos(theta) * 0.33, y + sin(theta) * 0.33, 1.58)),
            coords(data, (x - cos(theta) * 0.66, y - sin(theta) * 0.66, 1.58)),
        ), label
    print("NW17_WALK", n, floors)
    return dict(capsules=n, supports=floors, doors=len(data["lots"]["entries"]))


meshes = load_assets()
loaded = time.monotonic()
stamp = hashlib.sha256(
    json.dumps(
        [[(k, m["hash"], m["places"]) for k, m in models.items()], material_paths],
        sort_keys=True,
    ).encode()
).hexdigest()[:10]
level = dest + "/Levels/L_NW17_" + stamp
existing = lib.does_asset_exist(level)
if not existing:
    assert lv.new_level(level, False)
    populate(meshes)
assert lv.load_level(level)
tests = check()
res = dict(
    id="NW17",
    level=level,
    level_transform_cm_yaw=[0, 0, 0, 0],
    excluding=[
        "01",
        "02",
        "14",
        "NG17",
        "PGuard",
        "roads",
        "pavements",
        "people",
        "Bridge",
        "Shore",
        "E17",
    ],
    layout_sha256=hashlib.sha256((out / "layout.json").read_bytes()).hexdigest(),
    models=records,
    materials=material_paths,
    actors=instances,
    UE_clear=tests,
    level_cached=existing,
    seconds=dict(
        import_assets=loaded - start, level_and_check=time.monotonic() - loaded
    ),
    seams=json.loads((out / "seams.json").read_text()),
    frame=data["frame"],
    dependencies=data["dependencies"],
    lots=data["lots"],
    replace_by_id=data["legacy"],
    base=data["base"],
)
(out / ("integration.json" if standalone else "coordinator.json")).write_text(
    json.dumps(res, indent=2, ensure_ascii=False)
)
print("NW17_OK", level, len(instances), tests)
