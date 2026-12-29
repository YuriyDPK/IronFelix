"""Repeatable Metal captures of the ensemble. All settings are per process."""

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src.parent / "WinterPalace"))
import check_game as wp

root = wp.ROOT
out = root / "Saved/Architecture/Ensemble"
views = {
    "Winter": "32537 -3463 146 12 -36.08 0",
    "Staff": "20388 5641 146 16 144.62 0",
    "Admiralty": "1418 -33398 146 17 -37.73 0",
    "Quay": "51216 -17223 146 14 143.92 0",
}
# World centimetres. Use the same first four views to compare with the ensemble.
# New views include the Millionnaya portico and roads from Cartography/Atlas.json.
city = {
    "Isaac": "-36706 -45184 146 20 -44.49 0",
    "NewHermitage": "48876 11390 146 24 -19.64 0",
    "Canal": "28458 69811 146 15 23 0",
    "Znamenskaya": "-65269 265535 146 8 -104 0",
    "Smolny": "136531 434535 146 17 89 0",
    "Finland": "208031 220135 146 9 72 0",
    "Trinity": "109301 76795 146 4 -23 0",
    "Spit": "73031 -56065 146 9 7 0",
    "Mariinsky": "-115797 -106896 146 10 -159 0",
    "Sennaya": "-100669 22735 146 10 -119 0",
    "Narva": "-407669 -238065 146 9 23 0",
    "Putilov": "-608969 -293765 146 7 -31 0",
    "Port": "-309169 -430465 146 7 -93 0",
}
stride = 585
samples = 300


def load():
    # Report aggregate load without logging arguments, account names or PIDs.
    s = subprocess.check_output(
        ["ps", "-Ao", "pcpu=,comm="], text=True, env=dict(os.environ, LC_ALL="C")
    )
    load = {}
    ue = 0
    for l in s.splitlines():
        p, c = l.split(maxsplit=1)
        if Path(c).name == "UnrealEditor":
            ue += 1
            continue
        name = Path(c).name
        if name.startswith("Blender"):
            name = "Blender"
        load[name] = load.get(name, 0) + float(p)
    tasks = sum(
        v
        for k, v in load.items()
        if k.startswith(
            (
                "clang",
                "UnrealEditor-Cmd",
                "pdftoppm",
                "ShaderCompileWorker",
                "swift-frontend",
                "UnrealBuildTool",
                "metal-",
                "dotnet",
            )
        )
    )
    return dict(
        blender=round(load.get("Blender", 0), 1),
        build_cpu=round(tasks, 1),
        max_cpu=round(max(load.values()), 1),
        other_cpu=round(sum(load.values()), 1),
        unreal=ue,
    )


def quiet():
    start = time.monotonic()
    n = 0
    while n < 7:
        if time.monotonic() - start > 1800:
            raise TimeoutError("machine busy")
        a = load()
        if (
            a["blender"] < 8
            and a["build_cpu"] < 8
            and a["max_cpu"] < 65
            and a["other_cpu"] < 230
            and not a["unreal"]
        ):
            n += 1
        else:
            n = 0
        if n < 7:
            time.sleep(4)
    if (out.parent / "Integration.lock").exists():
        raise RuntimeError("busy")


def capture(folder, cmds, shots, n, extra, *, cold_cache=False):
    quiet()
    folder.mkdir(exist_ok=False)
    log = folder / "game.log"
    engine = Path(os.environ.get("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
    args = [
        str(
            engine / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
        ),
        str(root / "IronFelix.uproject"),
        wp.MAP,
        "-game",
        "-RenderOffScreen",
        "-NoLoadingScreen",
        "-NoStartupMovies",
        "-windowed",
        "-ResX=1280",
        "-ResY=720",
        "-DeviceProfile=" + wp.PROFILE,
        "-GameUserSettingsIni=" + str(wp.settings(folder)),
        "-abslog=" + str(log),
        "-nosplash",
        "-nop4",
        "-unattended",
        "-ForceLogFlush",
        "-csvGpuStats",
        f"-csvCaptureFrames={n}",
        "-csvExecCmds=" + ",".join(cmds),
    ] + extra
    if cold_cache:
        args.append("-ExitAfterCsvProfiling")
    hashes = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (
            root / "Binaries/Mac/libUnrealEditor-IronFelix.dylib",
            root / "Config/DefaultDeviceProfiles.ini",
        )
    }
    (folder / "protocol.json").write_text(
        json.dumps(
            dict(
                commands=cmds,
                shots=shots,
                frames=n,
                extra=extra,
                profile=wp.PROFILE,
                hashes=hashes,
            ),
            indent=2,
        )
    )
    t = time.time()
    with (
        (folder / "console.log").open("w") as stream,
        (folder / "load.jsonl").open("w") as telemetry,
    ):
        proc = subprocess.Popen(args, stdout=stream, stderr=subprocess.STDOUT, cwd=root)
        print("ENSEMBLE_START", folder.name, proc.pid, flush=True)
        try:
            while proc.poll() is None:
                text = log.read_text(errors="replace") if log.exists() else ""
                if "CSV finalize time" in text and not cold_cache:
                    time.sleep(2)
                    break
                if time.time() - t > max(1800 if cold_cache else 360, n / 18 + 90):
                    raise TimeoutError(folder)
                state = load()
                print(
                    json.dumps(dict(start_unix=t, elapsed=round(time.time() - t, 1), **state)),
                    file=telemetry,
                    flush=True,
                )
                # The game starts Metal workers before the first camera move.
                # Keep logging startup and enforce the CPU guard from the first
                # move, 255 frames before the first measured frame.
                measuring = bool(shots) and "BugItGo to:" in text
                if not cold_cache and (state["unreal"] > 1 or (
                    shots and state["blender"] > 15
                ) or (
                    measuring and state["build_cpu"] > 35
                )):
                    raise RuntimeError("Discard capture: concurrent task detected")
                time.sleep(2)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=95)
    text = log.read_text(errors="replace")
    assert "CSV finalize time" in text and "Apple M4" in text and wp.PROFILE in text
    file = Path(re.search(r"Writing CSV to file : (.*?\.csv)", text)[1]).name
    names = re.findall(
        r'Tracing Screenshot "([^"]+)" taken with size: 1280 x 720', text
    )
    assert len(set(names)) == len(shots), (shots, names)
    for source, dest in [(Path("Profiling/CSV") / file, "results.csv")] + [
        (Path("Screenshots/MacEditor") / (Path(x).name + ".png"), v + ".png")
        for x, v in zip(names, shots)
    ]:
        path = next(
            p / source
            for p in (
                Path.home() / "Library/Application Support/Epic/UnrealEngine/5.9/Saved",
                root / "Saved",
            )
            if (p / source).is_file() and (p / source).stat().st_mtime >= t
        )
        shutil.copyfile(path, folder / dest)
    assert proc.returncode == 0


def read(folder, count):
    csv.field_size_limit(2**25)
    with (folder / "results.csv").open() as f:
        reader = csv.DictReader(f)
        return [next(reader) for _ in range(count)]


def verify_game(text):
    module = str(root / "Binaries/Mac/libUnrealEditor-IronFelix.dylib")
    assert re.findall(r"InternalLoadLibrary: 'IronFelix' \('([^']+)'\)", text) == [
        module
    ], "Different game module"


def summarize(rows):
    wp.SAMPLE = len(rows)
    metrics = wp.stats(rows)
    for k in [
        "Exclusive/RenderThread/EventWait/Visibility",
        "RHIThreadTime",
        "GPUSceneInstanceCount",
        "RenderTargetPool/PeakUsedMB",
    ] + [k for k in rows[0] if k and k.startswith("GPU/")]:
        if k in rows[0]:
            metrics[k] = round(statistics.mean(float(r[k]) for r in rows), 3)
    return metrics


def report(folder):
    text = (folder / "game.log").read_text(errors="replace")
    verify_game(text)
    assert f"Selected Device Profile: [{wp.PROFILE}]" in text
    assert (
        "sg.ResolutionQuality=75"
        in (folder / "GameUserSettings.ini").read_text().splitlines()
    )
    result = {}
    rows = read(folder, len(views) * stride + 110)
    for i, (name, pose) in enumerate(views.items()):
        x, y, *_ = map(float, pose.split())
        assert f"BugItGo to: X={x:.3f} Y={y:.3f}" in text
        off = stride * i
        assert "BugItGo " + pose in rows[off + 114]["EVENTS"]
        assert "CsvExecCommand : shot" in rows[off + 324]["EVENTS"]
        result[name] = summarize(rows[off + 370 : off + 370 + samples])
        print(
            name,
            *[
                result[name][k]
                for k in ("fps", "FrameTime", "GPUTime", "p95_ms", "PhysicalUsedMB")
            ],
        )
    (folder / "summary.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("name")
    cli.add_argument(
        "--sky",
        action="store_true",
        help="Only for this M4 session, cap view and shadow integration steps of volumetric clouds.",
    )
    cli.add_argument("--report-only", action="store_true")
    cli.add_argument("--city", action="store_true", help="Include the wider city sample")
    a = cli.parse_args()
    if a.city:
        views.update(city)
    assert re.fullmatch("[A-Za-z0-9_-]+", a.name)
    folder = out / a.name
    if not a.report_only:
        cmds = []
        for i, pose in enumerate(views.values()):
            cmds.extend(
                [f"{stride * i + 115}:BugItGo {pose}", f"{stride * i + 325}:shot"]
            )
        extra = (
            [
                "-ExecCmds=r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6"
            ]
            if a.sky
            else []
        )
        capture(folder, cmds, list(views), len(views) * stride + 110, extra)
    report(folder)
