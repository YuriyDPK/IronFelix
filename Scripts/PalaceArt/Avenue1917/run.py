"""One Unreal process, same project and world as the game."""

import sys, re, subprocess, os, shutil, time
from pathlib import Path

src = Path(__file__).resolve().parent
repo = Path(os.environ.get("AV_ROOT", src.parents[2]))
assert (repo / "IronFelix.uproject").is_file()
sys.path.insert(0, str(repo / "Scripts/PalaceArt/City"))
from lease import lease

mode, tag = sys.argv[1:]
assert mode in ("survey", "apply", "check", "plan") and re.fullmatch(
    r"[a-zA-Z0-9]+", tag
)
out = repo / "Saved/Avenue1917" / tag
out.mkdir(exist_ok=False, parents=True)
with lease("AV17/" + tag) as rec:
    assert shutil.disk_usage(repo).free > 10 * 1024**3
    engine = (
        Path(os.environ.get("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9")) / "Engine"
    )
    command = [
        engine / "Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor",
        repo / "IronFelix.uproject",
        "/Engine/Maps/Entry",
        "-ExecutePythonScript=" + str(src / "scene.py"),
        "-EnablePlugins=PythonScriptPlugin,SmolnyDistrict",
        "-RenderOffScreen",
        "-NoStartupMovies",
        "-NoSound",
        "-unattended",
        "-nop4",
        "-nosplash",
        "-ForceLogFlush",
        "-abslog=" + str(out / "ue.log"),
        "-GameUserSettingsIni=" + str(out / "Settings.ini"),
        "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
        "-ini:Engine:[ConsoleVariables]:wp.Editor.HLOD.AllowShowingHLODsInEditor=0,[ConsoleVariables]:r.MeshCardRepresentation=0",
        "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
    ]
    with (out / "run.log").open("w") as f:
        rc = subprocess.call(
            command,
            cwd=repo,
            env=dict(os.environ, AV_ROOT=str(repo), AV_MODE=mode, AV_OUT=str(out)),
            stdout=f,
            stderr=subprocess.STDOUT,
        )
    log = (out / "ue.log").read_text(errors="replace")
    print(
        rc,
        round(time.time() - rec["start"], 2),
        "\n".join(
            l[:290]
            for l in log.splitlines()
            if "AV17:" in l or "LogPython: Error:" in l or "Fatal error:" in l
        )[-1700:],
    )
    assert not rc and "AV17: DONE" in log and "LogPython: Error:" not in log
