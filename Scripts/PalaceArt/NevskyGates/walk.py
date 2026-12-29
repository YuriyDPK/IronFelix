"""Pedestrian centre lines at the frontages. No surfaces from the game are duplicated."""

from math import dist, sin, cos, radians
import json
from pathlib import Path

out = Path(__file__).resolve().parents[3] / "Saved/NevskyGates"


def routes():
    site = json.loads((out / "layout.json").read_text())["lots"]
    tours = {}
    for name, e in site["entries"].items():
        x, y, _ = e["local_m"]
        t = radians(e["normal_yaw_deg"])
        tours[name] = [(x + cos(t) * d, y + sin(t) * d, 0) for d in (4.132, 0.975)]
    for key, pair in {
        "01": [(0, 1), (2, 3), (3, 4)],
        "02": [(0, 1), (3, 5)],
        "PGuard": [(3, 4), (6, 9)],
    }.items():
        r = site["survey"][key]
        for j, k in pair:
            a, b = r[j], r[k]
            u, v = [(q - p) / dist(a, b) for p, q in zip(a, b)]
            d = 2.245
            tours[key + "_" + str(j)] = [(x - d * v, y + d * u, 0) for x, y in (a, b)]
    a, b = site["survey"]["01"][1:3]
    u, v = [(q - p) / dist(a, b) for p, q in zip(a, b)]
    tours["BankCurve"] = [(x - v * 2.7, y + u * 2.7, 0) for x, y in site["arc"]]
    return tours


def probes():
    for k, row in routes().items():
        for a, b in zip(row, row[1:]):
            n = max(1, int(dist(a, b) / 0.34))
            prev = a
            for i in range(1, n + 1):
                q = tuple(x + (y - x) * i / n for x, y in zip(a, b))
                yield k, prev, q
                prev = q


def world(data, p):
    return [100 * x + v for x, v in zip(p, data["center"])]
