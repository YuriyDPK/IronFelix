"""Draw stage B infill in the existing geographic frame, in 128 m tiles."""

import json
import math
from pathlib import Path

from modules import Batch, ROAD, RIVER, Wall

HERE = Path(__file__).resolve().parent
ANGLE = math.radians(13.3)


def point(east, north):
    c, s = math.cos(ANGLE), math.sin(ANGLE)
    return c * east - s * north, -s * east - c * north


def surface(key, rectangles, water=False):
    batch = Batch()
    for east0, north0, east1, north1 in rectangles:
        if east1 <= east0 or north1 <= north0:
            raise ValueError((key, east0, north0, east1, north1))
        wall = Wall(batch, point(east0, north0), point(east1, north0))
        # Positive local wall Y points south in the Nevsky drawing.
        wall.block(0, wall.length, north0 - north1, 0,
                   -3.58 if water else -0.48, -3.55 if water else -0.03,
                   RIVER if water else ROAD, not water)
    return batch


def batches():
    data = json.loads((HERE / "castle_terrain.json").read_text())
    for water, section in ((False, "ground"), (True, "water")):
        for tile, rects in data[section].items():
            east, north = (int(x) for x in tile.split("_"))
            prefix = "DWater" if water else "DGround"
            yield prefix + tile, surface(tile, rects, water), point(east * 128, north * 128)
