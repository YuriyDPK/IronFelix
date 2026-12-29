"""Seal the isolated handoff after UE import, reload, gameplay and performance capture."""

import sys, shutil, itertools, re, csv
from pf_common import *
from play import views, motion_frames
from handoff import packages, inputs, source_files, requires, graph, prepare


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
    assert not proof["failed"] and "PF17_OK verify" in (control / "ue.log").read_text(errors="replace")
    layout = read(DOC / "layout.json")
    stats = read(DOC / "mesh_stats.json")
    deps = read(DOC / "dependencies.json")
    existing = read(DOC / "Existing.json")
    assert set(LEVELS.values()) <= set(graph(deps, PREVIEW_LEVEL))
    evidence = {k: sha(DOC / k) for k in inputs}
    generator = {k: sha(SRC / (k + ".py")) for k in source_files}
    owned = set()
    report = {}
    for tag, level in LEVELS.items():
        closure = packages(deps, level)
        owned.update(closure["packages"])
        modules = {}
        for key, row in layout["models"].items():
            if tag == "Winter":
                continue
            assert (group(key) == tag) == (row["path"] in deps[level]), key
            if group(key) != tag:
                continue
            assert stats[key]["hulls"] == row["collision"]
            assert all(p[4] == 0 for p in row["places"])
            lo, hi = row["bounds_cm"]
            modules[key] = dict(
                asset=row["path"],
                mesh_size_cm=[round(b - a, 3) for a, b in zip(lo, hi)],
                static_envelope_cm=bounds(row),
                digest=row["hash"],
                fbx_sha256=row["sha256"],
                count=len(row["places"]),
                transforms="layout.json#/models/" + key + "/places",
                animated=key.startswith("A_"),
                **stats[key]
            )
        labels = read(DOC / ("actors_" + tag + ".json"))
        extra = {}
        if tag == "People":
            extra["stations"] = read(DOC / "Stations.json")
        if tag == "Motion":
            extra["bindings"] = read(DOC / "motion_Motion.json")
        if tag == "Works":
            extra["rail_seams"] = existing["tracks"]
        limits = [q["static_envelope_cm"] for q in modules.values()]
        if not limits:
            limits = [
                [[x, y, z], [x, y, z + item["height"]]]
                for item in read(DOC / "Stations.json")
                for x, y, z in item["pavement"]
            ]
        box = [
            [round(op(b[i][axis] for b in limits), 3) for axis in range(3)] for i, op in enumerate((min, max))
        ]
        m = dict(
            schema="PF17.1",
            id="PF17_" + tag,
            epoch="1917-12",
            level=level,
            requires=requires[tag],
            preview_only=tag == "Winter",
            frame=validate_frame(),
            transform=[0, 0, 0, 0, 0, 0, 1, 1, 1],
            reference_cm=world(0, 0),
            yaw_deg=YAW,
            bounds_cm=box if tag != "Winter" else None,
            plot_corners_cm=existing["plot_corners_cm"],
            seams_cm=existing["seams_cm"],
            existing="Existing.json#/blocks",
            replace_automatically=[],
            generator=generator,
            evidence=evidence,
            actors=labels,
            models=modules,
            **closure,
            **extra
        )
        write(DOC / (tag + ".json"), m)
        report[tag] = dict(
            level=level,
            manifest=tag + ".json",
            models=len(modules),
            instances=sum(x["count"] for x in modules.values()),
            actors=len(labels),
            packages=len(closure["packages"]),
            shared=len(closure["shared"]),
        )
    assert sum(q["models"] for q in report.values()) == len(stats)
    write(
        DOC / "Manifest.json",
        dict(
            schema="PF17.1",
            base_commit="3456c5d6b8f697fae82094fc16d4463e6dfdcd2c",
            city=existing["schema"],
            identity_transform=True,
            preview_only="Winter",
            transform_format="X_cm,Y_cm,Z_cm,Yaw_deg,Pitch_deg,ScaleX",
            layers=report,
            files=len(owned),
            bytes=sum((ROOT / f).stat().st_size for f in owned),
        ),
    )
    (OUT / "paths.txt").write_text("\n".join(sorted(owned)) + "\n")
    prepare([k for k in LEVELS if k != "Winter"])
    print("CLOSURE", len(owned), report)
    return layout, stats, proof


def motion_samples(log):
    moving = read(DOC / "motion_Winter.json")
    assert len(moving) == 26
    data = {}
    for label, actor in moving.items():
        field = "RelativeLocation" if "Bridge" in label or "Ram" in label else "RelativeRotation"
        values = [
            line.split(" = ")[-1].strip()
            for line in log.splitlines()
            if "L_PF17_Motion_" in line and "." + actor + "." in line and field + " = " in line
        ]
        assert len(values) == 3 and len(set(values)) >= 2, (label, actor, field, values)
        data[label] = dict(component=field, values=values)
    heads = [line for line in log.splitlines() if "L_PF17_People_" in line and "LookYaw = " in line]
    assert len(heads) == len(read(DOC / "Stations.json")) * 3, len(heads)
    return dict(frames=list(motion_frames), actors=data, crew=len(heads) // 3)


def walk_timing(run, legs):
    """Record all W-held frames. Console probes and screenshots can stall these tests."""
    from statistics import median

    tracks = iter(legs)
    active = None
    samples = {}
    with (run / "results.csv").open() as stream:
        for index, row in enumerate(csv.DictReader(stream), 1):
            command = row["EVENTS"]
            if "CsvExecCommand : Input.+key W true" in command:
                assert active is None
                active = next(tracks)[0]
                samples[active] = []
            if "CsvExecCommand : Input.-key W" in command:
                assert active is not None
                active = None
            if active is not None:
                samples[active].append(
                    (
                        index,
                        float(row["FrameTime"]),
                        float(row["GPUTime"]),
                        "CsvExecCommand : shot" in command,
                    )
                )
    assert active is None and len(samples) == len(legs)
    timing = {}
    for name, rows in samples.items():
        shots = [p[0] for p in rows if p[3]]
        assert len(shots) == 1
        worst = max(rows, key=lambda x: x[1])
        timing[name] = dict(
            frames=len(rows),
            median_ms=round(median(r[1] for r in rows), 3),
            median_gpu_ms=round(median(r[2] for r in rows), 3),
            peak_ms=round(worst[1], 3),
            peak_frame=worst[0],
            shot_frame=shots[0],
            source=run.name,
        )
    return timing


def seal(check, game, walk):
    control, view, run = [OUT / k for k in (check, game, walk)]
    layout, stats, proof = manifests(control)
    assert read(DOC / "Loads.json")["level"] == PREVIEW_LEVEL, "Run the matching streaming comparison first"
    movement = read(run / "route.json")
    admin = OUT / walk.replace("Walk", "WalkAdmin", 1)
    more = read(admin / "route.json")
    assert PREVIEW_LEVEL in (admin / "ue.log").read_text(errors="replace")
    assert not more["failed"]
    movement["samples"].update(more["samples"])
    assert not movement["failed"]
    perf = read(view / "perf.json")
    csv.field_size_limit(2**25)
    from paths import routes, office_routes

    route_times = {**walk_timing(run, routes), **walk_timing(admin, office_routes)}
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
    assert math.dist(spawn, world(-19, 82, 1.0415)) < 3, spawn
    log = (run / "ue.log").read_text(errors="replace")
    speed = float(re.findall(r"MaxWalkSpeed = ([.0-9]+)", log)[-1])
    assert "BP_ThirdPersonCharacter_C" in log and "BP_ThirdPersonGameMode_C" in log
    assert (
        "CollisionCylinder.CapsuleRadius = 35." in log and "CollisionCylinder.CapsuleHalfHeight = 90." in log
    )
    assert PREVIEW_LEVEL in log
    source = read(OUT / "source_check.json")
    assert len(source) == len(stats) and not any(v["bad"] for v in source.values())
    for k, row in layout["models"].items():
        assert source[row["name"]]["triangles"] == row["triangles"], k
        # The UE triangle accessor exposes the conventional fallback for Nanite.
        if stats[k]["nanite"]:
            assert 0 < stats[k]["lods"][0] <= row["triangles"], k
        else:
            assert stats[k]["lods"][0] == row["triangles"], k
    write(DOC / "source_validation.json", source)

    def memory(folder):
        table = read(folder / "memory.json")["elapsed_ue_count_rss_kb"]
        with (folder / "results.csv").open() as stream:
            opening = [float(r["FrameTime"]) for r in itertools.islice(csv.DictReader(stream), 137)]
        load_log = (folder / "ue.log").read_text(errors="replace")
        registrations = re.findall(
            r"UWorld::AddToWorld: updating components for .*L_PF17_People_1917 took \(less than\) ([.0-9]+) ms",
            load_log,
        )
        return dict(
            first_csv_row_ms=opening[0],
            startup_peak_ms=max(opening[1:]),
            people_registration_max_ms=max(map(float, registrations), default=None),
            peakRSS_MiB=round(max(row[2] for row in table) / 1024, 1),
            seconds=table[-1][0],
            concurrentUE=max(row[1] for row in table),
        )

    write(
        DOC / "measurements.json",
        dict(
            motion=motion_samples(log),
            editor_init_errors=(control / "ue.log")
            .read_text(errors="replace")
            .count("LogAutomationTest: Error: Condition failed"),
            collision=proof,
            movement=movement,
            walk_frames=route_times,
            metrics=perf,
            views=memory(view),
            walk=memory(run),
            walk_admin=memory(admin),
            loads=read(DOC / "Loads.json"),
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
                for k in (control, view, run, admin)
            },
        ),
    )
    folder = DOC / "Views"
    folder.mkdir(exist_ok=True)
    # The walk and the static cameras deliberately share two view names.
    photos = {}
    for src, prefix, names in [(view, "", ["PlayerStart", *views]), (run, "Walk_", movement["samples"])]:
        for name in names:
            shot = (admin if prefix and name in more["samples"] else src) / (name + ".png")
            dst = folder / (prefix + shot.name)
            assert dst.name not in photos and shot.stat().st_size > 10000
            photos[dst.name] = sha(shot)
            if not dst.exists() or sha(dst) != photos[dst.name]:
                shutil.copyfile(shot, dst)
    write(DOC / "images.json", photos)
    from gallery import render

    measurements = read(DOC / "measurements.json")
    render(measurements, DOC)
    from report import report

    report()
    from interactive import render as render_plan

    render_plan()
    print("PF17 SEALED", len(layout["models"]), memory(view), memory(run))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        manifests(OUT / sys.argv[1])
    else:
        seal(*sys.argv[1:])
