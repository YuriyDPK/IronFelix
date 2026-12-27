"""Publish only the current tested level, local dependencies and reports. Exclude all shared assets."""

from pathlib import Path
import math, json, hashlib, zipfile, os
from itertools import product

src = Path(__file__).resolve().parent
repo = src.parents[2]
out = repo / "Saved/AdmiraltyDistrict"
stage = out / "Stage"
folder = "Environment/PalaceArt/AdmiraltyDistrict/"


def read(n):
    return json.loads((out / n).read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def active(p, suffix=".uasset"):
    name = p.split(".")[0]
    assert name.startswith("/Game/" + folder)
    f = stage / "Content" / (name[6:] + suffix)
    assert f.is_file() and f.resolve().is_relative_to(stage / "Content" / folder)
    return f


def bounds(m):
    # FBX local coordinates are the facade frame, UE world positions are centimetres.
    points = []
    for x, y, z, yaw, sx, sy, sz in m["places"]:
        c = math.cos(math.radians(yaw))
        s = math.sin(math.radians(yaw))
        for u, v, h in product(*zip(*m["bounds_m"])):
            points.append(
                (
                    x + 100 * (c * u * sx - s * v * sy),
                    y + 100 * (s * u * sx + c * v * sy),
                    z + 100 * h * sz,
                )
            )
    return [list(map(min, zip(*points))), list(map(max, zip(*points)))]


def deliver():
    d = read("integration.json")
    plan = read("layout.json")
    tests = read("checks.json")
    assert d["layout_sha256"] == sha(out / "layout.json") == tests["layout_sha256"]
    assert d["UE_clear"] == len(tests["passages"]) * 6 and not tests["errors"]
    assert plan["inputs"]["install.py"] == sha(src / "install.py")
    assert d["level_cached"] and all(m["cached"] for m in d["models"].values()), (
        "Reload with stage.py to prove idempotence"
    )
    assert not set(d["replace_by_id"]).intersection(("PAdmiralty", "I01"))
    files = [active(d["level"], ".umap")] + [active(k) for k in d["materials"].values()]
    for k, v in d["models"].items():
        files.append(active(v["path"]))
        m = plan["models"][k]
        assert v["sha256"] == sha(out / m["file"])
        v.update(
            bounds_local_m=m["bounds_m"],
            world_envelope_cm=bounds(m),
            fbx=m["file"],
            poses_cm_yaw_scale=m["places"],
        )
    d["source_sha256"] = {
        p.name: sha(p) for p in src.iterdir() if p.suffix in (".py", ".json", ".html")
    }
    pilot = Path(os.environ["SD17_PROJECT"]).resolve()
    d["project_sha256"] = {
        name: sha(pilot / name)
        for name in (
            "Saved/Art/means.json",
            "Scripts/PalaceArt/materials.py",
            "Scripts/PalaceArt/palette.py",
        )
    }
    assert (
        d["project_sha256"]["Scripts/PalaceArt/palette.py"]
        == plan["inputs"]["palette.py"]
    )
    d["parent_sha256"] = read("parents.json")
    d["new_lots"] = sorted(set(d["lots"]) - set(d["replace_by_id"]))
    d["integration"] = {
        "transform": "identity",
        "handoff": "coordinator only",
        "conflicts": [
            "CI17.1 Guards crosses I11",
            "24 legacy ids must not be shown with their replacements",
        ],
        "notes": "Preserve legacy actor GUIDs by applying shell meshes to existing actors. Do not mount the whole review level on top of existing actors.",
    }
    d["validation"] = tests
    d["seams"] = read("seams.json")
    assert d["seams"]["sha256"] == d["frame"]["CI17_sha256"]
    d["view_estimate"] = read("visibility.json")["estimate"]
    d["anchors"] = {
        k: dict(
            pivot_cm=v["pivot_cm"],
            registration="current NEV_ID"
            if k in d["replace_by_id"]
            else "survey proposal",
            bounds_cm=d["models"][v["model"]]["world_envelope_cm"],
        )
        for k, v in d["lots"].items()
    }
    d["packages"] = {
        p.relative_to(stage).as_posix(): dict(sha256=sha(p), bytes=p.stat().st_size)
        for p in files
    }
    (out / "SD17.json").write_text(json.dumps(d, ensure_ascii=False, indent=2))
    review = (src / "review.html").read_text()
    review = review.replace(
        "/*MANIFEST*/",
        json.dumps(
            {"lots": d["lots"], "seams": d["seams"], "level": d["level"]},
            ensure_ascii=False,
        ).replace("</", "<\\/"),
    )
    captures = [
        (f, title)
        for f, title in [
            ("UE_Eye", "UE · Арка"),
            ("UE_Above", "UE · Сверху"),
            ("UE_Portico", "UE · Манеж"),
        ]
        if (out / (f + ".png")).exists()
    ]
    review = review.replace(
        "/*CAPTURES*/",
        "".join(json.dumps(item, ensure_ascii=False) + "," for item in captures),
    )
    (out / "Review.html").write_text(review)
    path = out / "SD17.zip"
    with zipfile.ZipFile(
        path.with_suffix(".partial"), "w", zipfile.ZIP_DEFLATED, compresslevel=5
    ) as z:
        for f in files:
            z.write(f, f.relative_to(stage))
        for f in src.iterdir():
            if f.suffix in (".py", ".json", ".html"):
                z.write(f, f.relative_to(repo))
        doc = repo / "Docs/Historical/AdmiraltyDistrict.md"
        z.write(doc, doc.relative_to(repo))
        for f in (
            "layout.json",
            "checks.json",
            "integration.json",
            "parents.json",
            "seams.json",
            "visibility.json",
            "SD17.json",
            "Review.html",
        ):
            z.write(out / f, (out / f).relative_to(repo))
        for v in plan["models"].values():
            f = out / v["file"]
            z.write(f, f.relative_to(repo))
        for f in [
            "Galernaya",
            "LegacyGalernaya",
            "Manege",
            "LegacyManege",
            "Horseman",
            "Banks",
            "LegacyBanks",
            "River",
            "Senate",
            "Court",
            "Plan",
            "UE_Eye",
            "UE_Above",
            "UE_Portico",
        ]:
            p = out / (f + ".png")
            if p.is_file():
                z.write(p, p.relative_to(repo))
    with zipfile.ZipFile(path.with_suffix(".partial")) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist()))
        assert all(
            f.startswith("Content/" + folder)
            for f in z.namelist()
            if f.startswith("Content/")
        )
    os.replace(path.with_suffix(".partial"), path)
    (out / "SD17.sha256").write_text(sha(path) + "  SD17.zip\n")
    print(
        "SD17_PACKAGE",
        len(files),
        sum(p.stat().st_size for p in files),
        path.stat().st_size,
        sha(path),
    )


if __name__ == "__main__":
    deliver()
