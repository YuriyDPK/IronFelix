"""Both HUD maps use the same local, oriented footprints. Never project world AABBs twice."""

import json, math
from pathlib import Path

src = Path(__file__).resolve().parents[2] / "Docs/Historical"


def read(p):
    return json.loads((src / p).read_text())


def replaced():
    if not (src / "Districts/Inputs.json").exists():
        return set()
    pf = read("Putilov/Existing.json")
    obsolete = {"FExtXTrainHall0", "FExtXFinland"}
    for part in pf["blocks"].values():
        obsolete.update(part["intersects"])
    return obsolete - {"FExtXFactoryChurch"}


def district_plan(point, poly, stroke, block, monument, edge, water, bridge):
    def footprint(at, yaw, bounds, scale, fill):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        ring = []
        for i, j in [(0, 0), (1, 0), (1, 1), (0, 1)]:
            x, y = bounds[i][0] * scale[0], bounds[j][1] * scale[1]
            north = (at[0] + c * x - s * y) / 100 - 71.31259812982518
            east = (at[1] + s * x + c * y) / 100 + 188.65448138852693
            ring.append(point(east, north))
        poly(ring, fill)
        stroke(ring + [ring[0]], 0.54, edge)

    fs = read("FinlandStation/manifest.json")
    for row in fs["placements"]:
        k = row["id"]
        if k in ("Pavilion", "Spine", "Tenement", "Office", "Workshop", "Warehouse"):
            footprint(
                row["at"],
                row["yaw"],
                fs["assets"][k]["bounds"],
                row["scale"],
                monument if row["zone"] == "Terminal" else block,
            )
    pf = read("Putilov/layout.json")["models"]
    for k, m in pf.items():
        if k.startswith(("Deck", "Range", "W_House")) or k in (
            "W_Tavern",
            "W_Trades",
            "Keeper",
            "Clockhouse",
            "Office",
        ):
            for x, y, z, yaw, pitch, scale in m["places"]:
                footprint(
                    (x, y),
                    yaw,
                    m["bounds_cm"],
                    [scale, 1],
                    monument if k.startswith("Deck") or k == "Office" else block,
                )
    from runpy import run_path

    layout = run_path(str(src.parents[1] / "Scripts/PalaceArt/Putilov/paths.py"))
    for x, y, a, b in layout["basins"]:
        for start, end, color in [(x, a, water)] + [
            (lo, hi, bridge) for lo, hi in layout["crossings"]
        ]:
            footprint(
                pf["Channel"]["places"][0],
                pf["Channel"]["places"][0][3],
                [
                    [100 * (start - 282), 100 * (y - 124)],
                    [100 * (end - 282), 100 * (b - 124)],
                ],
                [1, 1],
                color,
            )


def station_marker(points):
    """Reuse the central historical gate in the FCityMap::ToMap projection."""
    x, y, _ = read("FinlandStation/interfaces.json")["gates_cm"][1]
    matches = [p for p in points if p[2] == "Финляндский вокзал"]
    assert len(matches) == 1
    matches[0][:2] = [round(y * 0.01, 3), round(-x * 0.01, 3)]
