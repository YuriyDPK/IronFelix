"""Read-only checks on the actual editor logs and CSV Profiler captures for stage B."""

import csv
from math import ceil, isfinite
from pathlib import Path
import re
from statistics import mean
import sys

SAVED = Path(__file__).resolve().parents[3] / "Saved"


def log(name):
    return (SAVED / "Logs" / (name + ".log")).read_text(errors="replace")


def check_scene():
    for name in ("IsaacSandbox", "IsaacMain"):
        s = log(name)
        assert "LogPython: Error" not in s
        assert re.search(r"NEV_VERIFIED .* 91 88", s), name
        if name == "IsaacSandbox":
            assert re.search(r"NEV_APPLY .* 0 0 88", s)
        assert "UNavigationSystemV1::Build total execution time" in s
    s = log("IsaacPIE")
    assert 'rhiname="Metal"' in s and "NEV_INSPECT_DONE" in s and "LogPython: Error" not in s
    assert "ISAAC_OBSTRUCTION" not in s
    for event, total in (("NEV_PATH", 174), ("NEV_FLOOR", 171), ("ISAAC_SEAM", 5)):
        entries = [line for line in s.splitlines() if event + " " in line]
        assert len(entries) == total and all(" True" in e for e in entries), event
        print(event, len(entries))
    routes = re.findall(r"ISAAC_ROUTE I-([A-E]) (\d+)", s)
    assert sorted(k for k, n in routes) == list("ABCDE")
    print("Road segments", sum(int(n) - 1 for k, n in routes))
    shots = re.findall(r"NEV_CAPTURE (PIE_\w+)", s)
    assert len(set(shots)) == 11
    for key in shots:
        assert (SAVED / "Isaac/Renders" / (key + ".png")).stat().st_size > 10000


def capture(filename):
    with (SAVED / "Profiling/CSV" / filename).open() as f:
        rows = [r for r in csv.DictReader(f) if r.get("EVENTS") not in ("[HasHeaderRowAtEnd]", "EVENTS")]

    def values(k):
        series = []
        for r in rows:
            try:
                v = float(r[k])
            except (TypeError, ValueError, KeyError):
                continue
            if isfinite(v) and v >= 0:
                series.append(v)
        return series

    frames = [v for v in values("FrameTime") if v > 0]
    assert len(frames) > 10
    low = sorted(frames, reverse=True)[: ceil(len(frames) * 0.01)]
    stats = [
        len(frames),
        sum(frames) / 1000,
        1000 / mean(frames),
        1000 / mean(low),
        mean(frames),
        max(frames),
    ]
    for key in (
        "GameThreadTime",
        "RenderThreadTime",
        "RHIThreadTime",
        "GPUTime",
        "PhysicalUsedMB",
        "Exclusive/RenderThread/RenderShadows",
        "RHI/DrawCalls",
        "RHI/PrimitivesDrawn",
    ):
        vals = values(key)
        stats.append(mean(vals) if len(set(vals)) > 1 else None)
    print(filename, " | ".join(f"{n:.2f}" if n is not None else "n/a" for n in stats))


def profile(name):
    s = log(name)
    assert (
        'rhiname="Metal"' in s and 'gpu="Apple M4"' in s and 'deviceprofile="IronFelix_M4_Development"' in s
    )
    assert 'r.ScreenPercentage = "75"' in s
    assert re.search(r"Result=\{Success\} Name=\{IsaacMovementPIE\}", s), name
    assert "viewport=2027x1090" in s
    files = list(dict.fromkeys(re.findall(r"Capture Ended.*?/(Profile\(.*?\).csv)", s)))
    assert len(files) == 2
    print(name, re.findall(r"ISAAC_(?:WALK|DRIVE) cm=([\d.]+)", s))
    print(
        "n | seconds | FPS | 1% low | frame | max | game | render | RHI | GPU | physical MB | RT shadows | draws | prims"
    )
    for path in files:
        capture(path)


if __name__ == "__main__":
    csv.field_size_limit(10000000)
    check_scene()
    for name in sys.argv[1:]:
        profile(name)
