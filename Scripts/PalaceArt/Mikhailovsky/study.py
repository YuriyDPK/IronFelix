"""One unmanaged preview map. The context actors never enter the city handoff."""

import re
from place import *

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
context = "MP17_PreviewOnly"


def environment():
    # Lighting belongs only to the non-streaming review map.
    origin = world(0, 0, 20)
    spawn(u.SkyAtmosphere, "Study_Atmosphere", world(0, 0, -3.74), group=context)
    sun = spawn(u.DirectionalLight, "Study_Sun", origin, -14, -24, context)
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
    spawn(u.PlayerStart, "Study_Start", world(0, 80, 1.41), YAW - 90, 0, context)


def collision(level, logdir):
    def trace(x, y, h, x2, y2, h2, capsule=False):
        args = [level, u.Vector(*world(x, y, h)), u.Vector(*world(x2, y2, h2))]
        fn = u.SystemLibrary.line_trace_single
        if capsule:
            fn = u.SystemLibrary.capsule_trace_single
            args.extend((35.0, 90.0))
        return fn(*args, u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, False)

    failed = []
    points = 0
    sweeps = 0
    tracks = [
        (0, 114, 0, 35),
        (51, 53, -135, 53),
        (-89, 64, -89, -28),
        (47, 45, 95, 45),
        (95, 45, 95, -56),
        (-53, -36, 70, -36),
        (0, -36, 0, -227),
        (101, -79, 155, -79),
        (-148, -146, -212, -146),
        (-148, -99, -166, -99),
    ]
    for x, y, a, b in tracks:
        n = math.ceil(2 * math.hypot(a - x, b - y))
        for i in range(n + 1):
            sample_x, v = x + (a - x) * i / n, y + (b - y) * i / n
            h = 0.173
            if v == -79 and abs(sample_x - 128) < 20:
                h = 0.198 + 1.66 * (1 - ((sample_x - 128) / 20) ** 2)
            points += 1
            if not trace(sample_x, v, h + 0.35, sample_x, v, h - 0.25):
                failed.append(["floor", sample_x, v])
            sweeps += 1
            if trace(sample_x, v, h + 1.132, sample_x, v, h + 1.02, True):
                failed.append(["capsule", sample_x, v])
    barriers = [
        (12, 89, 12, 95),
        (25, 26, 25, 20),
        (35, -25, 35, -20),
        (72, 40, 78, 40),
        (-89, 72, -89, 78),
        (124, -79, 124, -75),
        (34.02, -237, 34.02, -244),
    ]
    for x, y, a, b in barriers:
        h = 2.83 if y == -79 else 2.21
        if not trace(x, y, h, a, b, h, True):
            failed.append(["barrier", x, y])
    # Independent check on the far side of the bridge and under the arch.
    for sample_x, v in [(126, -67), (131, -104), (123, -89), (20, -165), (0, 60), (11, 169)]:
        if not trace(sample_x, v, 0.31, sample_x, v, 0.129):
            failed.append(["independent snow", sample_x, v])
    print("MP17_TRACE", points, sweeps, len(barriers), len(failed), failed[:9])
    write(
        logdir / "collision.json",
        dict(
            independent=6, tracks=tracks, support=points, capsules=sweeps, barriers=barriers, failed=failed
        ),
    )
    assert not failed, failed[:8]


def build(data, stage, logdir):
    assert stage in ("study", "verify")
    from integrate import stage_assembly

    stage_assembly(data, stage == "study")
    marker = ROOT / "Content" / (PREVIEW_LEVEL[6:] + ".umap")
    digest = hashlib.sha256(
        "".join(sha(p) for p in (SRC / "study.py", SRC / "place.py", DOC / "layout.json")).encode()
    ).hexdigest()
    receipt = OUT / "level.json"
    assert PREVIEW_LEVEL == "/Game/Environment/PalaceArt/Mikhailovsky/L_MP17_Winter_1917"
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
        submitted = DOC / "integration.json"
        expected = (
            read(submitted)["packages"].get(str(marker.relative_to(ROOT))) if submitted.is_file() else None
        )
        assert expected == sha(marker) or (
            receipt.exists() and read(receipt) == dict(input=digest, level=sha(marker))
        ), "Different study exists. Preserve it and use a new revision."
        print("MP17_STUDY_CACHE")
    # editor.py waits for Chaos registration in both build and reload.


def inspect_level(data, stage, logdir):
    level = es.get_editor_world()
    assert level.get_path_name().startswith(PREVIEW_LEVEL + ".")
    rows = verify(data)
    print("MP17_ACTORS", len(rows))
    collision(level, logdir)
    if stage == "verify":
        registry = u.AssetRegistryHelpers.get_asset_registry()
        options = u.AssetRegistryDependencyOptions(
            include_hard_package_references=True, include_soft_package_references=True
        )
        todo = [PREVIEW_LEVEL, "/Game/Environment/Nevsky/BP_NevskyInstances", ENSEMBLE]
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
        print("MP17_DEPENDENCIES", len(tree), len(tree[PREVIEW_LEVEL]))
        write(DOC / "dependencies.json", dict(sorted(tree.items())))
