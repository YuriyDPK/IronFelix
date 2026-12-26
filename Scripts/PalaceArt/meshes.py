"""Content-addressed batch of FBX modules. No source city mesh is overwritten."""

from materials import asset, root, tools, out, save, u, lib
import json


def import_modules(folder=None):
    batch = folder or (out / "Fbx")
    data = json.loads((batch / "layout.json").read_text())
    tasks = []
    for k, item in data.items():
        name = item["name"]
        folder = root + "/Kits/" + item["hash"]
        if asset(folder + "/" + name):
            continue
        ui = u.FbxImportUI()
        ui.automated_import_should_detect_type = False
        ui.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        ui.import_as_skeletal = ui.import_animations = ui.import_materials = (
            ui.import_textures
        ) = False
        ui.import_mesh = True
        cfg = ui.static_mesh_import_data
        cfg.combine_meshes = False
        cfg.auto_generate_collision = False
        cfg.generate_lightmap_u_vs = False
        cfg.one_convex_hull_per_ucx = True
        cfg.transform_vertex_to_absolute = True
        cfg.convert_scene = True
        cfg.normal_import_method = (
            u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
        )
        t = u.AssetImportTask()
        t.filename = str(batch / item["file"])
        t.destination_name = name
        t.destination_path = folder
        t.options = ui
        t.automated = True
        t.save = False
        tasks.append(t)
    if tasks:
        tools.import_asset_tasks(tasks)
    st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    for k, item in data.items():
        folder = root + "/Kits/" + item["hash"]
        mesh = asset(folder + "/" + item["name"])
        assert mesh, (folder, k, lib.list_assets(folder))
        names = [
            str(m.get_editor_property("material_slot_name"))
            for m in mesh.get_editor_property("static_materials")
        ]
        assert sorted(names) == item["slots"], (names, item["slots"])
        if item["boxes"] and not st.get_simple_collision_count(mesh):
            # Some Interchange configurations skip UCX. Reuse the exact authored boxes.
            body = mesh.get_editor_property("body_setup")
            body.modify()
            shapes = body.get_editor_property("agg_geom")
            boxes = []
            for center, extent in item["boxes"]:
                box = u.KBoxElem()
                box.set_editor_property("center", u.Vector(*center))
                for axis, value in zip("xyz", extent):
                    box.set_editor_property(axis, value)
                boxes.append(box)
            shapes.set_editor_property("box_elems", boxes)
            body.set_editor_property("agg_geom", shapes)
        assert st.get_simple_collision_count(mesh) == item["collision"], (
            k,
            st.get_simple_collision_count(mesh),
            item["collision"],
        )
        if lib.get_metadata_tag(mesh, "PARecipe") != item["hash"]:
            for i, key in enumerate(names):
                mat = asset(root + "/Finishes/MI_PA_" + key)
                assert mat, key
                mesh.set_material(i, mat)
            lib.set_metadata_tag(mesh, "PARecipe", item["hash"])
            save(mesh)
        print("PILOT_KIT", k, mesh.get_num_triangles(0), mesh.get_bounds().box_extent)
    print("PILOT_KITS_OK", len(data), len(tasks))


if __name__ == "__main__":
    import_modules()
