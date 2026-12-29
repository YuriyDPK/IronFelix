"""One writer. Isolate geometry preparation flags from gameplay and forbid autosaves."""

from pathlib import Path
import sys, os, subprocess as sp, shutil, re, time

s = Path(__file__).resolve().parent
r = s.parents[2]
sys.path.insert(0, str(s.parent / "City"))
from lease import lease

mode, tag = sys.argv[1:3]
assert mode in (
    "build",
    "joins",
    "survey",
    "apply",
    "check",
    "audit",
    "warm",
    "nav",
) and re.fullmatch("[a-zA-Z0-9]+", tag)
root = Path(os.getenv("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9")) / "Engine"
o = r / "Saved/Districts" / tag
o.mkdir(exist_ok=False)
with lease("Districts/" + mode) as rec:
    assert shutil.disk_usage(r).free > 10 * 1024**3
    env = dict(
        os.environ,
        DISTRICTS_MODE=mode,
        DISTRICTS_TAG=tag,
        NEV_SECTOR="infill",
        NEV_ADDITION="X",
        NEV_DISTRICT_LINKS="1",
    )
    if mode == "build":
        cmd = [
            root / "Build/BatchFiles/Mac/Build.sh",
            "IronFelixEditor",
            "Mac",
            "Development",
            "-Project=" + str(r / "IronFelix.uproject"),
            "-architecture=arm64",
            "-NoHotReloadFromIDE",
            "-DisableUnity",
            "-MaxParallelActions=3",
        ]
    elif mode == "joins":
        cmd = [
            "/Applications/Blender.app/Contents/MacOS/Blender",
            "-b",
            "--factory-startup",
            "--threads",
            "3",
            "--python-exit-code",
            "1",
            "--python",
            r / "Scripts/Petrograd/Nevsky/build.py",
            "--",
            "infill",
            "extend=X",
            "district-links",
        ]
    else:
        script = s / ("navigation.py" if mode == "nav" else "scene.py")
        cmd = [
            root / "Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor",
            r / "IronFelix.uproject",
            "/Engine/Maps/Entry",
            "-ExecutePythonScript=" + str(script),
            "-EnablePlugins=PythonScriptPlugin,SmolnyDistrict",
            "-RenderOffScreen",
            "-NoStartupMovies",
            "-NoSound",
            "-unattended",
            "-nop4",
            "-nosplash",
            "-ForceLogFlush",
            "-abslog=" + str(o / "ue.log"),
            "-GameUserSettingsIni=" + str(o / "GameUserSettings.ini"),
            "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
        ]
        if mode == "nav":
            cmd.append("-nullrhi")
        if mode != "warm":
            cmd.extend(
                [
                    "-ini:Engine:[ConsoleVariables]:wp.Editor.HLOD.AllowShowingHLODsInEditor=0,[ConsoleVariables]:r.MeshCardRepresentation=0",
                    "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
                ]
            )
    with (o / "run.log").open("w") as f:
        rc = sp.call(cmd, cwd=r, env=env, stdout=f, stderr=sp.STDOUT)
    result = (o / ("ue.log" if (o / "ue.log").exists() else "run.log")).read_text(
        errors="replace"
    )
    print(mode, rc, round(time.time() - rec["start"], 2))
    if mode in ("joins", "build"):
        print(result[-900:])
    else:
        print(
            "\n".join(
                l[:288]
                for l in result.splitlines()
                if "DS17_" in l or "LogPython: Error:" in l or "Fatal error:" in l
            )[-1750:]
        )
        assert "DS17_DONE " + mode in result and "LogPython: Error:" not in result
    assert rc == 0
