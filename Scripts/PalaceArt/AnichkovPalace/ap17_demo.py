"""Only the gallery may be opened or saved here. Replay checks the serialized instances."""

from pathlib import Path
from math import sin, cos, radians
import json, time, os
import unreal as u
from layout import probes, views, point, DEMO, ANGLE, routes, joins

out = (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))
    / "AnichkovPalace"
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
    ob.set_actor_label("AP17_" + label)
    ob.tags = [u.Name("AP17"), u.Name("AP17_" + label)]
    return ob


def tm(row):
    t = u.Transform()
    t.translation = V(*row["at"])
    t.scale3d = V(*row["scale"])
    t.rotation = R(yaw=row["yaw"]).quaternion()
    return t


def validate(data, groups, cameras):
    result = {}
    labels = {
        a.get_actor_label(): a
        for a in actors.get_all_level_actors()
        if "AP17" in map(str, a.tags)
    }
    assert len(labels) == len(groups) + len(cameras) + 4, len(labels)
    for (k, state), items in groups.items():
        a = labels["AP17_" + k + "_" + state]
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
                abs((t.rotation.rotator().yaw - row["yaw"] + 180) % 360 - 180) < 0.01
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

    free = []
    for room in joins()["interior_reserves"]:
        centre = V(*room["centre_cm"])
        half = V(*[m * 50 for m in room["clear_box_m"]])
        hit = u.SystemLibrary.box_trace_single(
            w, centre, centre + V(0, 0, 0.1), half, R(yaw=room["yaw"]), *opts
        )
        assert not hit, (room["purpose"], str(hit.export_text())[:550] if hit else "")
        free.append(room["purpose"])
    result["clear_interior_volumes"] = free
    blocked = {}

    def vec(p):
        return V(*point(*p))

    for k, p, q in probes():
        hit = trace(vec(p), vec(q))
        label = hit.get_actor_label() if hit else "miss"
        assert label.startswith("AP17_" + k), (
            k,
            label,
        )
        blocked[k] = label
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
                if max(p[2], q[2]) > 0.1:
                    assert who.startswith(
                        ("AP17_Rossi", "AP17_Portico", "AP17_Entry")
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
        print("AP17 route", name, steps)
    for k in cameras:
        cameras[k]["object"] = labels["AP17_Camera_" + k].get_name()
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
    groups = {}
    for row in json.loads((out / "placement.json").read_text()):
        groups.setdefault((row["id"], row["zone"]), []).append(row)
    assert set(inventory) == {k for k, _ in groups}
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
    print("AP17 world", world())
    generated = [a for a in actors.get_all_level_actors() if "AP17" in map(str, a.tags)]
    if not generated or os.getenv("AP17_REFRESH_DEMO") == "1":
        if not generated:
            assert not any(
                isinstance(a, (u.StaticMeshActor, u.CameraActor, u.PlayerStart))
                for a in actors.get_all_level_actors()
            )
        previous = {a.get_actor_label(): a for a in generated}
        assert len(previous) == len(generated)

        def owned(cls, label, loc, rot):
            if "AP17_" + label not in previous:
                return spawn(cls, label, loc, rot)
            ob = previous["AP17_" + label]
            assert "AP17_" + label in map(str, ob.tags)
            ob.modify()
            ob.set_actor_location_and_rotation(V(*loc), rot, False, True)
            return ob

        for (k, state), items in groups.items():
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
        print("AP17 placements", len(groups))
        owned(u.PlayerStart, "Start", point(1645, 65, 1.08), R(yaw=ANGLE - 90))
        sun = owned(
            u.DirectionalLight,
            "Sun",
            point(1620, 110, 11),
            R(pitch=-23, yaw=ANGLE + 33),
        )
        lc = sun.get_component_by_class(u.DirectionalLightComponent)
        lc.set_mobility(u.ComponentMobility.MOVABLE)
        lc.set_editor_property("atmosphere_sun_light", True)
        lc.set_editor_property("light_source_angle", 1.45)
        lc.set_intensity(3.55)
        lc.set_light_color(u.LinearColor(1, 0.914, 0.818, 1))
        owned(u.SkyAtmosphere, "Sky", point(1620, 110, 0), R())
        sky = owned(
            u.SkyLight, "Ambient", point(1620, 110, 10), R()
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
            if k == "Nevsky":
                cam.set_editor_property(
                    "auto_activate_for_player", u.AutoReceiveInput.PLAYER0
                )
            print("AP17 camera", k, cam.get_name())
        result = validate(data, groups, cameras)
        world()
        assert levels.save_current_level()
        print("AP17 map saved")
        assert levels.load_level(DEMO)
    result = validate(data, groups, cameras)
    elapsed = round(time.monotonic() - start, 3)
    print(
        "AP17 validated",
        elapsed,
        "cached",
        bool(generated) and os.getenv("AP17_REFRESH_DEMO") != "1",
    )
    (out / "checks.json").write_text(json.dumps(result, indent=2))
    from layers import assemble_layers

    assemble_layers(inventory, bp)
