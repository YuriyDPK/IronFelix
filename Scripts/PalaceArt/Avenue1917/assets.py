source = repo / "Saved/Avenue1917/Build"
assets = read(source / "assets.json")
st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
jobs = {}
paths = {}
meshes = {}
report = {}
for k, m in assets.items():
    f = source / (m["mesh"] + ".fbx")
    assert sha(f.read_bytes()) == m["sha256"]
    sign = sha(
        repr(
            [
                m["hash"],
                [(s, table(k)[s].get_path_name()) for s in m["materials"]],
                "AV-lods01",
            ]
        ).encode()
    )[:13]
    group = dest + "/Meshes/" + sign
    paths[k] = group + "/" + m["mesh"]
    if lib.does_asset_exist(paths[k]):
        continue
    assert mode == "apply"
    ui = u.FbxImportUI()
    ui.automated_import_should_detect_type = False
    ui.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
    ui.import_as_skeletal = ui.import_animations = ui.import_materials = (
        ui.import_textures
    ) = False
    ui.import_mesh = True
    cfg = ui.static_mesh_import_data
    cfg.combine_meshes = cfg.auto_generate_collision = cfg.generate_lightmap_u_vs = (
        False
    )
    cfg.one_convex_hull_per_ucx = cfg.transform_vertex_to_absolute = (
        cfg.convert_scene
    ) = True
    cfg.normal_import_method = (
        u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
    )
    task = u.AssetImportTask()
    task.options = ui
    task.filename = str(f)
    task.destination_path = group
    task.automated = True
    task.save = task.replace_existing = False
    jobs[k] = task
if jobs:
    u.SystemLibrary.execute_console_command(
        world, "Interchange.FeatureFlags.Import.FBX 0"
    )
    tools.import_asset_tasks(list(jobs.values()))
for k, m in assets.items():
    mesh = named(paths[k])
    meshslots = list(mesh.get_editor_property("static_materials"))
    slots = [str(i.get_editor_property("material_slot_name")) for i in meshslots]
    assert sorted(slots) == sorted(m["materials"]), (k, slots, m["materials"])
    count = st.get_convex_collision_count(mesh)
    assert count == m["hulls"], (k, count, m["hulls"])
    assert st.get_num_uv_channels(mesh, 0) > 0
    assert all(
        abs(q * 2 - x) < 1.5
        for q, x in zip(xyz(mesh.get_bounds().box_extent), m["bounds"])
    ), k
    selected = table(k)
    if k in jobs:
        for i, s in zip(meshslots, slots):
            i.set_editor_property("material_interface", selected[s])
        mesh.set_editor_property("static_materials", meshslots)
        if k != "STG":
            opt = u.StaticMeshReductionOptions()
            opt.set_editor_property("auto_compute_lod_screen_size", False)
            opt.set_editor_property(
                "reduction_settings",
                [
                    u.StaticMeshReductionSettings(
                        percent_triangles=frac, screen_size=size
                    )
                    for frac, size in [
                        (1.0, 1.0),
                        (0.64, 0.37),
                        (0.29, 0.161),
                        (0.115, 0.076),
                    ]
                ],
            )
            assert st.set_lods_with_notification(mesh, opt, True) == 4
        lib.set_metadata_tag(mesh, "AV17", m["hash"])
        shared.save(mesh)
    assert lib.get_metadata_tag(mesh, "AV17") == m["hash"]
    assert all(mesh.get_material(i) == selected[s] for i, s in enumerate(slots))
    counts = [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]
    assert min(counts) > 0 and abs(counts[0] - m["triangles"]) < max(
        3, m["triangles"] * 0.005
    ), counts
    if k != "STG":
        assert len(counts) == 4 and counts[0] > counts[-1]
    meshes[k] = mesh
    report[k] = dict(
        path=paths[k],
        triangles=counts,
        ucx=count,
        cached=k not in jobs,
        position=m["location"],
        bounds=m["bounds"],
    )
dump("meshes", report)
print("AV17: meshes", len(assets), "imported", len(jobs))
