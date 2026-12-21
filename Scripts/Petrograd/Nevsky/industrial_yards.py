"""Measure intersections of X parcel footprints and check links to exterior rings."""

from functools import lru_cache
import json

import industrial_plan as plan
from infill_plan import mouth
from plan_geometry import edges


@lru_cache(None)
def outline(key):
    # Each nonhorizontal edge has x(y) = a y + b. Include inner boundaries.
    segments = []
    for loop in plan.rings(key):
        for (x, y), (u, v) in edges(loop):
            if v != y:
                slope = (u - x) / (v - y)
                segments.append((min(y, v), max(y, v), slope, x - slope * y))
    xs, ys = zip(*plan.rings(key)[0])
    return (min(xs), max(xs), min(ys), max(ys)), segments


def spans(segments, y):
    xs = sorted(a * y + b for lo, hi, a, b in segments if lo <= y < hi)
    assert len(xs) % 2 == 0
    return list(zip(xs[::2], xs[1::2]))


def intersection(first, second):
    (x, r, y, t), left = outline(first)
    (u, s, v, w), right = outline(second)
    lo, hi = max(y, v), min(t, w)
    if max(x, u) >= min(r, s) or lo >= hi:
        return 0
    levels = {lo, hi}
    for low, high, _, _ in left + right:
        levels.update(h for h in (low, high) if lo < h < hi)
    for l1, h1, a, b in left:
        for l2, h2, c, d in right:
            if a != c:
                height = (d - b) / (a - c)
                if max(l1, l2) < height < min(h1, h2):
                    levels.add(height)
    # Between vertices and crossings overlap width varies linearly.
    cuts = sorted(levels)
    area = 0
    for low, high in zip(cuts, cuts[1:]):
        if high - low <= 1e-8:
            continue
        mid = (low + high) * 0.5
        a, b = spans(left, mid), spans(right, mid)
        width = sum(max(0, min(j, q) - max(i, p)) for i, j in a for p, q in b)
        area += width * (high - low)
    return area


def missing_exits(key):
    rings = plan.rings(key)
    links = []
    for p, q in plan.gates(key):
        links.append({mouth(p, q, rings)[0], mouth(q, p, rings)[0]})
    found = {0}
    for _ in rings:
        for link in links:
            if found & link:
                found.update(link)
    return sorted(set(range(len(rings))) - found)


def audit():
    overlaps, closed = [], {}
    yards = 0
    for key in plan.LOTS:
        for other in plan.candidates(key):
            if other > key:
                area = intersection(key, other)
                if area > 0.01:
                    overlaps.append((round(area, 4), key, other))
        if len(plan.rings(key)) > 1:
            yards += len(plan.rings(key)) - 1
            missing = missing_exits(key)
            if missing:
                closed[key] = missing
    return dict(lots=len(plan.LOTS), yards=yards, unlinked=closed, overlaps=sorted(overlaps, reverse=True))


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
