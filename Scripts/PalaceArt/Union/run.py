"""Coordinator-only UE session with a single writer and private logs."""

from pathlib import Path
import sys, os, subprocess as sp, time, shutil, re

here = Path(__file__).resolve().parent
root = here.parents[2]
sys.path.insert(0, str(here.parent / "City"))
from lease import lease

mode, tag = sys.argv[1:3]
assert mode in ("read", "rehearse", "apply", "verify", "query") and re.fullmatch(
    "[A-Za-z0-9]+", tag
)
scope = "Trio" if sys.argv[3:] == ["--trio"] else "CityUnion"
if scope == "Trio":
    sp.run([sys.executable, "-B", str(here.parent / "Trio/transfer.py")], check=True)
folder = root / "Saved" / scope / tag
folder.mkdir(exist_ok=False)
with lease(scope + "/" + mode) as rec:
    assert shutil.disk_usage(root).free > 14 * 1024**3
    editor = (
        Path(os.getenv("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
        / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
    )
    log = folder / "engine.log"
    args = [
        str(editor),
        str(root / "IronFelix.uproject"),
        "/Engine/Maps/Entry",
        "-EnablePlugins=PythonScriptPlugin,SingerHouse,PeterPaulFortress",
        "-ExecutePythonScript="
        + str(here / ("saved_nav.py" if mode == "query" else "scene.py")),
        "-NoStartupMovies",
        "-NoSound",
        "-RenderOffScreen",
        "-unattended",
        "-nop4",
        "-nosplash",
        "-ForceLogFlush",
        "-abslog=" + str(log),
        "-GameUserSettingsIni=" + str(folder / "GameUserSettings.ini"),
        "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
        "-ini:Engine:[ConsoleVariables]:wp.Editor.HLOD.AllowShowingHLODsInEditor=0,[ConsoleVariables]:r.MeshCardRepresentation=0",
        "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
    ]
    with (folder / "console.log").open("w") as out:
        r = sp.run(
            args,
            cwd=root,
            env=dict(os.environ, UNION_MODE=mode, UNION_TAG=tag, UNION_SCOPE=scope),
            stdout=out,
            stderr=sp.STDOUT,
        )
    txt = log.read_text(errors="replace")
    ok = "UNION_DONE " + mode in txt and r.returncode == 0
    print(tag, ok, round(time.time() - rec["start"], 1))
    print(
        "\n".join(
            line[32:280]
            for line in txt.splitlines()
            if (
                "UNION_" in line
                or "LogPython: Error:" in line
                or "Fatal error:" in line
            )
        )[-1450:]
    )
    sys.exit(int(not ok))
