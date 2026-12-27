"""Run from the SD17 worktree. No calls to the game editor or shared map operations."""

from pathlib import Path
import fcntl
import json
import hashlib
import os
import shutil
import sys
import subprocess
import time

src = Path(__file__).resolve().parent
repo = src.parents[2]
out = repo / "Saved/AdmiraltyDistrict"
pilot = Path(os.environ["SD17_PROJECT"]).resolve()
blender = Path(
    os.getenv("SD17_BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
)
geography = Path(
    os.environ.get(
        "SD17_GEOGRAPHY",
        "/private/tmp/ironfelix-city-infrastructure/Docs/CityInfrastructure/Geography.json",
    )
)
nev = repo / "Scripts/Petrograd/Nevsky"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def hit():
    if not (out / "layout.json").is_file():
        return False
    d = json.loads((out / "layout.json").read_text())
    delivered = out / "SD17.json"
    if delivered.is_file():
        last = json.loads(delivered.read_text())
        if last["layout_sha256"] == digest(out / "layout.json"):
            for name, h in last.get("project_sha256", {}).items():
                if digest(pilot / name) != h:
                    return False
    for k, h in d["inputs"].items():
        locations = [
            src / k,
            nev / k,
            nev / "expansion" / k,
            repo / "Docs/Historical" / k,
            pilot / "Scripts/PalaceArt" / k,
        ]
        if not any(p.is_file() and digest(p) == h for p in locations):
            return False
    for f, h in d.get("pilots", {}).items():
        if digest(pilot / "Saved" / f / "imported.json") != h:
            return False
    for f, h in d["texture_inputs"].items():
        if digest(pilot / "Saved/Art/Tiles" / f) != h:
            return False
    if not (out / "AdmiraltyDistrict1917.blend").is_file():
        return False
    return all(
        (out / m["file"]).exists() and digest(out / m["file"]) == m["sha256"]
        for m in d["models"].values()
    )


def execute(args, log, **env):
    start = time.monotonic()
    with (out / (log + ".log")).open("w") as stream:
        result = subprocess.run(
            args,
            cwd=repo,
            stdout=stream,
            stderr=subprocess.STDOUT,
            env={**os.environ, **env},
        )
    print(
        "SD17", log, result.returncode, round(time.monotonic() - start, 2), flush=True
    )
    result.check_returncode()


def run():
    assert __debug__ and shutil.disk_usage(out).free > 4 * 1024**3
    assert (pilot / "IronFelix.uproject").is_file() and pilot != repo
    assert (src / "install.py").is_file()
    changed = "--rebuild" in sys.argv or not hit()
    cmd = [
        str(blender),
        "-b",
        "--factory-startup",
        "-t",
        "5",
        "--python-exit-code",
        "1",
        "--python",
    ]
    if changed:
        execute([*cmd, str(src / "build.py")], "build")
    else:
        print("SD17 cached FBX")
    checks = out / "checks.json"
    report = json.loads(checks.read_text()) if checks.exists() else {}
    if (
        changed
        or report.get("layout_sha256") != digest(out / "layout.json")
        or report.get("errors")
        or checks.stat().st_mtime_ns < (src / "verify.py").stat().st_mtime_ns
    ):
        execute([*cmd, str(src / "verify.py")], "verify")
    else:
        print("SD17 cached ray tests")
    if "--blender-only" in sys.argv:
        return
    exe = [sys.executable, "-B"]
    execute([*exe, src / "seams.py", geography], "seams")
    execute([*exe, src / "stage.py"], "import")
    if not json.loads((out / "integration.json").read_text())["level_cached"]:
        execute([*exe, src / "stage.py"], "reload")
    execute([*exe, src / "visibility.py"], "visibility")
    if "--images" in sys.argv:
        assert not (pilot / "Saved/Architecture/Integration.lock").exists()
        cmd[2] = str(out / "AdmiraltyDistrict1917.blend")
        execute(
            [*cmd, src / "render.py"],
            "comparison",
            SD17_BEFORE="1",
            SD17_SAMPLES="4",
            SD17_PLATES="Galernaya,Manege,Banks",
        )
        execute([*cmd, src / "render.py"], "plates", SD17_BEFORE="0", SD17_SAMPLES="8")
    if "--capture" in sys.argv:
        execute([*exe, src / "stage.py", "--capture"], "capture")
    if "--package" in sys.argv:
        execute([*exe, src / "delivery.py"], "delivery")


if __name__ == "__main__":
    out.mkdir(exist_ok=True, parents=True)
    with (out / "Pipeline.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run()
