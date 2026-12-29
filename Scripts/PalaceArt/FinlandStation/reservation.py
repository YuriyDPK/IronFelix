"""Atomic coordination of UE sessions on the shared M4."""

from pathlib import Path
import json, os, subprocess, sys, time
from layout import DEMO
from contextlib import contextmanager

root = Path(__file__).resolve().parents[3]
out = root / "Saved/FinlandStation"
engine = Path(os.getenv("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
editor = engine / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
out.mkdir(parents=True, exist_ok=True)


@contextmanager
def session():
    if "--wait-idle" not in sys.argv:
        sys.argv.extend(["--wait-idle", "900"])
    shared = Path(
        subprocess.check_output(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=root,
            text=True,
        ).strip()
    ).parent
    reservation = shared / "Saved/Architecture/Integration.lock"
    reservation.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + float(sys.argv[sys.argv.index("--wait-idle") + 1])
    with (out / "occupancy.log").open("a") as status:
        last = 0
        while True:
            if time.monotonic() >= deadline:
                raise TimeoutError("No free Metal session")
            if time.monotonic() - last < (10 if reservation.exists() else 1):
                time.sleep(0.15 if reservation.exists() else 0.5)
                continue
            procs = subprocess.check_output(
                ["ps", "ax", "-o", "comm="], text=True
            ).splitlines()
            ue, blender = (
                sum(Path(p.strip()).name == key for p in procs)
                for key in ["UnrealEditor", "Blender"]
            )
            ue += sum(Path(p.strip()).name == "UnrealEditor-Cmd" for p in procs)
            last = time.monotonic()
            print(
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "UE",
                ue,
                "Blender",
                blender,
                "Reserved",
                int(reservation.exists()),
                file=status,
                flush=True,
            )
            if ue + blender == 0:
                try:
                    stream = reservation.open("x")
                except FileExistsError:
                    continue
                break
            time.sleep(0.5)
    with stream:
        tag = json.dumps(
            dict(pid=os.getpid(), start=time.time(), task="FS17", owner="FS17")
        )
        stream.write(tag)
        stream.flush()
        try:
            yield reservation
        finally:
            if reservation.exists() and reservation.read_text() == tag:
                reservation.unlink()
