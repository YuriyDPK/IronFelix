"""Only persist external actors owned by Street1917. Never attach pedestrians to an HLOD."""

import statistics

life = json.loads((repo / "Docs/Historical/Gates/StreetLife.json").read_text())
sling = lib.load_asset(life["assets"]["Sling"]["path"])
assert sling
citizens = {}
for i, row in sorted(path_report.items()):
    key = f"P{i:02}"
    label = "IFStreet_" + key
    p = repo / "Saved/Gates/People" / key
    rig = json.loads((p / "unreal.json").read_text())
    spec = json.loads((p / "spec.json").read_text())
    assert rig["asset"] == spec["sha256"] and spec["cycle"] == 31
    mesh = lib.load_asset(rig["mesh"])
    cycle = life["cycles"][key]
    armed = key in life["armed"]
    seq = lib.load_asset(cycle["clip"])
    assert (
        mesh
        and seq
        and seq.get_editor_property("skeleton") == mesh.get_editor_property("skeleton")
    )
    path = [V(*v) for v in row["points"]]
    role, h, speed, pause, delay, turn, _ = lanes[i]
    scale = h / spec["height"]
    walk = statistics.median(spec["floors"][:-1])
    offset = -walk * scale
    lift = (walk - spec["floors"][-1]) * scale
    actor = actors.get(label)
    state = dict(
        walk_and_rest=seq,
        pavement=path,
        pace=speed,
        stride_length=cycle["stride"],
        dwell=pause,
        start_seconds=delay,
        look_yaw=turn,
        stance_lift=lift,
        sole_offset=offset,
        facing_offset=-90.0,
    )
    digest = hashlib.sha256(
        json.dumps(
            [row, lanes[i], rig["asset"], state["facing_offset"], cycle, armed],
            sort_keys=True,
        ).encode()
    ).hexdigest()[:16]
    tag = "StreetHash_" + digest
    if not actor:
        assert mode == "crowd"
        actor = ed.spawn_actor_from_class(
            u.StreetPedestrian, path[0], u.Rotator(), False
        )
        actor.set_actor_label(label)
        actors[label] = actor
    assert isinstance(actor, u.StreetPedestrian)
    c = actor.get_component_by_class(u.SkeletalMeshComponent)
    equipment = actor.get_component_by_class(u.StaticMeshComponent)
    capsule = actor.get_component_by_class(u.CapsuleComponent)
    assert equipment and capsule
    if tag not in map(str, actor.tags):
        assert mode == "crowd" and (
            "Street1917" in map(str, actor.tags) or not actor.tags
        )
        actor.modify()
        c.modify()
        actor.set_actor_location(path[0], False, True)
        actor.tags = ["Street1917", tag, role]
        actor.set_editor_property("enable_auto_lod_generation", False)
        actor.set_editor_property("is_spatially_loaded", True)
        actor.set_actor_enable_collision(True)
        capsule.modify()
        capsule.set_capsule_size(32.0, h * 0.485, False)
        capsule.set_relative_location(V(0, 0, h * 0.485), False, True)
        if armed:
            equipment.modify()
            equipment.set_static_mesh(sling)
            equipment.set_relative_location(V(16, -21, 56), False, True)
            equipment.set_relative_rotation(u.Rotator(pitch=17), False, True)
        c.set_skeletal_mesh_asset(mesh)
        factor = scale * rig["units"]["factor"]
        c.set_relative_scale3d(V(factor, factor, factor))
        c.set_collision_profile_name("NoCollision")
        c.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
        c.override_animation_data(seq, False, False, 1.6, 0.0)
        c.set_relative_location(V(0, 0, offset + lift), False, True)
        c.set_relative_rotation(
            u.Rotator(
                yaw=(
                    turn
                    if len(path) == 1
                    else math.degrees(
                        math.atan2(path[1].y - path[0].y, path[1].x - path[0].x)
                    )
                )
                - 90
            ),
            False,
            True,
        )
        for k, v in state.items():
            actor.set_editor_property(k, v)
        changed.add(label)
    assert (
        c.get_skeletal_mesh_asset() == mesh
        and actor.get_editor_property("walk_and_rest") == seq
    )
    assert len(actor.get_editor_property("pavement")) == len(path)
    assert (equipment.static_mesh == sling) == armed
    assert (
        "BLOCK"
        in str(
            capsule.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN)
        ).upper()
    )
    assert actor.get_actor_enable_collision() and not actor.get_editor_property(
        "enable_auto_lod_generation"
    )
    assert actor.get_editor_property("is_spatially_loaded")
    citizens[label] = dict(
        guid=guid(actor),
        role=role,
        mesh=rig["mesh"],
        clip=cycle["clip"],
        style=cycle["style"],
        armed=armed,
        start=row["points"][0],
        meters=row["length"] / 100,
    )
assert len(citizens) == len([x for x in actors if x.startswith("IFStreet_")]) == 24
dump("cast", citizens)
print("GATES_CAST", len(citizens), len(changed))

fleet = [a for k,a in actors.items() if k.startswith("IFCarriage_")]
if fleet:
    # Preserve the retired actor identities. drive/checkdrive owns moving vehicles.
    old = json.loads((repo / "Docs/Historical/Gates/Installed.json").read_text())["vehicles"]
    assert len(fleet) == 4 and len(parked) == len(old) == 6
    for key, info in old.items():
        retired = actors["NT17_" + key]
        assert guid(retired) == info["actor"]
        assert retired.get_editor_property("is_editor_only_actor") and not retired.get_actor_enable_collision()
    dump("transport",old)
else:
    exec((src / "park.py").read_text(), globals())
