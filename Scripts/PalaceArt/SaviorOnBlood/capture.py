"""Launch only this checkout & demo. Use standard built-in viewpoint commands and CSV profiler."""

from pathlib import Path
import json, os, subprocess, sys, time
from layout import DEMO
from contextlib import contextmanager

root = Path(__file__).resolve().parents[3]
out = root / "Saved/SaviorOnBlood"
engine = Path(os.getenv("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
editor = engine / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
out.mkdir(parents=True, exist_ok=True)
if (out / "checks.json").exists():
    cameras = json.loads((out / "checks.json").read_text())["cameras"]
else:
    cameras = json.loads(
        (root / "Docs/Historical/SaviorOnBlood/manifest.json").read_text()
    )["checks"]["cameras"]
mode = "shots" if "bench" not in sys.argv else "bench"


def command(frame, text):
    return "defer " * frame + text


commands = [
    "DisableAllScreenMessages",
    "set DefaultPawn bHidden true",
    command(2, "Editor.AsyncTextureCompilationFinishAll"),
    command(3, "Editor.AsyncAssetCompilationFinishAll"),
]
if mode == "shots":
    commands.append(command(95, "ListTextures"))
    for i, (name, cam) in enumerate(cameras.items()):
        frame = 15 + 32 * i
        commands.append(command(frame, "ViewActor " + cam["object"]))
        filename = str(out / (name + ".png"))
        if " " in filename:
            filename = "'" + filename + "'"
        commands.append(command(frame + 29, "Shot filename=" + filename + " -nosuffix"))
    if "all" in sys.argv:
        commands.append(command(180, "ViewActor " + cameras["South"]["object"]))
        commands.append(command(298, "CsvProfile Frames=360"))
    else:
        commands.append(command(194, "quit"))
else:
    commands.append(command(4, "ViewActor " + cameras["South"]["object"]))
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
    "-ModelContextProtocolPort=18728",
    "-DeviceProfile=IronFelix_M4_Development",
    "-GameUserSettingsIni=" + str(out / "GameUserSettings.ini"),
    "-abslog=" + str(out / (mode + ".log")),
    "-ExecCmds=" + ",".join(commands),
]
if mode == "bench" or "all" in sys.argv:
    args += ["-ExitAfterCsvProfiling"]


@contextmanager
def session():
    if "--wait-idle" not in sys.argv:
        yield
        return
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
            if reservation.exists() and time.monotonic() - last < 10:
                time.sleep(0.5)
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
            dict(pid=os.getpid(), start=time.time(), task="profile", owner="SB17")
        )
        stream.write(tag)
        stream.flush()
        try:
            yield
        finally:
            if reservation.exists() and reservation.read_text() == tag:
                reservation.unlink()


with session(), (out / (mode + ".stdout")).open("wb") as log:
    status = subprocess.run(args, cwd=root, stdout=log, stderr=subprocess.STDOUT)
    status.check_returncode()
