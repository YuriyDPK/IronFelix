"""Launch the main game at a supported district entrance, using the existing M4 profile."""

import sys, os, subprocess, time
from pathlib import Path

here = Path(__file__).resolve().parent
r = here.parents[2]
sys.path.insert(0, str(here.parent / "City"))
from lease import lease

from city_views import exterior, gate, short_retention, active as execs

poses = dict(exterior, Works=gate)
title = sys.argv[1] == "Title"
pose = None if title else poses[sys.argv[1]]
ue = (
    Path(os.getenv("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
    / "Engine/Binaries/Mac/UnrealEditor.app"
)
out = r / "Saved/Districts/Review"
out.mkdir(exist_ok=True, parents=True)
ini = out / "GameUserSettings.ini"
if not ini.exists():
    sys.path.insert(0, str(here.parent / "WinterPalace"))
    from check_game import settings

    settings(out)
log = out / ("game-" + str(int(time.time())) + ".log")
if (r / "Saved/Architecture/Integration.lock").exists() or any(
    subprocess.call(["pgrep", "-x", app], stdout=subprocess.DEVNULL) == 0
    for app in ("UnrealEditor", "UnrealEditor-Cmd")
):
    raise SystemExit("Unreal уже запущен. Второй сеанс не открыт.")
with lease("Districts/hand-off"):
    subprocess.run(
        [
            "/usr/bin/open",
            "-n",
            "-a",
            str(ue),
            "--args",
            str(r / "IronFelix.uproject"),
            "/Game/Maps/IronFelix_Menu" if title else "/Game/Maps/Petrograd/Main/Petrograd_Blockout",
            "-game",
            *([] if title else ["-CityArrival"]),
            "-NoStartupMovies",
            "-windowed",
            "-ResX=1280",
            "-ResY=720",
            "-nop4",
            "-nosplash",
            "-DeviceProfile=IronFelix_M4_Development",
            short_retention(),
            "-GameUserSettingsIni=" + str(ini),
            "-abslog=" + str(log),
            "-ExecCmds=" + execs + ("" if title else ",BugItGo " + pose + ",Walk"),
        ],
        check=True,
        cwd=r,
    )
    print(log, flush=True)
    for _ in range(240):
        txt = log.read_text(errors="replace") if log.exists() else ""
        if "Fatal error:" in txt or "LogExit: Exiting." in txt:
            raise RuntimeError("See " + str(log))
        if title and "CITY_UI IronFelix_Menu" in txt:
            print(next(x for x in txt.splitlines() if "CITY_UI IronFelix_Menu" in x))
            break
        if "BugItGo to:" in txt and "CITY_SHEET dismissed" in txt:
            print(next(x for x in txt.splitlines() if "CITY_SHEET dismissed" in x))
            break
        time.sleep(1)
    else:
        raise TimeoutError("Check " + str(log))
