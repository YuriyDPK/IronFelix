"""Warm only distance-field misses seen on actual game routes. Never save a package."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

here = Path(__file__).resolve().parent
repo = here.parents[2]
saved = repo / "Saved/Trio"


def targets(runs):
    names, paths = set(), {}
    for run in runs:
        assert re.fullmatch(r"[a-zA-Z0-9]+", run)
        text = (saved / run / "game.log").read_text(errors="replace")
        names.update(
            re.findall(r"Finished distance field build .*?triangles, (SM_\w+)", text)
        )
        for path in re.findall(r"/Game/Environment/(?:[\w]+/)+SM_\w+", text):
            paths.setdefault(path.split("/")[-1], set()).add(path)
    chosen = []
    for name in sorted(names):
        candidates = paths.get(name, set())
        if len(candidates) != 1:
            print("Skip missing or ambiguous package", name)
            continue
        (path,) = candidates
        if (repo / "Content" / (path[6:] + ".uasset")).is_file():
            chosen.append(path)
    return chosen


def prepare(tag, *runs):
    sys.path.insert(0, str(here.parent / "City"))
    from lease import lease

    assert re.fullmatch(r"[a-zA-Z0-9]+", tag)
    paths = targets(runs)
    if not paths:
        print("No matching distance field jobs")
        return
    assert len(paths) <= 64, "Select a smaller set of source logs"
    out = saved / tag
    editor = Path(os.getenv("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9")) / (
        "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
    )
    out.mkdir(exist_ok=False)
    (out / "meshes.json").write_text(json.dumps(paths, indent=2))
    log = out / "game.log"
    with lease("Trio/warm_fields"):
        assert shutil.disk_usage(repo).free > 14 * 1024**3
        start = time.monotonic()
        with (out / "console.log").open("w") as console:
            rc = subprocess.call(
                [
                    str(editor),
                    str(repo / "IronFelix.uproject"),
                    "/Engine/Maps/Entry",
                    "-EnablePlugins=PythonScriptPlugin",
                    "-ExecutePythonScript=" + str(here / "warm_fields.py"),
                    "-NoStartupMovies",
                    "-nosound",
                    "-unattended",
                    "-RenderOffScreen",
                    "-nop4",
                    "-nosplash",
                    "-ForceLogFlush",
                    "-abslog=" + str(log),
                    "-GameUserSettingsIni=" + str(out / "Settings.ini"),
                    "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
                ],
                cwd=repo,
                env=dict(os.environ, IRONFELIX_FIELD_BATCH=tag),
                stdout=console,
                stderr=subprocess.STDOUT,
            )
        text = log.read_text(errors="replace")
        print(
            tag,
            len(paths),
            "packages in",
            round(time.monotonic() - start, 1),
            "s,",
            text.count("Finished distance field build"),
            "logged field builds",
        )
        assert rc == 0 and f"CITY_CACHE_DONE {len(paths)}" in text
        assert "LogPython: Error:" not in text and "LogSavePackage: Moving" not in text


def warm(tag):
    import unreal as ue

    paths = json.loads((saved / tag / "meshes.json").read_text())
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world and world.get_name() == "Entry"
    for i in range(0, len(paths), 8):
        batch = [ue.load_asset(path) for path in paths[i : i + 8]]
        assert all(isinstance(mesh, ue.StaticMesh) for mesh in batch)
        # Keep strong refs through field finalization so a GC cannot cancel the work.
        ue.SystemLibrary.execute_console_command(
            world, "Editor.AsyncAssetCompilationFinishAll"
        )
        print("CITY_CACHE_BATCH", i + len(batch))
    print("CITY_CACHE_DONE", len(paths))


if "IRONFELIX_FIELD_BATCH" in os.environ:
    warm(os.environ["IRONFELIX_FIELD_BATCH"])
elif __name__ == "__main__":
    prepare(*sys.argv[1:])
