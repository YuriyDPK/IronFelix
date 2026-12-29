"""Summarize the last finite CSV capture. FrameTime includes idle time."""

import csv, statistics, math, json
from pathlib import Path

root = Path(__file__).resolve().parents[3]
capture = json.loads((root / "Saved/FinlandStation/capture.json").read_text())
path = root / "Saved/Profiling/CSV" / capture["profile"]
with path.open() as f:
    rows = [
        r
        for r in csv.DictReader(f)
        if (r.get("FrameTime") or "").replace(".", "", 1).isdigit()
    ]
assert len(rows) == 360, len(rows)
result = {"frames": len(rows)}
for key in [
    "FrameTime",
    "GameThreadTime",
    "RenderThreadTime",
    "GPUTime",
    "PhysicalUsedMB",
    "RenderTargetPoolSize",
    "RenderTargetPoolUsed",
    "RHI/DrawCalls",
    "RHI/PrimitivesDrawn",
]:
    if not rows[0].get(key):
        continue
    data = sorted(float(r[key]) for r in rows)
    result[key] = dict(
        mean=round(statistics.mean(data), 3),
        p95=data[math.ceil(0.95 * len(data)) - 1],
        max=data[-1],
    )
result["fps"] = round(1000 / result["FrameTime"]["mean"], 2)
result["frames_gt_33ms"] = sum(float(r["FrameTime"]) > 33.3333 for r in rows)
result["percent_over_60hz"] = round(
    sum(float(r["FrameTime"]) > 1000 / 60 for r in rows) * 100 / len(rows), 2
)
text = json.dumps(result, indent=2)
print(path.name, text)
(root / "Saved/FinlandStation/bench.json").write_text(text)
