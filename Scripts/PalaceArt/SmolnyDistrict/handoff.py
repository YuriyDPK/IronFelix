"""Freeze the versioned SMI17 plugin and the read-only city interface."""

from pathlib import Path
import math, os, json, hashlib, sys
from base import SURVEY, ue, SRC
from routes import anchors, entry, sources as bulbs, cm, I, C

repo = SRC.parents[2]
docs = repo / "Docs/Historical/SmolnyDistrict"
cache = repo / "Saved/SmolnyDistrict"
plugin = repo / "Plugins/SmolnyDistrict"
BASE = "3456c5d6b8f697fae82094fc16d4463e6dfdcd2c"
LEVEL = "/SmolnyDistrict/Levels/L_SMI17_"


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
    old = read(main / "Saved/Continuous/T/Full/imported.json")
    assert read(main / "Docs/Historical/FullCity/CI17.json")["frame"] == SURVEY["frame"]
    for k, data in SURVEY["legacy"].items():
        assert all(old[k].get(field) == value for field, value in data.items()), k
    return dict(
        frame=SURVEY["frame"],
        elevation_m=SURVEY["elevation_m"],
        previous=SURVEY["legacy"],
        road_joins_cm={
            "Leontievskaya": ue(4637, 1006, 0.055),
            "Square": ue(4592, 1295, 0.055),
            "SmolnyProspekt": ue(4640, 805, 0.055),
        },
        entry_cm={
            "Institute": cm(I, 0, 0, 1.49),
            "North": cm(I, -98.3, -39.55, 1.49),
            "WestChurch": cm(C, 0, -41.02, 2.115),
        },
        conflicts=[
            "FExtTInstitute",
            "FExtTCathedral",
            "FExtTConvent",
            "check FExtTAnnex and adjacent T parcel batches even where not standalone",
            "road surfaces, terrain, trees, gates and paths",
        ],
        instructions=[
            "No automatic replacement. Only the coordinator reconciles existing carriers and keeps NEV_ID and GUID in the main map.",
            "Use Closure OR Story with Institute. Never load Guard, VRC or review maps as city layers.",
            "Review base has no city role. Reconcile Grounds with city pavements first. Provide continuous ground, lights and safe streaming for the player before enabling any section.",
        ],
        snapshots=SURVEY["inputs"],
    )


PLAY = ["Exterior", "Interior", "Guard", "VRC"]
LAYERS = ["Institute", "Monastery", "Cathedral", "Grounds", "Story", "Closure"]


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
        if v.startswith("/SmolnyDistrict/")
    ]
    files = (
        ["SmolnyDistrict.uplugin"]
        + ["Content/" + p.split("/", 2)[-1] + ".uasset" for p in paths]
        + ["Content/Levels/L_SMI17_" + p + ".umap" for p in LAYERS + PLAY]
    )
    for k, r in rows.items():
        r.update(
            asset=models[r["model"]]["path"],
            label="SMI17_" + k + "_Shell",
            level=LEVEL
            + {"Interior": "Story", "Review": "Exterior"}.get(
                r["section"], r["section"]
            ),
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
        plugin="SmolnyDistrict",
        blender=bundle["build"],
        levels={k: LEVEL + k for k in LAYERS},
        review={k: LEVEL + k for k in PLAY},
        anchors={k: anchors(k) for k in PLAY},
        starts={k: entry(k) for k in PLAY},
        point_lights_cm_cd={
            k: [
                [*cm(I, x, y, z), 100 * distance, cd]
                for x, y, z, distance, cd in bulbs(k)
            ]
            for k in PLAY
        },
        story_link="North SNK suite, small corridor, White Hall and stairs. VRC and Guard are detached evidence reconstructions without georeferenced doors.",
        epoch="1917-12",
        scale=1,
        axis="UE cm. ISM [x,y,z m,yaw deg,sx,sy,sz] relative to shell pivot, no second rotation.",
        instance_transform=[0, 0, 0, 0, 0, 0, 1, 1, 1],
        id="SMI17",
        joints=joints(main),
        placements=rows,
        materials=bundle["materials"],
        models=models,
        dependencies=sorted(deps),
        dependency_hashes={p: dep(main, p) for p in sorted(deps)},
        sources=sources(),
        files={p: sha(plugin / p) for p in sorted(files)},
        metrics={
            k: stats(r for r in rows.values() if r["section"] in parts)
            for k, parts in dict(
                Exterior=[
                    "Review",
                    "Cathedral",
                    "Monastery",
                    "Grounds",
                    "Institute",
                    "Closure",
                ],
                Interior=[
                    "Review",
                    "Cathedral",
                    "Monastery",
                    "Grounds",
                    "Institute",
                    "Interior",
                ],
                Guard=["Guard"],
                VRC=["VRC"],
            ).items()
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
        if (main / "Saved/Continuous/T/Full/imported.json").is_file():
            assert joints(main) == data["joints"]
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
