"""Shared metre grid. Index by cell centre, with north up in every output."""

from math import ceil, sin, cos, radians
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
WORK = ROOT / "Saved/Completion"
DOC = ROOT / "Docs/Historical"
WEST, SOUTH, EAST, NORTH = -745, -930, 1825, 1290
W, H = EAST - WEST, NORTH - SOUTH
DX = 200 * cos(radians(13.3)) - 26 * sin(radians(13.3))
DY = 200 * sin(radians(13.3)) + 26 * cos(radians(13.3))


def cell(e, n):
    if WEST <= e < EAST and SOUTH < n <= NORTH:
        return int(NORTH - n) * W + int(e - WEST)


def spans(rings):
    """Even/odd scan conversion, clipped and half-open, holes included."""
    cuts = {}
    for ring in rings:
        for i, (x, y) in enumerate(ring):
            u, v = ring[i - 1]
            if y == v:
                continue
            start = max(0, ceil(NORTH - max(v, y) - 0.5))
            stop = min(H, ceil(NORTH - min(v, y) - 0.5))
            if start >= stop:
                continue
            slope = (u - x) / (v - y)
            for row in range(start, stop):
                cuts.setdefault(row, []).append(
                    ceil(x - WEST - 0.5 + (NORTH - row - 0.5 - y) * slope)
                )
    for row, xs in cuts.items():
        xs.sort()
        if len(xs) % 2:
            raise ValueError("unpaired intersection")
        for a, b in zip(xs[::2], xs[1::2]):
            if min(b, W) > max(a, 0):
                yield row * W + max(a, 0), row * W + min(b, W)
