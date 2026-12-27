"""Freeze and verify SG17 packaging, coordinates and dependency fingerprints."""

from pathlib import Path
import math, os, json, hashlib, sys

src = Path(__file__).resolve().parent
repo = src.parents[2]
docs = repo / "Docs/Historical/SingerHouse"
cache = repo / "Saved/SingerHouse"
plugin = repo / "Plugins/SingerHouse"
BASE = "ac7f5fc7ac392db936527429586149c2ea4050b5"


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def read(f):
    return json.loads(f.read_text())


def sources():
    return {
        f.name: sha(f)
        for f in sorted(src.iterdir())
        if f.suffix in (".py", ".json", ".html")
    }


def dep(main, path):
    assert path.startswith("/Game/")
    return sha(main / "Content" / (path[6:] + ".uasset"))


def prepare():
    main = Path(os.environ["PE_MAIN"])
    bundle = read(cache / "imported.json")
    assert bundle["survey_hash"] == sha(src / "survey.json")
    assert bundle["rows"] == read(cache / "layout.json")["rows"]
    models = bundle["models"]
    rows = bundle["rows"]
    r = rows["E28"]
    a = read(docs / "Alignment.json")
    kc = read(docs / "KazanJoin.json")
    assert r["pivot_cm"] == a["neighbours_cm"]["E28"]
    assert math.dist(kc["bank_axis_cm"], r["axes"][2]["center_cm"]) < 0.01
    old = read(main / "Saved/Completion/audit.json")["E28"]
    legacy = old["parts"][0]
    assert old["pivot"] == r["pivot_cm"] and legacy["name"] == "SM_Nev_E28"
    for m in models.values():
        m.pop("file")
        m["fbx_sha256"] = m.pop("hash")
    level = "/SingerHouse/Levels/L_SG17_Buildings"
    review = "/SingerHouse/Levels/L_SG17_Review"
    dependencies = {
        "/Game/Environment/PalaceArt/M_PA_Masonry",
        "/Game/Environment/Nevsky/BP_NevskyInstances",
    }
    dependencies.update(
        v.split(".")[0] for v in bundle["materials"].values() if v.startswith("/Game/")
    )
    dependencies.update(
        "/Game/Environment/PalaceArt/Finishes/MI_PA_" + parent[0]
        for parent in read(src / "finishes.json").values()
    )
    dependencies.add("/Game/Environment/PalaceArt/Finishes/MI_PA_Square")
    paths = [m["path"] for m in models.values()] + [
        v.split(".")[0]
        for v in bundle["materials"].values()
        if v.startswith("/SingerHouse/")
    ]
    files = (
        ["SingerHouse.uplugin"]
        + ["Content/" + p[13:] + ".uasset" for p in paths]
        + ["Content/" + p[13:] + ".umap" for p in [level, review]]
    )
    for k, item in rows.items():
        item.update(asset=models[item["model"]]["path"], label="SG17_" + k + "_Shell")
    manifest = dict(
        engine="5.9",
        base=BASE,
        plugin="SingerHouse",
        level=level,
        review=review,
        epoch="1917-12",
        scale=1,
        axis="UE cm, yaw deg. ISM arrays [x,y,z m,yaw deg,sx,sy,sz] relative to E28",
        instance_transform=[0, 0, 0, 0, 0, 0, 1, 1, 1],
        id="NEV_E28",
        replace_only_after_approval=dict(
            actor="NEV_E28",
            retain_guid=True,
            original=legacy,
            old_mesh_sha256=dep(main, legacy["path"].split(".")[0]),
            no_other_actor_removal=True,
            overlap_with_old_shell_forbidden=True,
        ),
        joints=a,
        kazan=kc,
        addresses=rows,
        materials=bundle["materials"],
        models=models,
        dependencies=sorted(dependencies),
        dependency_hashes={p: dep(main, p) for p in sorted(dependencies)},
        sources=sources(),
        files={p: sha(plugin / p) for p in sorted(files)},
        metrics=dict(
            unique_triangles=sum(m["triangles"] for m in models.values()),
            instances=sum(map(len, r["groups"].values())),
            ucx=sum(m["collision"] for m in models.values()),
            nominal_scene_triangles=sum(
                models[row["model"]]["triangles"] for row in rows.values()
            )
            + sum(len(v) * models[k]["triangles"] for k, v in r["groups"].items()),
        ),
    )
    (docs / "Manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )


def verify(main=None):
    data = read(docs / "Manifest.json")
    for rel, h in data["files"].items():
        assert sha(plugin / rel) == h, rel
    assert sources() == data["sources"]
    assert read(docs / "Alignment.json") == data["joints"]
    assert read(docs / "KazanJoin.json") == data["kazan"]
    for m in data["models"].values():
        assert "Content/" + m["path"][13:] + ".uasset" in data["files"]
    if main:
        for path, h in data["dependency_hashes"].items():
            assert dep(main, path) == h, path
        legacy = data["replace_only_after_approval"]
        assert (
            dep(main, legacy["original"]["path"].split(".")[0])
            == legacy["old_mesh_sha256"]
        )
    print("SG17 valid", len(data["files"]), data["metrics"])
    return data


if __name__ == "__main__":
    if "--export" in sys.argv:
        prepare()
    verify(Path(os.environ["PE_MAIN"]) if os.getenv("PE_MAIN") else None)
