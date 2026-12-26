"""Summarise the identical static interval in the two game captures, excluding screenshot stalls."""

from pathlib import Path
import csv, statistics, json, sys

out = Path(__file__).resolve().parents[3] / "Saved/WinterPalace"
csv.field_size_limit(2**25)


def summary(folder):
    with (folder / "results.csv").open() as f:
        rows = list(csv.DictReader(f))
    log = (folder / "game.log").read_text(errors="replace")
    assert "BugItGo to: X=32537.000 Y=-3463.000 Z=146.000 P=12.000000 Y=-36.08" in log
    assert (
        "1280 x 720" in log
        and "Selected Device Profile: [IronFelix_M4_Development]" in log
    )
    selected = rows[400:640]
    assert len(selected) == 240

    def series(k):
        return [float(r[k]) for r in selected]

    ms = series("FrameTime")
    assert all(t > 0 for t in ms) and not any("shot" in r["EVENTS"] for r in selected)
    metrics = {
        k: round(statistics.mean(series(k)), 3)
        for k in (
            "FrameTime",
            "GameThreadTime",
            "RenderThreadTime",
            "GPUTime",
            "PhysicalUsedMB",
        )
    }
    metrics.update(
        fps=round(1000 / statistics.mean(ms), 2),
        p95_ms=round(sorted(ms)[227], 3),
        peak_MiB=round(max(series("PhysicalUsedMB")), 2),
        over_60fps_budget=sum(t > 1000 / 60 for t in ms),
        over33ms=sum(t > 33.33 for t in ms),
    )
    return metrics


names = sys.argv[1:] or ["Before", "Final"]
profiles = {
    tuple(
        sorted(
            s
            for s in (out / n / "GameUserSettings.ini").read_text().splitlines()
            if s.startswith("sg.")
        )
    )
    for n in names
}
assert len(profiles) == 1 and "sg.ResolutionQuality=75" in next(iter(profiles))
report = {name: summary(out / name) for name in names}
print(json.dumps(report, indent=2))
if len(report) > 1:
    (out / "comparison.json").write_text(json.dumps(report, indent=2))
