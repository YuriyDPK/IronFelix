"""Offline checks of actual extruded rings, not just geographic input."""

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled for the generation checks.")

from math import dist, isfinite
from itertools import combinations
from pathlib import Path
import json
from plan import drawing, load, read_features
from architecture import structure
from plan_geometry import edges, cross, inside

root = Path(__file__).resolve().parents[3] / "Saved/Nevsky/Build"


def check():
    fs = read_features(load("modern.geojson"))
    specs = load("profiles.json")
    assets = json.loads((root / "manifest.json").read_text())["assets"]
    assert len(specs) == 16 and set(assets) == (set(specs) - {"14"}) | {"Shore", "Bridge"}
    rings = {}
    for k, c in specs.items():
        if k == "14":
            assert c["type"] == "vacant"
            continue
        loops = [list(map(drawing, r[:-1])) for r in fs["NEV-" + k]["geometry"]["coordinates"]]

        def check_roof(batch, parts, h, rise, mansard):
            rings[k] = parts[0]
            assert all(inside(p, parts[0]) for part in parts[1:] for p in part), k
            peak = max(rise, 3.495 if k == "13" else 0)
            assert abs(assets[k]["bounds"][2] * 0.01 - h - peak - 0.28) < 0.10, k

        batch = structure(k, c, loops, check_roof)
        assert all(isfinite(q) for v in batch.verts for q in v)
        assert len(batch.hulls) == assets[k]["hulls"] and batch.apertures == assets[k]["openings"]
    for (i, r), (j, s) in combinations(rings.items(), 2):
        for a, b in edges(r):
            for c, d in edges(s):
                if cross(a, b, c) * cross(a, b, d) < -1e-8 and cross(c, d, a) * cross(c, d, b) < -1e-8:
                    raise ValueError((i, j, a, b, c, d))
        assert not any(inside(p, s) for p in r) and not any(inside(p, r) for p in s), (i, j)
    for row in [("01", "03", "05", "07-09"), ("11", "13"), ("02", "04", "06", "08", "10", "12")]:
        for i, j in zip(row, row[1:]):
            assert min(dist(a, b) for a in rings[i] for b in rings[j]) < 0.001, (i, j)
    print(
        "OK",
        len(rings),
        "outlines",
        sum(a["triangles"] for a in assets.values()),
        "triangles",
        sum(a["hulls"] for a in assets.values()),
        "hulls",
        sum(a["openings"] for a in assets.values()),
        "openings",
    )


if __name__ == "__main__":
    check()
