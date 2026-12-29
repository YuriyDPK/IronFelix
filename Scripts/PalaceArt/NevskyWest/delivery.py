"""Publish exclusively the assets verified from this exact level and the matching evidence."""

import hashlib, json, math, os, zipfile
from pathlib import Path
from itertools import product
from colour import validate
from cameras import VIEWS
from frontage import audit, NG17
from wp_policy import groups, LAYER

src = Path(__file__).resolve().parent
repo = src.parents[2]
pilot = Path(os.environ["NW17_PROJECT"]).resolve()
out = repo / "Saved/NevskyWest"
stage = out / "Stage"
root = "Environment/PalaceArt/NevskyWest/"


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def load(key):
    return json.loads((out / key).read_text())


def package(name, ext=".uasset"):
    name = name.split(".")[0]
    assert name.startswith("/Game/" + root)
    f = stage / "Content" / (name[6:] + ext)
    assert f.is_file() and f.resolve().is_relative_to(stage / "Content" / root)
    return f


def envelope(m):
    pts = []
    for x, y, z, yaw, sx, sy, sz in m["places"]:
        c = math.cos(math.radians(yaw))
        s = math.sin(math.radians(yaw))
        for u, v, h in product(*zip(*m["bounds_m"])):
            pts.append(
                (
                    x + 100 * (c * u * sx - s * v * sy),
                    y + 100 * (s * u * sx + c * v * sy),
                    z + 100 * h * sz,
                )
            )
    return [list(map(min, zip(*pts))), list(map(max, zip(*pts)))]


def deliver():
    d = load("integration.json")
    plan = load("layout.json")
    tests = load("checks.json")
    metal = load("metal.json")
    movement = load("movement.json")
    seams = load("seams.json")
    assert __debug__ and d["level"] == movement["level"] == metal["level"]
    assert (
        d["layout_sha256"]
        == sha(out / "layout.json")
        == tests["layout_sha256"]
        == metal["layout"]
        == movement["layout_sha256"]
    )
    assert not movement["failures"] and not tests["errors"]
    assert d["UE_clear"]["capsules"] == sum(tests["passages"].values())
    assert d["level_cached"] and all(m["cached"] for m in d["models"].values())
    assert set(d["replace_by_id"]) == set(
        (
            "03",
            "04",
            "05",
            "06",
            "07-09",
            "08",
            "10",
            "11",
            "12",
            "13",
            "15",
            "16",
            "18",
        )
    )
    assert seams["sha256"] == plan["frame"]["CI17_sha256"]
    files = [package(d["level"], ".umap")] + [
        package(v) for v in d["materials"].values()
    ]
    fbx = []
    for k, m in d["models"].items():
        files.append(package(m["path"]))
        raw = plan["models"][k]
        f = out / raw["file"]
        assert m["sha256"] == sha(f) == raw["sha256"]
        fbx.append(f)
        m.update(
            fbx=raw["file"],
            world_envelope_cm=envelope(raw),
            bounds_local_m=raw["bounds_m"],
            poses_cm_yaw_scale=raw["places"],
            collision_per_mesh=raw["collision"],
        )
    d["lod_triangles_expanded"] = [
        sum(
            m["lod_triangles"][min(i, len(m["lod_triangles"]) - 1)]
            * len(m["poses_cm_yaw_scale"])
            for m in d["models"].values()
        )
        for i in range(4)
    ]
    d["world_partition"] = dict(
        groups=groups(d),
        cell_grouping_m=128,
        target_layer=LAYER,
        affected_old_proxies=sorted(
            {p["package"] for v in seams["before"].values() for p in v["proxies"]}
        ),
    )
    d["frame"].update(
        center_ue_cm=plan["center"],
        yaw=plan["yaw"],
        axes="CI17 local X north, Y east, Z up. Blender X north, Y west, Z up.",
    )
    d["connections"] = audit(pilot, plan)
    d["epoch"] = plan["epoch"]
    d["validation"] = tests
    d["character"] = movement
    d["blender_sha256"] = sha(out / "NevskyWest1917.blend")
    game = load("game.json")
    assert game["level"] == d["level"] and game["layout"] == d["layout_sha256"]
    assert set(game["windows"]) == {"Prospect", "Gogol", "Junker", "Chaplin", "Moika"}
    d["game"] = game
    d["metal"] = metal
    d["seams"] = seams
    d["placement"] = {
        "default": "isolated review only",
        "level_instance_transform": "identity, no origin shift",
        "joint_strategy": seams["coordinator"],
        "caveats": [
            "Estimates of specific paint, secondary fenestration, sculpture, roofline, door positions, trade signs and court infill.",
            "Standalone review only. City integration, WP/HLOD, navigation and main game profiling pending.",
        ],
        "interior": "Doorway markers in lots.entries. Closed doors, exterior only.",
    }
    assert d["seams"] == load("integration.json")["seams"]
    assert len(d["lots"]["entries"]) == d["UE_clear"]["doors"] == 26
    assert len(d["lots"]["signs"]) == 8 and set(d["lots"]["passages"]) == {"03", "05"}
    assert len(d["lots"]["fronts"]) == 29
    d["parent_sha256"] = load("parents.json")
    scripts = [
        f for f in sorted(src.iterdir()) if f.suffix in (".py", ".json", ".html")
    ]
    d["source_sha256"] = {f.name: sha(f) for f in scripts}
    for name, h in d["source_sha256"].items():
        if name in plan["inputs"]:
            assert h == plan["inputs"][name], name
    d["project_sha256"] = {
        n: sha(pilot / n)
        for n in (
            NG17,
            "Scripts/Petrograd/Nevsky/modern.geojson",
            "Scripts/Petrograd/Nevsky/profiles.json",
            "Scripts/Petrograd/Nevsky/architecture.py",
            "Scripts/Petrograd/Nevsky/history.json",
            "Scripts/Petrograd/Nevsky/sources.json",
            "Scripts/PalaceArt/GeneralStaff/reliefs.py",
            "Scripts/PalaceArt/NevskyGates/details.py",
            "Scripts/PalaceArt/StroganovPalace/kit.py",
            "Scripts/Petrograd/Nevsky/geography.py",
            "Scripts/Petrograd/Nevsky/modules.py",
            "Scripts/PalaceArt/materials.py",
            "Scripts/PalaceArt/palette.py",
            "Saved/Art/means.json",
            "Content/" + LAYER[6:] + ".uasset",
            "Saved/Nevsky/Build/imported.json",
        )
    }
    for n, h in d["project_sha256"].items():
        if n.startswith("Scripts/"):
            assert sha(repo / n) == h, n
    d["packages"] = {
        f.relative_to(stage).as_posix(): dict(sha256=sha(f), bytes=f.stat().st_size)
        for f in files
    }
    plates = load("plates.json")
    assert (
        plates["layout"] == d["layout_sha256"]
        and plates["blend"] == d["blender_sha256"]
    )
    assert plates["renderer"] == sha(src / "render.py")
    assert plates["cameras"] == sha(src / "cameras.py") and len(plates["files"]) == 7
    assert metal["views"] == json.loads(json.dumps(VIEWS)) and metal[
        "last_lod_components"
    ] == len(d["actors"])
    assert metal["renderer"] == sha(src / "capture.py")
    assert set(metal["pngs"]) == {k for k, *_ in VIEWS}
    for k, h in metal["pngs"].items():
        assert h == sha(out / ("UE_" + k + ".png")), k
    for name, h in plates["files"].items():
        assert h == sha(out / (name + ".png")), name
    frames = ["UE_" + v[0] for v in metal["views"]] + list(plates["files"])
    for k, target in game["windows"].items():
        assert target["sha256"] == sha(out / ("Game_" + k + ".png"))
        frames.append("Game_" + k)
    png = [out / (key + ".png") for key in frames]
    assert len({sha(f) for f in png}) == len(frames)
    assert all(
        f.read_bytes().endswith(bytes.fromhex("0000000049454e44ae426082")) for f in png
    )
    d["color"] = validate()
    d["review_sha256"] = {f.name: sha(f) for f in png}
    assert (
        movement["swept_steps"] == 2 * d["UE_clear"]["capsules"]
        and movement["doors_blocking"] == d["UE_clear"]["doors"]
    )
    assert d["seams"] == load("seams.json")
    d["plates_sha256"] = sha(out / "plates.json")
    d["reference"] = "Docs/Historical/NevskyWest.md"
    d["reference_sha256"] = sha(repo / d["reference"])
    d["geometry_local_m"] = {
        "axes": "model x north, y east, z up",
        "min": [
            tests["bounds_local_m"][0][0],
            -tests["bounds_local_m"][1][1],
            tests["bounds_local_m"][0][2],
        ],
        "max": [
            tests["bounds_local_m"][1][0],
            -tests["bounds_local_m"][0][1],
            tests["bounds_local_m"][1][2],
        ],
    }
    d["validation_bounds_space"] = "Blender (x, -y, z), metres"
    review = dict(
        level=d["level"],
        color=d["color"]["views"],
        standalone=d["color"]["standalone"],
        game=d["game"]["windows"],
        frames=frames,
        sw=movement["swept_steps"],
        lod=d["lod_triangles_expanded"],
        models=len(d["models"]),
        actors=len(d["actors"]),
    )
    page = (
        (src / "review.html")
        .read_text()
        .replace("/*DATA*/", json.dumps(review, ensure_ascii=False))
    )
    (out / "Review.html").write_text(page)
    d["review_sha256"]["Review.html"] = sha(out / "Review.html")
    (out / "NW17.json").write_text(json.dumps(d, indent=2, ensure_ascii=False))
    doc = repo / "Docs/Historical/NevskyWest.md"
    docs = [
        out / f
        for f in [
            "plates.json",
            "layout.json",
            "integration.json",
            "checks.json",
            "parents.json",
            "movement.json",
            "metal.json",
            "game.json",
            "color.json",
            "seams.json",
            "NW17.json",
            "Review.html",
            "NevskyWest1917.blend",
        ]
    ]
    path = out / "NW17.zip"
    tmp = path.with_suffix(".partial")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for f in files:
            z.write(f, f.relative_to(stage))
        for f in [doc, *scripts, *docs, *png, *fbx]:
            z.write(f, f.relative_to(repo))
    with zipfile.ZipFile(tmp) as z:
        assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
        assert {v for v in z.namelist() if v.startswith("Content/")} == set(
            d["packages"]
        )
        for name, v in d["packages"].items():
            assert hashlib.sha256(z.read(name)).hexdigest() == v["sha256"]
    os.replace(tmp, path)
    (out / "NW17.sha256").write_text(sha(path) + "  NW17.zip\n")
    print(
        "NW17_PACKAGE",
        len(files),
        sum(f.stat().st_size for f in files),
        len(frames),
        path.stat().st_size,
        sha(path),
    )


if __name__ == "__main__":
    deliver()
