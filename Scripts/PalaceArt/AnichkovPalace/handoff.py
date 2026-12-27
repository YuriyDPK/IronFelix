"""Reproducible, offline package inventory and integration data."""

from layout import *
from collections import Counter
import hashlib


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, d):
    t = json.dumps(d, ensure_ascii=False, indent=2) + "\n"
    if not p.exists() or p.read_text() != t:
        p.write_text(t)


def load(k):
    return json.loads((OUT / (k + ".json")).read_text())


def bounds(data, placements):
    def corners(p):
        a = radians(p["yaw"])
        lo, hi = data[p["id"]]["bounds"]
        for x in [lo[0], hi[0]]:
            for y in [lo[1], hi[1]]:
                for z in [lo[2], hi[2]]:
                    dx = x * p["scale"][0]
                    yield [
                        p["at"][0] + cos(a) * dx - sin(a) * y,
                        p["at"][1] + sin(a) * dx + cos(a) * y,
                        p["at"][2] + z,
                    ]

    axes = list(zip(*(pt for p in placements for pt in corners(p))))
    return {
        k: [round(fn(a), 3) for a in axes]
        for k, fn in [("lo", min), ("hi", max), ("size", lambda a: max(a) - min(a))]
    }


def build():
    DOC.mkdir(exist_ok=True, parents=True)
    data, imported, checks, places = map(
        load, ["source", "import", "checks", "placement"]
    )
    for k, v in data.items():
        ucx = v.pop("ucx")
        v.update(imported[k])
        v["instances"] = sum(p["id"] == k for p in places)
        v["ucx_blender_m"] = ucx
    assert len(places) == checks["instances"]
    assert checks["clear_interior_volumes"] == [
        r["purpose"] for r in joins()["interior_reserves"]
    ]
    assert set(checks["clear_corridors"]) == set(routes())
    counts = Counter(p["zone"] for p in places)
    totals = {
        zone: dict(
            instances=counts[zone],
            bounds_cm=bounds(data, [p for p in places if p["zone"] == zone]),
            lod=[
                sum(data[p["id"]]["lod"][j] for p in places if p["zone"] == zone)
                for j in range(3)
            ],
            convex=sum(data[p["id"]]["ucx"] for p in places if p["zone"] == zone),
        )
        for zone in counts
    }
    for k in [
        "Anichkov",
        "Cabinet",
        "East",
        "West",
        "WingK",
        "WingZ",
        "Stable",
        "CabinetSouth",
    ]:
        uid = "FBlockr1517637" if k == "CabinetSouth" else "FExtB" + k
        assert (
            dist(
                point(*survey[k][2 if k == "CabinetSouth" else 0], 0),
                survey["legacy"][uid]["pivot"],
            )
            < 0.001
        )
    assert len(places) == len(set((p["id"], tuple(p["at"]), p["yaw"]) for p in places))
    interfaces = joins()
    save(DOC / "interfaces.json", interfaces)
    assert len(interfaces["routes"]) == len(checks["clear_corridors"])
    folder = ROOT / "Content" / DEST[6:]
    levels = load("layers")
    paths = {DEST + "/BP_AP17_Instances", DEMO, *(x["level"] for x in levels.values())}
    for model in data.values():
        paths.add(model["path"])
        paths.update(model["materials"])
    paths.update(DEST + "/Materials/" + Path(k).stem for k in load("textures")["files"])
    packets = [
        ROOT
        / "Content"
        / (p[6:] + (".umap" if "/Levels/" in p or p == DEMO else ".uasset"))
        for p in paths
    ]
    assert all(p.is_file() and folder in p.parents for p in packets)
    master = folder.parent / "M_PA_Masonry.uasset"
    hashes = lambda ps: {str(p.relative_to(ROOT)): sha(p) for p in sorted(ps)}
    info = dict(
        code="AP17",
        source="ac7f5fc7ac392db936527429586149c2ea4050b5",
        epoch="1917-12 OS",
        units="UE cm, yaw degrees, scale XYZ. Geometry and UCX in Blender metres. Bounds enclose rotated local boxes.",
        demo=DEMO,
        source_levels=levels,
        template=DEST + "/BP_AP17_Instances",
        dependent_on="/Game/Environment/PalaceArt/M_PA_Masonry",
        published=False,
        source_anchor=dict(
            drawing_m=[1600, 112], world_cm=point(1600, 112, 0), yaw=ANGLE
        ),
        legacy=survey["legacy"],
        policy=dict(
            replace_geometry_only=[
                "FExtBAnichkov",
                "FExtBCabinet",
                "FBlockr1517637",
                "FExtBStable",
                "FExtBWingK",
                "FExtBWingZ",
                "FExtBWest",
                "FExtBEast",
            ],
            partial_only=["FExtBGardens", "FExtBTrees"],
            retain_entirely=["FExtBBridge"],
            note="Preserve the statue and Catherine square in shared FExtBGardens and FExtBTrees. Remove only the Anichkov subset by reviewed footprint. Keep bridge deck, groups, river and street support.",
            garden_outline_cm=[point(*p, 0) for p in survey["Garden"]],
            keep_world_transforms=True,
            rollback="Retain GUIDs and NEV_ID. Restore accepted meshes at old pivots and undo AP17 batches as a unit. Do not mix level and ISM deployment.",
        ),
        estate_bounds_cm=bounds(data, [p for p in places if p["zone"] != "Test"]),
        totals=totals,
        joins=interfaces,
        assets=data,
        placements=[p for p in places if p["zone"] != "Test"],
        demo_only=[p for p in places if p["zone"] == "Test"],
        checks=checks,
        profile=load("bench"),
        geometry_inputs=survey["inputs"],
        geometry_attribution="© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright",
        profile_setup=dict(
            level=DEMO,
            view="Nevsky",
            profile="IronFelix_M4_Development",
            shader="METAL_SM6",
            resolution=[1600, 900],
            quality_pct=75,
            warmup_frames=118,
            target_ms=1000 / 60,
            mode="static, automatic LOD",
        ),
        views=hashes(
            DOC / "Views" / (name + ".png")
            for name in [*checks["cameras"], "FarLOD0", "FarLOD2"]
        ),
        materials=load("textures"),
        bytes=sum(p.stat().st_size for p in packets),
        packages=hashes(packets),
        inputs=hashes(
            [
                *Path(__file__).parent.resolve().glob("*.py"),
                Path(__file__).resolve().with_name("build.sh"),
                Path(__file__).resolve().with_name("survey.json"),
                master,
                *master.parent.glob("Tiles/T_PA_Cast_*.uasset"),
                DOC.parent / "Continuous.geojson",
            ]
        ),
    )
    save(DOC / "manifest.json", info)
    print(json.dumps(totals, indent=1), info["bytes"])


if __name__ == "__main__":
    build()
