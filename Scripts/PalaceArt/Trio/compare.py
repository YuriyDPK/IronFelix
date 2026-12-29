"""Condense equivalent, uncontended Metal sample windows from the established city profiler."""

import json, sys, re
from pathlib import Path

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src.parent / "City"))
from metrics import per_run, b as bench
from scheduling import choices

out = src.parents[2] / "Saved/Trio"
first, second = sys.argv[1:3]
a, before, original_rows = per_run(out / first)
b, after, current_rows = per_run(out / second)


def render_protocol(protocol):
    return dict(
        protocol, extra=[p for p in protocol["extra"] if p not in choices.values()]
    )


def quality(tag):
    settings = (out / tag / "GameUserSettings.ini").read_text().splitlines()
    result = dict(
        line.split("=", 1)
        for line in settings
        if line.startswith(
            (
                "sg.",
                "ResolutionSize",
                "FrameRateLimit=",
                "bUseVSync=",
                "bUseDynamicResolution=",
            )
        )
    )
    assert (result["ResolutionSizeX"], result["ResolutionSizeY"]) == ("1280", "720")
    assert len(result) >= 15
    return result


assert render_protocol(a) == render_protocol(b), "Camera or profile mismatch"
assert quality(first) == quality(second), "Scalability, sync or resolution mismatch"
assert not any(
    item["busy_samples"] or item["streaming_unsettled"]
    for report in (before, after)
    for item in report["views"].values()
), "Unpaired window"
keys = (
    "fps",
    "FrameTime",
    "p95_ms",
    "p99_ms",
    "GameThreadTime",
    "RenderThreadTime",
    "GPUTime",
    "GPU/LumenSceneUpdate",
    "GPU/Basepass",
    "GPU/Prepass",
    "GPU/ShadowDepths",
    "GPU/NaniteVisBuffer",
    "GPU/NaniteBasePass",
    "PhysicalUsedMB",
    "peak_MiB",
    "over_budget_pct",
    "RHI/DrawCalls",
    "RHI/PrimitivesDrawn",
    "load_ms",
    "transition_p99",
    "transition_peak",
    "busy_samples",
    "background_cpu_pct_one_core",
    "streaming_unsettled",
    "LevelStreaming/NumLevelsLoading_frames",
)


def subset(row):
    return {k: row[k] for k in keys if k in row}


def table(run, rows, tag):
    log = (out / tag / "game.log").read_text(errors="replace")
    load = [
        json.loads(row) for row in (out / tag / "load.jsonl").read_text().splitlines()
    ]
    steady = [
        float(frame["FrameTime"])
        for i in range(len(run["views"]))
        for frame in rows[i * bench.stride + 370 : i * bench.stride + 562]
    ]
    # Separate streaming from steady rendering and the GPU readback for "shot".
    approach = [
        float(frame["FrameTime"])
        for i in range(len(run["views"]))
        for frame in rows[i * bench.stride + 114 : i * bench.stride + 324]
    ]
    updates = [
        float(value)
        for value in re.findall(
            r"AddToWorld: updating components for [^\n]*?took \(less than\) ([\d.]+) ms",
            log,
        )
    ]
    assert len(steady) == 4 * 192
    assert len(approach) == 4 * 210
    return {
        "tag": tag,
        "other_cpu_mean_pct_one_core": round(
            sum(r["other_cpu"] for r in load) / len(load), 1
        ),
        "in_game_distance_field_builds_logged": log.count(
            "Finished distance field build"
        ),
        "frames_above_50ms": sum(ms > 50 for ms in steady),
        "worst_steady_ms": max(steady),
        "approach_frames_above_50ms": sum(ms > 50 for ms in approach),
        "worst_approach_ms": max(approach),
        "approach_total_ms": round(sum(approach), 1),
        "vsm_queue_overflows": log.count("Non-Nanite Marking Job Queue overflow"),
        "add_to_world_reported_max_ms": max(updates, default=None),
        "wait_on_mesh_log_lines": log.count("Waiting on static mesh "),
        "level_s": run["level_s"],
        "init_s": run["startup"],
        "steady": subset(run["steady"]),
        "views": {name: subset(row) for name, row in run["views"].items()},
    }


report = dict(
    settings=quality(first),
    protocol=a,
    after_protocol=b,
    before=table(before, original_rows, first),
    after=table(after, current_rows, second),
)
(out / second / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
print(report["before"]["steady"], report["after"]["steady"])
