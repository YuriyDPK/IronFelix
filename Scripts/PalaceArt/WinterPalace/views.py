"""Eye-level images in the active main world. No persistent camera or rendering settings."""

import unreal as u
import place, math, time, traceback
from pathlib import Path
import json, os

folder = (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
    / "Saved/WinterPalace"
)
exterior = os.getenv("WINTER_EXTERIOR") == "1"
if exterior:
    folder = folder / "Exterior"
data = json.loads((folder / "layout.json").read_text())
angle = math.radians(data["yaw"])


def point(x, y, z):
    return u.Vector(
        data["center"][0] + 100 * (math.cos(angle) * x - math.sin(angle) * y),
        data["center"][1] + 100 * (math.sin(angle) * x + math.cos(angle) * y),
        100 * z,
    )


shots = [
    ("Gate1917", (0, 13.55, 1.66), (0, 0, 4.07)),
    ("Windows1917", (11.37, 5.75, 1.73), (13.69, 0, 4.58)),
    ("SouthEye", (-4.4, 29.3, 1.68), (0, 0, 12.41)),
    ("Ironwork", (5.37, 2.95, 1.68), (7.22, 0, 3.54)),
    ("Detail", (1.41, 12.22, 1.67), (0, 0, 13.44)),
]
if exterior:
    shots = [
        ("PalaceSquare", (-47, 94, 1.71), (-8, -9, 12.4)),
        ("NevskyBank", (52, -245, 2.1), (0, -172, 12.4)),
        ("Park", (-150, -107, 7.9), (-88, -91, 12.7)),
        ("Courtyard", (26, -107, 1.68), (-4, -53, 12.2)),
        ("Roofscape", (147, 97, 181), (1, -90, 12.85)),
    ]
u.EditorPythonScripting.set_keep_python_script_alive(True)
clock = time.monotonic()
counter = 0
busy = False


def capture(dt):
    global busy, counter
    if busy:
        return
    busy = True
    try:
        index = counter // 74
        if index >= len(shots) or time.monotonic() - clock > 260:
            u.unregister_slate_post_tick_callback(handle)
            u.EditorPythonScripting.set_keep_python_script_alive(False)
            u.SystemLibrary.execute_console_command(
                place.editor.get_editor_world(), "QUIT_EDITOR"
            )
            return
        label, eye, aim = shots[index]
        if counter % 74 == 1:
            v = point(*eye)
            place.editor.set_level_viewport_camera_info(
                v, u.MathLibrary.find_look_at_rotation(v, point(*aim))
            )
        if counter % 74 == 60:
            u.AutomationLibrary.take_high_res_screenshot(
                1600, 960, str(folder / (label + ".png"))
            )
            print("WP17_VIEW", label, eye)
        counter += 1
    except Exception:
        print("WP17_CAMERA_ERROR", traceback.format_exc())
        counter = 100000
    finally:
        busy = False


handle = u.register_slate_post_tick_callback(capture)
