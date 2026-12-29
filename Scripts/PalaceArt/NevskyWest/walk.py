"""Pedestrian centre lines at the frontages. No surfaces from the game are duplicated."""

from math import dist, sin, cos, radians
import json
from pathlib import Path

out = Path(__file__).resolve().parents[3] / "Saved/NevskyWest"


def routes():
    site = json.loads((out / "layout.json").read_text())["lots"]
    tours = {}
    for name, e in site["entries"].items():
        x, y, _ = e["local_m"]
        t = radians(e["normal_yaw_deg"])
        tours[name] = [(x + cos(t) * d, y + sin(t) * d, 0) for d in (2.602, 0.975)]
    for row in site["fronts"]:
        a, b = row["start"], row["end"]
        length = dist(a, b)
        if length < 12:
            continue
        u, v = [(q - p) / length for p, q in zip(a, b)]
        tours[row["address"] + "Side" + str(row["index"])] = [
            (a[0] + u * t - v * 2.15, a[1] + v * t + u * 2.15, 0)
            for t in (3, length - 3)
        ]
    for key, r in site["passages"].items():
        a, b = r["street"], r["court"]
        u, v, _ = [(q - p) / dist(a, b) for p, q in zip(a, b)]
        tours["Through" + key] = [
            (a[0] + u * t, a[1] + v * t, 0) for t in (-3, dist(a, b) + 3)
        ]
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
