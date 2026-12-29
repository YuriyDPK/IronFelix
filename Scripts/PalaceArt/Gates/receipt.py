"""Reconcile editor saves and tests with the original handoff. Emits no local paths."""

import json, sys, math
from pathlib import Path

src = Path(__file__).resolve().parent
repo = src.parents[2]
pool = repo / "Saved/Gates"


def load(p):
    return json.loads(p.read_text())


building = pool / "Install02"
check = pool / sys.argv[1]
hlod = repo / "Saved/FullCity/NG17Cells01"
a = load(building / "actors.json")
b = load(check / "actors.json")
assert a.keys() == b.keys()
for label, old in a.items():
    current = b[label]
    assert current["guid"] == old["guid"] and current["mesh"] == old["mesh"]
    assert math.dist(current["position"][:3], old["position"][:3]) < 0.05
assert not load(hlod / "result.json")["stale"]
units = {}
for p in sorted((pool / "People").glob("P??")):
    spec = load(p / "spec.json")
    rig = load(p / "unreal.json")
    assert rig["lods"] == 3 and rig["units"]["factor"] == 1
    for bone, loc in rig["sample"][0].items():
        assert math.dist(loc, rig["sample"][3][bone]) < 0.1
    units[p.name] = dict(
        source_hash=spec["input"],
        bones=spec["bones"],
        tris=spec["triangles"],
        height=spec["height"],
        body=rig["mesh"],
        lods=rig["lods"],
    )
assert len(units) == 24
cast = load(check / "cast.json")
assert (
    len(cast)
    == len({v["guid"] for v in cast.values()})
    == len({v["mesh"] for v in cast.values()})
    == 24
)
paths = load(check / "lanes.json")
assert not paths["errors"]
out = repo / "Docs/Historical/Gates/Installed.json"
d = dict(
    map="/Game/Maps/Petrograd/Main/Petrograd_Blockout",
    buildings={k: v["guid"] for k, v in b.items()},
    trim=load(check / "retained.json"),
    hlod=load(hlod / "result.json"),
    passages=load(check / "passages.json"),
    crowd=cast,
    vehicles=load(check / "transport.json") if (check / "transport.json").is_file() else {},
    rigs=units,
    lanes=len(paths["ready"]),
    probes=sum(len(r["points"]) for r in paths["ready"].values()),
    walk_m=round(sum(r["meters"] for r in cast.values()), 1),
)
out.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
print(
    d["lanes"],
    d["probes"],
    d["walk_m"],
    {k: v for k, v in d["passages"].items() if not v or v["offset_cm"]},
)
