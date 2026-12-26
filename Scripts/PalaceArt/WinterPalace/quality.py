"""Check a full WP17 manifest against its approved portico, without opening UE.

Usage: python3 -B quality.py <exterior-layout.json> <pilot-layout.json>
The result reports raw LOD0 triangles, not Nanite visibility or GPU memory.
"""

import argparse
from collections import Counter
import json
from math import atan2, cos, degrees, dist, isfinite, radians, sin
from pathlib import Path
import sys

NEVSKY = Path(__file__).resolve().parents[2] / "Petrograd/Nevsky"
SHELL_SLOTS = ["Lime", "Reveal", "Trim", "Zinc"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def numbers(values, size):
    return len(values) == size and all(
        type(v) in (float, int) and isfinite(v) for v in values
    )


def survey_frame():
    # Project survey in metres. Convert once, independently from the Blender file.
    sys.path.insert(0, str(NEVSKY))
    from palace_data import survey

    ring = survey()["PWinter"][0]
    a = radians(13.3)
    xy = [
        (
            -sin(a) * (x - 200) - cos(a) * (y - 26),
            cos(a) * (x - 200) - sin(a) * (y - 26),
        )
        for x, y in ring
    ]
    origin = xy[0]
    lo = [min(q) - q[0] for q in zip(*xy)]
    hi = [max(q) - q[0] for q in zip(*xy)]
    p, q = xy[44], xy[48]
    center = [50 * (u + v) for u, v in zip(p, q)] + [0]
    yaw = degrees(atan2(q[1] - p[1], q[0] - p[0]))
    return center, yaw, [100 * origin[0], 100 * origin[1], 0], lo, hi


def placement(p):
    require(len(p) in (5, 7) and numbers(p, len(p)), f"Invalid transform {p!r}")
    sx, sy, sz = p[4:] if len(p) == 7 else (p[4],) * 3
    require(min(sx, sy, sz) > 0, f"Non-positive scale {p}")
    return (
        *[round(v, 2) for v in p[:3]],
        round(p[3] % 360, 4) % 360,
        round(sx, 6),
        round(sy, 6),
        round(sz, 6),
    )


def check(layout, pilot):
    center, yaw, origin, lo, hi = survey_frame()
    for doc in (layout, pilot):
        require(
            numbers(doc["center"], 3) and dist(doc["center"], center) < 0.2,
            "Portico centre moved",
        )
        require(abs((doc["yaw"] - yaw + 180) % 360 - 180) < 0.001, "Facade yaw changed")
    require(layout["original"] == pilot["original"], "Source PWinter hash changed")
    require(abs(layout["extent"] - pilot["extent"]) < 0.001, "Portico extent changed")
    models = layout["models"]
    shell = models["Shell"]
    require(sorted(shell["slots"]) == SHELL_SLOTS, "Unexpected shell material slots")
    require(
        len(shell["places"]) == 1
        and placement(shell["places"][0]) == placement([*origin, 0, 1]),
        "Shell must stay on the original building pivot",
    )
    require(shell["collision"] > 0, "No collision hulls on shell")
    require("bounds_m" in shell, "Export local shell bounds_m in metres")
    low, high = shell["bounds_m"]
    require(numbers(low, 3) and numbers(high, 3), "Missing or non-finite shell bounds")
    # Include shallow porch/column projection. An offset shell and an inverted
    # north/south axis must not pass even if the overall dimensions look right.
    for j in (0, 1):
        require(
            lo[j] - 9 <= low[j] <= lo[j] + 3 and hi[j] - 3 <= high[j] <= hi[j] + 9,
            f"Shell axis {j} measured {low[j]:.2f}..{high[j]:.2f} m, "
            f"survey {lo[j]:.2f}..{hi[j]:.2f} m",
        )
    require(
        -5 <= low[2] <= 0.5 and 20 <= high[2] <= 60,
        f"Unexpected shell elevations {low[2]}..{high[2]} m",
    )
    require(
        not models.get("Crest", {}).get("places"), "The 1917 south crest must be absent"
    )
    pilot_keys = Counter(
        (k, placement(p))
        for k, v in pilot["models"].items()
        if k not in ("Shell", "Crest")
        for p in v["places"]
    )
    require(
        sum(pilot_keys.values()) == 177,
        "Wrong pilot baseline, expected 177 retained placements",
    )
    retained = Counter()
    seen = {}
    duplicates = []
    report = {}
    for key, m in models.items():
        n = len(m["places"])
        require(
            (n > 0 or key == "Crest")
            and type(m["triangles"]) is int
            and m["triangles"] > 0,
            f"{key} empty asset",
        )
        require(
            m["slots"] and all(m["slots"]) and len(m["slots"]) == len(set(m["slots"])),
            f"{key} invalid material slots",
        )
        require(m["hash"], f"{key} missing hash")
        require(
            type(m["collision"]) is int and m["collision"] >= 0,
            f"{key} invalid hull count",
        )
        for i, p in enumerate(m["places"]):
            t = placement(p)
            identity = (m["hash"], t)
            if identity in seen:
                duplicates.append([seen[identity], (key, i), t])
            seen[identity] = (key, i)
            retained[(key, t)] += 1
            if key != "Shell":
                # All module anchors must be within the building and its projections.
                x, y, z = [(v - ref) / 100 for v, ref in zip(t[:3], origin)]
                require(
                    lo[0] - 12 <= x <= hi[0] + 12
                    and lo[1] - 12 <= y <= hi[1] + 12
                    and -5 <= z <= 60,
                    f"{key}[{i}] outside palace bounds: {p}",
                )
        report[key] = dict(
            instances=n, triangles=m["triangles"], lod0=n * m["triangles"]
        )
    missing = pilot_keys - retained
    require(
        not missing, f"{sum(missing.values())} missing pilot items: {list(missing)[:3]}"
    )
    require(not duplicates, f"{len(duplicates)} duplicate placements: {duplicates[:6]}")
    sculptures = [
        placement(t)[:3]
        for key in (
            "Armature",
            "StatueA",
            "StatueB",
            "StatueC",
            "Draped",
            "Bearded",
            "CrestVase",
            "Urn",
        )
        for t in models[key]["places"]
    ]
    require(len(sculptures) == 177, "Check roofline schedule")
    clearance = min(
        dist(p, q) for i, p in enumerate(sculptures) for q in sculptures[:i]
    )
    require(clearance > 200, "Roof ornaments share a pedestal")
    require(sum(retained.values()) > 178, "No new exterior placements")
    ranked = sorted(report.items(), key=lambda item: -item[1]["lod0"])
    return dict(
        pilot_placements=177,
        duplicates=0,
        roofline_items=len(sculptures),
        closest_roofline_anchors_m=round(clearance / 100, 3),
        shell_dimensions_m=[round(b - a, 3) for a, b in zip(low, high)],
        shell_hulls=shell["collision"],
        models=len(report),
        instances=sum(v["instances"] for v in report.values()),
        unique_lod0_triangles=sum(v["triangles"] for v in report.values()),
        instanced_lod0_triangles=sum(v["lod0"] for v in report.values()),
        by_module=dict(ranked),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("exterior", type=Path)
    cli.add_argument("pilot", type=Path)
    args = cli.parse_args()
    result = check(
        json.loads(args.exterior.read_text()), json.loads(args.pilot.read_text())
    )
    print(json.dumps(result, indent=2))
