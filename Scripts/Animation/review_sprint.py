"""Run one guarded UE job at a time. Never modify the source take."""

import os
from pathlib import Path
import re
import sys
import subprocess as sp

src = Path(__file__).resolve().parent
repo = src.parents[1]
sys.path[:0] = [
    str(src.parent / "PalaceArt/City"),
    str(src.parent / "PalaceArt/WinterPalace"),
]
from lease import lease
from scheduling import choices
import check_game as game

mode, tag = sys.argv[1:]
assert mode in ("import", "test") and re.fullmatch(r"[a-zA-Z0-9]+", tag)
base = repo / "Saved/Architecture/Refresh"
out = base / tag
out.mkdir(exist_ok=False)
engine = (
    Path(os.environ.get("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
    / "Engine/Binaries/Mac"
)
binary = engine / (
    "UnrealEditor-Cmd"
    if mode == "import"
    else "UnrealEditor.app/Contents/MacOS/UnrealEditor"
)
log = out / "game.log"
args = [str(binary), str(repo / "IronFelix.uproject")]
if mode == "import":
    args += [
        "-run=pythonscript",
        "-script=" + str(src / "import_street.py"),
        "-EnablePlugins=PythonScriptPlugin",
        "-nullrhi",
        "-PacesOnly",
    ]
else:
    args += [
        game.MAP,
        "-game",
        choices["--nearby"],
        "-RenderOffScreen",
        "-NoLoadingScreen",
        "-NoStartupMovies",
        "-windowed",
        "-ResX=1280",
        "-ResY=720",
        "-DeviceProfile=" + game.PROFILE,
        "-NoCityUI",
        "-Deterministic",
        "-FPS=30",
        "-ForceRes",
        "-ExecCmds=IronFelix.ReviewAnimation",
        "-FelixOutput=" + str(out),
        "-FelixChecks",
        "-FelixKeyPoses",
        "-seconds=90",
    ]
args += [
    "-abslog=" + str(log),
    "-GameUserSettingsIni=" + str(game.settings(out)),
    "-ForceLogFlush",
    "-nosplash",
    "-unattended",
    "-nop4",
    "-nosound",
]
with lease("Sprint/" + mode), (out / "console.log").open("w") as console:
    rc = sp.call(args, cwd=repo, stdout=console, stderr=sp.STDOUT)
s = log.read_text(errors="replace")
print(
    "\n".join(
        l
        for l in s.splitlines()
        if any(
            k in l for k in ("LogPython: Error:", "FELIX_", "REFRESH_", "Fatal error:")
        )
    )[-1200:]
)
assert (
    rc == 0 and ("REFRESH_OK 2" if mode == "import" else "FELIX_REVIEW_DONE 390") in s
), rc
if mode == "test":
    from check_route import contact, street, load

    current = load(out)
    street(current)
    if (base / "SprintWalk01/route.csv").exists():
        old = load(base / "SprintWalk01")
        print("previous run", contact(old, 189, 237))
        print("previous sprint", contact(old, 254, 293))
        delta = max(abs(a["speed"] - b["speed"]) for a, b in zip(old, current))
        print("max speed change", delta)
        assert delta < 1 and all(a["air"] == b["air"] for a, b in zip(old, current))
