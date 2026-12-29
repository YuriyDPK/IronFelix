"""Only the gallery may be opened or saved here. Replay checks the serialized instances."""

from pathlib import Path
from math import sin, cos, radians
import json, time, os
import unreal as u
from layout import probes, views, point, DEMO, ANGLE, routes, joins

out = (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))
    / "FinlandStation"
)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
worlds = u.get_editor_subsystem(u.UnrealEditorSubsystem)
lib = u.EditorAssetLibrary
V, R = u.Vector, u.Rotator


def world():
    w = worlds.get_editor_world()
    assert w.get_path_name().split(".")[0] == DEMO, w
    return w


def spawn(cls, label, loc, rot):
    world()
    ob = actors.spawn_actor_from_class(cls, V(*loc), rot, False)
    ob.set_actor_label("FS17_" + label)
    ob.tags = [u.Name("FS17"), u.Name("FS17_" + label)]
    return ob


def tm(row):
    t = u.Transform()
    t.translation = V(*row["at"])
    t.scale3d = V(*row["scale"])
    t.rotation = R(yaw=row["yaw"], pitch=row["pitch"]).quaternion()
    return t


def validate(data, groups, cameras):
    result = {}
    labels = {
        a.get_actor_label(): a
        for a in actors.get_all_level_actors()
        if {"FS17", "FS17Layer"}.intersection(map(str, a.tags))
    }
    assert len(labels) == len(groups) + len(cameras) + 4, len(labels)
    for label, items in groups.items():
        k = items[0]["id"]
        a = labels[label]
        c = a.get_component_by_class(u.InstancedStaticMeshComponent)
        assert c.get_instance_count() == len(items)
        assert c.static_mesh.get_name() == data[k]["mesh"]
        assert all(
            c.get_material(i) == c.static_mesh.get_material(i)
            for i in range(c.get_num_materials())
        ), k
        assert str(c.get_collision_profile_name()) == (
            "BlockAll" if data[k]["ucx"] else "NoCollision"
        )
        for i, row in enumerate(items):
            t = c.get_instance_transform(i, True)
            e = tm(row)
            assert (t.translation - e.translation).length() < 0.1 and (
                t.scale3d - e.scale3d
            ).length() < 0.0001, (k, i)
            assert (
                abs(t.rotation.rotator().pitch - row["pitch"]) < 0.01
                and abs((t.rotation.rotator().yaw - row["yaw"] + 180) % 360 - 180)
                < 0.01
            ), (k, i)
    w = world()
    opts = [u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, False]
    by_path = {
        a.get_component_by_class(u.InstancedStaticMeshComponent).get_path_name(): a
        for a in labels.values()
        if a.get_component_by_class(u.InstancedStaticMeshComponent)
    }

    def trace(p, q):
        hit = u.SystemLibrary.line_trace_single(w, p, q, *opts)
        if not hit:
            return None
        details = hit.export_text()
        assert "bBlockingHit=True" in details, details
        found = [a for path, a in by_path.items() if "'" + path + "'" in details]
        assert len(found) == 1, details
        return found[0]

    from sockets_fs import fittings

    result["nodes"] = fittings(["Halls", "Yard", "Stock", "District"], DEMO, False)
    blocked = {}

    def vec(p):
        return V(*point(*p))

    for k, p, q in probes():
        hit = trace(vec(p), vec(q))
        label = hit.get_actor_label() if hit else "miss"
        assert label.startswith("FS17_" + k), (
            k,
            label,
        )
        blocked[k + "@" + str(p[2])] = label
    assert not trace(vec((35, 19, 1.6)), vec((35, 23, 1.6)))
    walked = {}
    supports = 0
    import math

    for name, line in routes().items():
        steps = 0
        for p, q in zip(line, line[1:]):
            length = math.dist(p, q)
            n = math.ceil(length / 0.39)
            for i in range(n + 1):
                f = i / n
                pos = vec([a + (b - a) * f for a, b in zip(p, q)])
                hit = trace(pos + V(0, 0, 17), pos - V(0, 0, 17))
                assert hit, (name, p, q, i, pos)
                who = hit.get_actor_label()
                if p[2] > 0.44 and q[2] > 0.44:
                    assert who.startswith(
                        (
                            "FS17_Spine",
                            "FS17_Pavilion",
                            "FS17_Deck",
                            "FS17_IslandDeck",
                            "FS17_Ramp",
                        )
                    ), who
                steps += 1
            delta = V(0, 0, 115 if max(p[2], q[2]) > 0.1 else 104)
            hit = u.SystemLibrary.capsule_trace_single(
                w, vec(p) + delta, vec(q) + delta, 42.0, 96.0, *opts
            )
            assert not hit, (name, p, q, str(hit.export_text())[:950] if hit else "")
        supports += steps
        walked[name] = dict(
            supports=steps,
            segments=len(line) - 1,
            metres=round(sum(math.dist(p, q) for p, q in zip(line, line[1:])), 3),
        )
        print("FS17 route", name, steps)
    seams = 0
    for v in (18.0, 31.43):
        for j in range(-11, 12):
            for delta in (-0.02, 0, 0.02):
                p = vec((7 * j + delta, v, 0.5))
                ground = trace(p + V(0, 0, 17), p - V(0, 0, 17))
                assert ground and ground.get_actor_label().startswith(
                    ("FS17_IslandDeck", "FS17_Deck", "FS17_Ramp")
                ), (v, j, delta)
                seams += 1
    result["platform_seam_hits"] = seams
    # Ignore the parked stock during the swept loading-gauge test.
    envelope = json.loads((out / "motion.json").read_text())["envelope_m"]
    start, stop, width, height = envelope
    ignore = [v for label, v in labels.items() if "_Stock_" in label]
    assert ignore
    centre = height / 2 + 0.1
    hit = u.SystemLibrary.box_trace_single(
        w,
        vec((start, 22.6, centre)),
        vec((stop, 22.6, centre)),
        V(1, width * 50, height * 50 - 1),
        R(yaw=ANGLE),
        opts[0],
        False,
        ignore,
        opts[3],
        False,
    )
    assert not hit, str(hit.export_text())[:950] if hit else ""
    result["swept_T1_m"] = envelope
    for k in cameras:
        cameras[k]["object"] = labels["FS17_Camera_" + k].get_name()
    result.update(
        blocked=blocked,
        supports=supports,
        clear_corridors=walked,
        instance_groups=len(groups),
        instances=sum(map(len, groups.values())),
        cameras=cameras,
    )
    return result


def assemble(inventory, mats, bp):
    start = time.monotonic()
    data = json.loads((out / "source.json").read_text())
    from layers import assemble_layers, groups as batches, packages

    rows = json.loads((out / "placement.json").read_text())
    groups = batches(p for p in rows if p["zone"] != "Test")
    groups["FS17_Court_Test"] = [p for p in rows if p["zone"] == "Test"]
    assert {p["id"] for p in rows} == set(inventory)
    cameras = {
        name: dict(at=p, yaw=yaw, pitch=pitch, fov=fov)
        for name, (p, yaw, pitch, fov) in views().items()
    }
    assert worlds.get_editor_world().get_path_name().startswith("/Engine/Maps/Entry.")
    existing = lib.does_asset_exist(DEMO)
    if existing:
        assert levels.load_level(DEMO)
    else:
        assert levels.new_level(DEMO)
    assemble_layers(inventory, bp)
    assert levels.load_level(DEMO)
    print("FS17 world", world())
    generated = [a for a in actors.get_all_level_actors() if "FS17" in map(str, a.tags)]
    if not generated or os.getenv("FS17_REFRESH_DEMO") == "1":
        if not generated:
            assert not any(
                isinstance(a, (u.StaticMeshActor, u.CameraActor, u.PlayerStart))
                for a in actors.get_all_level_actors()
            )
        previous = {a.get_actor_label(): a for a in generated}
        assert len(previous) == len(generated)

        def owned(cls, label, loc, rot):
            if "FS17_" + label not in previous:
                return spawn(cls, label, loc, rot)
            ob = previous["FS17_" + label]
            assert "FS17_" + label in map(str, ob.tags)
            ob.modify()
            ob.set_actor_location_and_rotation(V(*loc), rot, False, True)
            return ob

        for (k, state), items in {("Court", "Test"): groups["FS17_Court_Test"]}.items():
            a = owned(bp, k + "_" + state, items[0]["at"], R())
            c = a.get_component_by_class(u.InstancedStaticMeshComponent)
            a.root_component.set_mobility(u.ComponentMobility.STATIC)
            c.modify()
            c.clear_instances()
            c.set_mobility(u.ComponentMobility.STATIC)
            c.set_static_mesh(lib.load_asset(inventory[k]["path"]))

            c.set_collision_profile_name(
                "BlockAll" if data[k]["ucx"] else "NoCollision"
            )
            c.add_instances([tm(row) for row in items], False, True, False)
            assert c.get_instance_count() == len(items)
        print("FS17 placements", len(groups))
        owned(u.PlayerStart, "Start", point(0, -15, 1.08), R(yaw=ANGLE - 90))
        sun = owned(
            u.DirectionalLight,
            "Sun",
            point(0, -18, 11),
            R(pitch=-23, yaw=ANGLE - 56),
        )
        lc = sun.get_component_by_class(u.DirectionalLightComponent)
        lc.set_mobility(u.ComponentMobility.MOVABLE)
        lc.set_editor_property("atmosphere_sun_light", True)
        lc.set_editor_property("light_source_angle", 1.45)
        lc.set_intensity(3.55)
        lc.set_light_color(u.LinearColor(1, 0.914, 0.818, 1))
        owned(u.SkyAtmosphere, "Sky", point(0, -18, 0), R())
        sky = owned(
            u.SkyLight, "Ambient", point(0, -18, 10), R()
        ).get_component_by_class(u.SkyLightComponent)
        sky.set_mobility(u.ComponentMobility.MOVABLE)
        sky.set_editor_property("real_time_capture", True)
        sky.set_intensity(1.7)
        for k, r in cameras.items():
            cam = owned(
                u.CameraActor, "Camera_" + k, r["at"], R(yaw=r["yaw"], pitch=r["pitch"])
            )
            cam.camera_component.set_field_of_view(r["fov"])
            # Per-shot compensation on gallery cameras only.
            pp = cam.camera_component.get_editor_property("post_process_settings")
            pp.set_editor_property("override_auto_exposure_bias", True)
            pp.set_editor_property(
                "auto_exposure_bias", 0.12 if k in ["Top", "Far"] else 0.48
            )
            cam.camera_component.set_editor_property("post_process_settings", pp)
            if k == "Square":
                cam.set_editor_property(
                    "auto_activate_for_player", u.AutoReceiveInput.PLAYER0
                )
            print("FS17 camera", k, cam.get_name())
        parent = world()
        if not generated:
            for name, path in packages().items():
                streaming = u.EditorLevelUtils.add_level_to_world(
                    parent, path, u.LevelStreamingDynamic
                )
                assert streaming, path
                streaming.set_editor_property("initially_loaded", True)
                streaming.set_editor_property("initially_visible", True)
        assert u.EditorLoadingAndSavingUtils.save_map(parent, DEMO)
        print("FS17 map saved")
        assert levels.load_level(DEMO)
    u.GameplayStatics.flush_level_streaming(world())
    for name, path in packages().items():
        stream = u.GameplayStatics.get_streaming_level(world(), u.Name(path))
        assert (
            stream
            and stream.is_level_loaded()
            and stream.get_editor_property("initially_loaded")
            and stream.get_editor_property("initially_visible")
        ), path
    result = validate(data, groups, cameras)
    result["loaded_levels"] = packages()
    elapsed = round(time.monotonic() - start, 3)
    print(
        "FS17 validated",
        elapsed,
        "cached",
        bool(generated) and os.getenv("FS17_REFRESH_DEMO") != "1",
    )
    (out / "checks.json").write_text(json.dumps(result, indent=2))
