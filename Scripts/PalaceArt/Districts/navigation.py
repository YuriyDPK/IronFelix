"""One Recast pass on the city's single mesh. Wait for instance streaming before building."""

import os, json, time, traceback, shutil
from pathlib import Path
import unreal as u

src = Path(__file__).resolve().parent
repo = src.parents[2]
tag = os.environ["DISTRICTS_TAG"]
out = repo / "Saved/Districts" / tag
assert (
    json.loads((repo / "Saved/Architecture/Integration.lock").read_text())["pid"]
    == os.getppid()
)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
wp = u.WorldPartitionBlueprintLibrary
nav = u.NavigationSystemV1
assert lv.load_level("/Game/Maps/Petrograd/Main/Petrograd_Blockout")
world = editor.get_editor_world()
expected = json.loads((repo / "Docs/Historical/Districts/Inputs.json").read_text())[
    "levels"
].values()
assert (
    world.get_path_name().split(".")[0]
    == "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
)
prior = (
    repo
    / "Content/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout/5/MB/D7HNAN7Y87AU48CT6FX74F.uasset"
)
with prior.open("rb") as f:
    assert b"Default__RecastNavMesh" in f.read(8192)
shutil.copy2(prior, out / "recast.before")
shutil.copy2(
    repo / "Content/Maps/Petrograd/Main/Petrograd_Blockout.umap", out / "map.before"
)
before = time.monotonic()
phase = 0


def tick(dt):
    global phase
    try:
        if phase == 0:
            all_desc = [
                q
                for q in wp.get_actor_descs()
                if not str(q.label).startswith("HLOD_")
                and not (
                    q.native_class and "WorldPartitionHLOD" in q.native_class.get_name()
                )
            ]
            assert sum(str(q.label).startswith("DS17_") for q in all_desc) == 18
            wp.load_actors([a.guid for a in all_desc])
            print("DS17_NAV_LOAD", len(all_desc))
            phase += 1
            return
        assert time.monotonic() - before < 7200
        if nav.is_navigation_being_built_or_locked(world):
            return
        if phase == 1:
            levels = [
                a
                for a in actors.get_all_level_actors()
                if a.get_actor_label().startswith("DS17_")
            ]
            assert len(levels) == 18
            extents = [a.get_actor_bounds(False, True)[1] for a in levels]
            if any(max(e.x, e.y, e.z) < 10 for e in extents):
                return
            active = [v.get_path_name() for v in u.EditorLevelUtils.get_levels(world)]
            if not all(
                any(
                    "/" + p.split("/")[-1] + "_LevelInstance_" in name
                    for name in active
                )
                for p in expected
            ):
                return
            print("DS17_NAV_BEGIN", time.monotonic() - before)
            u.SystemLibrary.execute_console_command(world, "BuildPaths")
            phase = 2
            return
        if phase < 6:
            phase += 1
            return
        paths = {
            "Institute": ((107677, 446376, 40), (107535, 451726, 180)),
            "Cathedral": ((136852, 433198, 40), (136852, 435198, 40)),
            "Station": ((219600, 219800, 40), (219715, 217266, 40)),
            "Works": ((-600935, -291609, 52), (-597004, -300148, 58)),
            "Nevsky": ((3481, -14665, 52), (1251, -1685, 52)),
            "PalaceBridge": ((40031, -34565, 43), (61031, -50065, 43)),
            "MainGate": ((-600935, -291609, 52), (-600676, -292170, 52)),
            "Grounds": ((107677, 446376, 45), (107620, 448521, 45)),
        }
        status = {}
        for k, (a, b) in paths.items():
            path = nav.find_path_to_location_synchronously(
                world, u.Vector(*a), u.Vector(*b)
            )
            status[k] = bool(path and path.is_valid() and not path.is_partial())
        (out / "paths.json").write_text(json.dumps(status))
        print("DS17_NAV_PATHS", status)
        assert status and all(status.values()), status
        save = u.EditorLoadingAndSavingUtils
        dirty = list(save.get_dirty_map_packages()) + list(
            save.get_dirty_content_packages()
        )
        (out / "dirty.json").write_text(json.dumps([p.get_path_name() for p in dirty]))
        assert not any(
            not p.get_path_name().startswith(
                "/Game/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout/"
            )
            and p.get_path_name() != "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
            for p in dirty
        )
        assert all(
            p.get_path_name().endswith("/" + prior.stem)
            or p.get_path_name() == "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
            for p in dirty
        )
        assert len(dirty) <= 2 and lv.save_current_level()
        print("DS17_DONE nav", round(time.monotonic() - before, 1))
    except Exception:
        u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
    u.EditorPythonScripting.set_keep_python_script_alive(False)


u.EditorPythonScripting.set_keep_python_script_alive(True)
handle = u.register_slate_post_tick_callback(tick)
