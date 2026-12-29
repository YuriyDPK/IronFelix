"""One coordinator session at a time. Never saves an editor startup map."""

import shutil, os, re, sys, subprocess, json, time
from pathlib import Path

src = Path(__file__).resolve().parent
repo = src.parents[2]
sys.path.insert(0, str(src.parent / "City"))
from lease import lease

mode, tag = sys.argv[1:]
assert mode in ("survey","rolling","drive","checkdrive","gaits", "transit", "apply", "verify", "audit", "people", "crowd", "verifycrowd") and re.fullmatch(
    "[a-zA-Z0-9]+", tag
)
out = repo / "Saved/Gates" / tag
out.mkdir(exist_ok=False)
ue = Path(os.getenv("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9")) / "Engine/Binaries/Mac"
log = out / "editor.log"
with lease("Gates/" + mode) as rec:
    assert shutil.disk_usage(repo).free > 12 * 1024**3
    if mode in ("people","gaits","transit","rolling"):
        a = [
            ue / "UnrealEditor-Cmd",
            repo / "IronFelix.uproject",
            "-run=pythonscript",
            "-script=" + str(src / (mode+".py")),
            "-AllowCommandletRendering",
            "-RenderOffScreen",
        ]
    else:
        a = [
            ue / "UnrealEditor.app/Contents/MacOS/UnrealEditor",
            repo / "IronFelix.uproject",
            "/Engine/Maps/Entry",
            "-ExecutePythonScript=" + str(src / ("road.py" if mode in ("survey","drive","checkdrive") else "scene.py")),
            "-RenderOffScreen",
            "-ini:Engine:[ConsoleVariables]:wp.Editor.HLOD.AllowShowingHLODsInEditor=0,[ConsoleVariables]:r.MeshCardRepresentation=0",
            "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
        ]
    a += [
        "-NoStartupMovies",
        "-NoSound",
        "-unattended",
        "-nop4",
        "-nosplash",
        "-ForceLogFlush",
        "-EnablePlugins=PythonScriptPlugin",
        "-abslog=" + str(log),
        "-GameUserSettingsIni=" + str(out / "GameUserSettings.ini"),
        "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
    ]
    with (out / "console.log").open("w") as f:
        rc = subprocess.call(
            a,
            cwd=repo,
            stdout=f,
            stderr=subprocess.STDOUT,
            env=dict(os.environ, GATES_MODE=mode, GATES_TAG=tag),
        )
    s = log.read_text(errors="replace")
    print(tag, rc, round(time.time() - rec["start"], 2), flush=True)
    print(
        "\n".join(
            l[33:300]
            for l in s.splitlines()
            if "GATES_" in l or "LogPython: Error:" in l or "Fatal error:" in l
        )[-1450:]
    )
    assert rc == 0 and "GATES_DONE " + mode in s and "LogPython: Error:" not in s
