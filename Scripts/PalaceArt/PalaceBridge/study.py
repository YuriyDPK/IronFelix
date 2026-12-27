"""One unmanaged preview map. The context actors never enter the city handoff."""

import re
from place import *

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
context = "PB17_PreviewOnly"


def environment():
    # Lighting belongs only to the non-streaming review map.
    origin = world(0, 0, 20)
    spawn(u.SkyAtmosphere, "Study_Atmosphere", world(0, 0, -3.74), group=context)
    sun = spawn(u.DirectionalLight, "Study_Sun", origin, 112, -23, context)
    sc = sun.get_component_by_class(u.DirectionalLightComponent)
    sc.set_mobility(u.ComponentMobility.MOVABLE)
    sc.set_intensity(8.7)
    sc.set_light_color(u.LinearColor(1, 0.825, 0.64, 1))
    sc.set_editor_property("atmosphere_sun_light", True)
    sky = spawn(u.SkyLight, "Study_Sky", origin, group=context)
    c = sky.get_component_by_class(u.SkyLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_intensity(1.56)
    c.set_editor_property("real_time_capture", True)
    fog = spawn(u.ExponentialHeightFog, "Study_RiverMist", world(0, 0, -1), group=context)
    f = fog.get_component_by_class(u.ExponentialHeightFogComponent)
    f.set_editor_property("fog_density", 0.027)
    f.set_editor_property("start_distance", 900.0)
    spawn(u.PlayerStart, "Study_Start", world(-118, 4, z(-118) + 1.15), YAW, 0, context)
    for k, (path, p) in read(DOC / "context.json").items():
        a = spawn(u.StaticMeshActor, "Study_" + k, p, group=context)
        comp = a.static_mesh_component
        comp.set_mobility(u.ComponentMobility.STATIC)
        comp.set_static_mesh(load(path))
        comp.set_collision_profile_name("BlockAll" if k.startswith(("PQuay", "FPad")) else "NoCollision")
        finishes = {
            "Lime": "Pavilion",
            "Trim": "Limestone",
            "Reveal": "Glass",
            "Zinc": "Roof",
            "Street": "Sets",
            "Water": "River",
            "Paving": "Square",
            "Trees": "Bark",
            "Stone": "Quay",
        }
        if k.startswith(("PQuay", "FPad")):
            finishes.update(Lime="Square", Trim="Quay", Zinc="Iron")
        if k == "PWinter":
            finishes.update(Lime="Winter", Trim="WinterFrame")
        if k == "FExtVSpit":
            finishes.update(Lime="Winter", Trim="Granite")
        if k == "PGarden":
            finishes.update(Lime="Earth")
        for i, key in enumerate(comp.get_material_slot_names()):
            if str(key) in finishes:
                comp.set_material(i, load(ART + "/Finishes/MI_PA_" + finishes[str(key)]))


def collision(level, logdir):
    def trace(x, y, h, x2, y2, h2, capsule=False):
        args = [level, u.Vector(*world(x, y, h)), u.Vector(*world(x2, y2, h2))]
        fn = u.SystemLibrary.line_trace_single
        if capsule:
            fn = u.SystemLibrary.capsule_trace_single
            args.extend((35.0, 90.0))
        return fn(*args, u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, False)

    failed = []
    points = barriers = moves = 0
    errors = []
    deck_errors = []
    approaches = []
    # Scan five load lines every 25 cm plus both sides of every expansion joint.
    xs = [-129 + j * 0.25 for j in range(1033)]
    xs += sorted({s * (a + delta) for a, b in SECTIONS for delta in (-0.03, 0, 0.03) for s in (-1, 1)})
    for x in xs:
        for y in (-12.47, -5.0, 0.0, 5.0, 12.47):
            nominal = z(x) + (0.15 if abs(y) > 11 and abs(x) <= END else 0)
            hit = trace(x, y, nominal + 0.32, x, y, nominal - 0.29)
            points += 1
            if not hit:
                failed.append(["support", x, y])
            else:
                s = hit.export_text()
                if points == 1:
                    print("PB17_TRACE", s[:690])
                m = re.search(r"ImpactPoint=\(X=[^,]+,Y=[^,]+,Z=([-+.\d]+)", s)
                if m:
                    err = abs(float(m[1]) - nominal * 100)
                    errors.append(err)
                    if abs(x) < END - 0.1:
                        deck_errors.append(err)
                        if err > 3:
                            failed.append(["height", x, y, err])
                    elif abs(x) > END:
                        approaches.append([x, y, float(m[1])])
                else:
                    failed.append(["missing_impact_point", x, y])
    for s in (-1, 1):
        for j in range(127):
            x = -126 + j * 2
            barriers += 1
            if not trace(x, s * 12.77, z(x) + 0.91, x, s * 14.19, z(x) + 0.91):
                failed.append(["rail", x, s])
    for y in (-12.48, -4.0, 0.0, 4.0, 12.48):
        for j in range(256):
            x = -128 + j
            a = z(x) + (0.15 if abs(y) > 11 else 0)
            b = z(x + 1) + (0.15 if abs(y) > 11 else 0)
            moves += 1
            if trace(x, y, a + 0.998, x + 1, y, b + 0.998, True):
                failed.append(["blocked", x, y])
    report = dict(
        support=points,
        barriers=barriers,
        capsule_sweeps=moves,
        heights=len(errors),
        max_delta_cm=max(errors, default=None),
        max_deck_delta_cm=max(deck_errors, default=None),
        bank_heights_cm=approaches,
        failures=failed,
    )
    write(logdir / "collision.json", report)
    print("PB17_COLLISION", points, barriers, moves, len(errors), len(failed), failed[:6])
    assert not failed, (len(failed), failed[:5])


def build(data, stage, logdir):
    assert stage in ("study", "verify")
    marker = ROOT / "Content" / (MAP[6:] + ".umap")
    digest = hashlib.sha256(
        "".join(
            sha(p) for p in (SRC / "study.py", SRC / "place.py", DOC / "layout.json", DOC / "context.json")
        ).encode()
    ).hexdigest()
    receipt = OUT / "level.json"
    if stage == "study" and not marker.exists():
        assert levels.new_level(MAP, False)
    else:
        assert marker.exists() and levels.load_level(MAP)
    level = es.get_editor_world()
    assert level.get_path_name().startswith(MAP + "."), level
    before = rows_by_name()
    if stage == "study" and not before:
        assert not any(a.get_actor_label().startswith("Study_") for a in ed.get_all_level_actors())
        environment()
        build_bridge(data)
        verify(data)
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
        print("PB17_STUDY_CACHE")
    if stage == "verify":
        return
    inspect_level(data, stage, logdir)


def inspect_level(data, stage, logdir):
    level = es.get_editor_world()
    assert level.get_path_name().startswith(MAP + ".")
    rows = verify(data)
    print("PB17_ACTORS", len(rows))
    collision(level, logdir)
    # Raise the two leaves in memory and restore their serialized closed pose.
    leaves = [rows[ids("Leaf", i)] for i in range(2)]
    initial = [(a.get_actor_location(), a.get_actor_rotation()) for a in leaves]
    try:
        for a, (p, r) in zip(leaves, initial):
            a.set_actor_rotation(u.Rotator(yaw=r.yaw, pitch=40.0), True)
            assert (p - a.get_actor_location()).length() < 0.02
            assert a.get_actor_forward_vector().z > 0.64
        assert not u.SystemLibrary.line_trace_single(
            level,
            u.Vector(*world(0, 0, 12)),
            u.Vector(*world(0, 0, -2)),
            u.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False,
            [],
            u.DrawDebugTrace.NONE,
            False,
        )
    finally:
        for a, (p, r) in zip(leaves, initial):
            a.set_actor_rotation(r, True)
    print("PB17_PIVOT_OK", len(leaves))

    if stage == "verify":
        registry = u.AssetRegistryHelpers.get_asset_registry()
        options = u.AssetRegistryDependencyOptions(
            include_hard_package_references=True, include_soft_package_references=True
        )
        todo = [MAP, "/Game/Environment/Nevsky/BP_NevskyInstances", BASE + "/BP_PB17_Leaf"]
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
        print("PB17_DEPENDENCIES", len(tree), len(tree[MAP]))
        write(DOC / "dependencies.json", dict(sorted(tree.items())))
