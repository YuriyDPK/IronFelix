"""PIE, no map edits. Start with -DeviceProfile=IronFelix_M4_Development."""

import time, os, math
import unreal as u

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert (
    editor.get_editor_world().get_path_name().startswith("/Game/Maps/Petrograd/Main/Petrograd_Blockout.")
)
stage = "init"
start = time.monotonic()
sample = 0
palace = os.getenv("NEV_SECTOR") == "palace"
start_yaw = -76.7 if palace else 103.3
views = (
    [(92, -181, -102, 6), (-68, 32, -178, 13), (197, -194, 41, 11), (212, -463, -130, 10)]
    if palace
    else (
        [(757, 16, 94, 13), (828, 36, -148, 17), (1297, 32, 159, 6)]
        if os.getenv("NEV_SECTOR") == "east"
        else []
    )
)


def go(name):
    global stage, start
    stage = name
    start = time.monotonic()


def cmd(c):
    u.SystemLibrary.execute_console_command(editor.get_game_world() or editor.get_editor_world(), c)


def tick(dt):
    global sample
    t = time.monotonic() - start
    if stage == "init" and t > 7:
        cmd("t.IdleWhenNotForeground 0")
        cmd("Slate.bAllowThrottling 0")
        levels.editor_request_begin_play()
        go("start")
    elif stage == "start" and t > 5:
        game = editor.get_game_world()
        pc = u.GameplayStatics.get_player_controller(game, 0)
        pawn = u.GameplayStatics.get_player_pawn(game, 0)
        pawn.disable_input(pc)
        pawn.set_actor_rotation(u.Rotator(yaw=start_yaw), False)
        pc.set_control_rotation(u.Rotator(pitch=-6, yaw=start_yaw))
        cmd("r.ScreenPercentage 75")
        for c in (
            "r.ScreenPercentage",
            "r.ShadowQuality",
            "r.DynamicGlobalIlluminationMethod",
            "r.AntiAliasingMethod",
        ):
            cmd(c)
        go("warm")
    elif stage == "move" and t > 3:
        x, y, yaw, pitch = views[sample - 3]
        a = math.radians(13.3)
        x, y = x - 200, y - 26
        pawn = u.GameplayStatics.get_player_pawn(editor.get_game_world(), 0)
        camera = pawn.get_component_by_class(u.CameraComponent)
        camera.set_absolute(True, True, False)
        pos = u.Vector(
            -100 * (math.sin(a) * x + math.cos(a) * y), 100 * (math.cos(a) * x - math.sin(a) * y), 167
        )
        camera.set_world_location_and_rotation(pos, u.Rotator(pitch=pitch, yaw=103.3 + yaw), False, True)
        print("PAL_VIEW" if palace else "EAST_VIEW", sample, pos, yaw, pitch)
        go("settle")
    elif stage == "settle" and t > 9 or stage == "warm" and t > 30 or stage == "pause" and t > 4:
        game = editor.get_game_world()
        pc = u.GameplayStatics.get_player_controller(game, 0)
        print(
            "NEV_SAMPLE",
            sample,
            pc.get_viewport_size(),
            pc.get_control_rotation(),
            u.GameplayStatics.get_player_pawn(game, 0).get_actor_location(),
        )
        cmd("csvprofile start")
        go("run")
    elif stage == "run" and t > 12:
        cmd("csvprofile stop")
        sample += 1
        go("pause" if sample < 3 else "move" if sample < 3 + len(views) else "stats" if views else "stop")
    elif stage == "stats" and t > 3:
        cmd("stat SceneRendering")
        cmd("stat RHI")
        go("overlay")
    elif stage == "overlay" and t > 3:
        out = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())
        cmd(
            'Shot showui filename="'
            + out
            + ("/Palace" if palace else "/East")
            + '/Renders/DrawStats.png" -nosuffix'
        )
        go("stop")
    elif stage == "stop" and t > 5:
        levels.editor_request_end_play()
        go("exit")
    elif stage == "exit" and t > 4:
        print("NEV_BENCH_DONE")
        u.unregister_slate_post_tick_callback(handle)
        cmd("QUIT_EDITOR")


handle = u.register_slate_post_tick_callback(tick)
