"""Audit only. The ground, Nevsky, quay and Police Bridge are outside STG17."""

from pathlib import Path
import math, json, os, sys, hashlib

src = Path(__file__).resolve().parent
repo = src.parents[2]
sys.path.insert(0, str(repo / "Scripts/Petrograd/Nevsky"))
from siteplan import OFFSET, GEO_SHA, ue, OUT, IN, entries, local, uv, modern, east
from walk import routes

out = repo / "Saved/StroganovPalace"
path = Path(
    os.environ.get(
        "STG17_GEOGRAPHY",
        "/private/tmp/ironfelix-city-infrastructure/Docs/CityInfrastructure/Geography.json",
    )
)
geo = json.loads(path.read_text())
stamp = hashlib.sha256(path.read_bytes()).hexdigest()
assert stamp == GEO_SHA and tuple(geo["frame"]["offset"]) == OFFSET, (
    "Recheck new CI17 source before placing"
)
plan = json.loads((out / "layout.json").read_text())
assert plan["frame"]["CI17_sha256"] == stamp
assert set(plan["legacy"]) == {"E17"}
for k, q in plan["lots"]["joins"].items():
    assert math.dist(ue(*q["local_m"]), q["ue_cm"]) < 0.002, k
for wall in (OUT, IN):
    for p in wall:
        assert (
            math.dist(p, uv((ue(*p)[1] / 100 - OFFSET[1], ue(*p)[0] / 100 - OFFSET[0])))
            < 0.00001
        )
# The two cadastral outlines have the same endpoints in reverse order.
party = [uv(local(p)) for p in east["E19"][0][:2]]
assert max(math.dist(p, q) for p, q in zip(party, (OUT[6], OUT[5]))) < 0.001
bridge = [uv(local(p)) for p in modern["NEV-bridge"][0]]
west_limit = json.loads((out / "checks.json").read_text())["bounds_local_m"][1][0]
gap = min(x for x, y in bridge) - west_limit
assert gap > 0
# Compare every story marker with an actual detachable frame and an approach.
doorways = [p[:3] for k in ("Lobby", "StreetDoor") for p in plan["models"][k]["places"]]
errors = {}
for label, v in entries.items():
    error = min(math.dist(p[:2], v["ue_cm"][:2]) for p in doorways)
    distance, route = min(
        (math.dist(v["local_m"][:2], p[:2]), k)
        for k, w in routes().items()
        for p in [w[0], w[-1]]
    )
    assert error < 1 and distance < 1.6, (label, error, route, distance)
    errors[label] = dict(xy_error_cm=error, route=route, distance_m=distance)
result = dict(
    party_wall_local_m=party,
    bridge_clearance_lower_bound_m=gap,
    door_approaches=errors,
    schema=geo["schema"],
    sha256=stamp,
    joins=plan["lots"]["joins"],
    portals=entries,
    replace_only=["E17"],
    keep=["E19", "NEV-bridge", "EWest", "EEast", "moika"],
    source_geometry="modern.geojson at the Police Bridge, Nevsky and quay; east.geojson at r1028087; CI17 frame and grade only.",
    verified_level_origin=ue(0, 0),
    routes={k: dict(local_m=v, ue_cm=[ue(*p) for p in v]) for k, v in routes().items()},
    bridge_edge_local=[uv(local(p)) for p in modern["NEV-bridge"][0]],
)
(out / "seams.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
print("STG17_SEAMS", result["schema"], result["verified_level_origin"])
