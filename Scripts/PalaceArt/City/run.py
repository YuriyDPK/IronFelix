"""Single writer/reader at a time. Reuse the primary Editor module and project only."""

import os, sys, subprocess as sp, time, shutil, re, json
from pathlib import Path

src = Path(__file__).parent.resolve()
root = src.parents[2]
assert (root / ".git").is_dir() and __debug__
ue = (
    Path(os.environ.get("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
    / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
)
main = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
mode, tag = sys.argv[1:3]
assert mode in [
    "install",
    "verify",
    "navigation",
    "query",
    "finish",
    "setup",
    "hlod",
    "surfaces",
    "inspect",
    "travel",
] and re.fullmatch("[a-zA-Z0-9_-]+", tag)
from lease import lease


def perform(rec):
    assert shutil.disk_usage(root).free > 12 * 1024**3
    if mode == "install":
        ground = src / "ground.py"
        plan = root / "Docs/Historical/FullCity/Streets.json"
        if (
            not plan.is_file()
            or ground.stat().st_mtime > plan.stat().st_mtime
            or not (root / "Saved/FullCity/Fbx/layout.json").exists()
        ):
            with (root / "Saved/FullCity/ground.log").open("a") as f:
                sp.run(
                    [
                        "/Applications/Blender.app/Contents/MacOS/Blender",
                        "-b",
                        "--factory-startup",
                        "--threads",
                        "4",
                        "--python-exit-code",
                        "1",
                        "--python",
                        str(ground),
                    ],
                    stdout=f,
                    stderr=sp.STDOUT,
                    check=True,
                )
            sp.run([sys.executable, "-B", str(src / "clearance.py")], check=True)
    log = root / "Saved/FullCity" / tag
    log.mkdir()
    args = [str(ue), str(root / "IronFelix.uproject")]
    if mode in ("setup", "hlod"):
        args[0] = str(ue.parents[3] / "UnrealEditor-Cmd")
        args += [
            main,
            "-run=WorldPartitionBuilderCommandlet",
            "-Builder=WorldPartitionHLODsBuilder",
            "-AllowCommandletRendering",
            "-SCCProvider=None",
        ]
        args += (
            ["-SetupHLODs"]
            if mode == "setup"
            else ["-BuildHLODs", "-BuilderIdx=0", "-BuildManifest=" + sys.argv[3]]
        )
    elif mode in ("navigation", "query", "finish"):
        # Recast consumes collision from source actors only. Keep the rendering
        # project, cooked meshes, device profile and runtime CVar values untouched.
        args += [
            main,
            "-ExecutePythonScript="
            + str(src / ("finish.py" if mode == "finish" else "navigation.py")),
            "-ini:Engine:[ConsoleVariables]:wp.Editor.HLOD.AllowShowingHLODsInEditor=0,[ConsoleVariables]:r.MeshCardRepresentation=0",
            "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
        ]
    elif mode == "travel":
        # Match the interactive arrival profile. Editor defaults synchronously
        # wait on distant meshes when a route crosses the whole city.
        from runpy import run_path

        profile = run_path(str(src.parent / "Districts/city_views.py"))
        args += [
            main,
            "-game",
            "-windowed",
            "-ResX=1280",
            "-ResY=720",
            "-DeviceProfile=IronFelix_M4_Development",
            profile["stream"],
            "-NoStartupMovies",
            "-NoLoadingScreen",
            # PetrogradTravel requires the map widget to perform transfers.
            "-ExecCmds=" + profile["active"] + ",Automation RunTests IronFelix.Locomotion.PetrogradTravel; Quit",
            "-TestExit=Automation Test Queue Empty",
            "-ReportExportPath=" + str(log / "Travel"),
        ]
    else:
        args += [
            "/Game/Maps/IronFelix_Menu",
            "-ExecutePythonScript=" + str(src / "install.py"),
        ]
    args += [
        "-EnablePlugins=PythonScriptPlugin",
        "-RenderOffScreen",
        "-NoSound",
        "-unattended",
        "-nop4",
        "-nosplash",
        "-ForceLogFlush",
        "-abslog=" + str(log / "ue.log"),
        "-GameUserSettingsIni=" + str(log / "settings.ini"),
        "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
    ]
    token = rec["token"]
    with (log / "console.log").open("w") as f:
        proc = sp.run(
            args,
            cwd=root,
            env=dict(os.environ, CITY_TAG=tag, CITY_MODE=mode, VI17_TOKEN=token),
            stdout=f,
            stderr=sp.STDOUT,
        )
    text = (log / "ue.log").read_text(errors="replace")
    ready = {
        "navigation": "CITY_NAV_SAVED",
        "query": "CITY_NAV_QUERY_OK",
        "hlod": "Success - 0 error",
        "travel": "Automation Test Queue Empty",
    }.get(mode, "CITY_OK " + mode)
    if mode == "travel":
        results = json.loads(
            (log / "Travel/index.json").read_text(encoding="utf-8-sig")
        )
        assert len(results["tests"]) == 7 and all(
            t["state"] == "Success" for t in results["tests"]
        ), results.get("failed")
    print(mode, proc.returncode, round(time.time() - rec["start"], 2), ready in text)
    if proc.returncode or (ready not in text and mode not in ("setup", "hlod")):
        sys.exit(1)


with lease(mode) as rec:
    perform(rec)
    if mode == "travel" and sys.argv[3:4] == ["--captures"]:
        # Avoid switching the shared DDC between projects during measurement.
        # Each subprocess still verifies the parent lease and the real game module.
        assert len(sys.argv) == 6
        for script, key in zip(("profile", "walk"), sys.argv[4:]):
            assert re.fullmatch("[a-zA-Z0-9_-]+", key)
            sp.run(
                [sys.executable, "-B", str(src / (script + ".py")), key],
                check=True,
                cwd=root,
                env=dict(os.environ, CITY_OWNER=rec["token"]),
            )
