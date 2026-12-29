"""UE FBX import only. Versioned meshes, immutable source packages, single opaque slot."""

from pathlib import Path
import unreal as u
import os, json, hashlib

repo = Path(__file__).resolve().parents[3]
assert (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == repo
)
assert (
    json.loads((repo / "Saved/Architecture/Integration.lock").read_text())["pid"]
    == os.getppid()
)
pool = repo / "Saved/Gates/Transit"
dest = "/Game/Environment/Street1917/Transport"
lib = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
edit = u.MaterialEditingLibrary
st = u.get_default_object(u.StaticMeshEditorSubsystem)
models = json.loads((pool / "stock.json").read_text())


def load(path):
    return lib.load_asset(path) if lib.does_asset_exist(path) else None


def task(file):
    job = u.AssetImportTask()
    job.filename = str(file)
    job.automated = True
    job.destination_path = dest
    job.destination_name = file.stem
    job.save = job.replace_existing = False
    return job


def save(o):
    assert lib.save_loaded_asset(o, False), o


def tex(n):
    return load(dest + "/T_NT_" + n)


for kind in ["FBX", "Texture"]:
    u.SystemLibrary.execute_console_command(
        None, "Interchange.FeatureFlags.Import." + kind + " 0"
    )
jobs = []
for file in sorted(pool.glob("T_NT_*.*")):
    if not load(dest + "/" + file.stem):
        jobs.append(task(file))
if jobs:
    tools.import_asset_tasks(jobs)
for t in jobs:
    (ob,) = t.get_objects()
    n = ob.get_name()
    norm = n.endswith("_normal")
    if norm or n.endswith(("_orm", "Finish")):
        ob.set_editor_property("srgb", False)
        ob.set_editor_property(
            "compression_settings",
            u.TextureCompressionSettings.TC_NORMALMAP
            if norm
            else u.TextureCompressionSettings.TC_MASKS,
        )
    if norm:
        ob.set_editor_property("flip_green_channel", True)
    if n.endswith(("Paint", "Finish")):
        ob.set_editor_property(
            "mip_gen_settings", u.TextureMipGenSettings.TMGS_NO_MIPMAPS
        )
    save(ob)


def paint(name):
    if name == "C24":
        return load("/Game/Vehicles/RussoBalt/M_C24")
    m = "M_NT_" + name
    mat = load(dest + "/" + m)
    if mat:
        return mat
    mat = tools.create_asset(m, dest, u.Material, u.MaterialFactoryNew())
    P = u.MaterialProperty
    pins = [
        [("RGB", P.MP_BASE_COLOR)],
        [("G", P.MP_ROUGHNESS), ("B", P.MP_METALLIC)],
        [("RGB", P.MP_NORMAL)],
    ]
    textures = (
        ["Paint", "Finish"]
        if name == "Livery"
        else [name + "_" + k for k in ["diffuse", "orm", "normal"]]
    )
    stypes = [
        u.MaterialSamplerType.SAMPLERTYPE_COLOR,
        u.MaterialSamplerType.SAMPLERTYPE_MASKS,
        u.MaterialSamplerType.SAMPLERTYPE_NORMAL,
    ]
    for i, k in enumerate(textures):
        ob = tex(k)
        assert ob, k
        node = edit.create_material_expression(
            mat, u.MaterialExpressionTextureSample, -510, i * 270 - 290
        )
        node.set_editor_property("texture", ob)
        node.set_editor_property("sampler_type", stypes[i])
        for pin, prop in pins[i]:
            assert edit.connect_material_property(node, pin, prop)
    edit.recompile_material(mat)
    save(mat)
    return mat


mats = {k: paint(k) for k in ["Bay", "Draft", "Livery", "C24"]}
assert all(mats.values())
jobs = []
for k, m in models.items():
    f = pool / (m["mesh"] + ".fbx")
    assert hashlib.sha256(f.read_bytes()).hexdigest() == m["sha"]
    m["path"] = dest + "/" + m["mesh"]
    if load(m["path"]):
        continue
    job = task(f)
    ui = u.FbxImportUI()
    ui.automated_import_should_detect_type = False
    ui.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
    ui.import_as_skeletal = ui.import_animations = ui.import_textures = (
        ui.import_materials
    ) = False
    ui.import_mesh = True
    cfg = ui.static_mesh_import_data
    cfg.combine_meshes = cfg.auto_generate_collision = cfg.generate_lightmap_u_vs = (
        False
    )
    cfg.one_convex_hull_per_ucx = cfg.transform_vertex_to_absolute = (
        cfg.convert_scene
    ) = True
    cfg.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    job.options = ui
    jobs.append(job)
if jobs:
    tools.import_asset_tasks(jobs)
for key, m in models.items():
    mesh = load(m["path"])
    assert mesh, key
    box = mesh.get_bounding_box()
    err = max(
        abs(x - y)
        for a, b in zip(m["bounds"], [box.min, box.max])
        for x, y in zip(a, (b.x, b.y, b.z))
    )
    assert err < 1, (key, box, err)
    assert len(mesh.get_editor_property("static_materials")) == 1, key
    assert st.get_convex_collision_count(mesh) == m["ucx"], (
        key,
        st.get_convex_collision_count(mesh),
    )
    if any(t.destination_name == m["mesh"] for t in jobs):
        mesh.set_material(0, mats[m["material"]])
        opts = u.StaticMeshReductionOptions()
        opts.auto_compute_lod_screen_size = False
        opts.reduction_settings = [
            u.StaticMeshReductionSettings(percent_triangles=f, screen_size=s)
            for f, s in [(1.0, 1.0), (0.54, 0.18), (0.19, 0.065)]
        ]
        assert st.set_lods_with_notification(mesh, opts, True) == 3, key
        lib.set_metadata_tag(mesh, "TransportFBX", m["sha"])
        save(mesh)
    assert (
        mesh.get_material(0) == mats[m["material"]]
        and lib.get_metadata_tag(mesh, "TransportFBX") == m["sha"]
    )
    m["triangles"] = [mesh.get_num_triangles(i) for i in range(3)]
    assert min(m["triangles"]) > 0
    print("GATES_STOCK", key, m["ucx"], m["triangles"])
out = repo / "Saved/Gates" / os.environ["GATES_TAG"]
(out / "assets.json").write_text(json.dumps(models, indent=2))
print("GATES_DONE transit")
