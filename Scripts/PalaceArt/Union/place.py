"""Executed inside scene.py. All changes held in memory until probes pass."""

import time


def load(path):
    m = lib.load_asset(path)
    assert m and m.get_path_name().split(".")[0] == path, path
    return m


def component(a):
    return a.get_component_by_class(u.StaticMeshComponent)


def tform(p):
    t = u.Transform()
    t.translation = V(*p[:3])
    q = u.Quat()
    q.x, q.y, q.z, q.w = p[3:7]
    t.rotation = q
    t.scale3d = V(*p[7:])
    return t


def same(p, q):
    return (
        math.dist(p[:3], q[:3]) < 0.4
        and math.dist(p[7:], q[7:]) < 0.002
        and abs(sum(a * b for a, b in zip(p[3:7], q[3:7]))) > 0.99999
    )


def garden_asset():
    data = layout["garden"]
    path = "/Game/Environment/PalaceArt/Union/" + data["hash"][:12]
    target = path + "/" + data["mesh"]
    if not lib.does_asset_exist(target):
        assert mode != "verify"
        u.SystemLibrary.execute_console_command(
            world, "Interchange.FeatureFlags.Import.FBX 0"
        )
        opts = u.FbxImportUI()
        opts.automated_import_should_detect_type = False
        opts.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        opts.import_as_skeletal = opts.import_animations = opts.import_materials = (
            opts.import_textures
        ) = False
        opts.import_mesh = True
        cfg = opts.static_mesh_import_data
        cfg.combine_meshes = cfg.auto_generate_collision = (
            cfg.generate_lightmap_u_vs
        ) = False
        cfg.one_convex_hull_per_ucx = cfg.convert_scene = (
            cfg.transform_vertex_to_absolute
        ) = True
        cfg.normal_import_method = (
            u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
        )
        task = u.AssetImportTask()
        task.filename = str(cache / (data["mesh"] + ".fbx"))
        task.options = opts
        task.destination_path = path
        task.automated = True
        task.save = task.replace_existing = False
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        obj = load(target)
        oldmesh = load(prior[garden]["mesh"])
        assert len(oldmesh.get_editor_property("static_materials")) == len(
            data["materials"]
        )
        table = list(obj.get_editor_property("static_materials"))
        for i, entry in enumerate(table):
            slot = str(entry.get_editor_property("material_slot_name"))
            assert slot == data["materials"][i], (slot, data["materials"])
            entry.set_editor_property("material_interface", oldmesh.get_material(i))
        obj.set_editor_property("static_materials", table)
        assert lib.save_loaded_asset(obj, False)
    obj = load(target)
    st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    assert st.get_convex_collision_count(obj) == 1
    assert all(
        obj.get_material(i) == load(prior[garden]["mesh"]).get_material(i)
        for i in range(len(data["materials"]))
    )
    return obj


def setwp(a, label, row):
    if trio:
        return trio_wp(a, label, row)
    # Always present bridge, floor plates and stair support. Keep scene detail spatial.
    fixed = label.startswith(
        (
            "PF17_Hare",
            "PF17_JohnBridge",
            "TP17_Snow",
            "TP17_I_Vestibule",
            "TP17_I_Rotunda",
            "TP17_I_Catherine",
            "TP17_I_Corridors",
            "TP17_I_Duma",
            "TP17_I_Staircases",
        )
    )
    distant = (
        not fixed
        and not label.startswith(
            ("TP17_I_", "TP17_Drift", "TP17_Drive", "TP17_Parterre")
        )
        and (not row["ism"] or row["collision"] == "BlockAll" or "Residence" in label)
    )
    a.set_editor_property("is_spatially_loaded", not fixed)
    a.set_editor_property("enable_auto_lod_generation", distant)
    if distant:
        a.set_editor_property(
            "hlod_layer", load("/Game/Environment/Streaming/HLOD_Instances")
        )


def write_one(key, row):
    label = aliases.get(key, key)
    t = tform(row["actor"])
    if key in aliases:
        a = actors[label]
        a.modify()
        a.set_actor_transform(t, False, True)
    else:
        assert label not in actors
        a = ed.spawn_actor_from_class(
            bp if row["ism"] else u.StaticMeshActor,
            t.translation,
            t.rotation.rotator(),
            False,
        )
        a.set_actor_label(label)
        a.set_folder_path("Petrograd/" + key.split("_")[0])
        a.set_actor_transform(t, False, True)
        actors[label] = a
    a.tags = (
        list(a.tags) + [marker, key] + (["Nevsky_Manual"] if key in aliases else [])
    )
    if key.startswith("PF17_Hare"):
        a.tags = list(a.tags) + ["NEV_ID_FPadUnion" + key]
    a.root_component.set_mobility(u.ComponentMobility.STATIC)
    c = component(a)
    c.modify()
    c.set_mobility(u.ComponentMobility.STATIC)
    assert not row["overrides"]
    c.set_editor_property("override_materials", [])
    assert c.set_static_mesh(load(row["mesh"])), label
    c.set_collision_profile_name(row["collision"])
    c.set_cast_shadow(row["shadow"])
    if row["ism"]:
        assert not c.get_instance_count()
        c.add_instances([tform(p) for p in row["instances"]], False, True, True)
        c.set_cull_distances(*row["cull"])
    setwp(a, key, row)


def change():
    global bp
    bp = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
    assert bp
    for name in set(old) | {garden} | set(plan["trim"]):
        a = actors[name]
        r = prior[name]
        assert (
            descs[name].guid.export_text() == r["guid"]
            and r["mesh"] == snap(a)["mesh"]
            and "Nevsky_Manual" not in map(str, a.tags)
        ), name
        assert "NEV_ID_" + name[4:] in map(str, a.tags)
        assert same(pack(a.get_actor_transform()), r["actor"])
    retire_previous()
    a = actors[garden]
    a.modify()
    c = component(a)
    c.modify()
    assert c.set_static_mesh(garden_obj)
    a.tags = list(a.tags) + [marker, "Nevsky_Manual"]
    for name, exclude in plan["trim"].items():
        a = actors[name]
        a.modify()
        c = component(a)
        c.modify()
        assert c.get_instance_count() == len(prior[name]["instances"])
        for i in sorted(exclude, reverse=True):
            assert c.remove_instance(i)
        a.tags = list(a.tags) + [marker, "Nevsky_Manual"]
    for key, row in src_rows.items():
        write_one(key, row)


def retire_previous():
    for name in set(old) - set(aliases.values()):
        a = actors[name]
        c = component(a)
        a.modify()
        c.modify()
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        c.set_visibility(False, True)
        c.set_collision_profile_name("NoCollision")
        a.set_editor_property("enable_auto_lod_generation", False)
        a.set_editor_property("is_editor_only_actor", True)
        a.tags = list(a.tags) + [marker, "Nevsky_Manual", "Replaced"]


def validate():
    for name in set(old) | {garden} | set(plan["trim"]):
        assert descs[name].guid.export_text() == prior[name]["guid"], name
        a = actors[name]
        assert marker in map(str, a.tags) and "NEV_ID_" + name[4:] in map(
            str, a.tags
        ), name
        if name in old and name not in aliases.values():
            assert (
                not a.get_actor_enable_collision() and not component(a).is_visible()
            ), name
    assert component(actors[garden]).static_mesh == garden_obj
    for name, exclude in plan["trim"].items():
        left = [p for i, p in enumerate(prior[name]["instances"]) if i not in exclude]
        actual = snap(actors[name])["instances"]
        assert len(left) == len(actual) and all(
            any(same(x, y) for y in actual) for x in left
        )
    for label in layout["retained"]:
        assert descs[label].guid.export_text() == prior[label]["guid"]
        assert snap(actors[label])["mesh"] == prior[label]["mesh"]
    validate_rows()


def validate_rows():
    counts = {}
    for key, row in src_rows.items():
        label = aliases.get(key, key)
        a = actors[label]
        assert marker in map(str, a.tags), label
        r = snap(a)
        assert all(
            r[k] == row[k] for k in ("mesh", "ism", "collision", "shadow", "overrides")
        ), label
        assert same(row["actor"], r["actor"]), label
        if r["ism"]:
            assert r["cull"] == row["cull"] and len(r["instances"]) == len(
                row["instances"]
            ), label
            assert all(same(x, y) for x, y in zip(r["instances"], row["instances"])), (
                label
            )
        part = key.split("_")[0]
        counts[part] = counts.get(part, 0) + len(row.get("instances", [0]))
    assert not any(k in actors for k in ("TP17_PortalCaps_01", *aliases))
    print("UNION_READY", counts)
    dump(out / "counts.json", counts)


def persist():
    dirty = list(save.get_dirty_map_packages()) + list(
        save.get_dirty_content_packages()
    )
    allowed = tuple(
        "/Game/" + p + "/Maps/Petrograd/Main/Petrograd_Blockout/"
        for p in ("__ExternalActors__", "__ExternalObjects__")
    )
    outside = [
        p.get_path_name() for p in dirty if not p.get_path_name().startswith(allowed)
    ]
    assert not outside, outside[:5]
    print("UNION_DIRTY", len(dirty))
    if mode == "apply" and dirty:
        assert save.save_packages(dirty, True)
        clean()
    if mode == "verify":
        clean()


def run_probes():
    u.EditorPythonScripting.set_keep_python_script_alive(True)
    frames = 0
    start = time.monotonic()

    def tick(dt):
        nonlocal frames
        frames += 1
        if frames < 28 or time.monotonic() - start < 3:
            return
        try:
            exec((here / "probes.py").read_text(), globals())
            if not probe() and (trio or mode != "rehearse"):
                if not trio and time.monotonic() - start < 48:
                    frames = -140
                    return
                raise ValueError("Inspect physical checks before saving")
            persist()
            print("UNION_DONE", mode)
        except Exception:
            u.log_error("UNION_ERROR " + traceback.format_exc())
        u.unregister_slate_post_tick_callback(handle)
        u.EditorPythonScripting.set_keep_python_script_alive(False)

    handle = u.register_slate_post_tick_callback(tick)


if trio:
    exec((here.parent / "Trio/install.py").read_text(), globals())
else:
    marker = "FullUnion17"
    aliases = layout["aliases"]
    garden = "NEV_FExtBGardens"
    plan = layout["plan"]
    prior = layout["legacy"]
    src_rows = read(source_file)
    assert not lv.is_in_play_in_editor()
    garden_obj = garden_asset()
    clean()
    installed = [k for k in src_rows if k in actors]
    from runpy import run_path

    cluster = run_path(str(here.parent / "Trio/clusters.py"))
    variants = cluster["prepare"](src_rows, mode == "apply")
    dump(out / "variants.json", variants)
    clean()
    cluster["bind"](src_rows, variants, actors, installed, mode, component, marker)
    if not installed and mode != "verify":
        change()
    validate()
    sys.path.insert(0, str(here.parent / "Tauride"))
    from lights import interior_lighting

    interior_lighting(ed, actors, marker, mode)
    u.SystemLibrary.execute_console_command(
        world, "Editor.AsyncAssetCompilationFinishAll"
    )
    run_probes()
