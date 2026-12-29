"""Frame statistics at fixed positions, keeping slow frames and marking resource contention."""

from pathlib import Path
from datetime import datetime, timezone
import json, csv, hashlib, sys, math, re, statistics

root = Path(__file__).resolve().parents[3]
csv.field_size_limit(2**25)


def read(p):
    return json.loads(p.read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pct(v, q):
    return sorted(v)[math.ceil(len(v) * q) - 1]


def compare(tag):
    out = root / "Saved/Districts" / tag
    protocol = read(out / "protocol.json")
    log = (out / "game.log").read_text(errors="replace")
    st = [json.loads(line) for line in (out / "load.jsonl").read_text().splitlines()]
    # UE timestamps are UTC. Estimate the frame window from the command event,
    # before the screenshot readback. Background samples arrive about every 2 s.
    shots = {
        int(frame): datetime.strptime(utc, "%Y.%m.%d-%H.%M.%S:%f")
        .replace(tzinfo=timezone.utc)
        .timestamp()
        for utc, frame in re.findall(
            r'^\[([\d.:-]+)\].*CsvExecCommand : shot" \[Frame (\d+)\]', log, re.M
        )
    }
    result = {
        "hashes": protocol["hashes"],
        "profile": protocol["profile"],
        "csv": sha(out / "results.csv"),
        "start_at": st[0]["start_unix"],
        "other_cpu_median": statistics.median(t["other_cpu"] for t in st),
        "peak_background_process": max(t["max_cpu"] for t in st),
        "launch_options": protocol["extra"],
        "station_tiles_ready": "CITY_TILES FS17 loaded=21" in log,
        "distance_fields": log.count("Finished distance field build"),
        "overlap_samples": sum(
            t["unreal"] > 1 or t["blender"] > 10 or t["build_cpu"] > 35 for t in st
        ),
        "mesh_builds": log.count("Built static mesh ["),
        "mesh_waits": log.count("Waiting for static meshes"),
        "vsm": log.count("[VSM]"),
        "errors": log.count("Error: "),
        "walk": log.count("MovementMode = MOVE_Walking"),
    }
    views = read(out / "stats.json")
    with (out / "results.csv").open() as f:
        rd = csv.DictReader(f)
        rows = [next(rd) for _ in range(protocol["frames"])]
    all_samples = []
    visibility = "Exclusive/RenderThread/EventWait/Visibility"
    waits = []
    for i, (name, record) in enumerate(views.items()):
        offset = 540 * i
        record["position"] = protocol["commands"][5 * i].split("BugItGo ")[1]
        assert "CsvExecCommand : shot" in rows[offset + 605]["EVENTS"]
        trans = rows[offset + 110 : offset + 430]
        window = rows[offset + 430 : offset + 580]
        frames = [float(row["FrameTime"]) for row in window]
        assert len(frames) == 150
        end = shots[offset + 606] - sum(
            float(x["FrameTime"]) for x in rows[offset + 580 : offset + 605]
        ) / 1000
        background = [
            t["other_cpu"] for t in st
            if end - sum(frames) / 1000 <= t["start_unix"] + t["elapsed"] < end
        ]
        record["other_cpu_samples_pct"] = background
        if visibility in window[0]:
            samples = [float(row[visibility] or 0) for row in window]
            record["visibility_wait_ms"] = round(statistics.mean(samples), 3)
            if i < 6:
                waits.extend(samples)
        record.update(
            first_320_frames_ms=round(sum(float(row["FrameTime"]) for row in trans), 2),
            transition_over_100ms=sum(float(row["FrameTime"]) > 100 for row in trans),
            transition_peak=round(max(float(row["FrameTime"]) for row in trans), 2),
            loading_samples=sum(
                any(
                    float(row.get("LevelStreaming/" + k) or 0) > 0
                    for k in ("NumLevelsLoading", "NumLevelsMakingVisible")
                )
                for row in rows[offset + 430 : offset + 580]
            ),
        )
        if i < 6:
            all_samples.extend(frames)
    result["overview"] = dict(
        fps=round(1000 / statistics.mean(all_samples), 2),
        frame_ms=round(statistics.mean(all_samples), 3),
        frames=len(all_samples),
        p95=pct(all_samples, 0.95),
        p99=pct(all_samples, 0.99),
        above_16_67=sum(t > 1000 / 60 for t in all_samples),
        over_50_ms=sum(t > 50 for t in all_samples),
        over_100_ms=sum(t > 100 for t in all_samples),
        visibility_wait_ms=round(statistics.mean(waits), 3) if waits else None,
    )
    for key in ("gt", "rt", "gpu", "ram"):
        result["overview"][key] = round(
            statistics.mean(record[key] for record in list(views.values())[:6]), 3
        )
    result["views"] = views
    print(tag, result["overview"], result["overlap_samples"], result["mesh_builds"])
    return result


runs = {tag: compare(tag) for tag in sys.argv[1:]}
if len(runs) > 1:
    first = next(iter(runs.values()))
    for v in runs.values():
        # Permit only the isolated allocator experiment. Record the original argv.
        options = [
            s.replace("mi.MemoryResetDelay=100,", "mi.MemoryResetDelay=500,")
            for s in v["launch_options"]
        ]
        assert (
            v["profile"] == first["profile"]
            and options == first["launch_options"]
            and v["hashes"]["DefaultDeviceProfiles.ini"]
            == first["hashes"]["DefaultDeviceProfiles.ini"]
        )
        assert all(
            v["views"][n]["position"] == p["position"]
            for n, p in first["views"].items()
        )
    (root / "Docs/Historical/Districts/Performance.json").write_text(
        json.dumps(runs, indent=2) + "\n"
    )
