"""Compare equivalent steady windows and document streaming separately from FPS."""

import json, re, math, datetime, sys, statistics
from pathlib import Path

src = Path(__file__).parent
sys.path.insert(0, str(src.parent / "Ensemble"))
import benchmark as b


def read(f):
    return json.loads(f.read_text())


def pct(seq, q):
    return round(sorted(seq)[math.ceil(len(seq) * q) - 1], 2)


def summarize(rows):
    d = b.summarize(rows)
    d["p99_ms"] = pct([float(r["FrameTime"]) for r in rows], 0.99)
    for key in [
        "RHI/DrawCalls",
        "RHI/PrimitivesDrawn",
        "DrawCall/Basepass",
        "RenderTargetPool/PeakUsedMB",
        "NaniteStreaming/RootAllocationMB",
    ]:
        if key in rows[0]:
            d[key] = round(statistics.mean(float(r[key]) for r in rows), 2) or None
    return d


def per_run(folder):
    p = read(folder / "protocol.json")
    log = (folder / "game.log").read_text(errors="replace")
    b.verify_game(log)
    assert (
        "sg.ResolutionQuality=75"
        in (folder / "GameUserSettings.ini").read_text().splitlines()
    )
    assert f"Selected Device Profile: [{b.wp.PROFILE}]" in log
    rows = b.read(folder, p["frames"])
    startup = float(
        re.search(r"\(Engine Initialization\) Total time: ([\d.]+)", log)[1]
    )
    load = float(
        re.search(
            r"LogLoad: Took ([0-9.]+) seconds to LoadMap\(/Game/Maps/Petrograd/Main/",
            log,
        )[1]
    )
    states = [json.loads(l) for l in (folder / "load.jsonl").read_text().splitlines()]
    def stamp(s):
        return datetime.datetime.strptime(s, "%Y.%m.%d-%H.%M.%S:%f")

    events = [
        (stamp(t), int(i) - 1)
        for t, i in re.findall(
            r"^\[([^]]+)\].*CsvExecCommand : .*?\[Frame (\d+)\]", log, re.M
        )
    ]
    # -ExitAfterCsvProfiling can spend tens of seconds in teardown. The
    # final ps sample does not represent the end of the last recorded frame.
    if "start_unix" in states[0]:
        epoch = datetime.datetime.fromtimestamp(
            states[0]["start_unix"], datetime.timezone.utc
        ).replace(tzinfo=None)
    else:
        # Older captures only have a relative process clock.
        epoch = stamp(re.search(r"^\[(\d{4}\.\d{2}\.\d{2}-[^]]+)\]", log, re.M)[1])

    def secs(i):
        t0, j = min(events, key=lambda e: abs(e[1] - i))
        duration = (
            sum(float(r["FrameTime"]) for r in rows[min(j, i) : max(j, i)]) / 1000
        )
        return (t0 - epoch).total_seconds() + (-duration if j > i else duration)

    clean = []
    allrows = []
    views = {}
    for i, name in enumerate(p["shots"]):
        off = i * b.stride
        assert p["commands"][2 * i].split(":", 1)[1] in rows[off + 114]["EVENTS"]
        assert "CsvExecCommand : shot" in rows[off + 324]["EVENTS"]
        window = rows[off + 370 : off + 562]
        view = summarize(window)
        times = [secs(off + t) for t in (370, 562)]
        cpu = [s["other_cpu"] for s in states if times[0] - 1 <= s["elapsed"] <= times[1] + 1]
        view["background_cpu_pct_one_core"] = round(statistics.mean(cpu), 1) if cpu else None
        overlap = [
            s
            for s in states
            if times[0] - 3 <= s["elapsed"] <= times[1] + 3
            and (s["unreal"] > 1 or s["blender"] > 10 or s["build_cpu"] > 35)
        ]
        buf = rows[off + 114 : off + 584]
        loading = [
            j
            for j, t in enumerate(buf)
            if any(
                float(t.get("LevelStreaming/" + k) or 0) > 0
                for k in ("NumLevelsLoading", "NumLevelsMakingVisible")
            )
        ]
        view["load_ms"] = (
            round(sum(float(t["FrameTime"]) for t in buf[: loading[-1] + 1]), 2)
            if loading
            else None
        )
        view["streaming_unsettled"] = bool(loading and loading[-1] >= len(buf) - 2)
        view["transition_p99"] = pct([float(t["FrameTime"]) for t in buf], 0.99)
        view["transition_peak"] = max(float(t["FrameTime"]) for t in buf)
        view["busy_samples"] = len(overlap)
        view["times"] = times
        views[name] = view
        if not overlap:
            clean.extend(window)
        allrows.extend(window)
    result = dict(
        startup=startup,
        level_s=load,
        steady=summarize(allrows),
        clean=summarize(clean) if clean else None,
        views=views,
    )
    (folder / "timings.json").write_text(json.dumps(result, indent=1))
    print(folder.name, "init", startup, "map", round(load, 2), "fps/p99/streaming ms")
    for k, v in views.items():
        print(
            k,
            v["fps"],
            v["p99_ms"],
            v["load_ms"],
            "overlap" if v["busy_samples"] else "",
        )
    return p, result, rows


if __name__ == "__main__":
    root = b.root / "Saved/FullCity"
    a, base, r0 = per_run(root / sys.argv[1])
    if len(sys.argv) > 2:
        p, after, r = per_run(root / sys.argv[2])
        assert a == p
        common = [
            i
            for i, k in enumerate(p["shots"])
            if not any(x["views"][k]["busy_samples"] for x in (base, after))
        ]

        def paired(raw):
            return (
                summarize(
                    [
                        f
                        for i in common
                        for f in raw[i * b.stride + 370 : i * b.stride + 562]
                    ]
                )
                if common
                else None
            )

        (root / "paired.json").write_text(
            json.dumps(
                dict(
                    views=[p["shots"][i] for i in common],
                    before=paired(r0),
                    after=paired(r),
                ),
                indent=1,
            )
        )
