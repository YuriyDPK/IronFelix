"""One unmanaged preview map. The context actors never enter the city handoff."""

from paths import samples, barriers, tracks
from place import *

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
context = "TP17_PreviewOnly"


def environment():
    # Lighting belongs only to the non-streaming review map.
    origin = world(0, 0, 20)
    spawn(u.SkyAtmosphere, "Study_Atmosphere", world(0, 0, -3.74), group=context)
    sun = spawn(u.DirectionalLight, "Study_Sun", origin, YAW - 112, -21, context)
    sc = sun.get_component_by_class(u.DirectionalLightComponent)
    sc.set_mobility(u.ComponentMobility.MOVABLE)
    sc.set_intensity(8.7)
    sc.set_light_color(u.LinearColor(1, 0.825, 0.64, 1))
    sc.set_editor_property("atmosphere_sun_light", True)
    sky = spawn(u.SkyLight, "Study_Sky", origin, group=context)
    c = sky.get_component_by_class(u.SkyLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_intensity(1.28)
    c.set_editor_property("real_time_capture", True)
    fog = spawn(u.ExponentialHeightFog, "Study_RiverMist", world(0, 0, -1), group=context)
    f = fog.get_component_by_class(u.ExponentialHeightFogComponent)
    f.set_editor_property("fog_density", 0.017)
    f.set_editor_property("start_distance", 900.0)
    # Stand-ins for reflected daylight in this preview only. No light actors
    # or global overrides are carried into either integration layer.
    lights = [
        (0, -6, 5.25, 3400, 8),
        (0, -16, 5.7, 5800, 9),
        (0, -27, 7.44, 12400, 15),
        (0, -38.5, 6.37, 7000, 10),
        (0, -61, 6.5, 6300, 9),
        (0, -72, 9.45, 21500, 19),
        (0, -81, 10.1, 12300, 16),
    ]
    for x in range(-30, 31, 10):
        lights.append((x, -48.42, 8.37, 12900, 13.1))
    for sign in (-1, 1):
        for x, y, z, power, r in [
            (16, -8, 5.5, 4400, 9),
            (16.8, -17.5, 6.6, 3400, 7),
            (16, -26, 5.5, 4400, 9),
            (16, -35, 5.6, 4100, 9),
            (25, -22, 5.7, 5300, 11),
            (25, -34, 5.61, 4200, 8),
            (10, -76.8, 8.51, 12800, 16.4),
        ]:
            lights.append((sign * x, y, z, power, r))
    for i, (x, y, z, power, r) in enumerate(lights):
        a = spawn(u.PointLight, "Study_Bounce_%02d" % i, world(x, y, z), group=context)
        comp = a.get_component_by_class(u.PointLightComponent)
        comp.set_mobility(u.ComponentMobility.MOVABLE)
        comp.set_cast_shadows(False)
        comp.set_editor_property("attenuation_radius", float(r * 100))
        comp.set_light_color(u.LinearColor(1, 0.857, 0.703, 1))
        # Keep the landing, glazing and back wall within the same exposure range.
        comp.set_intensity(float(power) * (0.068 if y > -21 else 0.122))
    spawn(u.PlayerStart, "Study_Start", world(0, 50, 1.41), YAW - 90, 0, context)


def collision(level, logdir):
    def trace(x, y, h, x2, y2, h2, capsule=False):
        args = [level, u.Vector(*world(x, y, h)), u.Vector(*world(x2, y2, h2))]
        fn = u.SystemLibrary.line_trace_single
        if capsule:
            fn = u.SystemLibrary.capsule_trace_single
            args.extend((35.0, 90.0))
        return fn(*args, u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE, False)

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
    print("TP17_TRACE", points, sweeps, len(barriers), len(failed), failed[:9])
    write(
        logdir / "collision.json",
        dict(tracks=tracks, support=points, capsules=sweeps, barriers=barriers, failed=failed),
    )
    assert not failed, failed[:8]


def build(data, stage, logdir):
    assert stage in ("study", "verify")
    from integrate import stage_assembly

    stage_assembly(data, stage == "study")
    data["models"].pop("PortalCaps")
    marker = ROOT / "Content" / (PREVIEW_LEVEL[6:] + ".umap")
    digest = hashlib.sha256(
        "".join(sha(p) for p in (SRC / "study.py", SRC / "place.py", DOC / "layout.json")).encode()
    ).hexdigest()
    receipt = OUT / "level.json"
    assert PREVIEW_LEVEL == "/Game/Environment/PalaceArt/Tauride/L_TP17_Winter_1917_R3"
    existing = marker.exists()
    if stage == "study" and not existing:
        assert levels.new_level(PREVIEW_LEVEL, False)
    else:
        assert marker.exists() and levels.load_level(PREVIEW_LEVEL)
    level = es.get_editor_world()
    assert level.get_path_name().startswith(PREVIEW_LEVEL + "."), level
    before = rows_by_name()
    if stage == "study" and not existing:
        assert not before
        assert not any(a.get_actor_label().startswith("Study_") for a in ed.get_all_level_actors())
        environment()
        build_ensemble(data)
        verify(data)
        assert es.get_editor_world().get_path_name().split(".")[0] == PREVIEW_LEVEL
        assert levels.save_current_level()
        write(receipt, dict(input=digest, level=sha(marker)))
    elif stage == "study":
        submitted = DOC / "preview.json"
        expected = (
            read(submitted)["packages"].get(str(marker.relative_to(ROOT))) if submitted.is_file() else None
        )
        assert expected == sha(marker) or (
            receipt.exists() and read(receipt) == dict(input=digest, level=sha(marker))
        ), "Different study exists. Preserve it and use a new revision."
        print("TP17_STUDY_CACHE")
    # editor.py waits for Chaos registration in both build and reload.


def inspect_level(data, stage, logdir):
    level = es.get_editor_world()
    assert level.get_path_name().startswith(PREVIEW_LEVEL + ".")
    rows = verify(data)
    print("TP17_ACTORS", len(rows))
    collision(level, logdir)
    if stage == "verify":
        registry = u.AssetRegistryHelpers.get_asset_registry()
        options = u.AssetRegistryDependencyOptions(
            include_hard_package_references=True, include_soft_package_references=True
        )
        todo = [PREVIEW_LEVEL, "/Game/Environment/Nevsky/BP_NevskyInstances", ENSEMBLE, INTERIORS]
        todo.extend(r["path"] for r in data["models"].values())
        tree = {}
        while todo:
            pkg = todo.pop()
            if pkg in tree:
                continue
            children = sorted(
                s for s in map(str, registry.get_dependencies(pkg, options) or []) if s.startswith("/Game/")
            )
            tree[pkg] = children
            todo.extend(children)
        print("TP17_DEPENDENCIES", len(tree), len(tree[PREVIEW_LEVEL]))
        write(DOC / "dependencies.json", dict(sorted(tree.items())))
