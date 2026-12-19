"""Dedicated Metal editor only. V8_BASELINE=1 measures parked view without the extra driver pass."""
import os
import time
import traceback
from pathlib import Path
import unreal as u

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert editor.get_editor_world().get_path_name().startswith("/Game/Maps/Petrograd/Main/Petrograd_Blockout.")
out = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / 'V8'
out.mkdir(parents=True, exist_ok=True)
stage = "init"
start = time.monotonic()
sample = 0

def go(name):
    global stage, start
    stage = name
    start = time.monotonic()

def cmd(c):
    u.SystemLibrary.execute_console_command(editor.get_game_world() or editor.get_editor_world(), c)

def shot(name):
    cmd('Shot filename="'+str(out/(name+'.png'))+'" -nosuffix')

def run():
    global sample
    t = time.monotonic() - start
    game = editor.get_game_world()
    if stage == "init" and t > 7:
        cmd("t.IdleWhenNotForeground 0")
        cmd("Slate.bAllowThrottling 0")
        levels.editor_request_begin_play()
        go("start")
    elif stage == "start" and t > 5:
        pc = u.GameplayStatics.get_player_controller(game, 0)
        pawn = u.GameplayStatics.get_player_pawn(game, 0)
        pawn.disable_input(pc)
        pawn.set_actor_rotation(u.Rotator(yaw=37), False)
        pc.set_control_rotation(u.Rotator(pitch=-6, yaw=37))
        cmd("r.ScreenPercentage 75")
        for c in ("r.ScreenPercentage","r.ShadowQuality","r.DynamicGlobalIlluminationMethod","r.AntiAliasingMethod"):
            cmd(c)
        go("warm")
    elif stage == "warm" and t > 30 or stage == "pause" and t > 4 or stage == 'driver' and t > 9:
        pc = u.GameplayStatics.get_player_controller(game, 0)
        pawn = u.GameplayStatics.get_player_pawn(game, 0)
        print("V8_SAMPLE", sample, pc.get_viewport_size(), pc.get_control_rotation(), pawn.get_name(), pawn.get_actor_location())
        if sample == 3:
            assert isinstance(pawn,u.DriveableCar)
        cmd("csvprofile start")
        go("run")
    elif stage == "run" and t > 12:
        cmd("csvprofile stop")
        sample += 1
        go("pause" if sample < 3 else 'enter' if sample==3 and not os.getenv('V8_BASELINE') else 'finish')
    elif stage == 'enter' and t > 3:
        pc = u.GameplayStatics.get_player_controller(game, 0)
        pawn = u.GameplayStatics.get_player_pawn(game, 0)
        pawn.enable_input(pc)
        car, = u.GameplayStatics.get_all_actors_of_class(game,u.DriveableCar)
        pawn.set_actor_location(car.get_actor_location()+car.get_actor_right_vector()*204,False,True)
        pc.set_control_rotation(u.Rotator(yaw=car.get_actor_rotation().yaw-90))
        go('aim')
    elif stage == 'aim' and t > 2:
        pawn = u.GameplayStatics.get_player_pawn(game, 0)
        pawn.get_component_by_class(u.InteractionComponent).try_interact()
        go('driver')
    elif stage == 'finish' and t > 3:
        shot('Chase' if sample==4 else 'Before')
        go('overlay')
    elif stage == 'overlay' and t > 2:
        cmd('stat RHI')
        cmd('stat SceneRendering')
        go('read')
    elif stage == 'read' and t > 3:
        cmd('stat dumpframe')
        shot('Stats')
        go('stop')
    elif stage == 'stop' and t > 3:
        levels.editor_request_end_play()
        go('exit')
    elif stage == 'exit' and t > 4:
        u.unregister_slate_post_tick_callback(handle)
        print('V8_END',sample)
        cmd('QUIT_EDITOR')

def tick(dt):
    try:
        run()
    except Exception:
        u.log_error(traceback.format_exc())
        if levels.is_in_play_in_editor():
            levels.editor_request_end_play()
        go('exit')

handle = u.register_slate_post_tick_callback(tick)
