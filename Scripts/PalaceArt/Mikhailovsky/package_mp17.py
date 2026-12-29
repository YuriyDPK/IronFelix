"""Seal the isolated handoff after UE import, reload, gameplay and performance capture."""

import sys, shutil, itertools, re, csv
from mp_common import *
from play import views


def bounds(row):
    points = []
    for x, y, z, yaw, pitch, scale in row["places"]:
        a = math.radians(yaw)
        for i, j, k in itertools.product(*zip(*row["bounds_cm"])):
            points.append(
                (
                    x + scale * i * math.cos(a) - j * math.sin(a),
                    y + scale * i * math.sin(a) + j * math.cos(a),
                    z + k,
                )
            )
    return [[round(fn(axis), 3) for axis in zip(*points)] for fn in (min, max)]


def seal(check, game, walk):
    control, view, run = [OUT / k for k in (check, game, walk)]
    validate_frame()
    proof = read(control / "collision.json")
    assert not proof["failed"] and "MP17_OK verify" in (control / "ue.log").read_text(errors="replace")
    movement = read(run / "route.json")
    assert not movement["failed"]
    layout = read(DOC / "layout.json")
    stats = read(DOC / "mesh_stats.json")
    deps = read(DOC / "dependencies.json")
    assert ENSEMBLE in deps and PREVIEW_LEVEL in deps
    packages = {}
    shared = {}
    for pkg in deps:
        assert pkg.startswith("/Game/")
        owner = ROOT if pkg.startswith(BASE + "/") else PROJECT
        name = "Content/" + pkg[6:] + (".umap" if pkg in [ENSEMBLE, PREVIEW_LEVEL] else ".uasset")
        if not (owner / name).exists():
            raise RuntimeError(name)
        (packages if owner == ROOT else shared)[name] = sha(owner / name)
    source = ROOT / "Content" / BASE[6:]
    for path in source.rglob("*.uasset"):
        if str(path.relative_to(ROOT)) not in packages:
            print("Exclude unreferenced package", path)
    modules = {}
    for k, row in layout["models"].items():
        if k == "PreviewGrade":
            continue
        assert row["path"] in deps[ENSEMBLE] and stats[k]["hulls"] == row["collision"]
        lo, hi = row["bounds_cm"]
        modules[k] = dict(
            asset=row["path"],
            instances=len(row["places"]),
            bounds_cm=bounds(row),
            size_cm=[round(b - a, 3) for a, b in zip(lo, hi)],
            **stats[k],
        )
    survey = read(DOC / "survey.json")
    art = {
        k: world(*v)
        for k, v in dict(
            MainGate=(0, 92, 0.165),
            StairToe=(0, 34.4, 0.165),
            Vestibule=(0, 23.89, 1.381),
            GardenSteps=(0, -32.79, 0.171),
            WestCourt=(-122, 53, 0),
            NorthPassage=(-89, 8, 0.171),
            EastPassage=(55, 45, 0.165),
            Moika=(32, -257, 0.171),
            PondWest=(108, -79, 0.198),
            PondEast=(148, -79, 0.198),
            Square=(1, 116, 0.165),
            SpasNorth=(*read(DOC / "paths.json")["gate"], 0.165),
            SpasSouth=(*read(DOC / "paths.json")["second"], 0.165),
        ).items()
    }
    assert layout["models"]["PreviewGrade"]["path"] not in deps[ENSEMBLE]
    manifest = dict(
        schema="MP17.1",
        epoch="1917-12 OS",
        frame=layout["frame"],
        ci_sha256=sha(PROJECT / "Docs/Historical/FullCity/CI17.json"),
        reference_cm=world(0, 0),
        yaw=YAW,
        level=ENSEMBLE,
        level_transform=dict(location_cm=[0, 0, 0], rotation=[0, 0, 0], scale=[1, 1, 1]),
        review_only=[PREVIEW_LEVEL, "PreviewGrade"],
        basis="UE cm, yaw deg. layout.json places = X,Y,Z,yaw,pitch,scaleX. Local Blender = X,-Y,Z metres.",
        seams_cm=art,
        portals=[
            dict(
                id="Vestibule" + str(i + 1),
                sill=world(x, 23.89, 1.381),
                outward_yaw=YAW + 90,
                opening_cm=[264, 330],
                closed=True,
            )
            for i, x in enumerate([-8.57, -4.285, 0, 4.285, 8.57])
        ],
        modules=modules,
        packages=packages,
        shared=shared,
        legacy={k: v["path"] for k, v in survey["legacy"].items()},
        legacy_filter="survey.json + actor and transform match, require SB17 before C03 replacement",
        geometry=sha(DOC / "layout.json"),
        blend=sha(DOC / "MP17.blend"),
    )
    write(DOC / "integration.json", manifest)
    perf = read(view / "perf.json")
    csv.field_size_limit(2**25)
    with (view / "results.csv").open() as f, (DOC / "frames.csv").open("w", newline="") as out:
        rows = list(csv.DictReader(f))
        keys = ["FrameTime", "GameThreadTime", "RenderThreadTime", "GPUTime", "PhysicalUsedMB"]
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["View", "Frame", *keys])
        for i, k in enumerate(["PlayerStart", *views]):
            for f in range(199 + i * 240, 319 + i * 240):
                writer.writerow([k, f + 1, *[rows[f][field] for field in keys]])
    log = (run / "ue.log").read_text(errors="replace")
    speed = float(re.findall(r"MaxWalkSpeed = ([.0-9]+)", log)[-1])
    assert "BP_ThirdPersonCharacter_C" in log and "BP_ThirdPersonGameMode_C" in log
    assert (
        "CollisionCylinder.CapsuleRadius = 35." in log
        and "CollisionCylinder.CapsuleHalfHeight = 90." in log
    )
    assert PREVIEW_LEVEL in log
    source = read(OUT / "source_check.json")
    assert len(source) == len(stats) and not any(v["bad"] for v in source.values())
    for k, row in layout["models"].items():
        assert source[row["name"]]["triangles"] == stats[k]["lods"][0] == row["triangles"]
    write(DOC / "source_validation.json", source)

    def memory(folder):
        table = read(folder / "memory.json")["elapsed_ue_count_rss_kb"]
        return dict(
            peakRSS_MiB=round(max(row[2] for row in table) / 1024, 1),
            seconds=table[-1][0],
            concurrentUE=max(row[1] for row in table),
        )

    write(
        DOC / "measurements.json",
        dict(
            collision=proof,
            movement=movement,
            metrics=perf,
            views=memory(view),
            walk=memory(run),
            camera=views,
            game=dict(
                level=PREVIEW_LEVEL,
                mode="BP_ThirdPersonGameMode_C",
                pawn="BP_ThirdPersonCharacter_C",
                capsule_cm=[35, 90],
                max_walk_speed_cm_sec=speed,
            ),
            inputs={
                k.name: {file: sha(k / file) for file in ("ue.log", "results.csv") if (k / file).is_file()}
                for k in (control, view, run)
            },
        ),
    )
    folder = DOC / "Views"
    folder.mkdir(exist_ok=True)
    for name in [*views, *movement["samples"]]:
        shot = (view if name in views else run) / (name + ".png")
        assert shot.stat().st_size > 10000
        if not (folder / shot.name).exists() or sha(folder / shot.name) != sha(shot):
            shutil.copyfile(shot, folder / shot.name)
    print("MP17 SEALED", len(modules), len(packages), len(shared), memory(view), memory(run))


if __name__ == "__main__":
    seal(*sys.argv[1:])
