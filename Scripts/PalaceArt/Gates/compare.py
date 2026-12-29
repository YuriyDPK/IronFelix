"""Paired ranges in unmodified, full-resolution Metal screenshots. No ISP normalization."""

import json, sys, statistics, csv
from pathlib import Path
from PIL import Image
import numpy as np

root = Path(__file__).resolve().parents[3] / "Saved/Gates"
before, after = [root / tag for tag in sys.argv[1:]]


def load(p):
    return json.loads(p.read_text())


protocol = [load(d / "protocol.json") for d in (before, after)]
assert protocol[0]["profile"] == protocol[1]["profile"]
assert protocol[0]["extra"] == protocol[1]["extra"]
assert (
    protocol[0]["hashes"]["DefaultDeviceProfiles.ini"]
    == protocol[1]["hashes"]["DefaultDeviceProfiles.ini"]
)
assert protocol[0]["commands"] == protocol[1]["commands"][: len(protocol[0]["commands"])]
# Window bays and colonnade, excluding neighbouring buildings and sky. Matched via scene landmarks.
roi = {
    "GuardFar": (747, 338, 943, 369),
    "GuardMatch": (690, 334, 902, 370),
    "GuardIn": (671, 337, 948, 381),
    "GuardSide": (627, 326, 1026, 394),
    "GuardClose": (290, 328, 934, 405),
}
roi.update(GuardReturn=roi["GuardIn"], GuardOuter=roi["GuardFar"])


def color(p, k):
    src = Image.open(p / (k + ".png"))
    assert src.size == (1280, 720)
    x, y, r, b = roi[k]
    rgb = np.asarray(src)[y:b, x:r, :3].astype(float)
    avg = rgb.mean(axis=2)
    bright = rgb[avg >= np.percentile(avg, 70)]
    channel = np.median(bright, axis=0)
    return dict(
        rgb=channel.tolist(),
        red_minus_blue=round(channel[0] - channel[2], 1),
        neutral_pct=round(
            100 * np.mean((rgb.ptp(axis=2) if hasattr(rgb, "ptp") else np.ptp(rgb, axis=2)) < 18), 2
        ),
    )


stats = [load(d / "stats.json") for d in (before, after)]
report = {"series": {}, "screenshot_roi_px": roi}
for d, s in zip((before, after), stats):
    sec = {
        k: round(statistics.mean(s[name][k] for name in stats[0]), 2)
        for k in ("ms", "gpu", "rt", "gt", "calls", "ram")
    }
    csv.field_size_limit(2**25)
    with (d / "results.csv").open() as source:
        window = [
            float(row["FrameTime"])
            for i, row in enumerate(csv.DictReader(source))
            if 0 <= i - 325 < len(stats[0]) * 363 and (i - 325) % 363 < 100
        ]
    assert len(window) == 100 * len(stats[0]) and abs(statistics.mean(window) - sec["ms"]) < 0.01
    sec["p95"], sec["p99"] = np.percentile(window, [95, 99]).round(2).tolist()
    sec["fps"] = round(1000 / sec["ms"], 2)
    sec["facade"] = {k: color(d, k) for k in roi}
    sec["samples"] = s
    report["series"][d.name] = sec
    print(
        d.name,
        sec["fps"],
        sec["ms"],
        sec["gpu"],
        sec["ram"],
        {k: v["red_minus_blue"] for k, v in sec["facade"].items()},
    )
(after / "comparison.json").write_text(json.dumps(report, indent=2))
