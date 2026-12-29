"""Game physics on the actual serialized level. No map write, control, BP or C++ modifications."""

from pathlib import Path
import json, sys, time, hashlib
import unreal as u

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
from walk import probes, world, routes as route_nodes

out = src.parents[2] / "Saved/KazanCathedral"
assert (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    == out / "Stage"
)
d = json.loads((out / "integration.json").read_text())
assert d["level"].startswith(
    "/Game/Environment/PalaceArt/KazanCathedral/Levels/L_KC17_"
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
    if item.get_actor_label().startswith(("KC17_Corinthian", "KC17_ShellArcade")):
        comp = item.get_component_by_class(u.StaticMeshComponent)
        print(
            "KC17_BODY",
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
# Only test the grade of external joins. The city owns the real ground.
floor = actors.spawn_actor_from_class(
    u.StaticMeshActor, pos((0, 35, -0.52)), u.Rotator(), True
)
floor.static_mesh_component.set_static_mesh(
    u.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube")
)
floor.static_mesh_component.set_collision_profile_name("BlockAll")
floor.set_actor_scale3d(u.Vector(350, 350, 1))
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
    "KC17_PAWN",
    capsule.get_collision_enabled(),
    capsule.get_scaled_capsule_size(),
)
step = move.get_editor_property("max_step_height")
print("KC17_WALK_LIMIT", step)
routes = {}
failures = []
uw = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
blocked = 0
for x, y, z, *_ in layout["models"]["Corinthian"]["places"]:
    # A clear aisle must not come at the cost of non-blocking columns.
    test = u.SystemLibrary.line_trace_single(
        uw,
        u.Vector(x - 108, y, z + 167),
        u.Vector(x + 108, y, z + 167),
        u.TraceTypeQuery.ECC_VISIBILITY,
        False,
        [],
        u.DrawDebugTrace.NONE,
        False,
    )
    if test:
        blocked += 1
print("KC17_BLOCKED", blocked)
tic = time.perf_counter()
for direction in (-1, 1):
    for k, a, b in probes():
        if direction < 0:
            a, b = b, a
        samples = routes.setdefault(k, dict(inside=0, grade=0, max_rise_cm=0))
        rise = 100 * (b[2] - a[2])
        samples["max_rise_cm"] = max(rise, samples["max_rise_cm"])
        assert rise < step
        # The first contact height is queried above the adjacent riser.
        test = move.find_floor(pos(b, 108))
        if (
            not routes.get("west")
            and samples["inside"] + samples["grade"] + len(failures) == 0
        ):
            print(
                "KC17_GRADE",
                test.get_editor_property("blocking_hit"),
                test.get_editor_property("floor_dist"),
            )
        if not test.get_editor_property("walkable_floor"):
            failures.append((k, a, b, "no walkable support"))
            continue
        samples["inside" if b[2] > 0.1 else "grade"] += 1
# Independently query the middle of every tread, including the first failed
# point on the north flight. A standing character settles against the nosing
# of the previous step here. Do not ignore a non-walkable impact.
centres = {}
nosing = route_nodes()
for k, line in route_nodes(tread=0.5).items():
    for idx, b in enumerate(line):
        if b == nosing[k][idx]:
            continue
        hit = move.find_floor(pos(b, 108))
        if not hit.get_editor_property("walkable_floor"):
            failures.append((k, line[idx - 1], b, "tread centre"))
        centres[k] = centres.get(k, 0) + 1
assert sum(centres.values()) == 52
elapsed = time.perf_counter() - tic
result = dict(
    level=d["level"],
    layout_sha256=d["layout_sha256"],
    seconds=elapsed,
    step_cm=step,
    columns_blocking=blocked,
    centre_checks=centres,
    routes=routes,
    failures=failures,
)
(out / "movement.json").write_text(json.dumps(result, indent=2))
print("KC17_CHARACTER", elapsed, len(failures), failures[:4])
assert blocked == 136, blocked
assert not failures
