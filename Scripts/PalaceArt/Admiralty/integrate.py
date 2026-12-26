"""Launch from the coordinator's checkout. Default operation is a read-only audit."""

import argparse
import os
from pathlib import Path
import json
import subprocess
import time
from handoff import src, out, audit, require


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode",
        nargs="?",
        choices=("check", "import", "place", "restore"),
        default="check",
    )
    parser.add_argument("--project", type=Path)
    parser.add_argument(
        "--editor",
        type=Path,
        default=Path(
            "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
        ),
    )
    args = parser.parse_args()
    project = (args.project or Path.cwd()).resolve()
    data, summary = audit(project if args.mode != "check" or args.project else None)
    print("AD17_HANDOFF", summary, flush=True)
    if args.mode == "check":
        return
    require((project / ".git").is_dir(), "Coordinator main checkout required")
    target = project / "IronFelix.uproject"
    require(json.loads(target.read_text())["EngineAssociation"] == "5.9", target)
    require(
        (project / "Content/Maps/Petrograd/Main/Petrograd_Blockout.umap").is_file(),
        "Use the actual main checkout",
    )
    require(
        (project / "Scripts/PalaceArt/materials.py").is_file(), "PalaceArt required"
    )
    require(args.editor.is_file(), args.editor)
    folder = project / "Saved/Architecture"
    folder.mkdir(exist_ok=True, parents=True)
    lock = folder / "Integration.lock"
    owner = json.dumps(
        dict(owner="AD17", pid=os.getpid(), start=time.time(), mode=args.mode)
    )
    try:
        f = lock.open("x")
    except FileExistsError:
        raise RuntimeError(f"Architecture session occupied: {lock}") from None
    with f:
        f.write(owner)
    try:
        processes = subprocess.check_output(["ps", "-ax", "-o", "command="], text=True)
        require(
            not any(
                "UnrealEditor" in line and "IronFelix.uproject" in line
                for line in processes.splitlines()
            ),
            "Active project session",
        )
        mode = args.mode
        logfile = out / f"Editor-{mode}.log"
        command = [
            str(args.editor),
            str(target),
            "/Game/Maps/IronFelix_Menu",
            f"-ExecutePythonScript={src / 'install.py'}",
            "-FullStdOutLogOutput",
            "-FORCELOGFLUSH",
            "-RenderOffScreen",
            f"-GameUserSettingsIni={out / 'EditorSettings.ini'}",
            "-EnablePlugins=PythonScriptPlugin",
            "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
            "-unattended",
            "-NoSound",
            "-nop4",
            "-nosplash",
            f"-abslog={logfile}",
        ]
        with (out / f"Editor-{mode}.out").open("w") as stream:
            subprocess.run(
                command,
                env=dict(os.environ, AD17_OWNER=owner, AD17_MAIN=str(project)),
                stdout=stream,
                stderr=subprocess.STDOUT,
                check=True,
            )
        require(
            f"AD17_EDITOR_OK {mode} {os.getpid()}"
            in logfile.read_text(errors="replace"),
            logfile,
        )
    finally:
        if lock.is_file() and lock.read_text() == owner:
            lock.unlink()


if __name__ == "__main__":
    main()
