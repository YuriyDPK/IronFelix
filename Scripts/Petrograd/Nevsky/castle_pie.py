"""Short real-render PIE smoke test. All movement and cameras are transient."""

import math
import os
import time
import traceback
from pathlib import Path
import unreal as u

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
series = os.getenv("NEV_SERIES", "review")
output = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / "Castle" / series
output.mkdir(parents=True, exist_ok=True)
target = "/Game/Maps/Petrograd/" + (
    "Tests/Castle_Sandbox" if os.getenv("NEV_TARGET") == "sandbox" else "Main/Petrograd_Blockout"
)
angle = math.radians(13.3)
east_offset = 200 * math.cos(angle) - 26 * math.sin(angle)
north_offset = 200 * math.sin(angle) + 26 * math.cos(angle)
stage, since, view = "init", time.monotonic(), 0
checks = []
views = [
    ("CastleApproach", (1435, 210), -6.5, 3, ((1435, 210), (1450, 205))),
    ("Panteleimon", (1418, 532), 77, 3, ((1418, 532), (1490, 546))),
    ("Field", (979, 686), -65, 3, ((979, 686), (959, 735))),
    ("Garden", (1273, 780), -19, 3, ((1273, 780), (1257, 828))),
]


if series in ("review", "detail"):
    views.extend(
        [
            ("Million", (745, 779), -127, 5, ((745, 779), (706, 747))),
            ("Saltykov", (1054, 941), -23, 8, ((1054, 941), (1035, 986))),
            ("SaltTown", (1478, 670), 49, 3, ((1478, 670), (1470, 736))),
            ("Voskresensky", (1448, 267), -19, 8, ((1448, 267), (1423, 341))),
            ("Courtyard", (1420, 348), 162, 8, ((1420, 348), (1420, 341))),
            ("Summer", (1295, 1073), 46, 5, ((1295, 1073), (1301, 1082))),
            ("Canal", (1112, 1068), 156, 0, ((1097, 1060), (1128, 1076))),
            ("Laundry", (1320, 1160), 66, 2, ((1320, 1160), (1380, 1184))),
            ("Engineer", (1432, 489), -34, 3, ((1432, 489), (1418, 510))),
            ("Sadovy", (1299, 404), -20, 2, ((1299, 404), (1287, 439))),
            ("Lower", (1304, 452), 66, 2, ((1304, 452), (1341, 471))),
        ]
    )

if series == "detail":
    views = [item for item in views if item[0] == "Summer"] + [
        ("PalaceSouth", (1325, 1073), 9, 6, ((1325, 1073), (1325, 1084))),
        ("SaltQuay", (1450, 680), 38, 4, ((1450, 680), (1460, 704))),
    ]

if series == "infill_after":
    for title, pos, yaw, pitch, dest in [
        ("SummerArrival", (1295, 1073), 46, 6, (1301, 1082)),
        ("Sadovaya", (1324, -131), -167, 5, (1301, -225)),
        ("Guards", (627, 132), -139, 15, (611, 93)),
        ("Maria", (615, 111), 96, 14, (618, 134)),
        ("Volyn", (430, 100), 81, 5, (585, 124)),
        ("Quay", (451, 418), 131, 4, (465, 422)),
        ("Volkonsky", (477, 438), 141, 9, (497, 414)),
        ("Courts", (509, 417), -24, 7, (508, 429)),
        ("Konyushennaya", (624, 161), 12, 6, (650, 263)),
        ("Archway", (584, 361), 111, 5, (617, 347)),
        ("Post", (-672, -490), 150, 8, (-658, -514)),
        ("Marine", (-463, -646), -117, 5, (-547, -678)),
        ("Canal", (648, -582), -70, 4, (621, -600)),
    ]:
        views.append((title, pos, yaw, pitch, (pos, dest)))


if series == "quarters":
    for title, pos, yaw, pitch, dest in [
        ("KazanSouth", (506, -586), 35, 7, (534, -526)),
        ("Gorokhovaya", (232, -566), 134, 6, (269, -616)),
        ("Galernaya", (-700, -261), 70, 5, (-657, -236)),
        ("PostSouth", (-717, -658), 55, 6, (-662, -626)),
        ("KazanCourt", (263, -730), 150, 7, (274, -749)),
        ("SadovayaSouth", (772, -790), 48, 5, (915, -670)),
        ("Karavannaya", (1624, -256), -162, 6, (1618, -302)),
        ("KaravanCourt", (1609, -358), -83, 6, (1588, -355)),
        ("PostGate", (-557, -604), -120, 8, (-579, -617)),
        ("MoykaSouth", (371, -339), -153, 9, (356, -367)),
        ("KazanCorner", (178, -804), -29, 9, (204, -790)),
        ("KaravanGate", (1615, -325), -80, 8, (1584, -320)),
        ("SadovayaGate", (1218, -415), 140, 7, (1236, -437)),
        ("SummerArrival", (1295, 1073), 46, 6, (1301, 1082)),
    ]:
        views.append((title, pos, yaw, pitch, (pos, dest)))


if series == "cityA":
    views = [
        ("TradingRows", (855,-721), -131, 7, ((855,-721),(794,-776))),
        ("Vault", (793,-776), 144, 6, ((794,-776),(809,-802))),
        ("Bank", (831,-722), -38, 6, ((831,-722),(815,-731))),
        ("Pages", (1032,-570), 139, 6, ((1032,-570),(1088,-525))),
        ("Synod", (-548,-164), -129, 10, ((-571,-181),(-615,-210))),
        ("Chernyshev", (930,-624), -55, 5, ((930,-624),(848,-567))),
        ("AnichkovLane", (1182,-505), 114, 5, ((1138,-483),(1230,-530))),
        ("Shopping", (931,-714), 136, 6, ((931,-714),(991,-776))),
    ]

if series == "cityBC":
    views = [
        ("Theatre", (1355,-536), -165, 14, ((1315,-559),(1394,-560))),
        ("Anichkov", (1556,-411), -166, 12, ((1442,-377),(1700,-441))),
        ("Bridge", (1690,-439), 104, 3, ((1699,-441),(1785,-462))),
        ("Sheremetev", (1810,-88), 90, 8, ((1764,93),(1802,-88))),
        ("Simeon", (1685,77), 78, 4, ((1691,79),(1764,93))),
    ]

if series == "cityT":
    views = [
        ("Palace", (3558, 1267), 180, 10, ((2048, 1316), (3558, 1280))),
        ("Garden", (3433, 1008), 53, 5, ((3557, 1040), (3557, 1087))),
        ("Shpalernaya", (4146, 1260), -89, 6, ((3558, 1280), (4375, 1259))),
        ("Institute", (4622, 1007), 92, 6, ((4366, 1015), (4681, 1005))),
        ("Cathedral", (4528, 1295), 90, 19, ((4378, 1259), (4592, 1295))),
    ]

if series == "cityV":
    views = [
        ("PalaceBridge", (-168, 344), -37, 5, ((-128, 289), (-327, 583))),
        ("Exchange", (-308, 736), -111, 6, ((-420, 800), (-330, 1262))),
        ("Kunstkamera", (-421, 446), -47, 16, ((-335, 557), (-1001, 99))),
        ("Andrew", (-1600, 230), -24, 14, ((-1206, 464), (-1665, 275))),
        ("Nicholas", (-1206, -409), -26, 3, ((-974, -314), (-1386, -90))),
    ]

if series == "cityP":
    views = [
        ("Trinity", (955, 1026), -23, 4, ((962, 997), (720, 1583))),
        ("Square", (724, 1651), 46, 5, ((720, 1583), (453, 2133))),
        ("Mosque", (604, 1950), 44, 14, ((591, 1735), (541, 1584))),
        ("Gates", (509, 1532), -111, 7, ((541, 1584), (420, 1498))),
        ("Spire", (325, 1451), -101, 22, ((420, 1498), (185, 1425))),
    ]

if series == "cityL":
    views = [
        ("Hospital", (2005, -242), 90, 8, ((1991, -513), (2009, 107))),
        ("Yusupova", (1999, 107), 90, 10, ((1764, 93), (2009, 107))),
        ("Muruzi", (2021, 640), 141, 12, ((2026, 621), (1489, 547))),
        ("Transfiguration", (2195, 639), 90, 17, ((2026, 621), (2180, 630))),
        ("Arsenal", (2049, 1342), -178, 5, ((2038, 1034), (2052, 1405))),
    ]

if series == "cityZ":
    views = [
        ("Liteyny", (1958, -505), 104, 7, ((1858,-481),(2110,-543))),
        ("Nevsky", (2248, -577), 104, 6, ((2110,-543),(2445,-625))),
        ("Church", (2693, -686), 3, 17, ((2445,-625),(2726,-695))),
        ("Square", (2739, -714), 43, 9, ((2726,-695),(2820,-718))),
        ("Station", (2776, -734), 172, 16, ((2730,-743),(2815,-748))),
    ]

if series == "cityBC" and os.getenv("NEV_BANK_ONLY")=="1":
    views = [item for item in views if item[0] in ("Bridge","Simeon")]

if series == "quarter_turn":
    views = [
        (name, (506, -586), yaw, 7, ((506, -586), (534, -526)))
        for name, yaw in [("Forward", 35), ("Reverse", -145), ("Return", 35)]
    ]


# Retake only missing or premature views. A cold editor may still show the
# initial viewport while PIE already answers physics and navigation queries.
retake = set(filter(None, os.getenv("NEV_RECAPTURE", "").split(",")))
if retake:
    assert series in ("cityL", "cityT", "cityP", "cityV") and retake <= {item[0] for item in views}
    views = [item for item in views if item[0] in retake]


def settle_seconds():
    if series in ("cityT", "cityP", "cityV"):
        return 36 if view == 0 else 14
    if series == "cityL":
        return 36 if view == 0 else (16 if retake else 8)
    if series in ("cityBC", "cityZ"):
        return 8
    if series == "quarter_turn":
        return 17 if view == 0 else 2
    if view < 4:
        return 10
    return 19 if views[view][0] == "Post" else 8


def point(e, n, z=120):
    return u.Vector((n + north_offset) * 100, (e - east_offset) * 100, z)


def go(next_stage):
    global stage, since
    stage, since = next_stage, time.monotonic()


def command(text):
    u.SystemLibrary.execute_console_command(editor.get_game_world() or editor.get_editor_world(), text)


def tick(_):
    global view
    try:
        elapsed = time.monotonic() - since
        if stage == "init" and elapsed > 5:
            assert editor.get_editor_world().get_path_name().split(".")[0] == target
            command("t.IdleWhenNotForeground 0")
            command("Slate.bAllowThrottling 0")
            levels.editor_request_begin_play()
            go("play")
        elif stage == "play" and elapsed > 12:
            world = editor.get_game_world()
            assert world
            pawn = u.GameplayStatics.get_player_pawn(world, 0)
            assert pawn
            movement = pawn.get_component_by_class(u.CharacterMovementComponent)
            if movement:
                movement.disable_movement()
            command("r.ScreenPercentage 75")
            print(
                "CASTLE_PIE_PLAYER",
                pawn.get_class().get_name(),
                u.GameplayStatics.get_player_controller(world, 0).get_viewport_size(),
            )
            go("move")
        elif stage == "move" and elapsed > 1:
            name, pos, yaw, pitch, _ = views[view]
            world = editor.get_game_world()
            pawn = u.GameplayStatics.get_player_pawn(world, 0)
            if not retake and (series in ("infill_after", "quarters") or series.startswith("city")):
                # Trace before moving the streaming source. Recast alone does not prove ground support.
                for check in views[view][4]:
                    hit = u.SystemLibrary.line_trace_single(
                        world, point(*check, 55), point(*check, -65), u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                        False, [pawn], u.DrawDebugTrace.NONE, False,
                    )
                    print("INFILL_EARLY", name, check, bool(hit))
                    if series.startswith("city"):
                        checks.append(bool(hit))
            assert pawn.set_actor_location(point(*pos, 350), False, True)
            camera = pawn.get_component_by_class(u.CameraComponent)
            assert camera
            camera.set_absolute(True, True, False)
            camera.set_world_location_and_rotation(
                point(*pos, 180), u.Rotator(yaw=yaw, pitch=pitch), False, True
            )
            print("CASTLE_PIE_MOVE", name, pos)
            if series == "quarter_turn" and view:
                command('Shot filename="' + str(output / (name + "_turn.png")) + '" -nosuffix')
            go("settle")
        elif stage == "settle" and elapsed > settle_seconds():
            if view < 4 and series not in ("detail", "quarter_turn", "cityBC", "cityZ", "cityL", "cityT", "cityP", "cityV"):
                print("NORTH_SAMPLE", series, views[view][0])
                command("csvprofile start")
                go("capture")
            else:
                go("check")
        elif stage == "capture" and elapsed > 6:
            command("csvprofile stop")
            go("check")
        elif stage == "check" and elapsed > 0.6:
            name, _, _, _, positions = views[view]
            world = editor.get_game_world()
            pawn = u.GameplayStatics.get_player_pawn(world, 0)
            if retake:
                go("capture_view")
                return
            for pos in positions:
                hit = u.SystemLibrary.line_trace_single(
                    world,
                    point(*pos, 600),
                    point(*pos, -100),
                    u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                    False,
                    [pawn],
                    u.DrawDebugTrace.NONE,
                    False,
                )
                checks.append(bool(hit))
                print("CASTLE_PIE_FLOOR", name, pos, bool(hit))
            route = u.NavigationSystemV1.find_path_to_location_synchronously(
                world, point(*positions[0]), point(*positions[1])
            )
            good = bool(route and route.is_valid() and not route.is_partial())
            checks.append(good)
            print("CASTLE_PIE_PATH", name, good)
            go("capture_view")
        elif stage == "capture_view":
            name = views[view][0]
            command(
                'Shot filename="'
                + str(output / (name + "_" + os.getenv("NEV_TARGET", "main") + ".png"))
                + '" -nosuffix'
            )
            go("shot")
        elif stage == "shot" and elapsed > 2.5:
            view += 1
            go("move" if view < len(views) else "stop")
        elif stage == "stop" and elapsed > 1:
            levels.editor_request_end_play()
            if retake:
                print("CASTLE_RECAPTURE", sorted(retake))
            else:
                print("CASTLE_PIE_RESULT", len(checks), all(checks))
            go("exit")
        elif stage == "exit" and elapsed > 3:
            u.unregister_slate_post_tick_callback(handle)
            command("QUIT_EDITOR")
    except Exception:
        u.log_error("CASTLE_PIE_ERROR " + traceback.format_exc())
        if levels.is_in_play_in_editor():
            levels.editor_request_end_play()
        go("exit")


handle = u.register_slate_post_tick_callback(tick)
