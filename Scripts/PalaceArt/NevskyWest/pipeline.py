"""Reproducible, incremental NW17 build. All outputs live under Saved/NevskyWest."""

import fcntl, sys, time, json, hashlib, subprocess, shutil, os, argparse
from pathlib import Path

src = Path(__file__).resolve().parent
repo = src.parents[2]
pilot = Path(os.environ["NW17_PROJECT"]).resolve()
nev = repo / "Scripts/Petrograd/Nevsky"
out = repo / "Saved/NevskyWest"
blender = os.getenv("NW17_BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def valid():
    if (
        not (out / "layout.json").is_file()
        or not (out / "NevskyWest1917.blend").is_file()
    ):
        return False
    d = json.loads((out / "layout.json").read_text())
    for f, h in d["inputs"].items():
        if not any(
            (p / f).is_file() and sha(p / f) == h
            for p in (
                src,
                nev,
                Path("/System/Library/Fonts/Supplemental"),
                src.parent / "StroganovPalace",
                src.parent / "NevskyGates",
                src.parent / "GeneralStaff",
                pilot / "Scripts/PalaceArt",
                pilot / "Saved/Art",
            )
        ):
            return False
    for f, h in d["pilots"].items():
        if sha(pilot / "Saved" / f / "imported.json") != h:
            return False
    for f, h in d["texture_inputs"].items():
        if sha(pilot / "Saved/Art/Tiles" / f) != h:
            return False
    return all(
        (out / m["file"]).is_file() and sha(out / m["file"]) == m["sha256"]
        for m in d["models"].values()
    )


def execute(name, command):
    start = time.monotonic()
    log = out / (name + ".log")
    with log.open("w") as stream:
        p = subprocess.run(command, cwd=repo, stdout=stream, stderr=subprocess.STDOUT)
    print(
        "NW17", name, p.returncode, round(time.monotonic() - start, 3), log, flush=True
    )
    p.check_returncode()


def main(args):
    if (
        not __debug__
        or not (pilot / "IronFelix.uproject").is_file()
        or pilot == repo
        or shutil.disk_usage(out).free < 7 * 1024**3
    ):
        raise RuntimeError("Check project, assertions, disk and worktree")
    py = [sys.executable, "-B"]
    b = [
        blender,
        "-b",
        "--factory-startup",
        # Fixed topology order for Blender BMesh and reproducible FBX cache keys.
        "-t",
        "1",
        "--python-exit-code",
        "1",
        "--python",
    ]
    changed = args.rebuild or not valid()
    if changed:
        execute("build", [*b, src / "build.py"])
    else:
        print("NW17 FBX cache hit")
    report = out / "checks.json"
    d = json.loads(report.read_text()) if report.exists() else {}
    if (
        changed
        or d.get("layout_sha256") != sha(out / "layout.json")
        or d.get("errors")
        or any(
            p.stat().st_mtime_ns > report.stat().st_mtime_ns
            for p in (src / "walk.py", src / "verify.py")
        )
    ):
        execute("verify", [*b, src / "verify.py"])
    else:
        print("NW17 geometry tests cached")
    execute("seams", [*py, src / "seams.py"])
    if args.images:
        execute("render", [*py, src / "stage.py", "--plates"])
    if args.blender_only:
        return
    execute("validation", [*py, src / "stage.py", "--validate"])
    if args.capture and args.play:
        execute("media", [*py, src / "stage.py", "--media"])
    elif args.capture:
        execute("capture", [*py, src / "stage.py", "--capture"])
    elif args.play:
        execute("play", [*py, src / "stage.py", "--play"])
    if args.package:
        execute("delivery", [*py, src / "delivery.py"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("blender-only", "rebuild", "images", "capture", "play", "package"):
        parser.add_argument("--" + flag, action="store_true")
    out.mkdir(exist_ok=True, parents=True)
    with (out / "Pipeline.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        main(parser.parse_args())
