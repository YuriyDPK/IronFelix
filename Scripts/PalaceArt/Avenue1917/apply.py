"""Install only the selected World Partition changes. An interrupted run is safe to resume."""

sys.path.insert(0, str(repo / "Scripts/PalaceArt"))
baseline = read(src / "baseline.json")
for label, original in baseline.items():
    a = actors[label]
    assert (
        guid(a) == original["guid"]
        and math.dist(original["position"], xyz(a.get_actor_location())) < 0.2
    ), label
    c = comp(a)
    assert c.is_visible() and not a.get_editor_property("hidden")
    assert c.static_mesh.get_path_name() == original["mesh"] or (
        "/Avenue1917/" in c.static_mesh.get_path_name() and "AV17" in map(str, a.tags)
    ), label
    if "AV17" not in map(str, a.tags):
        assert original["materials"] == [
            m.get_path_name() if m else None for m in c.get_materials()
        ], label
changed = set()


def change(label):
    assert mode == "apply", ("unexpected change", label)
    if label in changed:
        return
    changed.add(label)
    a = actors[label]
    a.modify()
    if comp(a):
        comp(a).modify()
    a.tags = list(a.tags) + [
        tag for tag in ("AV17", "Nevsky_Manual") if tag not in map(str, a.tags)
    ]


def override(label, material_map):
    c = comp(actors[label])
    for i, slot in enumerate(c.get_material_slot_names()):
        wanted = material_map.get(str(slot))
        if not wanted or c.get_material(i) == wanted:
            continue
        change(label)
        c.set_material(i, wanted)
        assert c.get_material(i) == wanted, label


if mode != "plan":
    for filename in ("finishes", "assets"):
        exec((src / (filename + ".py")).read_text(), globals())
    assert not dirty(), [p.get_path_name() for p in dirty()][:4]
    for k, m in assets.items():
        overlay = k == "STG"
        label = "AV17_STG_Windows" if overlay else "NEV_" + k
        if label not in actors:
            assert overlay and mode == "apply"
            a = ed.spawn_actor_from_class(
                u.StaticMeshActor, V(*m["location"]), u.Rotator(), False
            )
            a.set_actor_label(label)
            a.set_folder_path(actors["NEV_I02"].get_folder_path())
            a.set_editor_property("enable_auto_lod_generation", False)
            a.set_editor_property("is_spatially_loaded", True)
            actors[label] = a
        a = actors[label]
        c = comp(a)
        assert math.dist(m["location"], xyz(a.get_actor_location())) < 0.2, label
        if c.static_mesh != meshes[k]:
            change(label)
            c.set_editor_property("override_materials", [])
            assert c.set_static_mesh(meshes[k])
            if overlay:
                c.set_collision_profile_name("NoCollision")
                c.set_cast_shadow(False)
                c.set_editor_property("ld_max_draw_distance", 11500.0)
                a.set_actor_enable_collision(False)
        assert c.static_mesh == meshes[k] and not list(
            c.get_editor_property("override_materials")
        )
        if not overlay:
            assert a.get_actor_enable_collision() and "BlockAll" in str(
                c.get_collision_profile_name()
            ), (k, c.get_collision_profile_name())
    for name in sorted(baseline):
        if name.startswith("NW17_"):
            kit = name.split("_")[1]
            glass = (
                shop
                if kit in ("Case", "CurvedCase", "Double")
                else (
                    bank
                    if kit in ("WA", "WB", "WC", "ArchedGranite", "Tall")
                    else light
                )
            )
            palette = dict(west_coats, Glazing=glass, Transom=light)
            if kit == "Shell18":
                palette["Plinth"] = polished
            if kit.startswith("Shell"):
                palette["Plinth"] = palette.get("Plinth", plinth)
            override(name, palette)
        elif name == "NEV_IRoad":
            override(
                name,
                dict(
                    Street=pa("Sets"),
                    Lime=pa("Quay"),
                    Trim=pa("Granite"),
                    Zinc=pa("Iron"),
                ),
            )
        elif name == "NEV_I06":
            override(
                name, dict(Trim=pa("Granite"), Lime=pa("Limestone"), Zinc=pa("Earth"))
            )
        elif name[4:] not in assets:
            override(
                name,
                dict(
                    Lime=secondary[sum(map(ord, name)) % len(secondary)],
                    Trim=trim,
                    Reveal=light,
                    Zinc=pa("Roof"),
                ),
            )
    # The existing interaction actor stays movable. Preserve its native mesh, scale,
    # rotation behaviour, collision and prompt. No changes to the class or CDO.
    boxes = [(n, a) for n, a in actors.items() if isinstance(a, u.InteractionTestActor)]
    assert len(boxes) == 1, len(boxes)
    box_label, box = boxes[0]
    box_mesh = comp(box)
    assert box_mesh.static_mesh.get_path_name() == "/Engine/BasicShapes/Cube.Cube"
    assert (
        box.get_name() == "InteractionTestActor_UAID_685EDD2FCD26841F03_1784920799"
    ), box.get_name()
    assert box.get_actor_enable_collision() and "BlockAll" in str(
        box_mesh.get_collision_profile_name()
    )
    code = (src / "packing.usf").read_text()
    crate = "M_AV17_Packing_" + sha(code.encode())[:10]
    if lib.does_asset_exist(folder + "/" + crate):
        timber = named(folder + "/" + crate)
    else:
        assert mode == "apply"
        make = types.FunctionType(
            shared.master.__code__, dict(vars(shared), root=folder)
        )
        material_maps = maps("dark_wooden_planks")
        timber = make(
            {
                key.replace("dark_wooden_planks", "Cast"): value
                for key, value in material_maps.items()
            },
            crate,
            code,
        )
    assert lib.get_metadata_tag(timber, "ArtShader") == sha(code.encode())
    if box_mesh.get_material(0) != timber:
        assert not box_mesh.get_editor_property("override_materials") or "AV17" in map(
            str, box.tags
        )
        change(box_label)
        box_mesh.set_material(0, timber)
    assert box_mesh.get_material(0) == timber
    print("AV17: surfaces", len(changed))
exec((src / "crowd.py").read_text(), globals())
if mode != "plan":
    assert len(ready) >= 21, "incomplete street supports"
    existing = {k for k in actors if k.startswith("AV17_Citizen")}
    assert not existing - set(ready), existing - set(ready)
    for name, row in ready.items():
        origin = actors[row["model"]]
        path = [V(*p) for p in row["points"]]
        digest = "AV_Walk_" + sha(json.dumps(row, sort_keys=True).encode())[:12]
        if name not in actors:
            assert mode == "apply"
            person = ed.duplicate_actor(origin, world, V(0, 0, 0))
            assert person and person != origin
            person.set_actor_label(name)
            person.tags = ["AV17", str(origin.tags[-1])]
            actors[name] = person
        person = actors[name]
        assert isinstance(person, u.StreetPedestrian)
        if digest not in map(str, person.tags):
            change(name)
            person.tags = ["AV17", digest, str(origin.tags[-1])]
            person.set_actor_location(path[0], False, True)
            person.set_editor_property("pavement", path)
            for prop in ("pace", "dwell", "start_seconds", "look_yaw"):
                person.set_editor_property(prop, float(row[prop]))
        if "half_height" in row:
            capsule = person.get_component_by_class(u.CapsuleComponent)
            h = row["half_height"]
            if abs(capsule.get_unscaled_capsule_half_height() - h) > 0.001:
                change(name)
                capsule.modify()
                capsule.set_capsule_size(32.0, h, False)
                capsule.set_relative_location(V(0, 0, h), False, True)
            assert abs(capsule.get_unscaled_capsule_half_height() - h) < 0.001
        assert person.get_editor_property(
            "walk_and_rest"
        ) == origin.get_editor_property("walk_and_rest")
        assert (
            person.get_component_by_class(
                u.SkeletalMeshComponent
            ).get_skeletal_mesh_asset()
            == origin.get_component_by_class(
                u.SkeletalMeshComponent
            ).get_skeletal_mesh_asset()
        )
        assert (
            person.get_actor_enable_collision()
            and person.get_editor_property("is_spatially_loaded")
            and not person.get_editor_property("enable_auto_lod_generation")
        )
        assert len(person.get_editor_property("pavement")) == len(path)
        assert math.dist(xyz(person.get_actor_location()), row["points"][0]) < 0.2
    # Guard the original IDs, active mesh and set of packages. Do not write persistent level, lighting or shared map settings.
    for name, old in baseline.items():
        assert guid(actors[name]) == old["guid"]
    for k in ("NEV_I01", "NEV_I11"):
        assert info(actors[k]) == read(out / "snapshot.json")[k]
    active_packages = dirty()
    pkg_names = [p.get_path_name() for p in active_packages]
    dump("modified", dict(actors=sorted(changed), packages=pkg_names))
    print("AV17: changes", len(changed), len(pkg_names))
    assert len(pkg_names) == len(changed), (len(pkg_names), len(changed))
    for n in pkg_names:
        assert n.startswith(
            "/Game/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout/"
        )
        path = repo / "Content" / (n.removeprefix("/Game/") + ".uasset")
        if path.exists():
            backup = out / "Before" / path.relative_to(repo)
            backup.parent.mkdir(exist_ok=True, parents=True)
            assert not backup.exists()
            shutil.copy2(path, backup)
    dump(
        "installed",
        {k: info(a) for k, a in actors.items() if "AV17" in map(str, a.tags)},
    )
    if active_packages:
        assert mode == "apply" and save.save_packages(active_packages, True)
    assert not dirty()
