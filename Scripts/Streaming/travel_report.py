"""Summarise Metal -game TRIP_FRAME samples, excluding warm-up and final braking."""
import math
from pathlib import Path
import statistics
import sys


def report(path):
    trips = {}
    for line in path.read_text().splitlines():
        if "TRIP_FRAME " in line:
            row = list(map(float, line.split("TRIP_FRAME ", 1)[1].split()))
            trips.setdefault(int(row[0]), []).append(row)
    if not trips:
        raise ValueError(f"No TRIP_FRAME samples in {path}")
    for route, data in trips.items():
        window = [r for r in data if r[1] >= 3]
        if not window:
            raise ValueError(f"No samples after warm-up on route {route}")
        frames = sorted(r[2] for r in window)
        p95 = frames[math.ceil(.95 * len(frames))-1]
        slow = [r for r in window if r[2] >= 50]
        print(f"Route {route}: {data[-1][9]:.1f} m in {data[-1][1]:.1f} s, {len(window)} frames after 3s warm-up")
        print(f"{1000/statistics.mean(frames):.1f} FPS, mean {statistics.mean(frames):.2f} ms, p95 {p95:.2f} ms, max {max(frames):.2f} ms")
        print("GT RT GPU ms", *(round(statistics.mean(r[i] for r in window), 2) for i in (3, 4, 5)))
        print("peak RSS MiB", int(max(r[6] for r in window)), "minimum wheel contacts", int(min(r[8] for r in data)))
        print("frames >= 50 ms", len(slow), "with pending visibility", sum(r[7] > 0 for r in slow),
              "frames with pending visibility", sum(r[7] > 0 for r in window))
        print("worst samples by time, GT, RT, GPU, MiB, pending, contacts, distance and Z")
        for r in sorted(window, key=lambda a: -a[2])[:3]:
            print(*r[1:])


if __name__ == "__main__":
    report(Path(sys.argv[1]))
