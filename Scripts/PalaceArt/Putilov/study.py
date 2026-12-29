from paths import samples, barriers, tracks, pedestrian_tracks
from place import *

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
context = "PF17_PreviewOnly"


def collision(level, logdir):
    crew = [a for a in ed.get_all_level_actors() if "PF17Crew" in map(str, a.tags)]

    def trace(x, y, h, x2, y2, h2, capsule=False):
        args = [level, u.Vector(*world(x, y, h)), u.Vector(*world(x2, y2, h2))]
        fn = u.SystemLibrary.line_trace_single
        if capsule:
            fn = u.SystemLibrary.capsule_trace_single
            args.extend((35.0, 90.0))
        return fn(*args, u.TraceTypeQuery.ECC_VISIBILITY, False, crew, u.DrawDebugTrace.NONE, False)

    failed = []
    points = 0
    sweeps = 0
    for j, x, y, h in samples():
        points += 1
        if not trace(x, y, h + 0.263, x, y, h - 0.211):
            failed.append(["floor", j, x, y, h])
        sweeps += 1
        if trace(x, y, h + 1.195, x, y, h + 1.099, True):
            failed.append(["capsule", j, x, y, h])
    for x, y, a, b, h in barriers:
        if not trace(x, y, h, a, b, h, True):
            failed.append(["barrier", x, y])
    print("PF17_TRACE", points, sweeps, len(barriers), len(failed), failed[:9])
    write(
        logdir / "collision.json",
        dict(
            tracks=tracks,
            crew=pedestrian_tracks(),
            support=points,
            capsules=sweeps,
            barriers=barriers,
            failed=failed,
        ),
    )
    assert not failed, failed[:8]


def lighting():
    from paths import shops

    def lamp(k, i, x, y, z, power, r):
        a = spawn(u.PointLight, "PF17_" + k + str(i), world(x, y, z), group="PF17_Light")
        c = a.get_component_by_class(u.PointLightComponent)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_cast_shadows(False)
        c.set_editor_property("attenuation_radius", 100.0 * r)
        c.set_editor_property("max_draw_distance", 9600.0)
        c.set_light_color(
            u.LinearColor(1, 0.304, 0.085, 1) if k == "Furnace" else u.LinearColor(1, 0.735, 0.456, 1)
        )
        c.set_intensity(float(power))

    for k, x, y, n, w, _ in shops:
        for i in range(n // 2):
            lamp("Light" + k, i, x + 6 + i * 12, y, 5.08, 25, 11.6)
    for i in range(7):
        lamp("Furnace", i, 118 + 12 * i, 168.95, 1.725, 15, 5.75)
        lamp("Furnace", i + 7, 126 + 16 * i, 246.1, 1.876, 18, 6.45)


def admin_lights(rows):
    # The corridor pendants are 18 m apart. Fill the unlit bays and the two
    # stair openings with warm bounced light, confined to the counting house.
    lamps = [([x, y, z - 15], 9.0, 585.0) for x, y, z, *_ in rows["models"]["D_Pendant"]["places"]]
    for floor in range(3):
        for x in (22, 40, 58, 76):
            lamps.append((world(x, 32.6, 2.64 + floor * 3.48), 4.5, 720.0))
    for floor, start in enumerate((39.0, 53.0)):
        for distance in (1.45, 5.19):
            height = 2.65 + floor * 3.48 + distance * 0.174 / 0.34
            lamps.append((world(start + distance, 29.4, height), 3.5, 525.0))
    for index, (location, power, radius) in enumerate(lamps):
        a = spawn(u.PointLight, "PF17_OfficeLight" + str(index), location, group="PF17_Light")
        c = a.get_component_by_class(u.PointLightComponent)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_cast_shadows(False)
        c.set_editor_property("attenuation_radius", radius)
        c.set_editor_property("max_draw_distance", 3400.0)
        c.set_light_color(u.LinearColor(1, 0.751, 0.526, 1))
        c.set_intensity(power)


def environment():
    origin = world(100, 50, 21)
    spawn(u.SkyAtmosphere, "Study_Atmosphere", world(0, 0, -3.49), group=context)
    sun = spawn(u.DirectionalLight, "Study_Sun", origin, YAW + 37, -15, context)
    sc = sun.get_component_by_class(u.DirectionalLightComponent)
    sc.set_mobility(u.ComponentMobility.MOVABLE)
    sc.set_intensity(4.32)
    sc.set_light_color(u.LinearColor(1, 0.894, 0.817, 1))
    sc.set_editor_property("atmosphere_sun_light", True)
    sky = spawn(u.SkyLight, "Study_Sky", origin, group=context)
    c = sky.get_component_by_class(u.SkyLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_intensity(1.52)
    c.set_editor_property("real_time_capture", True)
    fog = spawn(u.ExponentialHeightFog, "Study_Fog", world(0, 0, -1), group=context)
    f = fog.get_component_by_class(u.ExponentialHeightFogComponent)
    f.set_editor_property("fog_density", 0.029)
    f.set_editor_property("start_distance", 1200.0)
    spawn(u.PlayerStart, "Study_Start", world(-19, 82, 1.43), YAW, 0, context)


def scoped(data, tag):
    return dict(models={k: r for k, r in data["models"].items() if tag == "Winter" or group(k) == tag})


def check(tag, layer):
    from motion import inspect_motion

    rows = verify(layer)
    actors = ed.get_all_level_actors()
    people = [a for a in actors if "PF17Crew" in map(str, a.tags)]
    assert len(people) == (len(read(DOC / "Stations.json")) if tag in ("Winter", "People") else 0)
    labels = {a.get_actor_label(): a for a in actors if a.get_actor_label().startswith("PF17_")}
    assert len(labels) == len([a for a in actors if a.get_actor_label().startswith("PF17_")])
    if tag != "Winter":
        assert not any(a.get_actor_label().startswith("Study_") for a in actors)
    lights = [a for a in labels.values() if isinstance(a, u.PointLight)]
    assert len(lights) == {"Shops": 43, "Admin": 54, "Winter": 97}.get(tag, 0), len(lights)
    for a in people:
        assert a.get_editor_property("walk_and_rest") and len(a.get_editor_property("pavement")) >= 1
    inspect_motion(rows, tag)
    return {k: a.get_editor_property("actor_guid").export_text() for k, a in sorted(labels.items())}


def connect_layers():
    """Only for the standalone PF17 test world. Never mount on Petrograd_Blockout."""
    level = es.get_editor_world()
    assert level.get_path_name().split(".")[0] == PREVIEW_LEVEL
    environment()
    for path in LEVELS.values():
        if path != PREVIEW_LEVEL:
            # All walkable storeys and obstacles on the spawn route must
            # exist before play. Only the distant ranges, FX, animated parts
            # and crew may be exchanged while the preview is running.
            fixed = path in {LEVELS[k] for k in ("Works", "Shops", "Admin", "Settlement")}
            sub = u.EditorLevelUtils.add_level_to_world(
                level, path, u.LevelStreamingAlwaysLoaded if fixed else u.LevelStreamingDynamic
            )
            assert sub, path
            if not fixed:
                near = path != LEVELS["HLOD"]
                sub.set_editor_property("initially_loaded", near)
                sub.set_editor_property("initially_visible", near)
    u.GameplayStatics.flush_level_streaming(level)
    assert u.EditorLoadingAndSavingUtils.save_map(level, PREVIEW_LEVEL)
    assert levels.load_level(PREVIEW_LEVEL)


def build(data, stage, logdir):
    from motion import motion
    from crew import populate

    assert stage in ("study", "verify")
    validate_frame()
    for tag, target in LEVELS.items():
        assert target.startswith(BASE + "/L_PF17_") and not es.get_editor_world().get_path_name().startswith(
            MAIN + "."
        )
        layer = scoped(data, tag)
        exists = (ROOT / "Content" / (target[6:] + ".umap")).is_file()
        if exists:
            assert levels.load_level(target)
        else:
            assert stage == "study" and levels.new_level(target, False)
        assert es.get_editor_world().get_path_name().split(".")[0] == target
        u.GameplayStatics.flush_level_streaming(es.get_editor_world())
        path = DOC / ("actors_" + tag + ".json")
        if not exists or (
            stage == "study"
            and not path.exists()
            and not any(
                a.get_actor_label().startswith(("PF17_", "Study_")) for a in ed.get_all_level_actors()
            )
        ):
            if tag == "Winter":
                connect_layers()
            else:
                build_ensemble(layer)
                if tag == "People":
                    populate()
                if tag == "Admin":
                    admin_lights(layer)
                if tag == "Shops":
                    lighting()
                if tag == "Motion":
                    motion(target, rows_by_name())
                check(tag, layer)
                assert es.get_editor_world().get_path_name().split(".")[0] == target
                assert levels.save_current_level()
        u.GameplayStatics.flush_level_streaming(es.get_editor_world())
        a = check(tag, layer)
        if tag == "Winter":
            assert a == {
                label: guid
                for k in LEVELS
                if k != "Winter"
                for label, guid in read(DOC / ("actors_" + k + ".json")).items()
            }
        build_ensemble(layer)
        assert check(tag, layer) == a and len(a) == len(set(a.values()))
        if stage == "verify":
            assert levels.load_level(target)
            u.GameplayStatics.flush_level_streaming(es.get_editor_world())
            assert check(tag, layer) == a == read(path)
        else:
            write(path, a)
        print("PF17_STAGE", tag, len(a), exists)


def inspect_level(data, stage, logdir):
    level = es.get_editor_world()
    assert level.get_path_name().startswith(PREVIEW_LEVEL + ".")
    verify(data)
    collision(level, logdir)
    if stage == "verify":
        reg = u.AssetRegistryHelpers.get_asset_registry()
        opts = u.AssetRegistryDependencyOptions(
            include_hard_package_references=True, include_soft_package_references=True
        )
        todo = list(LEVELS.values())
        tree = {}
        while todo:
            pkg = todo.pop()
            if pkg in tree:
                continue
            kids = sorted(
                s for s in map(str, reg.get_dependencies(pkg, opts) or []) if s.startswith("/Game/")
            )
            assert MAIN not in kids
            tree[pkg] = kids
            todo.extend(kids)
        write(DOC / "dependencies.json", dict(sorted(tree.items())))
        print("PF17_DEPS", len(tree))
