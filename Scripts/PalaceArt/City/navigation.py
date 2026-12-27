"""Recast build for the single, non-tiled nav data actor. Do not save an incomplete world."""

from pathlib import Path
import json, time, traceback, os
import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
wp = u.WorldPartitionBlueprintLibrary
nav = u.NavigationSystemV1
if (
    not editor.get_editor_world()
    .get_path_name()
    .startswith("/Game/Maps/Petrograd/Main/Petrograd_Blockout.")
):
    assert levels.load_level("/Game/Maps/Petrograd/Main/Petrograd_Blockout")
world = editor.get_editor_world()
assert (
    world.get_path_name().split(".")[0]
    == "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
)
assert (
    json.loads((root / "Saved/Architecture/Integration.lock").read_text())["pid"]
    == os.getppid()
)
out = root / "Saved/FullCity" / os.environ["CITY_TAG"]
data = json.loads((root / "Docs/Historical/FullCity/Streets.json").read_text())
cfg = json.loads((root / "Docs/Historical/FullCity/CI17.json").read_text())


def vector(en):
    return u.Vector(
        (en[1] + data["offset"][0]) * 100, (en[0] + data["offset"][1]) * 100, 43
    )


def command(text):
    u.SystemLibrary.execute_console_command(world, text)


def paths():
    routes = {
        k: [line[0], line[-1]]
        for k, v in data["roads"].items()
        for line in (data["walkableAxes"].get(k, v["axis"]),)
    }
    routes["PalaceBridge"] = [[-157, 329], [-312, 539]]
    routes["QuayToIsland"] = [[32, 424], [-338, 539]]
    # VI17 road 1, station 5 on the Academy frontage. (-431,472) is
    # inside the Kunstkamera, not at the Academy or a public entrance.
    routes["AcademyToPalace"] = [[-508, 380], [-112, 267]]
    routes["SenateToSquare"] = [[-542, -208], [-35, 121]]
    routes["Passage"] = [[-586, -193], [-599, -201]]
    report = {}
    for name, (a, b) in routes.items():
        p = nav.find_path_to_location_synchronously(world, vector(a), vector(b))
        report[name] = dict(
            ok=bool(p and p.is_valid() and not p.is_partial()),
            route=[a, b],
            points=[[q.x, q.y, q.z] for q in p.path_points]
            if p and p.is_valid()
            else [],
        )
    (out / "nav.json").write_text(json.dumps(report, indent=1))
    print("CITY_NAV_PATHS", len(report), [k for k, v in report.items() if not v["ok"]])
    # Verify existing paths in remote industrial and southwest districts too.
    import sys

    sys.path.insert(0, str(root / "Scripts/Petrograd/Nevsky"))
    import industrial_checks, southwest_checks

    industrial_checks.verify_paths(world)
    southwest_checks.verify_paths(world)
    assert report["PalaceBridge"]["ok"]
    return report


started = time.monotonic()
phase = 0


def tick(dt):
    global phase
    try:
        if phase == 0:
            selected = [
                a
                for a in wp.get_actor_descs()
                if not str(a.label).startswith("HLOD_")
                and not (
                    a.native_class and "WorldPartitionHLOD" in a.native_class.get_name()
                )
            ]
            print("CITY_NAV_LOAD", len(selected))
            wp.load_actors([a.guid for a in selected])
            print("CITY_NAV_LOADED", len(actors.get_all_level_actors()))
            phase = 1
            return
        if time.monotonic() - started > 10800:
            raise TimeoutError("BuildPaths lock")
        if nav.is_navigation_being_built_or_locked(world):
            return
        if phase == 1:
            print("CITY_NAV_BEGIN", round(time.monotonic() - started, 2))
            command("BuildPaths")
            phase = 2
            return
        if phase < 6:
            phase += 1
            return
        paths()
        dirty = list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())
        print("CITY_NAV_PACKAGES", len(dirty))
        assert levels.save_current_level()
        print("CITY_NAV_SAVED", round(time.monotonic() - started, 2))
    except Exception:
        u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
    u.EditorPythonScripting.set_keep_python_script_alive(False)


if os.environ["CITY_MODE"] == "query":
    # Only open saved navigation data. Never save a world from a partial editor view.
    recast = [a.guid for a in wp.get_actor_descs() if "RecastNavMesh" in str(a.label)]
    if recast:
        wp.load_actors(recast)
    rows = paths()
    assert all(v["ok"] for v in rows.values())
    print("CITY_NAV_QUERY_OK", len(rows))
else:
    u.EditorPythonScripting.set_keep_python_script_alive(True)
    handle = u.register_slate_post_tick_callback(tick)
