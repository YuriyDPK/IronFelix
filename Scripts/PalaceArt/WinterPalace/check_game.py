"""Main checkout only. One -game launch, 3 fixed views, one CSV and three screenshots.

Usage: python3 -B Scripts/PalaceArt/WinterPalace/check_game.py <new-run-name>
Pass --wait-idle 600 to wait up to ten minutes for concurrent Mac renders.
Re-read an existing completed capture by passing --report-only after the run name.
"""

import argparse
import csv
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import time

ROOT = Path(__file__).resolve().parents[3]
PILOT = ROOT / "Saved/WinterPalace"
PROFILE = "IronFelix_M4_Development"
MAP = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
STRIDE = 700
FIRST_SHOT = 350
SAMPLE = 360
FRAMES = STRIDE * 3 + 90


def cameras(layout):
    # Wall Y points away from the southern facade. The quay edge is at Y=-212 m.
    a = math.radians(layout["yaw"])
    cx, cy, _ = layout["center"]

    def southward(x, y, pitch):
        px = cx + 100 * (x * math.cos(a) - y * math.sin(a))
        py = cy + 100 * (x * math.sin(a) + y * math.cos(a))
        return f"{round(px)} {round(py)} 146 {pitch} {layout['yaw'] + 90:.2f} 0"

    return {
        "South": "32537 -3463 146 12 -36.08 0",
        "North": southward(-1.2, -204, 14),
        "Court": southward(-0.5, -63, 13),
    }


def commands(views):
    for i, pose in enumerate(views.values()):
        yield f"{i * STRIDE + 115}:BugItGo {pose}"
        yield f"{i * STRIDE + FIRST_SHOT}:shot"


def settings(out):
    # Only the run-specific copy can be modified by the game. Keep landscape and
    # other settings identical to the accepted portico capture when available.
    source = PILOT / "Final/GameUserSettings.ini"
    if not source.is_file():
        source = ROOT / "Saved/Config/MacEditor/GameUserSettings.ini"
    profile = (ROOT / "Config/DefaultDeviceProfiles.ini").read_text()
    block = profile.split(f"[{PROFILE} DeviceProfile]", 1)[1].split("\n[", 1)[0]
    levels = dict(re.findall(r"^\+CVars=(sg\.\w+)=(\d+)$", block, re.M))
    if len(levels) != 11 or levels.get("sg.ResolutionQuality") != "75":
        raise RuntimeError("Review M4 device profile before comparing against pilot")
    head, sep, body = source.read_text().partition("[ScalabilityGroups]")
    if not sep:
        raise ValueError(f"No scalability section in {source}")
    group, boundary, tail = body.partition("\n[")
    for key, value in levels.items():
        group, n = re.subn(
            "^" + re.escape(key) + "=.*$", key + "=" + value, group, flags=re.M
        )
        if not n:
            group += f"\n{key}={value}\n"
    ini = out / "GameUserSettings.ini"
    ini.write_text(head + sep + group + boundary + tail)
    return ini


def process_counts():
    # Keep only application counts. Never save command lines or signal other tasks.
    commands = subprocess.check_output(
        ["ps", "-A", "-o", "pcpu=,comm="], text=True, env=dict(os.environ, LC_ALL="C")
    )
    counts = {"Blender": 0, "BusyBlender": 0, "UnrealEditor": 0}
    for row in commands.splitlines():
        cpu, path = row.strip().split(None, 1)
        name = Path(path).name
        if name == "UnrealEditor":
            counts[name] += 1
        if name == "Blender":
            counts[name] += 1
            counts["BusyBlender"] += float(cpu) >= 10.0
    return counts


def wait_idle(seconds):
    deadline = time.monotonic() + seconds
    clear_since = None
    previous = None
    while True:
        counts = process_counts()
        if counts != previous:
            print("WP17_RENDERERS", counts, flush=True)
            previous = counts
        now = time.monotonic()
        if counts["BusyBlender"] or counts["UnrealEditor"]:
            clear_since = None
        elif clear_since is None:
            clear_since = now
        elif now - clear_since >= 10:
            return
        if now >= deadline:
            raise TimeoutError("No quiet interval. Game was not started")
        time.sleep(5)


def launch(out, views, wait_seconds):
    editor = (
        Path(os.getenv("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
        / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
    )
    if not (ROOT / f"Content/{MAP.removeprefix('/Game/')}.umap").is_file():
        raise FileNotFoundError("Run only from main checkout with the installed map")
    if wait_seconds:
        wait_idle(wait_seconds)
    if (ROOT / "Saved/Architecture/Integration.lock").exists():
        raise RuntimeError("An architecture integration is in progress")
    out.mkdir(parents=True, exist_ok=False)
    log = out / "game.log"
    args = [
        str(editor),
        str(ROOT / "IronFelix.uproject"),
        MAP,
        "-game",
        "-RenderOffScreen",
        "-NoLoadingScreen",
        "-NoStartupMovies",
        "-windowed",
        "-ResX=1280",
        "-ResY=720",
        "-DeviceProfile=" + PROFILE,
        "-GameUserSettingsIni=" + str(settings(out)),
        "-abslog=" + str(log),
        "-nosplash",
        "-nop4",
        "-unattended",
        "-ForceLogFlush",
        f"-csvCaptureFrames={FRAMES}",
        "-csvExecCmds=" + ",".join(commands(views)),
    ]
    (out / "cameras.json").write_text(json.dumps(views, indent=2))
    start = time.time()
    deadline = time.monotonic() + 360
    next_sample = 0
    with (out / "console.log").open("w") as stream:
        proc = subprocess.Popen(args, stdout=stream, stderr=subprocess.STDOUT, cwd=ROOT)
        print(f"WP17_GAME_PID {proc.pid}", flush=True)
        try:
            while proc.poll() is None:
                if wait_seconds and time.time() >= next_sample:
                    sample = {
                        "elapsed": round(time.time() - start, 1),
                        **process_counts(),
                    }
                    with (out / "renderers.jsonl").open("a") as f:
                        print(json.dumps(sample), file=f)
                    next_sample = time.time() + 10
                if log.exists() and "CSV finalize time" in log.read_text(
                    errors="replace"
                ):
                    time.sleep(2)
                    break
                if time.monotonic() > deadline:
                    raise TimeoutError(f"CSV timeout. Inspect {log}")
                time.sleep(0.75)
        finally:
            # This handle is strictly the child launched above. Never find or signal by name.
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=55)
    data = log.read_text(errors="replace")
    if "CSV finalize time" not in data:
        raise RuntimeError(f"No completed capture. Inspect {log}")
    file = Path(re.search(r"Writing CSV to file : (.*?\.csv)", data)[1]).name
    shots = re.findall(
        r'Tracing Screenshot "([^"]+)" taken with size: 1280 x 720', data
    )
    if len(shots) != 3 or len(set(shots)) != 3:
        raise ValueError(f"Three 720p screenshots expected, got {shots}")
    base = Path.home() / "Library/Application Support/Epic/UnrealEngine/5.9/Saved"
    items = {"results.csv": Path("Profiling/CSV") / file}
    for view, shot in zip(views, shots):
        items[view + ".png"] = Path("Screenshots/MacEditor") / (
            Path(shot).name + ".png"
        )
    for target, item in items.items():
        source = next(
            (
                f
                for folder in (base, ROOT / "Saved")
                if (f := folder / item).is_file() and f.stat().st_mtime >= start
            ),
            None,
        )
        if not source:
            raise FileNotFoundError(item)
        shutil.copyfile(source, out / target)
    if proc.returncode:
        raise RuntimeError(f"Unexpected game exit {proc.returncode}. Inspect {log}")


def stats(rows):
    if len(rows) != SAMPLE or any("CsvExecCommand" in r["EVENTS"] for r in rows):
        raise ValueError("Invalid sample window")

    def series(key):
        values = [float(r[key]) for r in rows]
        if not all(math.isfinite(v) and v >= 0 for v in values):
            raise ValueError(key)
        return values

    ms = series("FrameTime")
    if min(ms) <= 0:
        raise ValueError("Missing frames")
    metrics = {
        key: round(statistics.mean(series(key)), 3)
        for key in (
            "FrameTime",
            "RenderThreadTime",
            "GameThreadTime",
            "GPUTime",
            "PhysicalUsedMB",
        )
    }
    if min(metrics["PhysicalUsedMB"], metrics["GPUTime"]) <= 0:
        raise ValueError("Missing Metal GPU or process memory counters")
    count = sum(v > 1000 / 60 for v in ms)
    metrics.update(
        fps=round(1000 / statistics.mean(ms), 2),
        p95_ms=round(sorted(ms)[math.ceil(0.95 * SAMPLE) - 1], 3),
        peak_MiB=round(max(series("PhysicalUsedMB")), 2),
        over_60fps_budget=count,
        over_budget_pct=round(100 * count / SAMPLE, 2),
        gpu_over_budget=sum(v > 1000 / 60 for v in series("GPUTime")),
        over33ms=sum(v > 1000 / 30 for v in ms),
    )
    for k in (
        "LevelStreaming/NumLevelsLoading",
        "TextureStreaming/PendingStreamInData",
    ):
        if k in rows[0]:
            metrics[k + "_frames"] = sum(v > 0 for v in series(k))
    return metrics


def report(out):
    views = json.loads((out / "cameras.json").read_text())
    log = (out / "game.log").read_text(errors="replace")
    if f"Selected Device Profile: [{PROFILE}]" not in log or "Apple M4" not in log:
        raise RuntimeError("Wrong profile or hardware")
    if (
        "sg.ResolutionQuality=75"
        not in (out / "GameUserSettings.ini").read_text().splitlines()
    ):
        raise RuntimeError("Resolution scale changed")
    if len(re.findall(r"Tracing Screenshot .* taken with size: 1280 x 720", log)) != 3:
        raise RuntimeError("Wrong viewport size")
    csv.field_size_limit(2**25)
    with (out / "results.csv").open() as f:
        reader = csv.DictReader(f)
        rows = [next(reader) for _ in range(FRAMES)]
    report = {}
    for i, (name, pose) in enumerate(views.items()):
        x, y, *_ = map(float, pose.split())
        start = i * STRIDE + 400
        if f"BugItGo to: X={x:.3f} Y={y:.3f}" not in log:
            raise ValueError(f"No confirmed teleport to {name}")
        for row, cmd in (
            (i * STRIDE + 114, "BugItGo " + pose),
            (i * STRIDE + FIRST_SHOT - 1, "shot"),
        ):
            if "CsvExecCommand : " + cmd not in rows[row]["EVENTS"]:
                raise ValueError(f"Unexpected command timing at row {row}")
        report[name] = dict(
            first_row=start, frames=SAMPLE, **stats(rows[start : start + SAMPLE])
        )
    summary = json.dumps(report, indent=2)
    (out / "summary.json").write_text(summary)
    print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--wait-idle", type=int, default=0, metavar="SECONDS")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", args.run):
        parser.error("Use a folder name without paths")
    folder = PILOT / "Exterior" / args.run
    if not args.report_only:
        launch(
            folder,
            cameras(json.loads((PILOT / "layout.json").read_text())),
            args.wait_idle,
        )
    report(folder)
