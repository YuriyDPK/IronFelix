"""Publish exclusively the assets verified from this exact level and the matching evidence."""

import hashlib, json, math, os, zipfile
from pathlib import Path
from itertools import product
from alignment import measure

src = Path(__file__).resolve().parent
repo = src.parents[2]
pilot = Path(os.environ["STG17_PROJECT"]).resolve()
out = repo / "Saved/StroganovPalace"
stage = out / "Stage"
root = "Environment/PalaceArt/StroganovPalace/"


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
    assert set(d["replace_by_id"]) == {"E17"}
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
        axes="+X follows Nevsky from No.19 towards the Police Bridge, +Y towards Nevsky, Z up. Blender scene uses -Y towards Nevsky.",
    )
    d["epoch"] = plan["epoch"]
    d["validation"] = tests
    d["character"] = movement
    d["blender_sha256"] = sha(out / "StroganovPalace1917.blend")
    game = load("game.json")
    assert game["level"] == d["level"] and game["layout"] == d["layout_sha256"]
    assert set(game["windows"]) == {"Prospect", "Corner", "Portal", "Garden", "Above"}
    d["game"] = game
    d["metal"] = metal
    d["seams"] = seams
    d["placement"] = {
        "default": "isolated review only",
        "level_instance_transform": "identity, no origin shift",
        "joint_strategy": "Coordinator must verify E17 against live WP descriptors, suppress its legacy geometry only when STG17 is mounted, and preserve the GUID and NEV_ID. Keep E19, NEV-bridge, the quays, streets and their support. Align the 16.5 cm pavement to the 12 cm gate floor.",
        "caveats": [
            "C for exact finishes, court openings, sculpture details, roofline, garden layout and hardware. Gate leaves open for gameplay.",
            "Standalone review only. City integration, WP/HLOD, navigation and main game profiling pending.",
        ],
        "interior": "Nine local/world doorway markers in lots.entries. Replace selected Lobby and StreetDoor instances at fit-out. GateL/R pivot independently at the jambs. No fitted interiors.",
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
            "Scripts/Petrograd/Nevsky/modern.geojson",
            "Scripts/Petrograd/Nevsky/east.geojson",
            "Scripts/Petrograd/Nevsky/geography.py",
            "Scripts/Petrograd/Nevsky/modules.py",
            "Scripts/PalaceArt/materials.py",
            "Scripts/PalaceArt/palette.py",
            "Saved/Art/means.json",
            "Saved/East/Build/imported.json",
        )
    }
    for n, h in d["project_sha256"].items():
        if n.startswith("Scripts/Petrograd/"):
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
    assert len(plates["files"]) == 11 and len(metal["views"]) == 10
    for name, h in plates["files"].items():
        assert h == sha(out / (name + ".png")), name
    frames = ["UE_" + v[0] for v in metal["views"]] + list(plates["files"])
    for k, target in game["windows"].items():
        assert target["sha256"] == sha(out / ("Game_" + k + ".png"))
        frames.append("Game_" + k)
    png = [out / (key + ".png") for key in frames]
    assert len({sha(f) for f in png}) == len(frames)
    views = {k: (p, q, f) for k, p, q, f in metal["views"]}
    views["Gate1912"] = plates["gate_camera"]
    d["projection"] = measure(plan, views)
    d["review_sha256"] = {f.name: sha(f) for f in png}
    assert (
        movement["swept_steps"] == 2 * d["UE_clear"]["capsules"]
        and movement["bollards_blocking"] == 4
    )
    assert d["seams"] == load("seams.json")
    d["plates_sha256"] = sha(out / "plates.json")
    d["reference"] = "Docs/Historical/StroganovPalace.md"
    d["reference_sha256"] = sha(repo / d["reference"])
    d["geometry_local_m"] = {
        "axes": "model x from E19 to river, y to street, z up",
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
    d["placement"]["caveats"].append(
        "Two null player input messages in the isolated test host. No city input, streaming, HLOD or NavMesh tests."
    )
    review = dict(
        files=frames,
        site=d["lots"],
        routes=seams["routes"],
        movement=movement["routes"],
        columns=[local(plan, p) for p in plan["models"]["Composite"]["places"]],
        stats=game["windows"],
        projection=d["projection"],
        level=d["level"],
        count=len(d["models"]),
        lod=d["lod_triangles_expanded"],
        shots={},
    )

    def page(name):
        html = (src / "review.html").read_text()
        assert html.count("/*STG_DATA*/") == 1
        (out / name).write_text(
            html.replace(
                "/*STG_DATA*/",
                json.dumps(review, ensure_ascii=False).replace("</", "<\\/"),
            )
        )

    page("Review.html")
    d["review_sha256"]["Review.html"] = sha(out / "Review.html")
    (out / "STG17.json").write_text(json.dumps(d, indent=2, ensure_ascii=False))
    for key, p in {
        "Prospect": pilot / "Saved/East/387654_20_i_040.jpg",
        "Corner": out / "sp2-0.jpg",
        "Gate1912": out / "Gate1912.jpg",
    }.items():
        if p.is_file():
            review["shots"][key] = p.as_uri()
    page("Comparison.html")
    doc = repo / "Docs/Historical/StroganovPalace.md"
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
            "seams.json",
            "STG17.json",
            "Review.html",
            "StroganovPalace1917.blend",
        ]
    ]
    path = out / "STG17.zip"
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
    (out / "STG17.sha256").write_text(sha(path) + "  STG17.zip\n")
    print(
        "STG17_PACKAGE",
        len(files),
        sum(f.stat().st_size for f in files),
        len(frames),
        path.stat().st_size,
        sha(path),
    )


if __name__ == "__main__":
    deliver()
