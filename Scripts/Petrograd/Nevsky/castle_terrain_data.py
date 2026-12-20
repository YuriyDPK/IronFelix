"""Derive ground infill from the reviewed, metre-resolution survey masks.

This writes only a reproducible text input for the stage B generator. The
mask source hashes make it possible to detect a changed accepted baseline.
"""

import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "expansion"))
from coverage_grid import H, W, WORK, cell, spans
from geography import local

WEST, SOUTH, EAST, NORTH = 1190, 15, 1825, 550
TILE = 128


def rectangles_for(allowed):
    active, rectangles = {}, []
    for north in range(SOUTH, NORTH):
        runs, start = [], None
        for east in range(WEST, EAST + 1):
            pos = cell(east + 0.5, north + 0.5) if east < EAST else None
            allowed_cell = pos is not None and allowed(pos)
            if allowed_cell and start is None:
                start = east
            if not allowed_cell and start is not None:
                runs.append((start, east))
                start = None
        current = {run: active.get(run, north) for run in runs}
        rectangles.extend((a, active[(a, b)], b, north) for a, b in active if (a, b) not in current)
        active = current
    rectangles.extend((a, start, b, NORTH) for (a, b), start in active.items())
    return rectangles


def tile_rectangles(rectangles):
    tiles = defaultdict(list)
    for x0, y0, x1, y1 in rectangles:
        for tx in range(x0 // TILE, (x1 - 1) // TILE + 1):
            for ty in range(y0 // TILE, (y1 - 1) // TILE + 1):
                tiles[(tx, ty)].append([
                    max(x0, tx * TILE), max(y0, ty * TILE),
                    min(x1, (tx + 1) * TILE), min(y1, (ty + 1) * TILE),
                ])
    return {f"{x}_{y}": sorted(rows) for (x, y), rows in sorted(tiles.items())}


def build():
    masks = {k: (WORK / (k + ".bin")).read_bytes() for k in ("ground", "green", "water", "islands")}
    hashes = {k: hashlib.sha256(v).hexdigest() for k, v in masks.items()}
    # Keep the contemporary restored Voskresensky canal out of the 1917 plan.
    features = json.loads((HERE.parents[2] / "Docs/Historical/Completion_A.geojson").read_text())["features"]
    river = bytearray(W * H)
    for feature in features:
        if feature["properties"]["osm"] not in {"r1201708", "r1201709"}:
            continue
        rings = [[local(p) for p in ring] for ring in feature["geometry"]["coordinates"]]
        for a, b in spans(rings):
            river[a:b] = b"\x01" * (b - a)
    assert any(river), "River polygons missing"
    gap = bytearray(W * H)
    for north in range(SOUTH, NORTH):
        for east in range(WEST, EAST):
            pos = cell(east + 0.5, north + 0.5)
            if masks["islands"][pos] and not any(
                masks[k][pos] for k in ("ground", "green", "water")
            ) and not river[pos]:
                gap[pos] = 1

    def ground_cell(pos):
        if gap[pos]:
            return True
        # A metre beneath the accepted surface closes rasterisation wedges.
        # Never enlarge the surface into rivers or off the island.
        return (masks["islands"][pos] and not river[pos] and not masks["water"][pos]
                and (masks["ground"][pos] or masks["green"][pos])
                and any(0 <= n < len(gap) and gap[n] for n in (pos - 1, pos + 1, pos - W, pos + W)))

    ground = rectangles_for(ground_cell)
    water = rectangles_for(lambda p: river[p] and not any(
        masks[k][p] for k in ("ground", "green", "water")
    ))
    out = {
        "baseline": "/Game/Maps/Petrograd/Main/Petrograd_Blockout at 3af470b",
        "method": "1 metre unbuilt land cells and a one-cell underlap below existing ground; bounds are east/north metres",
        "extent": [WEST, SOUTH, EAST, NORTH],
        "tile_m": TILE,
        "mask_sha256": hashes,
        "ground": tile_rectangles(ground),
        "water": tile_rectangles(water),
    }
    (HERE / "castle_terrain.json").write_text(json.dumps(out, indent=2) + "\n")
    print("CASTLE_GROUND", len(out["ground"]), sum(map(len, out["ground"].values())), len(ground))
    print("CASTLE_WATER", len(out["water"]), sum(map(len, out["water"].values())), len(water))


if __name__ == "__main__":
    build()
