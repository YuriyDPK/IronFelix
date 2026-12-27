"""Preflight the handoff or import SD17 assets and its isolated level as coordinator."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import time

src = Path(__file__).resolve().parent
out = src.parents[2] / "Saved/AdmiraltyDistrict"


def check_file(folder, name, expected):
    path = (folder / name).resolve(strict=True)
    if (
        not path.is_relative_to(folder)
        or hashlib.sha256(path.read_bytes()).hexdigest() != expected
    ):
        raise ValueError(f"SD17 dependency changed {path}")


def check(project):
    if (
        not (project / "IronFelix.uproject").is_file()
        or not (project / ".git").is_dir()
    ):
        raise ValueError("Expected the coordinator's main IronFelix checkout")
    d = json.loads((out / "SD17.json").read_text())
    if d["id"] != "SD17" or d["validation"]["errors"] or not d["level_cached"]:
        raise ValueError("A verified handoff is required")
    check_file(out, "layout.json", d["layout_sha256"])
    for name, h in d["source_sha256"].items():
        check_file(src, name, h)
    for name, h in d["project_sha256"].items():
        check_file(project, name, h)
    for name, h in d["parent_sha256"].items():
        check_file(project / "Content", name, h)
    for model in d["models"].values():
        check_file(out, model["fbx"], model["sha256"])
    for name, key in [
        ("parents.json", "parent_sha256"),
        ("seams.json", "seams"),
        ("checks.json", "validation"),
    ]:
        if json.loads((out / name).read_text()) != d[key]:
            raise ValueError(f"Inconsistent review data in {name}")
    for key, legacy in d["replace_by_id"].items():
        path = legacy["path"]
        if (
            key in ("PAdmiralty", "I01")
            or not path.startswith("/Game/Environment/Nevsky/Meshes/")
            or legacy["hash"][:12] not in path
            or not (project / "Content" / (path[6:] + ".uasset")).is_file()
        ):
            raise ValueError(f"Missing or unexpected legacy source {key}")
    print(
        "SD17_PREFLIGHT",
        d["level"],
        len(d["models"]),
        len(d["parent_sha256"]),
        len(d["replace_by_id"]),
        flush=True,
    )
    return d


def import_review(project):
    root = project / "Saved/Architecture"
    root.mkdir(exist_ok=True, parents=True)
    lock = root / "Integration.lock"
    editor = Path(
        os.getenv(
            "SD17_EDITOR",
            "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor-Cmd",
        )
    )
    if shutil.disk_usage(project).free < 7 * 1024**3:
        raise RuntimeError("Insufficient space for the UE import")
    token = secrets.token_hex(16)
    with lock.open("x") as stream:
        ino = os.fstat(stream.fileno()).st_ino
        try:
            json.dump(
                dict(
                    owner="SD17",
                    mode="isolated",
                    pid=os.getpid(),
                    start=time.time(),
                    token=token,
                ),
                stream,
            )
            stream.flush()
            if (
                subprocess.run(
                    ["pgrep", "-x", "UnrealEditor|UnrealEditor-Cmd"],
                    stdout=subprocess.DEVNULL,
                ).returncode
                != 1
            ):
                raise RuntimeError("Editor busy or process inventory unavailable")
            d = check(project)
            log = out / f"import-{time.time_ns()}.log"
            print("SD17_LOG", log, flush=True)
            result = out / "coordinator.json"
            before = result.stat().st_mtime_ns if result.exists() else None
            with log.open("x") as output:
                subprocess.run(
                    [
                        str(editor),
                        str(project / "IronFelix.uproject"),
                        "-run=pythonscript",
                        f'-script="{src / "install.py"}"',
                        "-NullRHI",
                        "-unattended",
                        "-NoSound",
                        "-nop4",
                        "-NoLiveCoding",
                        "-NoAutoSave",
                        "-NoSplash",
                        "-stdout",
                        "-FullStdOutLogOutput",
                        "-corelimit=4",
                    ],
                    cwd=project,
                    check=True,
                    stdout=output,
                    stderr=subprocess.STDOUT,
                    env=dict(
                        os.environ,
                        SD17_PROJECT=str(project),
                        SD17_INTEGRATOR_TOKEN=token,
                    ),
                )
            receipt = json.loads(result.read_text())
            if before == result.stat().st_mtime_ns or any(
                receipt[k] != d[k]
                for k in ("level", "UE_clear", "actors", "layout_sha256")
            ):
                raise RuntimeError(f"Review level verification failed. See {log}")
            print("SD17_IMPORTED", receipt["level"])
        finally:
            if lock.exists() and lock.stat().st_ino == ino:
                lock.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "import-review"])
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Do not disable assertions")
    (check if args.action == "check" else import_review)(args.project.resolve())
