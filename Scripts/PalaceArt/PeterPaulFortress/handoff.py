"""Freeze the versioned PF17 plugin and the read-only city interface."""

from pathlib import Path
import math, os, json, hashlib, sys
from base import CITY, SURVEY, PLAN, GATES, ue, SRC
from routes import stairpoints

repo = SRC.parents[2]
docs = repo / "Docs/Historical/PeterPaulFortress"
cache = repo / "Saved/PeterPaulFortress"
plugin = repo / "Plugins/PeterPaulFortress"
BASE = "ac7f5fc7ac392db936527429586149c2ea4050b5"
LEVEL = "/PeterPaulFortress/Levels/L_PF17_"


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def read(f):
    return json.loads(f.read_text())


def sources():
    return {
        f.name: sha(f)
        for f in sorted(SRC.iterdir())
        if f.suffix in (".py", ".json", ".html")
    }


def dep(main, path):
    assert path.startswith("/Game/")
    return sha(main / "Content" / (path[6:] + ".uasset"))


def joints(main):
    source = main / "Saved/Continuous/P/Full/imported.json"
    old = read(source)
    cfg = read(main / "Docs/Historical/FullCity/CI17.json")
    assert cfg["frame"] == SURVEY["frame"]
    sys.path.insert(0, str(SRC.parents[1] / "Petrograd/Nevsky"))
    import peterside_plan as p
    from north_plan import tiles
    from plan_geometry import inside

    keys = {
        k
        for k, r in p.LOTS.items()
        if inside([sum(v) / len(v) for v in zip(*r["loops"][0])], p.LAND[2])
    }
    assert len(keys) == 18, keys
    clusters = {k: v for k, v in p.clusters().items() if set(v) & keys}
    assert all(set(v) <= keys for v in clusters.values())
    clusters.update(
        {"FExtP" + k: ["FExtP" + k] for k in ["Fort", "East", "West", "BridgeJohn"]}
    )
    oldIds = {}
    for k, pieces in clusters.items():
        info = old[k]
        oldIds["NEV_" + k] = dict(
            members=pieces,
            pivot_cm=info["location"],
            mesh=info["path"],
            sha256=dep(main, info["path"]),
        )
    for key in ["Fort", "East", "West"]:
        assert (
            math.dist(ue(*CITY["walls"][key][0][0]), old["FExtP" + key]["location"])
            < 0.05
        )
    _, a, b, width = PLAN["BRIDGES"]["John"]
    assert math.dist(ue(*a), old["FExtPBridgeJohn"]["location"]) < 0.05
    pads = sorted(set(p.pad(i // 2, j // 2) for (i, j), _ in tiles([CITY["land"][2]])))
    return dict(
        survey=SURVEY,
        city_version=cfg["schema"],
        baseline_sha256=sha(source),
        previous=oldIds,
        retain_guid=True,
        do_not_replace_wholesale=["NEV_" + k for k in pads]
        + ["NEV_FStreetExtPWater", "NEV_FExtPGrove*Trees"],
        bridge=dict(
            island_cm=ue(*a, 0.18),
            approach_cm=ue(*b, 0.18),
            width_m=width,
            road_to_cm=ue(591, 1735, 0.055),
            deck_delta_m=0.139,
        ),
        shoreline_cm=[ue(*x, 0.135)[:2] for x in CITY["land"][2]],
        gates={
            k: dict(
                name=name,
                axis_cm=[ue(*a, 0.15), ue(*b, 0.15)],
                span_m=round(math.dist(a, b), 3),
            )
            for k, (a, b, name) in GATES.items()
        },
        stairs_cm={k: [a[0], a[-1]] for k, a in stairpoints().items()},
        conditions=[
            "No automatic replacement. Verify loaded WP actor descriptors, transforms and content against this baseline before commissioning.",
            "Bridge and ground are for isolated review. Do not superimpose duplicate decks, trees or pads.",
            "Keep shared water, roads and all external packages. No placement in Petrograd_Blockout by PF17.",
        ],
    )


def prepare():
    main = Path(os.environ["PE_MAIN"])
    bundle = read(cache / "imported.json")
    assert bundle["survey_hash"] == sha(SRC / "survey.json")
    assert bundle["rows"] == read(cache / "layout.json")["rows"]
    models = bundle["models"]
    rows = bundle["rows"]
    for m in models.values():
        m.pop("file")
        m["fbx_sha256"] = m.pop("hash")
    sections = sorted({r["section"] for r in rows.values() if not r["far"]})
    deps = {
        "/Game/Environment/PalaceArt/M_PA_Masonry",
        "/Game/Environment/Nevsky/BP_NevskyInstances",
    }
    deps.update(
        v.split(".")[0] for v in bundle["materials"].values() if v.startswith("/Game/")
    )
    deps.update(
        "/Game/Environment/PalaceArt/Finishes/MI_PA_" + parent[0]
        for parent in read(SRC / "finishes.json").values()
    )
    paths = [m["path"] for m in models.values()] + [
        v.split(".")[0]
        for v in bundle["materials"].values()
        if v.startswith("/PeterPaulFortress/")
    ]
    files = (
        ["PeterPaulFortress.uplugin"]
        + ["Content/" + p.split("/", 2)[-1] + ".uasset" for p in paths]
        + [
            "Content/Levels/L_PF17_" + p + ".umap"
            for p in sections + ["Distance", "Review", "FarReview"]
        ]
    )
    for k, r in rows.items():
        r.update(
            asset=models[r["model"]]["path"],
            label="PF17_" + k + "_Shell",
            level=LEVEL + ("Distance" if r["far"] else r["section"]),
        )

    def stats(group):
        a = list(group)
        return dict(
            actors=len(a),
            instances=sum(len(h) for r in a for h in r["groups"].values()),
            ucx=sum(models[r["model"]]["collision"] for r in a),
            nominal_triangles=sum(
                models[r["model"]]["triangles"]
                + sum(len(v) * models[k]["triangles"] for k, v in r["groups"].items())
                for r in a
            ),
        )

    manifest = dict(
        engine="5.9",
        base=BASE,
        plugin="PeterPaulFortress",
        blender=bundle["build"],
        levels={k: LEVEL + k for k in sections},
        distance=LEVEL + "Distance",
        review=LEVEL + "Review",
        far_review=LEVEL + "FarReview",
        epoch="1917-12",
        scale=1,
        axis="UE cm. ISM [x,y,z m,yaw deg,sx,sy,sz] relative to shell pivot, no second rotation.",
        instance_transform=[0, 0, 0, 0, 0, 0, 1, 1, 1],
        id="PF17",
        joints=joints(main),
        placements=rows,
        materials=bundle["materials"],
        models=models,
        dependencies=sorted(deps),
        dependency_hashes={p: dep(main, p) for p in sorted(deps)},
        sources=sources(),
        files={p: sha(plugin / p) for p in sorted(files)},
        metrics={
            k: stats(r for r in rows.values() if r["far"] == far)
            for k, far in [("near", False), ("far", True)]
        },
        per_section={
            s: stats(r for r in rows.values() if not r["far"] and r["section"] == s)
            for s in sections
        },
    )
    (docs / "Manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, separators=(",", ":")) + "\n"
    )


def verify(main=None):
    data = read(docs / "Manifest.json")
    for rel, h in data["files"].items():
        assert sha(plugin / rel) == h, rel
    assert data["sources"] == sources()
    if main:
        for path, h in data["dependency_hashes"].items():
            assert dep(main, path) == h, path
    return data


if __name__ == "__main__":
    if "--write" in sys.argv:
        prepare()
    main = Path(os.environ["PE_MAIN"]) if os.getenv("PE_MAIN") else None
    if "--site" in sys.argv:
        print(list(joints(main)["previous"]))
    else:
        print(verify(main)["metrics"])
