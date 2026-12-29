"""Audit only. Never change the infrastructure manifest, the street graph or the shared terrain."""

import hashlib, json, os, math, sys
from pathlib import Path

src = Path(__file__).resolve().parent
repo = src.parents[2]
sys.path.insert(0, str(repo / "Scripts/Petrograd/Nevsky"))
from siteplan import OFFSET, GEO_SHA, east, uv, local, en, ue, monuments
from walk import routes

out = repo / "Saved/KazanCathedral"
path = Path(
    os.environ.get(
        "KC17_GEOGRAPHY",
        "/private/tmp/ironfelix-city-infrastructure/Docs/CityInfrastructure/Geography.json",
    )
)
geo = json.loads(path.read_text())
stamp = hashlib.sha256(path.read_bytes()).hexdigest()
assert stamp == GEO_SHA, "Recheck new CI17 source before placing"
assert tuple(geo["frame"]["offset"]) == OFFSET
data = json.loads((out / "layout.json").read_text())
bank = [uv(local(p)) for p in east["left"]]


def distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(
        0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx**2 + dy**2 + 1e-14))
    )
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def gap(p):
    return min(distance(p, a, b) for a, b in zip(bank, bank[1:]))


joins = data["lots"]["joins"]
result = dict(
    sha256=stamp,
    schema=geo["schema"],
    joins=joins,
    bank_clearance_m={
        "east_pier": gap((-56.99, 78.74)),
        "east_attic": gap((-57.72, 79.52)),
        "Kutuzov_fence": gap((monuments["Kutuzov"][0] - 7.19, monuments["Kutuzov"][1])),
    },
    street_responsibility="coordinator",
    replace_only=["EKazan", "EColonnade"],
    keep=["EWest", "EEast", "ECanal"],
    routes={k: dict(local_m=v, ue_cm=[ue(*p) for p in v]) for k, v in routes().items()},
)
print(result["bank_clearance_m"])
for key, q in joins.items():
    x, y, z = q["ue_cm"]
    assert (
        math.dist((y / 100 - OFFSET[1], x / 100 - OFFSET[0]), en(*q["local_m"][:2]))
        < 0.001
    )
assert min(result["bank_clearance_m"].values()) > 0.01
(out / "seams.json").write_text(json.dumps(result, indent=2))
