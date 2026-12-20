"""UE Python commandlet. Import revisioned static meshes, never overwrite a user asset."""

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled for the generation checks.")

import json, os
from pathlib import Path
import unreal as u

base = "/Game/Environment/Nevsky"
sector = os.getenv("NEV_SECTOR", "west")
assert sector in ("east", "west", "palace", "isaac", "mikhail", "castle", "infill")
isaac = sector == "isaac"
east = sector != "west"
root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / (
    "Infill/Build" if sector == "infill" else "Castle/Build"
    if sector == "castle"
    else "Mikhail/Build"
    if sector == "mikhail"
    else (
        "Isaac/Build"
        if isaac
        else "Palace/Build" if sector == "palace" else "East/Build" if east else "Nevsky/Build"
    )
)
if sector=="castle" and os.getenv("NEV_PREVIEW")=="1":
    root = root.parent / "Preview"
manifest = json.loads((root / "manifest.json").read_text())
lib = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
u.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")


def master():
    name = "M_Nev_Masonry"
    path = base + "/Materials/" + name
    if lib.does_asset_exist(path):
        result = lib.load_asset(path)
        assert isinstance(result, u.MaterialInterface)
        return result
    result = tools.create_asset(name, base + "/Materials", u.Material, u.MaterialFactoryNew())
    edit = u.MaterialEditingLibrary
    result.set_editor_property("used_with_nanite", True)
    color = edit.create_material_expression(result, u.MaterialExpressionScalarParameter, -360, 0)
    color.set_editor_property("parameter_name", "Grey")
    color.set_editor_property("default_value", 0.59)
    assert edit.connect_material_property(color, "", u.MaterialProperty.MP_BASE_COLOR)
    rough = edit.create_material_expression(result, u.MaterialExpressionConstant, -360, 190)
    rough.set_editor_property("r", 0.83)
    assert edit.connect_material_property(rough, "", u.MaterialProperty.MP_ROUGHNESS)
    assert lib.save_loaded_asset(result, False)
    return result


parent = master()


def material(label, value):
    name = "MI_Nev_" + label
    path = base + "/Materials/" + name
    if lib.does_asset_exist(path):
        return lib.load_asset(path)
    mi = tools.create_asset(
        name, base + "/Materials", u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()
    )
    edit = u.MaterialEditingLibrary
    edit.set_material_instance_parent(mi, parent)
    assert edit.set_material_instance_scalar_parameter_value(mi, "Grey", value)
    assert lib.save_loaded_asset(mi, False)
    return mi


materials = {name: material(name, v) for name, v in manifest["palette"].items()}


def load_mesh(info):
    filename = info["mesh"]
    folder = base + "/Meshes/" + info["hash"][:12]
    path = folder + "/" + filename
    new = not lib.does_asset_exist(path)
    if new:
        ui = u.FbxImportUI()
        ui.automated_import_should_detect_type = False
        ui.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        ui.import_mesh = True
        ui.import_as_skeletal = False
        ui.import_animations = ui.import_materials = ui.import_textures = False
        data = ui.static_mesh_import_data
        if info.get("tangents"):
            data.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
        data.combine_meshes = False
        data.auto_generate_collision = False
        data.generate_lightmap_u_vs = False
        data.one_convex_hull_per_ucx = True
        data.transform_vertex_to_absolute = True
        data.convert_scene = True
        task = u.AssetImportTask()
        task.filename = str(root / (filename + ".fbx"))
        task.destination_path = folder
        task.automated = True
        task.save = False
        task.replace_existing = False
        task.options = ui
        tools.import_asset_tasks([task])
        (mesh,) = task.get_objects()
        assert mesh.get_path_name() == path + "." + filename
    else:
        mesh = lib.load_asset(path)
        assert lib.get_metadata_tag(mesh, "NevskySource") == info["hash"]
    assert isinstance(mesh, u.StaticMesh)
    slots = mesh.get_editor_property("static_materials")
    names = [str(s.get_editor_property("material_slot_name")) for s in slots]
    box = mesh.get_bounding_box()
    if not new and sector in ("mikhail", "castle", "infill") and mesh.get_editor_property("nanite_settings").enabled:
        # Nanite can enlarge render bounds. Recheck the actual imported source
        # vertices without changing the saved mesh or loosening the 1 cm limit.
        lod = u.GeometryScriptMeshReadLOD(lod_type=u.GeometryScriptLODType.SOURCE_MODEL)
        source, outcome = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
            mesh, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), lod
        )
        assert outcome == u.GeometryScriptOutcomePins.SUCCESS, filename
        box = u.GeometryScript_MeshQueries.get_mesh_bounding_box(source)
    ext = box.max - box.min
    body = mesh.get_editor_property("body_setup")
    hulls = len(body.get_editor_property("agg_geom").get_editor_property("convex_elems"))
    print("NEV_IMPORT", filename, names, hulls, ext)
    # UE reports union bounds after LOD reduction. Validate LOD0 at first import to 1 cm.
    reduced = not new and mesh.get_num_lods() > 1
    if hulls != info["hulls"] or not all(
        abs(a - b) < (max(1.0, a * 0.005) if reduced else 1.0)
        for a, b in zip(info["bounds"], (ext.x, ext.y, ext.z))
    ):
        raise RuntimeError("Invalid collision or centimetre scale: " + filename)
    if sorted(names) != sorted(info["materials"]):
        raise RuntimeError("Unexpected material slots: " + str(names))
    if new:
        if east:
            slots = list(slots)
            for slot, k in zip(slots, names):
                slot.set_editor_property("material_interface", materials[k])
            mesh.set_editor_property("static_materials", slots)
        else:
            for i, k in enumerate(names):
                mesh.set_material(i, materials[k])
        for i, k in enumerate(names):
            if mesh.get_material(i) != materials[k]:
                mesh.set_material(i, materials[k])
        lib.set_metadata_tag(mesh, "NevskySource", info["hash"])
        assert lib.save_loaded_asset(mesh, False)
    if east:
        assert all(mesh.get_material(i) == materials[k] for i, k in enumerate(names))
    return path


for k, info in manifest["assets"].items():
    info["path"] = load_mesh(info)
(root / "imported.json").write_text(json.dumps(manifest["assets"], indent=2))
import runpy
project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
if sector not in ("castle", "infill") and (project / "Saved/Interface/Atlas.json").exists():
    runpy.run_path(str(project / "Scripts/Interface/prepare.py"))["import_plan"]()
print("NEV_IMPORT_DONE")
