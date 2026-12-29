"""Read-only dependencies of the pilot and its old HLOD cells. No package edits."""

from pathlib import Path
import hashlib, json, os, re
from walk import out, routes, world

pilot = Path(os.environ["NG17_PROJECT"]).resolve()
ci = Path(
    os.getenv(
        "NG17_GEOGRAPHY",
        "/private/tmp/ironfelix-city-infrastructure/Docs/CityInfrastructure/Geography.json",
    )
)
plan = json.loads((out / "layout.json").read_text())
geo = json.loads(ci.read_text())
sha = hashlib.sha256(ci.read_bytes()).hexdigest()
assert sha == plan["frame"]["CI17_sha256"] and geo["frame"]["scale"] == 1
assert geo["frame"]["offset"] == plan["frame"]["offset"]
assert geo["elevation_m"]["walk"] * 100 == plan["frame"]["walk_cm"]
base = Path("Content/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout")
ids = {
    "01": ("7/42/TGJEUI9TLIZIGQM2BYX5WI", "0/RC/ZXF5BT1J41JOC22T0Y6OQH", "L0_X-1_Y-2"),
    "02": ("3/DI/OR46E89LOH98I7R6FPW3E5", "E/OO/YKXXPC141Y3KYMLLRPQFEV", "L0_X0_Y-2"),
    "PGuard": (
        "8/IO/8C31XUTFAHBKNTLPVQRY74",
        "E/KP/DSRM6T7XYB29PN1ML3YXOO",
        "L0_X3_Y0",
    ),
}


def inspect(name, marker, mesh):
    path = base / (name + ".uasset")
    data = (pilot / path).read_bytes()
    assert marker.encode() in data and mesh.encode() in data, path
    slots = sorted(
        {m.decode() for m in re.findall(rb"/Game/Environment/[\w/-]+/MI_[\w]+", data)}
    )
    return dict(
        package=str(path),
        sha256=hashlib.sha256(data).hexdigest(),
        material_references=slots,
    )


baseline = {}
for key, (a, b, cell) in ids.items():
    mesh = plan["legacy"][key]["path"]
    baseline[key] = dict(
        cell=cell,
        actor=inspect(a, "NEV_ID_" + key, mesh),
        proxy=inspect(b, "MainPartition_" + cell, mesh),
    )
seams = dict(
    sha256=sha,
    schema=geo["schema"],
    frame=geo["frame"],
    elevation_m=geo["elevation_m"],
    before=baseline,
    routes={
        k: dict(
            local_m=v,
            ue_cm=[world(plan, (*p[:2], geo["elevation_m"]["walk"])) for p in v],
        )
        for k, v in routes().items()
    },
    frontages_ue_cm={
        k: [world(plan, (*p, 0)) for p in v] for k, v in plan["lots"]["survey"].items()
    },
    streaming={
        "PGuard": "resident, asset LOD only",
        "01": "spatial, instance HLOD",
        "02": "spatial, instance HLOD",
    },
    coordinator="Retire the 3 pilot IDs before activation. Refresh affected shared proxies, preserve other contributors.",
)
(out / "seams.json").write_text(json.dumps(seams, indent=2))
print(
    "NG17_SEAMS",
    sha,
    len(seams["routes"]),
    baseline["PGuard"]["actor"]["material_references"],
)
