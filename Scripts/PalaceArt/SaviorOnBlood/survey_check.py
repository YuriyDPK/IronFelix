"""Verify the read-only survey excerpt and the MP17 contract in another checkout."""

import sys, json, argparse
from pathlib import Path
from math import dist
from layout import survey, survey_point, DOC

arg = argparse.ArgumentParser()
arg.add_argument("--checkout", type=Path)
arg.add_argument("--seam", type=Path)
opt = arg.parse_args()
if opt.checkout:
    sys.path.insert(0, str(opt.checkout / "Scripts/Petrograd/Nevsky"))
    from mikhail_data import survey as city

    data = city()
    for k, line in [
        ("C01", data["C01"][0]),
        ("C06", data["C06"][0]),
        ("C03", data["C03"][0][19:53]),
        ("right", data["right"][2:21]),
    ]:
        assert [[round(v, 5) for v in p] for p in line] == survey[k], k
    print("SB17 C01 C03 C06 right match")
if opt.seam:
    other = json.loads(opt.seam.read_text())
    strip = [survey_point(*p, 0.165) for p in survey["C03"]]
    gate = [(a + b) / 2 for a, b in zip(strip[14], strip[15])]
    error = max(
        dist(a, b)
        for a, b in zip(strip + [gate], other["points"] + [other["gate"]], strict=True)
    )
    assert error < 0.01, error
    print("SB17 MP17", len(strip), "points and gate, worst discrepancy (cm)", error)
