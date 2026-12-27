"""Extract only AP17's survey rings and the reference anchors from the full local checkout."""

import sys, json, hashlib
from pathlib import Path
from math import sin, cos, radians, dist

base = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(base / "Scripts/Petrograd/Nevsky"))
from continuous_plan import rings, surveyed
from castle_terrain import point
from north_plan import source
from geography import local

mfile = base / "Saved/Continuous/X/Full/imported.json"
current = json.loads(mfile.read_text())
path = Path(__file__).with_name("survey.json")


def draw(p):
    return [round(v, 6) for v in point(*p)]


def get(k):
    return [draw(q) for q in surveyed(k)]


def digest(p):
    return hashlib.sha256((base / p).read_bytes()).hexdigest()


keys = ["Anichkov", "Cabinet", "West", "East", "Stable", "WingK", "WingZ"]
data = {k: [draw(p) for p in rings("FExtB" + k)[0]] for k in keys}
data.update(
    CabinetSouth=get("r1517637"),
    Link=get("w456266462"),
    Garden=get("r1770781"),
    Bridge=get("r5537267"),
    Bank=get("r1201709")[160:168],
)
data["legacy"] = {
    k: {
        "mesh": current[k]["mesh"],
        "path": current[k]["path"],
        "pivot": current[k]["location"],
        "tag": "NEV_ID_" + k,
        "keep_guid": True,
    }
    for k in ["FExtB" + n for n in keys + ["Bridge", "Gardens", "Trees"]]
    + ["FBlockr1517637"]
}
data["inputs"] = {
    p: digest(p)
    for p in [
        "Scripts/Petrograd/Nevsky/" + k
        for k in [
            "continuous.tsv",
            "continuous_plan.py",
            "geography.py",
            "castle_terrain.py",
            "north_plan.py",
        ]
    ]
    + ["Docs/Historical/Completion_A.geojson"]
}
if "--create" in sys.argv and not path.exists():
    path.write_text(json.dumps(data, indent=2) + "\n")
assert json.loads(path.read_text()) == data
print(
    "AP17 checked 7 FExtB buildings, southern Cabinet, colonnade, garden, bridge and bank"
)
