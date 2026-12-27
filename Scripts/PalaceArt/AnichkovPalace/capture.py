"""Launch only this checkout & demo. Use standard built-in viewpoint commands and CSV profiler."""

from pathlib import Path
import json, os, subprocess, sys, time
from layout import DEMO
from reservation import session

root = Path(__file__).resolve().parents[3]
out = root / "Saved/AnichkovPalace"
engine = Path(os.getenv("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
editor = engine / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
out.mkdir(parents=True, exist_ok=True)
if (out / "checks.json").exists():
    cameras = json.loads((out / "checks.json").read_text())["cameras"]
else:
    cameras = json.loads(
        (root / "Docs/Historical/AnichkovPalace/manifest.json").read_text()
    )["checks"]["cameras"]
mode = "shots" if "bench" not in sys.argv else "bench"


def command(frame, text):
    return "defer " * frame + text


targets = []


def shot(name, frame):
    target = out / (name + ".png")
    targets.append(target)
    filename = str(target)
    if " " in filename:
        filename = "'" + filename + "'"
    commands.append(command(frame, "Shot filename=" + filename + " -nosuffix"))


commands = [
    "DisableAllScreenMessages",
    "set DefaultPawn bHidden true",
    command(2, "Editor.AsyncTextureCompilationFinishAll"),
    command(3, "Editor.AsyncAssetCompilationFinishAll"),
]
if mode == "shots":
    commands.append(command(95, "ListTextures"))
    for i, (name, cam) in enumerate(cameras.items()):
        frame = 10 + 17 * i
        commands.append(command(frame, "ViewActor " + cam["object"]))
        shot(name, frame + 14)
    # Diagnostic pair in the isolated process. Restore automatic LOD before warmup.
    assert list(cameras)[-1] == "Far"
    for index, detail in enumerate((0, 2)):
        frame = 129 + index * 17
        commands.append(command(frame, "r.ForceLOD " + str(detail)))
        shot("FarLOD" + str(detail), frame + 14)
    commands.append(command(163, "r.ForceLOD -1"))
    if "all" in sys.argv:
        commands.append(command(168, "ViewActor " + cameras["Nevsky"]["object"]))
        commands.append(command(286, "CsvProfile Frames=360"))
    else:
        commands.append(command(176, "quit"))
else:
    commands.append(command(4, "ViewActor " + cameras["Nevsky"]["object"]))
    commands.append(command(380, "CsvProfile Frames=360"))
args = [
    str(editor),
    str(root / "IronFelix.uproject"),
    DEMO + "?game=/Script/Engine.GameModeBase",
    "-game",
    "-windowed",
    "-ResX=1600",
    "-ResY=900",
    "-ForceRes",
    "-RenderOffScreen",
    "-unattended",
    "-nosound",
    "-nop4",
    "-nosplash",
    "-culture=en",
    "-ModelContextProtocolPort=18762",
    "-DeviceProfile=IronFelix_M4_Development",
    "-GameUserSettingsIni=" + str(out / "GameUserSettings.ini"),
    "-abslog=" + str(out / (mode + ".log")),
    "-ExecCmds=" + ",".join(commands),
]
if mode == "bench" or "all" in sys.argv:
    args += ["-ExitAfterCsvProfiling"]


def capture_reserved(lock):
    record = json.loads(lock.read_text())
    assert record["owner"] == "AP17" and record["pid"] == os.getpid()
    assert sum(len(str(x).encode()) + 3 for x in args) < 16000, "UE command line limit"
    started = time.time()
    with (out / (mode + ".stdout")).open("wb") as log:
        status = subprocess.run(args, cwd=root, stdout=log, stderr=subprocess.STDOUT)
    if status.returncode:
        raise RuntimeError(f"AP17 {mode} exited with {status.returncode}. See {out}")
    for target in targets:
        assert (
            target.is_file()
            and target.stat().st_mtime >= started
            and target.stat().st_size > 1024
        ), target
    if mode == "bench" or "all" in sys.argv:
        csv = max(
            (root / "Saved/Profiling/CSV").glob("Profile*.csv"),
            key=lambda p: p.stat().st_mtime,
        )
        assert csv.stat().st_mtime >= started
        (out / "capture.json").write_text(
            json.dumps(
                dict(
                    profile=csv.name,
                    shots=[p.name for p in targets],
                    duration_sec=round(time.time() - started, 3),
                )
            )
        )


if __name__ == "__main__":
    with session() as lock:
        capture_reserved(lock)
