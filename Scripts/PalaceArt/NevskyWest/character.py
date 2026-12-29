"""Game physics on the actual serialized level. No map write, control, BP or C++ modifications."""

from pathlib import Path
import json, sys, time, hashlib
import unreal as u

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
from walk import probes, world

out = src.parents[2] / "Saved/NevskyWest"
assert (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    == out / "Stage"
)
d = json.loads((out / "integration.json").read_text())
assert d["level"].startswith("/Game/Environment/PalaceArt/NevskyWest/Levels/L_NW17_")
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
# Temporary flat ground, to separate frontage tests from the city's streaming pavement.
grade = layout["frame"]["walk_cm"] / 100
floor = actors.spawn_actor_from_class(
    u.StaticMeshActor, pos((130, 110, grade - 0.5)), u.Rotator(), True
)
floor.static_mesh_component.set_static_mesh(
    u.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube")
)
floor.static_mesh_component.set_collision_profile_name("BlockAll")
floor.set_actor_scale3d(u.Vector(750, 750, 1))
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
    "NW17_PAWN",
    capsule.get_collision_enabled(),
    capsule.get_scaled_capsule_size(),
)
step = move.get_editor_property("max_step_height")
print("NW17_WALK_LIMIT", step)
routes = {}
failures = []
uw = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
blocked = d["UE_clear"]["doors"]
print("NW17_BLOCKED", blocked)
sweeps = 0
tic = time.perf_counter()
for direction in (-1, 1):
    for k, a, b in probes():
        if direction < 0:
            a, b = b, a
        samples = routes.setdefault(k, dict(inside=0, grade=0, max_rise_cm=0))
        ha = hb = grade
        rise = 100 * (hb - ha)
        samples["max_rise_cm"] = max(rise, samples["max_rise_cm"])
        assert rise < step
        # Sweep the actual Pawn capsule at the higher of adjacent support heights.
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
    doors_blocking=blocked,
    exterior_cm=grade * 100,
    swept_steps=sweeps,
    routes=routes,
    failures=failures,
)
(out / "movement.json").write_text(json.dumps(result, indent=2))
print("NW17_CHARACTER", elapsed, len(failures), failures[:4])
assert blocked == len(layout["lots"]["entries"]) >= 13, blocked
assert not failures
