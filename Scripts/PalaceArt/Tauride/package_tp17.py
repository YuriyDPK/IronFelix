"""Seal the isolated handoff after UE import, reload, gameplay and performance capture."""

import sys, shutil, itertools, re, csv
from tp_common import *
from play import views
from handoff import packages, prior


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


def manifests(control):
    validate_frame()
    proof = read(control / "collision.json")
    assert not proof["failed"] and "TP17_OK verify" in (control / "ue.log").read_text(errors="replace")
    layout = read(DOC / "layout.json")
    stats = read(DOC / "mesh_stats.json")
    deps = read(DOC / "dependencies.json")
    assert ENSEMBLE in deps and INTERIORS in deps and PREVIEW_LEVEL in deps
    old = prior()
    write(DOC / "prior.json", old)
    write(DOC / "preview.json", dict(level=PREVIEW_LEVEL, **packages(deps, PREVIEW_LEVEL)))
    for title, level in (("Exterior", ENSEMBLE), ("Interiors", INTERIORS)):
        outer = level == ENSEMBLE
        modules = {}
        for k, r in layout["models"].items():
            if k.startswith("I_") == outer:
                assert r["path"] not in deps[level]
                continue
            assert r["path"] in deps[level] and stats[k]["hulls"] == r["collision"]
            lo, hi = r["bounds_cm"]
            modules[k] = dict(
                asset=r["path"],
                instances=len(r["places"]),
                bounds_cm=bounds(r),
                size_cm=[round(b - a, 3) for a, b in zip(lo, hi)],
                placements=r["places"],
                digest=r["hash"],
                fbx_sha256=r["sha256"],
                **stats[k],
            )
        volumes = [v["bounds_cm"] for v in modules.values()]
        box = [
            [round(op(b[i][axis] for b in volumes), 3) for axis in range(3)]
            for i, op in enumerate((min, max))
        ]
        seams = dict(Entrance=(0, -0.8, 0.84))
        if outer:
            seams.update(
                WestGate=(58.53, 58.4, 0.12),
                EastGate=(-58.53, 58.4, 0.12),
                StreetEast=(-58.53, 62, 0.12),
                StreetWest=(58.53, 62, 0.12),
                Garden=(0, -114, 0.12),
                SideEast=(-65, 37, 0.84),
                SideWest=(65, 37, 0.84),
                Ministerial=(-51, -103, 0.12),
            )
        else:
            seams.update(
                Vestibule=(0, -6, 0.84),
                Dome=(0, -25.3, 0.84),
                Catherine=(0, -47.95, 0.84),
                AssemblyUpper=(0, -63, 3.24),
                Lectern=(0, -85, 0.944),
                WestOffice=(22, -23.68, 0.84),
                EastOffice=(-22, -23.68, 0.84),
                WestLanding=(16.817, -18, 4.24),
                EastLanding=(-16.817, -18, 4.24),
            )
        m = dict(
            schema="TP17.1",
            epoch="1917-12 OS",
            frame=layout["frame"],
            ci_sha256=sha(PROJECT / "Docs/Historical/FullCity/CI17.json"),
            reference_cm=world(0, 0),
            yaw=YAW,
            bounds_cm=box,
            size_cm=[round(b - a, 3) for a, b in zip(*box)],
            level=level,
            level_transform=dict(location_cm=[0, 0, 0], rotation=[0, 0, 0], scale=[1, 1, 1]),
            review_only=[PREVIEW_LEVEL],
            basis="UE cm. Each placement = X,Y,Z,yaw degrees,pitch degrees,scaleX. Local Blender = X,-Y,Z metres.",
            seams_cm={name: world(*v) for name, v in seams.items()},
            actor_guids=read(DOC / ("actors_" + title + ".json")),
            joint=dict(
                closed_actor="TP17_PortalCaps_01",
                opening_cm=[304, 455],
                outward_yaw_deg=YAW + 90,
                combined="Exclude only the identified closure when staging both layers. Restore before streaming out the interior. No runtime logic supplied.",
            ),
            modules=modules,
            **packages(deps, level),
            legacy=old if outer else {},
            geometry=sha(DOC / "layout.json"),
            sources=sha(DOC / "Sources.md"),
            survey=sha(DOC / "survey.json"),
            generator={name: sha(SRC / name) for name in (
                "tp_common.py", "model.py", "assembly.py", "editor.py", "integrate.py", "place.py", "survey.py"
            )},
            blend=sha(DOC / "TP17.blend"),
        )
        write(DOC / (title + ".json"), m)
        print(title, len(modules), len(m["packages"]), len(m["shared"]), m["size_cm"])
    return layout, stats, proof


def seal(check, game, walk):
    control, view, run = [OUT / k for k in (check, game, walk)]
    layout, stats, proof = manifests(control)
    movement = read(run / "route.json")
    assert not movement["failed"]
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
    capture = (view / "ue.log").read_text(errors="replace")
    assert PREVIEW_LEVEL in capture
    start = re.findall(r"LastUpdateLocation = \(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)", capture)
    assert len(start) == 1 and "MovementMode = MOVE_Walking" in capture
    spawn = list(map(float, start[0]))
    assert math.dist(spawn, world(0, 50, 1.0415)) < 3, spawn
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
            vsm_warnings={k.name: data.count("Warning: [VSM]") for k, data in [(view, capture), (run, log)]},
            game=dict(
                level=PREVIEW_LEVEL,
                mode="BP_ThirdPersonGameMode_C",
                pawn="BP_ThirdPersonCharacter_C",
                capsule_cm=[35, 90],
                settled_cm=spawn,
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
    # The walk and the static cameras deliberately share two view names.
    photos = {}
    for src, prefix, names in [(view, "", ["PlayerStart", *views]), (run, "Walk_", movement["samples"])]:
        for name in names:
            shot = src / (name + ".png")
            dst = folder / (prefix + shot.name)
            assert dst.name not in photos and shot.stat().st_size > 10000
            photos[dst.name] = sha(shot)
            if not dst.exists() or sha(dst) != photos[dst.name]:
                shutil.copyfile(shot, dst)
    write(DOC / "images.json", photos)
    from gallery import render

    from validation import report

    measurements = read(DOC / "measurements.json")
    render(measurements, DOC)
    report(measurements)
    print("TP17 SEALED", len(layout["models"]), memory(view), memory(run))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        manifests(OUT / sys.argv[1])
    else:
        seal(*sys.argv[1:])
