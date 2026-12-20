"""Conservative 2D route screening. Unreal collision and PIE remain mandatory."""

import json
import math
import sys
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "expansion"))
from coverage_grid import WORK, cell
from geography import local
from north_plan import BRIDGES, HOUSES, geography, outline

WEST, SOUTH, EAST, NORTH, STEP = 430, -200, 1810, 1280, 2
WIDTH, HEIGHT = (EAST - WEST) // STEP, (NORTH - SOUTH) // STEP


def index(east, north):
    x, y = int((east - WEST) // STEP), int((north - SOUTH) // STEP)
    return y * WIDTH + x if 0 <= x < WIDTH and 0 <= y < HEIGHT else None


def build():
    support = bytearray(WIDTH * HEIGHT)
    blocked = bytearray(WIDTH * HEIGHT)
    old_ground = (WORK / "ground.bin").read_bytes()
    old_build = (WORK / "built.bin").read_bytes()
    for y in range(HEIGHT):
        for x in range(WIDTH):
            pos = cell(WEST + STEP * x + 1, SOUTH + STEP * y + 1)
            support[y * WIDTH + x] = bool(old_ground[pos])
            blocked[y * WIDTH + x] = bool(old_build[pos])
    features = json.loads((HERE / "expansion/survey.geojson").read_text())["features"]
    objects = json.loads((HERE.parents[2] / "Docs/Historical/Castle_B_register.json").read_text())[
        "objects"
    ]

    def paint(rings, array):
        for y in range(HEIGHT):
            # Scan a horizontal row through the entire ring with even/odd holes.
            n = SOUTH + y * STEP + 1
            cuts = []
            for ring in rings:
                for (e0, n0), (e1, n1) in zip(ring, ring[1:] + ring[:1]):
                    if (n0 > n) != (n1 > n):
                        cuts.append(e0 + (n - n0) * (e1 - e0) / (n1 - n0))
            cuts.sort()
            for a, b in zip(cuts[::2], cuts[1::2]):
                for x in range(
                    max(0, math.ceil((a - WEST - 1) / STEP)), min(WIDTH, math.ceil((b - WEST - 1) / STEP))
                ):
                    array[y * WIDTH + x] = 1

    def local_rings(geom):
        return [list(map(local, r[:-1])) for r in geom["coordinates"]]

    for rings in geography()[0]:
        paint(rings, support)
    for _, ref, *_ in HOUSES:
        paint(outline(ref), blocked)
    for feature in features:
        if feature["id"] in BRIDGES:
            paint(local_rings(feature["geometry"]), support)
        if feature["id"] in {"D01", "D11", "D12"}:
            paint(local_rings(feature["geometry"]), blocked)
    for obj in objects:
        if obj["id"] in {"r1502550", "w28691689", "w28691685", "w105218767", "r1025845"}:
            paint(local_rings(obj["geometry"]), blocked)
    return support, blocked


def screen():
    support, blocked = build()
    start = index(1100, 80)
    assert support[start] and not blocked[start], "Start point is not an open surface"
    visited = bytearray(WIDTH * HEIGHT)
    visited[start] = 1
    queue = deque([start])
    while queue:
        current = queue.popleft()
        x, y = current % WIDTH, current // WIDTH
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if not (0 <= nx < WIDTH and 0 <= ny < HEIGHT):
                continue
            nxt = ny * WIDTH + nx
            if not visited[nxt] and support[nxt] and not blocked[nxt]:
                visited[nxt] = 1
                queue.append(nxt)
    # Nearby open samples, not paths through the structures themselves.
    for name, e, n in (
        ("Approach", 1435, 210),
        ("CastleSouth", 1420, 270),
        ("MikhailBridge", 1294, 419),
        ("FirstEngineer", 1425, 500),
        ("Panteleimon", 1454, 539),
        ("PanteleimonEast", 1481, 548),
        ("Field", 979, 686),
        ("Garden", 1273, 780),
        ("Million", 745, 779),
        ("Upper", 1112, 1068),
        ("Laundry", 1351, 1175),
        ("Lower", 1323, 462),
    ):
        samples = [index(e + dx, n + dy) for dx in range(-12, 13, 2) for dy in range(-12, 13, 2)]
        count = sum(visited[i] for i in samples if i is not None)
        print("CASTLE_ROUTE_2D", name, count)
        assert count, name
    print("CASTLE_ROUTE_VISITED", sum(visited))


if __name__ == "__main__":
    screen()
