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
        v.update(imported[k])
        v["instances"] = sum(p["id"] == k for p in places)
        v["ucx_blender_m"] = load("source")[k]["ucx"]
    assert len(places) == checks["instances"]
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
    old = json.loads((DOC.parent / "Mikhail_register.json").read_text())["positions"]
    for k, p in [("C01", (830, -512)), ("C06", (828.5, -607.4))]:
        assert dist(old[k]["pivot_ue_cm"], survey_point(*p, 0)) < 0.01
    assert 8098 < totals["C01"]["bounds_cm"]["hi"][2] < 8102
    mp = survey["C03"]
    seam = dict(
        frame="CI17.1",
        units="UE cm",
        edge_range="C03[0] 19..51 inclusive",
        points=[survey_point(*q, 0.165) for q in mp],
        gate=survey_point(*[(a + b) / 2 for a, b in zip(mp[14], mp[15])], 0.165),
        axis_gate=survey_point(*mp[23], 0.165),
        parland_candidate=[21, 51],
        length_m=sum(dist(a, b) for a, b in zip(mp[2:-1], mp[3:-1])),
        excluded=[
            "C02",
            "C04",
            "C05",
            "CCourt",
            "CTrees",
            "CPond",
            "CEast",
            "CWest",
            "CWater",
        ],
        handoff="MP17 owns garden surface. Never combine with legacy C03 railing.",
    )
    save(DOC / "seam.json", seam)
    joins = {
        "garden": seam,
        "bank_right_2_20": [survey_point(*q, 0) for q in survey["right"]],
        "bank_8_9": [survey_point(*q, 0) for q in survey["right"][6:8]],
        "routes": {k: [point(*p) for p in route] for k, route in routes().items()},
        "road": dict(
            north=point(0, 20.71, 0),
            south=point(0, -20.71, 0),
            east=point(35, 0, 0),
            west=point(-28.63, 0, 0),
        ),
    }
    folder = ROOT / "Content" / DEST[6:]
    levels = load("layers")
    paths = {DEST + "/BP_SB17_Instances", DEMO, *(x["level"] for x in levels.values())}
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
        code="SB17",
        source="ac7f5fc7ac392db936527429586149c2ea4050b5",
        epoch="1917-12 OS",
        units="UE cm, yaw degrees, scale XYZ. Geometry and UCX in Blender metres. Bounds enclose rotated local boxes.",
        demo=DEMO,
        source_levels=levels,
        template=DEST + "/BP_SB17_Instances",
        dependent_on="/Game/Environment/PalaceArt/M_PA_Masonry",
        published=False,
        source_anchor=dict(drawing_m=origin, world_cm=point(0, 0, 0), yaw=ANGLE),
        legacy={
            k: dict(
                tag="NEV_ID_" + k,
                mesh=old[k]["mesh"],
                pivot=old[k]["pivot_ue_cm"],
                keep_guid=True,
            )
            for k in ["C01", "C06", "C03"]
        },
        totals=totals,
        joins=joins,
        assets=data,
        placements=[p for p in places if p["zone"] != "Test"],
        demo_only=[p for p in places if p["zone"] == "Test"],
        checks=checks,
        profile=load("bench"),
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
                DOC.parent / "Mikhail_register.json",
            ]
        ),
    )
    save(DOC / "manifest.json", info)
    print(json.dumps(totals, indent=1), info["bytes"])


if __name__ == "__main__":
    build()
