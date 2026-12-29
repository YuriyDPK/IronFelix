"""Publish exclusively the assets verified from this exact level and the matching evidence."""

import hashlib, json, math, base64, os, zipfile
from pathlib import Path
from itertools import product

src = Path(__file__).resolve().parent
repo = src.parents[2]
pilot = Path(os.environ["KC17_PROJECT"]).resolve()
out = repo / "Saved/KazanCathedral"
stage = out / "Stage"
root = "Environment/PalaceArt/KazanCathedral/"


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


def local(d, p):
    x, y, z, rot, *scale = p
    x, y = (x - d["center"][0]) / 100, (y - d["center"][1]) / 100
    a = math.radians(d["yaw"])
    return [
        x * math.cos(a) + y * math.sin(a),
        y * math.cos(a) - x * math.sin(a),
        z / 100,
        rot - d["yaw"],
        *scale,
    ]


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
    assert set(d["replace_by_id"]) == {"EKazan", "EColonnade"}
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
    d["frame"].update(
        center_ue_cm=plan["center"],
        yaw=plan["yaw"],
        axes="+X liturgical west, +Y towards Nevsky, Z up. Blender scene uses -Y towards Nevsky.",
    )
    d["epoch"] = plan["epoch"]
    d["validation"] = tests
    d["character"] = movement
    d["blender_sha256"] = sha(out / "KazanCathedral1917.blend")
    game = load("game.json")
    assert game["level"] == d["level"] and game["layout"] == d["layout_sha256"]
    assert len(game["windows"]) == 3
    d["game"] = game
    d["metal"] = metal
    d["seams"] = seams
    d["placement"] = {
        "default": "isolated review only",
        "level_instance_transform": "identity, no origin shift",
        "joint_strategy": "Coordinator checks EKazan and EColonnade against live WP descriptors, hides old proxies as a pair, and places KC17 only after verifying canal and street joins. Preserve original GUID and NEV_ID. Keep terrain EWest. Do not mount both sets.",
        "caveats": [
            "C for exact openings, surface colour, relief poses, steps, garden beds and fence alignment",
            "Approval of world integration, WP/HLOD, navigation and -game profile pending",
        ],
        "interior": "Detach Leaf, Paradise, GateStory* first. Retain the independent shell and gallery. Future fit-out supplies the interior floor and vaults.",
    }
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
            "Scripts/PalaceArt/materials.py",
            "Scripts/PalaceArt/palette.py",
            "Saved/Art/means.json",
            "Saved/East/Build/imported.json",
        )
    }
    d["packages"] = {
        f.relative_to(stage).as_posix(): dict(sha256=sha(f), bytes=f.stat().st_size)
        for f in files
    }
    frames = ["UE_" + v[0] for v in metal["views"]] + [
        "Nevsky",
        "Portico",
        "Arcade",
        "Gates",
        "Kutuzov",
        "Barclay",
        "West",
        "Plan",
        "South",
        "Icon",
        "Dome",
    ]
    frames.insert(0, frames.pop(frames.index("UE_Bulla")))
    for k, target in game["windows"].items():
        assert target["sha256"] == sha(out / ("Game_" + k + ".png"))
        frames.append("Game_" + k)
    png = [out / (key + ".png") for key in frames]
    assert len({sha(f) for f in png}) == len(frames)
    d["review_sha256"] = {f.name: sha(f) for f in png}
    (out / "KC17.json").write_text(json.dumps(d, indent=2, ensure_ascii=False))
    bulla = pilot / "Saved/East/kazan.jpg"
    assert (
        "creativecommons.org/licenses/by/4.0" in bulla.with_suffix(".html").read_text()
    )
    review = dict(
        files=frames,
        site=d["lots"],
        routes=seams["routes"],
        movement=movement["routes"],
        columns=[local(plan, p) for p in plan["models"]["Corinthian"]["places"]],
        photo="data:image/jpeg;base64," + base64.b64encode(bulla.read_bytes()).decode(),
    )
    (out / "Review.html").write_text(
        (src / "review.html")
        .read_text()
        .replace(
            "/*KC_DATA*/", json.dumps(review, ensure_ascii=False).replace("</", "<\\/")
        )
    )
    doc = repo / "Docs/Historical/KazanCathedral.md"
    docs = [
        out / f
        for f in [
            "layout.json",
            "integration.json",
            "checks.json",
            "parents.json",
            "movement.json",
            "metal.json",
            "game.json",
            "seams.json",
            "KC17.json",
            "Review.html",
            "KazanCathedral1917.blend",
        ]
    ]
    path = out / "KC17.zip"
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
    (out / "KC17.sha256").write_text(sha(path) + "  KC17.zip\n")
    print(
        "KC17_PACKAGE",
        len(files),
        sum(f.stat().st_size for f in files),
        len(frames),
        path.stat().st_size,
        sha(path),
    )


if __name__ == "__main__":
    deliver()
