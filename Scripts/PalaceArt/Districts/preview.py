"""Render a menu and city pause from the actual game with separate review settings."""
import os, re, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
r = here.parents[2]
sys.path[:0] = [str(here.parent / sub) for sub in ("City", "WinterPalace")]
from lease import lease
from check_game import settings
from city_views import short_retention, active

tag = sys.argv[1]
assert re.fullmatch(r"[a-zA-Z0-9]+", tag)
out = r / "Saved/MenuAndTravel" / tag
engine = Path(os.getenv("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
with lease("Menu/" + tag):
    out.mkdir(parents=True, exist_ok=False)
    args = [str(engine / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"),
            str(r / "IronFelix.uproject"), "/Game/Maps/IronFelix_Menu", "-game",
            "-windowed", "-ResX=1280", "-ResY=720", "-DeviceProfile=IronFelix_M4_Development",
            "-NoStartupMovies", "-nosplash", "-nop4", "-RenderOffScreen", "-unattended",
            "-abslog=" + str(out / "game.log"), "-MenuPreview=" + tag,
            "-GameUserSettingsIni=" + str(settings(out)), short_retention(), "-ExecCmds=" + active]
    with (out / "console.log").open("w") as stream:
        subprocess.run(args, cwd=r, stdout=stream, stderr=subprocess.STDOUT, check=True)
log = (out / "game.log").read_text(errors="replace")
for shot in ("Title", "Quit", "Video", "Input", "Pause"):
    assert (out / (shot + ".png")).is_file(), shot
assert "Error: " not in log and "CITY_SHEET dismissed" in log
print(out)
