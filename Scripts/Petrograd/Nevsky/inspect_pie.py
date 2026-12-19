"""Start in a dedicated Metal editor. Capture real PIE and verify complete navigation paths."""

import time, os, math, traceback
import unreal as u
from pathlib import Path

palace = os.getenv("NEV_SECTOR") == "palace"
start_yaw = -76.7 if palace else 103.3
east = os.getenv("NEV_SECTOR") == "east"
out = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / (
    "Palace/Renders" if palace else "East/Renders" if east else "Nevsky/Renders"
)
out.mkdir(parents=True, exist_ok=True)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
stage = "init"
start = time.monotonic()
shots = [
    ("PIE_Player", None, 0, 0),
    ("PIE_West", (256, 29), 183, 5),
    ("PIE_East", (115, 22), 1, 6),
    ("PIE_Bank", (181, 16), 133, 12),
    ("PIE_Bridge", (390, 23), 2, 3),
    ("PIE_Kotomin", (430, 32), 204, 8),
]
if east:
    shots = [
        ("PIE_Player", None, 0, 0),
        ("PIE_Seam", (426, 29), 0, 4),
        ("PIE_Kazan", (757, 16), 94, 13),
        ("PIE_Singer", (828, 36), -148, 17),
        ("PIE_Gostiny", (1297, 32), 159, 6),
        ("PIE_Duma", (1095, 25), 156, 9),
        ("PIE_Colonnade", (739, 95), 65, 20),
        ("PIE_Canal", (806, -58), 83, 7),
        ("PIE_Arcade", (1100, 69), 0, 2),
        ("PIE_West", (979, 29), 181, 5),
    ]
if palace:
    shots = [
        ("PIE_Player", None, 0, 0),
        ("PIE_Winter", (92, -181), -102, 6),
        ("PIE_Admiralty", (-68, 32), -178, 13),
        ("PIE_Arch", (197, -194), 41, 11),
        ("PIE_Column", (92, -191), -38, 17),
        ("PIE_Court", (-4, -358), 40, 8),
        ("PIE_Gate", (95, -279), -140, 11),
        ("PIE_Atlas", (212, -463), -130, 10),
        ("PIE_Canal", (212, -549), -140, 8),
        ("PIE_Fountain", (-107, 108), -140, 11),
        ("PIE_Through", (259, -137), -139, 9),
    ]
index = 0


def point(x, y, h=20):
    a = math.radians(13.3)
    x, y = x - 200, y - 26
    return u.Vector(
        -100 * (math.sin(a) * x + math.cos(a) * y), 100 * (math.cos(a) * x - math.sin(a) * y), h
    )


def go(s):
    global stage, start
    stage = s
    start = time.monotonic()


def cmd(c):
    u.SystemLibrary.execute_console_command(editor.get_game_world() or editor.get_editor_world(), c)


def nav(game):
    checkpoints = (
        [
            (470, 26),
            (579, 26),
            (579, -20),
            (645, -45),
            (754, 92),
            (751, 126),
            (816, 30),
            (854, 28),
            (953, 25),
            (1053, 1),
            (1179, 37),
            (1308, 40),
            (1100, 69),
            (490, 77),
            (545, 71),
            (645, 71),
            (873, -20),
        ]
        if east or palace
        else []
    )
    if palace:
        checkpoints += [
            (-52, 26),
            (-68, 32),
            (-164, 33),
            (-195, 32),
            (-107, 108),
            (0, -94),
            (92, -181),
            (92, -191),
            (197, -194),
            (250, -148),
            (272, -130),
            (294, -77),
            (82, -290),
            (59, -310),
            (-4, -358),
            (-70, -437),
            (163, -425),
            (212, -463),
            (212, -549),
            (117, -637),
            (242, -534),
            (308, -400),
        ]
        for a, b, want in [
            ((197, -194), (267, -134), False),
            ((92, -181), (90, -205), False),
            ((82, -290), (45, -321), False),
            ((100, -278), (20, -346), True),
            ((108, -212), (148, -235), True),
            ((-52, 26), (0, 26), False),
        ]:
            hit = u.SystemLibrary.line_trace_single(
                game,
                point(*a, 125),
                point(*b, 125),
                u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                False,
                [],
                u.DrawDebugTrace.NONE,
                False,
            )
            print("PAL_TRACE", a, b, bool(hit) == want)
    for pos in checkpoints + [
        (20, 26),
        (427, 26),
        (454, 26),
        (169, 60),
        (308, 0),
        (37, 60),
        (75, 62),
        (408, -8),
        (236, 0),
    ]:
        path = u.NavigationSystemV1.find_path_to_location_synchronously(game, point(200, 26), point(*pos))
        print(
            "NEV_PATH",
            pos,
            bool(path and path.is_valid() and not path.is_partial()),
            len(path.path_points) if path else -1,
        )
    if east or palace:
        for a, b, wanted in [
            ((600, 30), (600, 49), True),
            ((737, 14), (737, 0), True),
            ((810, 14), (810, 36), False),
            ((470, 27), (545, 27), False),
            ((1100, 47), (1100, 60), False),
        ]:
            hit = u.SystemLibrary.line_trace_single(
                game,
                point(*a, 125),
                point(*b, 125),
                u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                False,
                [],
                u.DrawDebugTrace.NONE,
                False,
            )
            print("EAST_TRACE", a, b, bool(hit) == wanted)
    if palace:
        # A zero-radius ray can miss a shared triangle edge. Keep the seam as a path
        # destination, sweep it with a sphere, then check the faces on both sides.
        for y in (16, 26, 36):
            hit = u.SystemLibrary.sphere_trace_single(
                game,
                point(-52, y, 180),
                point(-52, y, -60),
                34.0,
                u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                False,
                [],
                u.DrawDebugTrace.NONE,
                False,
            )
            print("PAL_SEAM", y, bool(hit))
        checkpoints.remove((-52, 26))
        checkpoints.extend([(x, y) for x in (-52.01, -51.99) for y in (16, 26, 36)])
        water = u.SystemLibrary.line_trace_single(
            game,
            point(215, -549, 200),
            point(215, -549, -60),
            u.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False,
            [],
            u.DrawDebugTrace.NONE,
            False,
        )
        print("PAL_CANAL_CLEAR", not bool(water))
    for pos in checkpoints + [(40, 26), (430, 26), (454, 26), (75, 62), (37, 60), (130, 36)]:
        hit = u.SystemLibrary.line_trace_single(
            game,
            point(*pos, 200),
            point(*pos, -60),
            u.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False,
            [],
            u.DrawDebugTrace.NONE,
            False,
        )
        print("NEV_FLOOR", pos, bool(hit))


def tick(dt):
    global index
    try:
        t = time.monotonic() - start
        if stage == "init" and t > 6:
            cmd("t.IdleWhenNotForeground 0")
            cmd("Slate.bAllowThrottling 0")
            if os.getenv("NEV_TARGET") == "sandbox":
                assert levels.load_level(
                    "/Game/Maps/Petrograd/Tests/Palace_Sandbox"
                    if palace
                    else (
                        "/Game/Maps/Petrograd/Tests/East_Sandbox"
                        if east
                        else "/Game/Maps/Petrograd/Tests/Nevsky_Sandbox"
                    )
                )
            go("begin")
        elif stage == "begin" and t > 4:
            print("NEV_PLAY", editor.get_editor_world().get_path_name())
            levels.editor_request_begin_play()
            go("pie")
        elif stage == "pie" and t > 10:
            game = editor.get_game_world()
            pc = u.GameplayStatics.get_player_controller(game, 0)
            pawn = u.GameplayStatics.get_player_pawn(game, 0)
            print("NEV_PLAYER", pawn.get_class().get_name(), pawn.get_actor_location())
            pawn.disable_input(pc)
            pawn.set_actor_rotation(u.Rotator(yaw=start_yaw), False)
            pc.set_control_rotation(u.Rotator(pitch=-6, yaw=start_yaw))
            nav(game)
            go("view")
        elif stage == "view" and t > 2:
            name, xy, yaw, pitch = shots[index]
            game = editor.get_game_world()
            pc = u.GameplayStatics.get_player_controller(game, 0)
            if xy:
                pawn = u.GameplayStatics.get_player_pawn(game, 0)
                camera = pawn.get_component_by_class(u.CameraComponent)
                camera.set_absolute(True, True, False)
                camera.set_world_location_and_rotation(
                    point(*xy, 167), u.Rotator(pitch=pitch, yaw=103.3 + yaw), False, True
                )
            go("shoot")
        elif stage == "shoot" and t > 3:
            name = shots[index][0]
            print(
                "NEV_CAPTURE",
                name,
                u.GameplayStatics.get_player_camera_manager(
                    editor.get_game_world(), 0
                ).get_camera_location(),
            )
            cmd('Shot filename="' + str(out / (name + ".png")) + '" -nosuffix')
            index += 1
            go("view" if index < len(shots) else "stats" if east else "stop")
        elif stage == "stats" and t > 2:
            cmd("stat SceneRendering")
            cmd("stat RHI")
            go("counters")
        elif stage == "counters" and t > 3:
            cmd("stat dumpframe")
            cmd('Shot filename="' + str(out / "Counters.png") + '" -nosuffix')
            go("stop")
        elif stage == "stop" and t > 3:
            levels.editor_request_end_play()
            go("exit")
        elif stage == "exit" and t > 4:
            print("NEV_INSPECT_DONE")
            u.unregister_slate_post_tick_callback(handle)
            cmd("QUIT_EDITOR")
    except Exception:
        u.log_error(traceback.format_exc())
        if levels.is_in_play_in_editor():
            levels.editor_request_end_play()
        go("exit")


handle = u.register_slate_post_tick_callback(tick)
