"""Integrity, lineage and coordinate checks independent of UE. No mutation."""

from pathlib import Path
import hashlib, json, sys, math

src = Path(__file__).resolve().parent
r = src.parents[2]


def read(p):
    return json.loads(p.read_text())


ds = r / "Docs/Historical/Districts"
payload = read(ds / "Inputs.json")
levels = payload["levels"]
assert len(set(levels.values())) == len(levels) == 18
assert "Smolny_Story" in levels and "Smolny_Closure" not in levels
for p in levels.values():
    assert not any(w in p for w in ("Demo", "Review", "Winter_1917", "_HLOD_"))
    file = r / (
        ("Content/" + p[6:])
        if p.startswith("/Game/")
        else "Plugins/SmolnyDistrict/Content/" + p.split("/", 2)[2]
    )
    assert file.with_suffix(".umap").stat().st_size > 1000
for package in payload["sources"].values():
    for path, sha in package["hashes"].items():
        assert hashlib.sha256((r / path).read_bytes()).hexdigest() == sha, path
from transfer import sha

before = read(r / "Saved/Districts/Before/snapshot.json")
assert all(sha(r / "Saved/Districts/Before" / path) == h for path, h in before.items())
assert all(
    sha(r / path) == h
    for path, h in before.items()
    if path.startswith(
        (
            "Content/Characters/",
            "Source/IronFelix/Combat/",
            "Source/IronFelix/World/Street",
            "Content/Environment/PalaceArt/",
        )
    )
)
legacy = read(ds / "Legacy.json")
assert len(legacy) == len({v["guid"] for v in legacy.values()}) == 32
assert not set(legacy) & {
    "FExtXFactoryChurch",
    "PGuard",
    "01",
    "02",
    "PStaffReturn",
    "E17",
}
joins = read(r / "Saved/Districts/Build/imported.json")
stock = read(r / "Saved/Continuous/X/Full/imported.json")
for k, m in joins.items():
    assert (
        stock[k]["path"] == legacy[k]["path"]
        and math.dist(stock[k]["location"], m["location"]) < 0.01
    )
    assert (r / "Content" / (m["path"][6:] + ".uasset")).exists()
    assert m["hulls"] > 0
print(
    "Hash and coordinate checks",
    len(levels),
    "layers,",
    len(legacy),
    "registered carriers,",
    len(joins),
    "mesh joins",
)
if sys.argv[1:]:
    out = r / "Saved/Districts" / sys.argv[1]
    ids = read(out / "guids.json")
    assert all(ids["NEV_" + k] == v["guid"] for k, v in legacy.items())
    assert len(set(ids.values())) == len(ids)
    assert sum(k.startswith("NW17_") for k in ids) == 139
    assert set(k[5:] for k in ids if k.startswith("DS17_")) == levels.keys()
    for path in read(out / "dirty.json"):
        assert (r / "Content" / (path[6:] + ".uasset")).is_file(), path
    print(
        "Saved deployment",
        len(ids),
        "unique GUIDs,",
        len(read(out / "dirty.json")),
        "written packages",
    )
    if (out / "practicals.json").exists():
        lights = read(out / "practicals.json")
        assert len(lights) == len(set(lights.values())) == 105 and not set(
            lights.values()
        ) & set(ids.values())
        assert len(read(out / "floor.json")) == 22 and all(
            read(out / "floor.json").values()
        )
        print("Interior lights, package identities and all 22 supports verified")
tiles = {
    p.stem
    for p in (r / "Content/Environment/PalaceArt/FinlandStation/Materials").glob(
        "T_FS17_*.uasset"
    )
}
assert tiles == {
    f"T_FS17_{tile}_{channel}"
    for tile in ("Grain", "Letters", "Minton", "Relief", "Setts", "Sheet", "Wood")
    for channel in ("C", "N", "ORM")
}
if sys.argv[1:] and (out / "spatial.json").exists():
    placements = read(out / "spatial.json")
    assert set(placements) == {"DS17_" + k for k in levels}
    for key, (low, high) in placements.items():
        assert all(low[i] < high[i] for i in range(3)), key
        assert low[0] * high[0] > 0 and low[1] * high[1] > 0, key
    print("18 local World Partition bounds excluding the origin")
