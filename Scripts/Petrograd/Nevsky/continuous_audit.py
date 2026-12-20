"""Recount coverage on the initial one-metre survey. Never infer age from a footprint."""

import json
from collections import Counter
from math import dist
from continuous_plan import ADDITIONS, STAGES, rings, gates, roads, source, outline
from infill_plan import LOTS, walls, streets, quarter_roads, apron, quarter_ground, edge_support
from north_plan import HOUSES, survey, geography, strip
from expansion.coverage_grid import WORK, spans, W, H, WEST, NORTH, DOC
from geography import local


def mark(layer, loops):
    for a, b in spans(loops):
        layer[a:b] = bytes([1]) * (b - a)


def baseline():
    built, ground, green, river = [
        bytearray((WORK / (k + ".bin")).read_bytes()) for k in ["built", "ground", "green", "water"]
    ]
    paving = bytearray(len(built))
    for loops in geography()[0]:
        mark(ground, loops)
    for ring in [apron(), *edge_support().values(), *quarter_ground().values()]:
        mark(ground, [ring])
    for _, ref, *_ in HOUSES:
        mark(built, outline(ref))
    for key in ("D01", "D11", "D12"):
        mark(built, survey()[key])
    for ref in ("r1502550", "w28691689", "w28691685", "w105218767", "r1025845"):
        mark(built, outline(ref))
    for k in LOTS:
        mark(built, walls(k))
    for _, line, width in streets() + quarter_roads():
        mark(paving, [strip(line, width)])
    return built, ground, green, river, paving


def footprint(ground, river, stages):
    from continuous_plan import shore, surveyed, DECKS

    for s in stages:
        land, water, _ = shore(s)
        for r in land:
            mark(ground, [r])
        for r in water:
            mark(river, [r])
        if s in DECKS:
            mark(ground, [surveyed(DECKS[s][0])])


def summary(stages):
    built, ground, green, river, paving = baseline()
    count = lambda arr: len(arr) - arr.count(0)
    result = {
        "survey": dict(W=W, H=H, west=WEST, north=NORTH, cell_m=1),
        "initial_support_m2": count(ground),
        "by_stage": {},
    }
    known = {c["ref"] for c in LOTS.values()} | {ref for _, ref, *_ in HOUSES}
    for s in stages:
        selected = [k for k in ADDITIONS if k[4] == s]
        length = sum(dist(a, b) for title, line, w in roads(s) for a, b in zip(line, line[1:]))
        previous = count(built)
        for k in selected:
            known.add(ADDITIONS[k]["ref"])
            mark(built, rings(k))
        result["by_stage"][s] = dict(
            outlines=len(selected),
            yards=sum(len(rings(k)) - 1 for k in selected),
            through_gates=sum(len(gates(k)) for k in selected),
            road_axis_m=round(length, 1),
            additional_roof_m2=count(built) - previous,
        )
    footprint(ground, river, stages)
    pending = []
    for ref, feature in source().items():
        p = feature["properties"]
        if ref in known or p["kind"] != "building" or not p["central"]:
            continue
        loops = [list(map(local, loop[:-1])) for loop in feature["geometry"]["coordinates"]]
        cells = list(spans(loops))
        total = sum(b - a for a, b in cells)
        if not total:
            continue
        filled = sum((b - a) - built[a:b].count(0) for a, b in cells) / total
        if filled >= 0.9:
            continue
        if p["edge"]:
            reason = "edge"
        elif filled > 0.0:
            reason = "partial"
        elif any(any(green[a:b]) or any(river[a:b]) for a, b in cells):
            reason = "park_or_water"
        elif any(0 in ground[a:b] for a, b in cells):
            reason = "support"
        elif ref in ("w222751438", "r6598561", "w66583072"):
            reason = "late"
        elif total < 100:
            reason = "minor"
        else:
            reason = "review"
        pending.append(
            dict(
                id=ref,
                sector=p["sector"],
                address=p.get("address"),
                area=total,
                coverage=round(filled, 3),
                reason=reason,
            )
        )
    result["support_m2"] = count(ground)
    result["pending_counts"] = dict(Counter(p["reason"] for p in pending))
    result["modern_footprints_for_review"] = sorted(pending, key=lambda r: -r["area"])
    return result


if __name__ == "__main__":
    data = summary(STAGES)
    (DOC / "Continuous_audit.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    print({k: v for k, v in data.items() if k != "modern_footprints_for_review"})
