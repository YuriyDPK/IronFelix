"""Independent planar check in city east/north metres. Does not move buildings."""

from pathlib import Path
from math import hypot, ceil, dist
import json

base = Path(__file__).resolve().parents[3]
data = base / "Docs/Historical/FullCity"
ci = json.loads((data / "CI17.json").read_text())
sd = json.loads((data / "SD17.json").read_text())
s = json.loads((data / "Streets.json").read_text())
skip = {
    "PArch",
    "PAlexander",
    "Passage",
    "Garden",
    "Square",
    "Fence",
    "Fountain",
    "Pool",
    "Canal",
    "Bridge",
    "First",
    "NEV-bridge",
}
lots = {k: r[0] for k, r in ci["parcels"].items() if k not in skip}
lots.update({k: v["rings_en"][0] for k, v in sd["lots"].items() if "rings_en" in v})


def inside(p, ring):
    x, y = p
    return (
        sum(
            1
            for (i, j), (u, v) in zip(ring, ring[1:] + ring[:1])
            if (j > y) != (v > y) and x < i + (u - i) * (y - j) / (v - j)
        )
        % 2
    )


def foot(p, a, b):
    x, y = p
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / max(1e-8, dx**2 + dy**2)))
    return hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def bounds(r):
    x, y = zip(*r)
    return [min(x), min(y), max(x), max(y)]


boxes = {k: bounds(r) for k, r in lots.items()}


def review(line, width):
    hits = {}
    minima = {}
    for i, (a, b) in enumerate(zip(line, line[1:])):
        x, y, u, v = bounds((a, b))
        n = ceil(dist(a, b) / 0.8)
        for k, (l, t, r, d) in boxes.items():
            if l > u + width or t > v + width or r < x - width or d < y - width:
                continue
            ring = lots[k]
            for j in range(n + 1):
                p = [p0 + (p1 - p0) * j / n for p0, p1 in zip(a, b)]
                if inside(p, ring):
                    hits.setdefault(k, set()).add(i)
                if k == "I11":
                    minima[k] = min(
                        minima.get(k, 1e6),
                        *(foot(p, aa, bb) for aa, bb in zip(ring, ring[1:] + ring[:1])),
                    )
    return dict(crossings={k: sorted(v) for k, v in hits.items()}, closest_m=minima)


if __name__ == "__main__":
    report = {k: review(v["axis"], 20) for k, v in s["roads"].items()}
    print({k: v for k, v in report.items() if v["crossings"] or k == "Guards"})
    print(
        "Original Guards",
        review(next(v["axis"] for v in ci["roads"] if v["id"] == "Guards"), 20),
    )
    (base / "Saved/FullCity/clearance.json").write_text(json.dumps(report, indent=1))
    assert not report["Guards"]["crossings"]
