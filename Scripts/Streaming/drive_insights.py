"""Align CityMeasure driving samples with an Insights timing export. Milliseconds."""

import csv
import json
import math
import statistics
import sys
from pathlib import Path
from report import columns, read, root


SITES = {"old": (28.3, -98.5), "new": (9.8, -20.3)}


def nearby(sample, xy):
    return math.hypot(sample["x"] - xy[0], sample["y"] - xy[1]) < 5


def correlate(tag, export):
    read(tag)  # Reject an incomplete capture or an incorrect target.
    samples = {}
    index = 0
    for line in (root / (tag + ".out")).read_text(errors="replace").splitlines():
        if "CITY_ROW " not in line:
            continue
        scenario, run, *row = line.split("CITY_ROW ", 1)[1].split(",")
        if scenario == "drive":
            samples[index] = dict(run=int(run), **dict(zip(columns, map(float, row))))
        index += 1
    frames = {}
    with export.open(encoding="utf-8-sig") as file:
        for line in file:
            if line.startswith("Game Frames,Game Frame "):
                _, key, start, end, *_ = line.split(",")
                frames[int(key.split()[-1])] = (float(start), float(end))

    # Frame intervals are measured at the game callback. Determine the offset
    # empirically and reject ambiguous matches, rather than assuming clock origins.
    def score(shift):
        pairs = [
            (s["frame"], 1000 * (frames[k + shift][1] - frames[k + shift][0]))
            for k, s in samples.items()
            if k + shift in frames
        ]
        if len(pairs) < 0.98 * len(samples):
            return None
        a, b = zip(*pairs)
        if not statistics.pstdev(b):
            return None
        return statistics.correlation(a, b), shift

    base = max(frames) - index
    ranked = sorted(filter(None, (score(base + i) for i in range(-9, 10))), reverse=True)
    assert len(ranked) >= 2, "Incomplete trace timing export"
    quality, offset = ranked[0]
    assert quality > 0.72 and quality > ranked[1][0] + 0.08, ranked[:2]
    selected = []
    for run in (1, 2, 3):
        group = [i for i in samples if samples[i]["run"] == run]
        for name, site in [("peak", None), *SITES.items()]:
            indices = [i for i in group if not site or nearby(samples[i], site)]
            if not indices:
                continue
            k = max(indices, key=lambda i: samples[i]["frame"])
            start, end = frames[k + offset]
            selected.append(
                dict(
                    zone=name,
                    frame_id=k + offset,
                    sample=samples[k],
                    start=start,
                    end=end,
                    timing_ms=round((end - start) * 1000, 3),
                    timers={},
                )
            )
    with export.open(encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            if float(row["Duration"]) < 0.002:
                continue
            t = row["ThreadName"]
            if t.endswith(" Frames"):
                continue
            for event in selected:
                overlap = 1000 * (
                    min(float(row["EndTime"]), event["end"])
                    - max(float(row["StartTime"]), event["start"])
                )
                if overlap <= 2:
                    continue
                label = t + " / " + row["TimerName"]
                timers = event["timers"]
                timers[label] = round(max(overlap, timers.get(label, 0)), 3)
    for event in selected:
        event["timers"] = dict(sorted(event["timers"].items(), key=lambda kv: -kv[1])[:22])
    return dict(tag=tag, correlation=round(quality, 4), offset=offset, events=selected)


def intervals(tags):
    # Both historic spikes, in game metres. Never compare a segment the car did not reach.
    result = {}
    for tag in tags:
        logs = read(tag)
        result[tag] = []
        for n in (1, 2, 3):
            run = logs["drive", n]
            peak = max(run, key=lambda p: p["frame"])

            def zone(xy):
                a = [r["frame"] for r in run if nearby(r, xy)]
                return {"frames": len(a), "max": max(a, default=None)}

            result[tag].append(
                dict(
                    run=n,
                    peak=peak,
                    old=zone(SITES["old"]),
                    new=zone(SITES["new"]),
                    min_contacts=min(r["contacts"] for r in run),
                    distance_m=round(
                        math.dist((run[0]["x"], run[0]["y"]), (run[-1]["x"], run[-1]["y"])), 1
                    ),
                )
            )
    return result


if __name__ == "__main__":
    tag, *args = sys.argv[1:]
    if args and args[0].endswith(".csv"):
        data = correlate(tag, Path(args[0]))
    else:
        data = intervals([tag] + args)
    print(json.dumps(data, indent=2, ensure_ascii=False))
