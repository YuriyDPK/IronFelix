"""Read-only dependencies of the pilot and its old HLOD cells. No package edits."""

from pathlib import Path
import hashlib, json, os, re
from walk import out, routes, world

pilot = Path(os.environ["NW17_PROJECT"]).resolve()
ci = Path(
    os.getenv(
        "NW17_GEOGRAPHY",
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
baseline = {key: dict(proxies=[]) for key in plan["legacy"]}
for f in sorted((pilot / base).rglob("*.uasset")):
    data = f.read_bytes()
    if b"/Game/Environment/Nevsky/Meshes/" not in data:
        continue
    for key, ref in plan["legacy"].items():
        # UE serialises numeric FName suffixes without leading zeros as a separate number.
        expected = ref["path"]
        compressed = key.isdigit() and key == str(int(key))
        if compressed:
            expected = expected.removesuffix("_" + key)
        if (expected + "\0").encode() not in data:
            continue
        info = dict(
            package=str(f.relative_to(pilot)), sha256=hashlib.sha256(data).hexdigest()
        )
        if ("NEV_ID_" + key).encode() in data or (
            compressed
            and b"NEV_ID\0" in data
            and ("NEV_" + key + "\0").encode() in data
            and ("NEV_HASH_" + ref["hash"][:12]).encode() in data
        ):
            info["layers"] = sorted(
                set(s.decode() for s in re.findall(rb"/Game/[\w/]+/HLOD_[\w]+", data))
            )
            assert "actor" not in baseline[key], key
            baseline[key]["actor"] = info
        else:
            cells = sorted(
                set(
                    x.decode()
                    for x in re.findall(rb"MainPartition_L\d+_X-?\d+_Y-?\d+", data)
                )
            )
            if cells:
                baseline[key]["proxies"].append(dict(info, cells=cells))
assert all("actor" in b for b in baseline.values()), baseline.keys() - {
    k for k, b in baseline.items() if "actor" in b
}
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
    frontages_ue_cm=plan["lots"]["joins"],
    streaming={
        k: dict(spatial=True, retain_layers=v["actor"]["layers"])
        for k, v in baseline.items()
    },
    coordinator="Retire the 13 pilot IDs before activation. Refresh affected shared proxies, preserve other contributors.",
)
(out / "seams.json").write_text(json.dumps(seams, indent=2))
print(
    "NW17_SEAMS",
    sha,
    len(seams["routes"]),
    {k: len(b["proxies"]) for k, b in baseline.items()},
)
