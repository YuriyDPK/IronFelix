"""Loaded by cast.py. Keep transport off the pavement, entrances, lanes and existing props."""

slots = [
    ("Victoria", "Bay", 4850, -19240, -83),
    ("Dray", "Draft", 10200, -17950, -168),
    ("Delivery", None, 3340, -22620, 54),
    ("Tourer", None, 34300, 2180, 7),
]
inventory = {}
lanepoints = [v[:2] for r in path_report.values() for v in r["points"]]


def seek(body, horse, x, y, yaw):
    half = 271 if horse else 194
    a = math.cos(math.radians(yaw))
    b = math.sin(math.radians(yaw))
    reason = {}
    for along in [0, -145, 145, -315, 315, -495, 495, -675, 675]:
        for shift in [
            0,
            -44,
            44,
            -88,
            88,
            -132,
            132,
            -176,
            176,
            -216,
            216,
            -270,
            270,
            -315,
            315,
        ]:

            def pos(t, w):
                return [
                    round(x + (along + t) * a - (shift + w) * b, 2),
                    round(y + (along + t) * b + (shift + w) * a, 2),
                ]

            xy = pos(0, 0)
            if any(math.dist(v["pose"][:2], xy) < 720 for v in inventory.values()):
                continue
            badspot = None
            ground = []
            for t in range(0, 2 * half + 1, 60):
                mid = pos(t - half, 0)
                if any(math.dist(mid, p) < 179 for p in lanepoints) or any(
                    math.dist(mid, p) < 260 for p in doors
                ):
                    badspot = "access"
                    break
                for w in (-79, 0, 79):
                    pt = pos(t - half, w)
                    if building(*pt):
                        badspot = "parcel"
                        break
                    hit = trace(*pt, 56, -30)
                    if not hit:
                        badspot = "gap"
                        break
                    height, what = hit_info(hit)
                    if not (-6 <= height <= 8.6):
                        badspot = "kerb " + str(height) + " " + what
                        break
                    ground.append(height)
                if badspot:
                    break
            if not badspot and max(ground) - min(ground) > 2.0:
                badspot = "slope"
            if not badspot:
                base = statistics.median(ground)
                for w in (-64, 0, 64):
                    if sweep(
                        pos(-half + 20, w) + [base + 98],
                        pos(half - 20, w) + [base + 98],
                        37,
                    ):
                        badspot = "blocked"
                        break
            if not badspot:
                print("GATES_SITE", body, xy, base, along, shift)
                return [*xy, base, yaw], len(ground), max(ground) - min(ground)
            reason[badspot] = reason.get(badspot, 0) + 1
    raise RuntimeError([body, reason])


def place(key, pose):
    label = "NT17_" + key
    entry = life["assets"][key]
    mesh = lib.load_asset(entry["path"])
    assert mesh and mesh.get_num_lods() == 3
    pt = V(*pose[:3])
    actor = actors.get(label)
    if not actor:
        assert mode == "crowd"
        actor = ed.spawn_actor_from_class(
            u.StaticMeshActor, pt, u.Rotator(yaw=pose[3]), False
        )
        actor.set_actor_label(label)
        actor.tags = ["NT17", key]
        actor.set_editor_property("enable_auto_lod_generation", False)
        actor.set_editor_property("is_spatially_loaded", True)
        comp = component(actor)
        comp.set_mobility(u.ComponentMobility.STATIC)
        comp.set_static_mesh(mesh)
        comp.set_collision_profile_name("BlockAll")
        actor.set_actor_enable_collision(True)
        parked.append(actor)
        actors[label] = actor
        changed.add(label)
    assert "NT17" in map(str, actor.tags) and component(actor).static_mesh == mesh
    assert (
        actor.get_actor_location() - pt
    ).length() < 0.1 and actor.get_actor_enable_collision()
    assert (
        "BLOCK"
        in str(
            component(actor).get_collision_response_to_channel(
                u.CollisionChannel.ECC_PAWN
            )
        ).upper()
    )
    return dict(pose=pose, actor=guid(actor), mesh=entry["path"], ucx=entry["ucx"])


for item in slots:
    k, horse = item[:2]
    pose, n, dz = seek(*item)
    inventory[k] = dict(**place(k, pose), samples=n, rise=dz)
    if horse:
        x, y, z, yaw = pose
        r = math.radians(yaw)
        inventory[horse] = place(
            horse, [x + 137 * math.cos(r), y + 137 * math.sin(r), z, yaw]
        )
assert len(parked) == len(inventory) == 6
# Second pass includes the parked meshes, to guarantee all pre-existing approaches.
ignored = parked
parked = []
assert all(find_passage(route) for route in walks.values())
for k, v in inventory.items():
    x, y, z, theta = v["pose"]
    if k in ("Dray", "Victoria"):
        x -= 150 * math.cos(math.radians(theta))
        y -= 150 * math.sin(math.radians(theta))
    h = trace(x, y, z + 220, z - 15)
    assert h and hit_info(h)[0] > z + 40, (k, hit_info(h) if h else None)
parked = ignored
dump("transport", inventory)
print("GATES_PARK", len(inventory), len(walks))
