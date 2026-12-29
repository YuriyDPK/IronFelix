"""Executed in scene.py after package and identity checks."""

import time, traceback

changed = set()


def retire(k):
    a = actors["NEV_" + k]
    c = comp(a)
    a.modify()
    c.modify()
    a.set_actor_hidden_in_game(True)
    a.set_actor_enable_collision(False)
    c.set_visibility(False, True)
    c.set_collision_profile_name("NoCollision")
    a.set_editor_property("enable_auto_lod_generation", False)
    a.set_editor_property("is_editor_only_actor", True)
    a.tags = list(a.tags) + ["DS17", "Nevsky_Manual", "Replaced"]
    changed.add(a.get_actor_label())


def replace(k, info):
    a = actors["NEV_" + k]
    c = comp(a)
    assert (a.get_actor_location() - V(*info["location"])).length() < 1
    mesh = lib.load_asset(info["path"])
    assert mesh and not c.get_editor_property("override_materials"), k
    a.modify()
    c.modify()
    c.set_static_mesh(mesh)
    a.tags = [t for t in a.tags if not str(t).startswith("NEV_HASH_")] + [
        "NEV_HASH_" + info["hash"][:12],
        "DS17",
        "Nevsky_Manual",
        "DistrictSeam",
    ]
    changed.add(a.get_actor_label())


def create(label, model, count):
    info = d["models"][model]
    single = model.startswith("Shell")
    poses = [
        p
        for p in info["poses_cm_yaw_scale"]
        if label == f"NW17_{model}_{int(p[0] // 12800)}_{int(p[1] // 12800)}"
    ]
    assert len(poses) == count
    t = tr(poses[0])
    a = ed.spawn_actor_from_class(
        u.StaticMeshActor if single else bp,
        t.translation,
        t.rotation.rotator() if single else u.Rotator(),
        False,
    )
    assert a
    a.set_actor_label(label)
    a.tags = ["NW17", "DS17", model, label]
    a.root_component.set_mobility(u.ComponentMobility.STATIC)
    c = comp(a)
    c.set_mobility(u.ComponentMobility.STATIC)
    mesh = lib.load_asset(info["path"])
    assert mesh
    c.set_static_mesh(mesh)
    c.set_collision_profile_name(
        "BlockAll" if info["collision_per_mesh"] else "NoCollision"
    )
    if not single:
        assert not c.get_instance_count()
        c.add_instances([tr(p) for p in poses], False, True, True)
        c.set_cull_distances(0, 0)
    a.set_actor_tick_enabled(False)
    actors[label] = a
    changed.add(label)


def insert_level(label, path):
    target = u.load_object(None, path + "." + path.split("/")[-1])
    assert target, path
    a = ed.spawn_actor_from_class(u.LevelInstance, V(0, 0, 0), u.Rotator(), False)
    a.set_actor_label(label)
    a.tags = ["DS17", label]
    a.set_editor_property(
        "desired_runtime_behavior", u.LevelInstanceRuntimeBehavior.LEVEL_STREAMING
    )
    a.set_editor_property("world_asset", target)
    a.set_editor_property("is_spatially_loaded", True)
    distant = label in {
        "DS17_Smolny_Institute",
        "DS17_Smolny_Monastery",
        "DS17_Smolny_Cathedral",
        "DS17_Station_Terminal",
        "DS17_Station_District",
        "DS17_Works_Sheds",
        "DS17_Works_Settlement",
    }
    a.set_editor_property("enable_auto_lod_generation", distant)
    if distant:
        a.set_editor_property("hlod_layer", lib.load_asset(policy.LAYER))
    actors[label] = a
    changed.add(label)


if not installed:
    assert mode in ("audit", "apply")
    bp = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
    assert bp
    for k in sorted(old):
        retire(k)
    for k, info in joins.items():
        replace(k, info)
    for label, (model, count) in expected.items():
        create(label, model, count)
    for label, path in layers.items():
        insert_level(label, path)
else:
    assert mode in ("audit", "check", "apply")
replaced = {k: actors["NEV_" + k] for k in d["replace_by_id"]}
west = {n: actors[n] for n in expected}
if not installed:
    policy.configure(west, replaced, lock["token"], verify_only=False)
policy.configure(west, replaced, lock["token"])
for k in old:
    a = actors["NEV_" + k]
    assert (
        not a.get_actor_enable_collision()
        and not comp(a).is_visible()
        and a.get_editor_property("is_editor_only_actor")
    )
for k in joins:
    a = actors["NEV_" + k]
    assert (
        asset(a) == joins[k]["path"]
        and a.get_actor_enable_collision()
        and comp(a).is_visible()
    )
for k in initial:
    assert guid(actors[k]) == initial[k]
for k, path in layers.items():
    a = actors[k]
    assert a.get_editor_property("world_asset").get_path_name().split(".")[0] == path
    assert (
        a.get_editor_property("is_spatially_loaded")
        and a.get_actor_location().length() < 0.01
    )
    assert (
        a.get_editor_property("desired_runtime_behavior")
        == u.LevelInstanceRuntimeBehavior.LEVEL_STREAMING
    )
print("DS17_INSTANCES", len(west), len(layers), len(old), len(joins))
start = time.monotonic()


def done():
    u.unregister_slate_post_tick_callback(handle)
    u.EditorPythonScripting.set_keep_python_script_alive(False)


frames = 0


def tick(dt):
    global frames
    frames += 1
    try:
        # Standalone LI must have real extents before WP serialises its descriptor.
        if frames < 6:
            return
        level_names = {p.split("/")[-1] for p in layers.values()}
        names = [v.get_path_name() for v in u.EditorLevelUtils.get_levels(world)]
        live = {
            name
            for name in level_names
            if any(("/" + name + "_LevelInstance_") in s for s in names)
        }
        missing = level_names - live
        if missing and time.monotonic() - start < 90:
            return
        print("DS17_STREAM", len(live), sorted(missing))
        dump("sublevels", names)
        assert not missing, missing
        dump(
            "spatial",
            {
                n: [coords(desc[n].bounds.min), coords(desc[n].bounds.max)]
                for n in layers
                if n in desc
            },
        )
        bounds = {}
        for name in layers:
            c, e = actors[name].get_actor_bounds(False, True)
            bounds[name] = [coords(c), coords(e)]
        empty = [n for n, (c, e) in bounds.items() if max(e) < 10]
        if empty and time.monotonic() - start < 45:
            return
        dump("bounds", bounds)
        print("DS17_BOUNDS", empty)
        assert not empty, empty
        u.SystemLibrary.execute_console_command(
            world, "Editor.AsyncAssetCompilationFinishAll"
        )
        exec(
            compile((src / "probes.py").read_text(), str(src / "probes.py"), "exec"),
            globals(),
        )
        exec(
            compile(
                (src / "lighting.py").read_text(), str(src / "lighting.py"), "exec"
            ),
            globals(),
        )
        pkgs = packages()
        dump("dirty", [p.get_path_name() for p in pkgs])
        assert all(
            p.get_path_name().startswith(
                "/Game/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout/"
            )
            for p in pkgs
        )
        assert len(pkgs) == len(changed), (len(pkgs), len(changed))
        if mode == "apply" and pkgs:
            assert save.save_packages(pkgs, True)
            clean()
        if mode == "apply" and not installed:
            runpy.run_path(str(repo / "Scripts/Interface/prepare.py"))["import_plan"]()
            clean()
        dump("guids", {k: guid(v) for k, v in actors.items()})
        print("DS17_DONE", mode, len(pkgs))
    except Exception:
        u.log_error(traceback.format_exc())
    done()


u.EditorPythonScripting.set_keep_python_script_alive(True)
handle = u.register_slate_post_tick_callback(tick)
