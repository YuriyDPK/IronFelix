"""Preflight the handoff or import NG17 assets and its isolated level as coordinator."""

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
out = src.parents[2] / "Saved/NevskyGates"


def check_file(folder, name, expected):
    path = (folder / name).resolve(strict=True)
    if (
        not path.is_relative_to(folder)
        or hashlib.sha256(path.read_bytes()).hexdigest() != expected
    ):
        raise ValueError(f"NG17 dependency changed {path}")


def check(project):
    if (
        not (project / "IronFelix.uproject").is_file()
        or not (project / ".git").is_dir()
    ):
        raise ValueError("Expected the coordinator's main IronFelix checkout")
    d = json.loads((out / "NG17.json").read_text())
    if d["id"] != "NG17" or d["validation"]["errors"] or not d["level_cached"]:
        raise ValueError("A verified handoff is required")
    geo = Path(
        os.environ.get(
            "NG17_GEOGRAPHY",
            "/private/tmp/ironfelix-city-infrastructure/Docs/CityInfrastructure/Geography.json",
        )
    ).resolve(strict=True)
    check_file(geo.parent, geo.name, d["seams"]["sha256"])
    if d["frame"]["CI17_sha256"] != d["seams"]["sha256"] or set(d["replace_by_id"]) != {
        "01",
        "02",
        "PGuard",
    }:
        raise ValueError("Check CI17 and replacement IDs")
    check_file(out, "layout.json", d["layout_sha256"])
    check_file(out, "NevskyGates1917.blend", d["blender_sha256"])
    check_file(out, "plates.json", d["plates_sha256"])
    check_file(src.parents[2], d["reference"], d["reference_sha256"])
    # The worktree has the packages under Stage, a detached ZIP has Content at its root.
    package_root = out / "Stage" if (out / "Stage/Content").is_dir() else src.parents[2]
    for name, record in d["packages"].items():
        if not name.startswith("Content/Environment/PalaceArt/NevskyGates/"):
            raise ValueError(f"Unexpected package {name}")
        check_file(package_root, name, record["sha256"])
    for name, h in d["review_sha256"].items():
        check_file(out, name, h)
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
        ("movement.json", "character"),
        ("metal.json", "metal"),
        ("game.json", "game"),
        ("color.json", "color"),
    ]:
        if json.loads((out / name).read_text()) != d[key]:
            raise ValueError(f"Inconsistent review data in {name}")
    from wp_policy import groups, resident

    if (
        d["legacy_trim"]["source_sha256"]
        != d["project_sha256"]["Saved/Art/Fbx/layout.json"]
    ):
        raise ValueError("Check old PA17 trim")

    if sum(map(resident, groups(d))) != d["guard_resident_actors"]:
        raise ValueError("Check NG17 cell boundaries")
    for row in d["seams"]["before"].values():
        for k in ("actor", "proxy"):
            check_file(project, row[k]["package"], row[k]["sha256"])
    for key, legacy in d["replace_by_id"].items():
        path = legacy["path"]
        if (
            key not in {"01", "02", "PGuard"}
            or not path.startswith("/Game/Environment/Nevsky/Meshes/")
            or legacy["hash"][:12] not in path
            or not (project / "Content" / (path[6:] + ".uasset")).is_file()
        ):
            raise ValueError(f"Missing or unexpected legacy source {key}")
    print(
        "NG17_PREFLIGHT",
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
            "NG17_EDITOR",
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
                    owner="NG17",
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
            print("NG17_LOG", log, flush=True)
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
                        NG17_PROJECT=str(project),
                        NG17_INTEGRATOR_TOKEN=token,
                    ),
                )
            receipt = json.loads(result.read_text())
            if before == result.stat().st_mtime_ns or any(
                receipt[k] != d[k]
                for k in ("level", "UE_clear", "actors", "layout_sha256")
            ):
                raise RuntimeError(f"Review level verification failed. See {log}")
            print("NG17_IMPORTED", receipt["level"])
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
