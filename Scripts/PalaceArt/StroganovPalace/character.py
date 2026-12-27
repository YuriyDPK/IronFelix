"""Game physics on the actual serialized level. No map write, control, BP or C++ modifications."""

from pathlib import Path
import json, sys, time, hashlib
import unreal as u

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
from walk import probes, world

out = src.parents[2] / "Saved/StroganovPalace"
assert (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    == out / "Stage"
)
d = json.loads((out / "integration.json").read_text())
assert d["level"].startswith(
    "/Game/Environment/PalaceArt/StroganovPalace/Levels/L_STG17_"
)
assert (
    hashlib.sha256((out / "layout.json").read_bytes()).hexdigest() == d["layout_sha256"]
)
layout = json.loads((out / "layout.json").read_text())
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(d["level"])


def pos(p, dz=0):
    x, y, z = world(layout, p)
    return u.Vector(x, y, z + dz)


uw = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
u.SystemLibrary.execute_console_command(uw, "Editor.AsyncAssetCompilationFinishAll")
for item in actors.get_all_level_actors():
    if item.get_actor_label().startswith(("STG17_Bollard", "STG17_ShellCarriageway")):
        comp = item.get_component_by_class(u.StaticMeshComponent)
        print(
            "STG17_BODY",
            item.get_actor_label(),
            comp.get_collision_profile_name(),
            comp.get_collision_enabled(),
            comp.get_collision_response_to_channel(u.CollisionChannel.ECC_VISIBILITY),
            comp.static_mesh.get_num_triangles(0),
            len(
                comp.static_mesh.get_editor_property("body_setup")
                .get_editor_property("agg_geom")
                .get_editor_property("convex_elems")
            ),
        )
# Temporary supports outside the two street walls. Never mask a missing court floor.
grade = layout["frame"]["walk_cm"] / 100
for x, y, width, length in [(37, 5.005, 102, 10.01), (81.5, -26, 12, 52)]:
    floor = actors.spawn_actor_from_class(
        u.StaticMeshActor, pos((x, y, grade - 0.5)), u.Rotator(yaw=layout["yaw"]), True
    )
    floor.static_mesh_component.set_static_mesh(
        u.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube")
    )
    floor.static_mesh_component.set_collision_profile_name("BlockAll")
    floor.set_actor_scale3d(u.Vector(width, length, 1))
pawn = actors.spawn_actor_from_class(u.Character, pos((0, 100, 3)), u.Rotator(), True)
capsule = pawn.get_component_by_class(u.CapsuleComponent)
capsule.set_capsule_size(43, 91, True)
move = pawn.get_component_by_class(u.CharacterMovementComponent)
# This is an editor world. BeginPlay normally registers the updated component.
pawn.set_actor_enable_collision(True)
capsule.set_collision_profile_name("Pawn")
move.set_updated_component(capsule)
assert move.get_editor_property("updated_component") == capsule
print(
    "STG17_PAWN",
    capsule.get_collision_enabled(),
    capsule.get_scaled_capsule_size(),
)
step = move.get_editor_property("max_step_height")
print("STG17_WALK_LIMIT", step)
routes = {}
failures = []
uw = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
blocked = 0
for x, y, z, *_ in layout["models"]["Bollard"]["places"]:
    # A clear aisle must not come at the cost of non-blocking bollards.
    test = u.SystemLibrary.line_trace_single(
        uw,
        u.Vector(x - 45, y, z + 70),
        u.Vector(x + 45, y, z + 70),
        u.TraceTypeQuery.ECC_VISIBILITY,
        False,
        [],
        u.DrawDebugTrace.NONE,
        False,
    )
    if test:
        blocked += 1
print("STG17_BLOCKED", blocked)
sweeps = 0
tic = time.perf_counter()
for direction in (-1, 1):
    for k, a, b in probes():
        if direction < 0:
            a, b = b, a
        samples = routes.setdefault(k, dict(inside=0, grade=0, max_rise_cm=0))
        # On the shared leading edge the pedestrian slab is 4.5 cm higher
        # than the gate sill. The highest support at y=0 controls the step.
        ha, hb = (grade if p[1] >= 0 else (p[2] or grade) for p in (a, b))
        rise = 100 * (hb - ha)
        samples["max_rise_cm"] = max(rise, samples["max_rise_cm"])
        assert rise < step
        # Sweep the actual Pawn capsule at the higher of adjacent support heights.
        # Resolve ground separately so the small step into the passage can be traversed.
        dz = 94 + 100 * max(ha, hb)
        pawn.set_actor_location(pos((*a[:2], 0), dz), False, True)
        target = pos((*b[:2], 0), dz)
        pawn.set_actor_location(target, True, False)
        if (pawn.get_actor_location() - target).length() > 0.1:
            failures.append((k, a, b, "blocked pawn sweep"))
        sweeps += 1
        test = move.find_floor(pos((*b[:2], hb), 108))
        if not test.get_editor_property("walkable_floor"):
            failures.append((k, a, b, "no walkable support"))
            continue
        samples["inside" if b[2] > 0.1 else "grade"] += 1
elapsed = time.perf_counter() - tic
result = dict(
    level=d["level"],
    layout_sha256=d["layout_sha256"],
    seconds=elapsed,
    step_cm=step,
    bollards_blocking=blocked,
    exterior_cm=grade * 100,
    swept_steps=sweeps,
    routes=routes,
    failures=failures,
)
(out / "movement.json").write_text(json.dumps(result, indent=2))
print("STG17_CHARACTER", elapsed, len(failures), failures[:4])
assert blocked == 4, blocked
assert not failures
