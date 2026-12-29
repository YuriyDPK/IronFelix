"""One cooked source skin per citizen. Editor commandlet, no world writes."""

from pathlib import Path
import unreal as u
import json, os, hashlib

root = Path(__file__).resolve().parents[3]
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == root
assert json.loads((root / "Saved/Architecture/Integration.lock").read_text())["pid"] == os.getppid()
pool = root / "Saved/Gates/People"
out = root / "Saved/Gates" / os.environ["GATES_TAG"]
library = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
edit = u.MaterialEditingLibrary
sk = u.get_default_object(u.SkeletalMeshEditorSubsystem)
folder = "/Game/Characters/Petrograd1917"


def load(key):
    return library.load_asset(key) if library.does_asset_exist(key) else None


def save(obj):
    assert library.save_loaded_asset(obj, False)


def task(path, dest, name):
    t = u.AssetImportTask()
    t.filename = str(path)
    t.destination_path = dest
    t.destination_name = name
    t.automated = True
    t.replace_existing = False
    t.save = False
    return t


def parent(tex):
    exists = load(folder + "/M_StreetCloth")
    if exists:
        return exists
    mat = tools.create_asset("M_StreetCloth", folder, u.Material, u.MaterialFactoryNew())
    mat.set_editor_property("used_with_skeletal_mesh", True)
    P = u.MaterialProperty
    for i, (suffix, sampler, pins) in enumerate(
        (
            ("D", u.MaterialSamplerType.SAMPLERTYPE_COLOR, [("RGB", P.MP_BASE_COLOR)]),
            ("N", u.MaterialSamplerType.SAMPLERTYPE_NORMAL, [("RGB", P.MP_NORMAL)]),
            (
                "M",
                u.MaterialSamplerType.SAMPLERTYPE_MASKS,
                [("R", P.MP_METALLIC), ("G", P.MP_ROUGHNESS)],
            ),
        )
    ):
        node = edit.create_material_expression(
            mat, u.MaterialExpressionTextureSampleParameter2D, -440, -260 + i * 280
        )
        for k, v in [
            ("parameter_name", suffix),
            ("texture", tex[suffix]),
            ("sampler_type", sampler),
        ]:
            node.set_editor_property(k, v)
        for pin, prop in pins:
            assert edit.connect_material_property(node, pin, prop)
    edit.recompile_material(mat)
    save(mat)
    return mat


exec(Path(__file__).with_name("units.py").read_text(), globals())


def build(p):
    key = p.name
    meta = json.loads((p / "spec.json").read_text())
    cloth = json.loads((p / "cloth.json").read_text())
    assert hashlib.sha256((p / "Body.fbx").read_bytes()).hexdigest() == meta["sha256"]
    for kind, digest in cloth["files"].items():
        assert (
            hashlib.sha256((p / ("T_" + key + "_" + kind + ".png")).read_bytes()).hexdigest()
            == digest
        )
    if (p / "unreal.json").exists():
        prior = json.loads((p / "unreal.json").read_text())
        assert (prior["asset"], prior["cloth"]) == (meta["sha256"], cloth["key"]), (
            "Changed source requires a new path or reviewed reimport"
        )
    dest = folder + "/" + key
    name = "SK_Street_" + key
    jobs = []
    if not load(dest + "/" + name):
        t = task(p / "Body.fbx", dest, name)
        ui = u.FbxImportUI()
        ui.automated_import_should_detect_type = False
        ui.mesh_type_to_import = u.FBXImportType.FBXIT_SKELETAL_MESH
        ui.import_as_skeletal = ui.import_mesh = ui.import_animations = True
        skeleton = load(dest + "/" + name + "_Skeleton")
        if skeleton:
            ui.skeleton = skeleton
            ui.import_animations = not load(dest + "/" + name + "_Anim")
        ui.create_physics_asset = ui.import_materials = ui.import_textures = False
        ui.skeletal_mesh_import_data.normal_import_method = (
            u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        )
        t.options = ui
        jobs.append(t)
    for k in "DNM":
        base = "T_" + key + "_" + k
        if not load(dest + "/" + base):
            jobs.append(task(p / (base + ".png"), dest, base))
    if jobs:
        tools.import_asset_tasks(jobs)
        print("GATES_IMPORT", key, [list(t.imported_object_paths) for t in jobs])
    mesh = load(dest + "/" + name)
    assert mesh, key
    seq = load(dest + "/" + name + "_Anim")
    if not seq:
        (seq,) = [
            a
            for a in (library.load_asset(q) for q in library.list_assets(dest))
            if isinstance(a, u.AnimSequence)
        ]
    assert seq.get_editor_property("skeleton") == mesh.get_editor_property("skeleton")
    assert abs(seq.get_play_length() - (meta["cycle"] + 102) / 30) < 0.04, seq.get_play_length()
    if jobs:
        for obj in [mesh.get_editor_property("skeleton"), seq, mesh]:
            save(obj)
    tex = {}
    for k in "DNM":
        base = "T_" + key + "_" + k
        obj = load(dest + "/" + base)
        if not obj:
            obj = next(a for t in jobs for a in t.get_objects() if a.get_name() == base)
        if jobs:
            if k != "D":
                obj.set_editor_property("srgb", False)
                obj.set_editor_property(
                    "compression_settings",
                    u.TextureCompressionSettings.TC_NORMALMAP
                    if k == "N"
                    else u.TextureCompressionSettings.TC_MASKS,
                )
            save(obj)
        tex[k] = obj
    mi = load(dest + "/MI_" + key)
    if not mi:
        mi = tools.create_asset(
            "MI_" + key, dest, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()
        )
        edit.set_material_instance_parent(mi, parent(tex))
        for k, o in tex.items():
            assert edit.set_material_instance_texture_parameter_value(mi, k, o)
        edit.update_material_instance(mi)
        save(mi)
    revise = False
    mats = list(mesh.get_editor_property("materials"))
    assert len(mats) == 1
    if mats[0].get_editor_property("material_interface") != mi:
        slot = mats[0].copy()
        slot.set_editor_property("material_interface", mi)
        mats[0] = slot
        mesh.set_editor_property("materials", mats)
        revise = True
    if sk.get_lod_count(mesh) < 3:
        sk.regenerate_lod(mesh, 3, False, False)
        revise = True
    assert sk.get_lod_count(mesh) == 3
    if revise or jobs:
        save(mesh)

    def xyz(v):
        return [v.x, v.y, v.z]

    def pose_at(frame):
        pose = u.AnimPoseExtensions.get_anim_pose_at_time(
            seq, frame / 30, u.AnimPoseEvaluationOptions()
        )
        return {
            str(b): xyz(
                u.AnimPoseExtensions.get_bone_pose(pose, b, u.AnimPoseSpaces.WORLD).translation
            )
            for b in u.AnimPoseExtensions.get_bone_names(pose)
            if str(b).endswith(("Hips", "LeftToeBase", "LeftFoot", "Head", "LeftHand"))
        }

    units = rig_size(mesh, seq)
    sample = [pose_at(f) for f in [0, 8, 16, 31, 43, 76]]
    report = dict(
        units=units,
        mesh=mesh.get_path_name(),
        motion=seq.get_path_name(),
        lods=sk.get_lod_count(mesh),
        length=seq.get_play_length(),
        sample=sample,
        asset=meta["sha256"],
        cloth=cloth["key"],
    )
    print("GATES_RIG", key, report["length"], sample[0])
    (p / "unreal.json").write_text(json.dumps(report, indent=1))


u.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
u.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.Texture 0")
ids = os.getenv("GATES_PEOPLE", "").split()
for p in sorted(pool.glob("P??")):
    if not ids or p.name in ids:
        build(p)
print("GATES_DONE people")
