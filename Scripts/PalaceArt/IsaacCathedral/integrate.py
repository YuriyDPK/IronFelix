"""Run from the coordinator's checkout. The default action validates files offline."""

import argparse
import os
import json
import time
import subprocess
import hashlib
import shutil
import secrets
from pathlib import Path
from finishes import FINISH

src = Path(__file__).resolve().parent
out = src.parents[2] / "Saved/IsaacCathedral"


def verify(project):
    data = json.loads((out / "layout.json").read_text())
    assert (
        data["legacy"]
        == json.loads((project / "Saved/Isaac/Build/imported.json").read_text())["I01"]
    )
    assert data["finishes"] == FINISH
    checks = json.loads((out / "verified.json").read_text())
    assert (
        checks["layout_sha256"]
        == hashlib.sha256((out / "layout.json").read_bytes()).hexdigest()
    )
    assert (
        checks["fbx"] == len(data["models"])
        and checks["approaches"] == 3
        and checks["dimensions_ok"]
    )
    assert checks["fbx_hashes"] == {k: m["sha256"] for k, m in data["models"].items()}
    assert data["inputs"] == {
        name: hashlib.sha256(
            next(
                p
                for p in (
                    src / name,
                    project / "Scripts/Petrograd/Nevsky" / name,
                    project / "Scripts/PalaceArt" / name,
                    project / "Scripts/Petrograd/Nevsky/expansion" / name,
                    project / "Saved/Art" / name,
                )
                if p.is_file()
            ).read_bytes()
        ).hexdigest()
        for name in data["inputs"]
    }
    for name, h in data["texture_inputs"].items():
        assert (
            hashlib.sha256(
                (project / "Saved/Art/Tiles" / name).read_bytes()
            ).hexdigest()
            == h
        ), name
    for m in data["models"].values():
        path = out / m["file"]
        assert (
            path.resolve().is_relative_to(out)
            and hashlib.sha256(path.read_bytes()).hexdigest() == m["sha256"]
        )
    print("IC17_VERIFIED", len(data["models"]), checks["ucx"])


def run(project, mode):
    if not __debug__:
        raise RuntimeError("Run without -O")
    verify(project)
    if mode == "verify":
        return
    assert (project / ".git").is_dir() and (
        project / "Content/Maps/Petrograd/Main/Petrograd_Blockout.umap"
    ).is_file()
    assert (
        subprocess.run(
            ["pgrep", "-x", "UnrealEditor"], stdout=subprocess.DEVNULL
        ).returncode
        == 1
    ), "Editor active or process list unavailable"
    assert shutil.disk_usage(project).free > 6 * 1024**3
    engine = Path(os.environ.get("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
    editor = engine / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
    lock = project / "Saved/Architecture/Integration.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    token = secrets.token_hex(16)
    with lock.open("x") as f:
        ident = os.fstat(f.fileno()).st_ino
        try:
            json.dump(
                dict(owner="IC17", pid=os.getpid(), start=time.time(), token=token), f
            )
            f.flush()
            log = out / (mode + ".log")
            args = [
                str(editor),
                str(project / "IronFelix.uproject"),
                "/Game/Maps/IronFelix_Menu",
                "-ExecutePythonScript=" + str(src / "install.py"),
                "-EnablePlugins=PythonScriptPlugin",
                "-GameUserSettingsIni=" + str(out / "IC17Settings.ini"),
                "-RenderOffScreen",
                "-NoSound",
                "-nop4",
                "-unattended",
                "-nosplash",
                "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
                "-FullStdOutLogOutput",
                "-FORCELOGFLUSH",
                "-abslog=" + str(log),
            ]
            with (out / (mode + ".out")).open("w") as stream:
                subprocess.run(
                    args,
                    cwd=project,
                    env=dict(os.environ, IC17_TOKEN=token, IC17_MODE=mode),
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            result = log.read_text(errors="replace")
            assert "IC17_OK " + mode in result and "Log file closed" in result, log
            if mode == "place":
                assert "IC17_STEPS_OK" in result
        finally:
            if lock.exists() and lock.stat().st_ino == ident:
                lock.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        nargs="?",
        choices=("verify", "check", "import", "place", "restore"),
        default="verify",
    )
    parser.add_argument("--project", type=Path, default=Path.cwd())
    args = parser.parse_args()
    run(args.project.resolve(), args.mode)
