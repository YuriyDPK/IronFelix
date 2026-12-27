"""Portable PE17 bill of materials, snapping points and integrity check."""

from pathlib import Path
import math, os, json, hashlib

src = Path(__file__).resolve().parent
wt = src.parents[2]
docs = wt / "Docs/Historical/PalaceEmbankment"
plugin = wt / "Plugins/PalaceEmbankment"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def point(p):
    return [round(x, 3) for x in p]


def joints(rows):
    special = {
        "36": "existing_interbuilding_passage",
        "34": "Winter_Canal_keep_open",
        "22": "Moshkov_lane_keep_open",
        "08": "Marble_lane_keep_open",
    }
    seq = "36 34 32 30 28 26 24 22 20 18 16 14 12 08 06A 06G 06".split()
    out = []
    for l, r in zip(seq, seq[1:]):
        a, b = rows[l]["edge_cm"][-1], rows[r]["edge_cm"][0]
        gap = math.dist(a, b)
        assert gap < 0.1 or l in special, (l, r, gap)
        out.append(
            dict(
                pair=[l, r],
                end=point(a),
                start=point(b),
                gap_cm=round(gap, 3),
                role=special.get(l, "abutment"),
            )
        )
    return out


def prepare():
    main = Path(os.environ["PE_MAIN"])
    data = json.loads((wt / "Saved/PalaceEmbankment/imported.json").read_text())
    rows = data["rows"]
    assert sha(src / "survey.json") == data["survey_hash"]
    manifest = dict(
        engine="5.9",
        base="8c0d955a",
        scale=1,
        axis="UE cm. Z up. Yaw degrees. Placement at identity.",
        plugin="PalaceEmbankment",
        level="/PalaceEmbankment/Levels/L_PE17_Buildings",
        review="/PalaceEmbankment/Levels/L_PE17_Review",
        instance_transform=[0, 0, 0, 0, 0, 0, 1, 1, 1],
        joints=joints(rows),
        materials=data["materials"],
        dependencies=[
            "/Game/Environment/Nevsky/BP_NevskyInstances",
            "/Game/Environment/PalaceArt/M_PA_Masonry",
        ],
        survey_sha256=data["survey_hash"],
        addresses=rows,
        models=data["models"],
    )
    manifest["sources"] = {
        p.name: sha(p) for p in sorted(src.iterdir()) if p.suffix in (".py", ".json")
    }
    deps = set(
        manifest["dependencies"]
        + [r["asset"] for r in rows.values() if r["mode"] == "existing"]
    )
    deps.update(
        v.split(".")[0] for v in data["materials"].values() if v.startswith("/Game/")
    )
    deps.update(
        "/Game/Environment/PalaceArt/Finishes/MI_PA_" + s
        for s in [
            "OldLime",
            "Quay",
            "Limestone",
            "Museum",
            "Pavilion",
            "Glass",
            "Granite",
            "Roof",
        ]
    )
    manifest["dependency_hashes"] = {
        p: sha(main / "Content" / (p[6:] + ".uasset")) for p in sorted(deps)
    }
    mainassets = main / "Content/Environment/Nevsky/Meshes"
    for k, r in rows.items():
        name = r.get("NEV_ID")
        if name and name != "-":
            r["legacy_label"] = "NEV_" + name
            r["legacy_candidates"] = [
                "/Game/" + str(f.relative_to(main / "Content").with_suffix(""))
                for f in sorted(mainassets.glob("*/SM_Nev_" + name + ".uasset"))
            ]
        else:
            r["legacy_label"] = None
            r["legacy_candidates"] = []
        r["requires_overlap_review"] = r["mode"] == "candidate"
        if "model" in r:
            r["asset"] = data["models"][r["model"]]["path"]
        r["instances"] = {s: len(v) for s, v in r.pop("groups", {}).items()}
        if k == "12":
            r["addresses"] = ["12", "10"]
    for model in manifest["models"].values():
        model.pop("file")
        model["fbx_sha256"] = model.pop("hash")
    manifest["files"] = {
        str(p.relative_to(plugin)): sha(p)
        for p in sorted(plugin.rglob("*"))
        if p.suffix in (".uasset", ".umap", ".uplugin")
    }
    assert len([p for p in manifest["files"] if p.endswith(".umap")]) == 2
    (docs / "Manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )


def verify():
    data = json.loads((docs / "Manifest.json").read_text())
    for name, digest in data["files"].items():
        assert sha(plugin / name) == digest, name
    for name, digest in data["sources"].items():
        assert sha(src / name) == digest, name
    for m in data["models"].values():
        filename = "Content" + m["path"].removeprefix("/PalaceEmbankment") + ".uasset"
        assert filename in data["files"], filename
    assert data["joints"] == joints(data["addresses"])
    print("PE17 valid", len(data["files"]), "files,", len(data["joints"]), "joints")
    return data


if __name__ == "__main__":
    import sys

    if "--export" in sys.argv:
        prepare()
    verify()
