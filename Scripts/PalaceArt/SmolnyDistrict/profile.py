"""Export measured frames and summary only. The raw CSV and logs remain in Saved."""

import csv, json, sys, math, statistics
from pathlib import Path

src = Path(__file__).resolve().parent
folder = src.parents[2] / "Saved/SmolnyDistrict" / sys.argv[1]
csv.field_size_limit(2**26)
with (folder / "frames.csv").open() as f:
    rows = list(csv.DictReader(f))
views = json.loads((folder / "cameras.json").read_text())
use = json.loads((folder / "usage.json").read_text())
report = dict(
    views={},
    rss_peak_mib=round(max(r[1] for r in use["mem"]) / 1024, 2),
    overlap=[r for r in use["mem"] if len(r[2]) > 1],
    elapsed=use["seconds"],
)


def stats(data):
    def series(k):
        vals = [float(r[k]) for r in data]
        assert all(math.isfinite(x) and x >= 0 for x in vals)
        return vals

    ft = series("FrameTime")
    assert min(ft) > 0
    d = {
        k: round(statistics.mean(series(k)), 3)
        for k in [
            "FrameTime",
            "GPUTime",
            "GameThreadTime",
            "RenderThreadTime",
            "PhysicalUsedMB",
        ]
    }
    d.update(
        frames=len(ft),
        fps=round(1000 / statistics.mean(ft), 2),
        p95_ms=round(sorted(ft)[math.ceil(0.95 * len(ft)) - 1], 3),
        over_budget_percent=round(100 * sum(x > 1000 / 60 for x in ft) / len(ft), 2),
    )
    return d


warmup = folder / "warmup.json"
if warmup.is_file():
    start = json.loads(warmup.read_text())["frames"]
    assert start >= 0
    report["warmup_frames"] = start
    rows = rows[start:]
samples = []
for i, (k, v) in enumerate(views.items()):
    if v == "default":
        assert "shot" in rows[589]["EVENTS"]
        selection = rows[180:580]
        assert len(selection) == 400
    else:
        assert "BugItGo " + v in rows[i * 250 + 94]["EVENTS"]
        assert "shot" in rows[i * 250 + 233]["EVENTS"]
        selection = rows[i * 250 + 130 : i * 250 + 230]
        assert len(selection) == 100
    assert not any("CsvExecCommand" in r["EVENTS"] for r in selection)
    report["views"][k] = dict(stats(selection), camera=v)
    samples += selection
report["pooled"] = stats(samples)
print(json.dumps(report, indent=2))
(folder / "stats.json").write_text(json.dumps(report, indent=2))
