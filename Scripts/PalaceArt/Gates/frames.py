"""Compare repeatable steady samples and transitions separately. Do not mix screenshots into hitch counts."""

from pathlib import Path
import json, csv, sys, re, statistics, math, itertools

saved = Path(__file__).resolve().parents[3] / "Saved/Gates"
csv.field_size_limit(2**25)


def summarize(frames):
    values = sorted(float(r["FrameTime"]) for r in frames)
    avg = lambda k: round(statistics.mean(float(r[k]) for r in frames), 2)
    return dict(
        n=len(frames),
        fps=round(1000 / statistics.mean(values), 2),
        ms=avg("FrameTime"),
        p95=round(values[math.ceil(0.95 * len(values)) - 1], 2),
        p99=round(values[math.ceil(0.99 * len(values)) - 1], 2),
        over_16_67=sum(t > 1000 / 60 for t in values),
        over_50=sum(t > 50 for t in values),
        over_100=sum(t > 100 for t in values),
        max=round(max(values), 2),
        gpu=avg("GPUTime"),
        game=avg("GameThreadTime"),
        render=avg("RenderThreadTime"),
        physical_mib=avg("PhysicalUsedMB"),
        visibility=avg("Exclusive/RenderThread/EventWait/Visibility"),
        draws=avg("RHI/DrawCalls") or None,
        flush_ms=avg("Exclusive/GameThread/FlushAsyncLoading"),
        gc_max_ms=round(max(float(x.get("Exclusive/GameThread/GarbageCollection",0)) for x in frames),2),
        shadow=avg("GPU/ShadowDepths"),
        cloud=avg("GPU/VolumetricCloud"),
        lumen=avg("GPU/LumenSceneUpdate"),
    )


def inspect(folder, ref):
    p = json.loads((folder / "protocol.json").read_text())
    assert (
        p["profile"] == ref["profile"]
        and p["hashes"]["DefaultDeviceProfiles.ini"]
        == ref["hashes"]["DefaultDeviceProfiles.ini"]
    )
    assert p["commands"][:60] == ref["commands"][:60] and p["extra"][-1].startswith(
        ref["extra"][-1]
    )
    with (folder / "results.csv").open() as f:
        frames = list(itertools.islice(csv.DictReader(f), 5555))
    assert len(frames) == 5555
    log = (folder / "game.log").read_text(errors="replace")
    windows = [frames[325 + i * 363 : 425 + i * 363] for i in range(15)]
    # Commands at frame 435 + i * 363 request a PNG. They block Metal and include disk I/O.
    samples = [
        (i, x) for i, x in enumerate(frames) if i >= 110 and (i - 435 + 3) % 363 > 10
    ]
    stress = [x for _, x in samples]
    hitches = [r for r in stress if float(r["FrameTime"]) > 100]
    # Keep counters for the common route apart from a longer run's extra views.
    prefix = re.split(r"CSVEvent .+?\[Frame 5555\]", log, maxsplit=1)[0]
    game = dict(
        facades=summarize(sum(windows[:9], [])),
        pavement=summarize(sum(windows[9:], [])),
        all_views=summarize(sum(windows, [])),
        travel=summarize(stress),
        slowest_non_capture=sorted(
            [(round(float(x["FrameTime"]), 2), i) for i, x in samples], reverse=True
        )[:6],
        loader="AsyncLoading2 - Created: Async Loading Thread: true" in log,
        waits_to_route_end=prefix.count("Waiting on static mesh StaticMesh "),
        street_mesh_waits=re.findall(
            r"Waiting for skinned assets to be ready [^\n]*?\((SK_Street_P\d+)\)",
            prefix,
        ),
        held_meshes=max(
            map(int, re.findall(r"StreetMeshCache hold=(\d+)", log)), default=0
        ),
        overlaps_50ms_flush=sum(
            float(r["Exclusive/GameThread/FlushAsyncLoading"]) > 50 for r in hitches
        ),
        over_100_by_thread={
            k: sum(float(r[k]) > 100 for r in hitches)
            for k in ("GameThreadTime", "RenderThreadTime", "GPUTime")
        },
        fields=log.count("Finished distance field build"),
        vsm=log.count("[VSM]"),
        errors=log.count("Error: "),
        pawn_probes=[log.count("pawnBlock=" + str(v)) for v in (1, 0)],
        args=p["extra"],
    )
    loads = [json.loads(row) for row in (folder / "load.jsonl").read_text().splitlines()]
    if loads:
        game["background"] = dict(
            mean_other_cpu=round(statistics.mean(x["other_cpu"] for x in loads),1),
            max_unreal=max(x["unreal"] for x in loads),
            max_blender_cpu=max(x["blender"] for x in loads),
            max_build_cpu=max(x["build_cpu"] for x in loads),
        )
    drives={}
    for model,distance,speed in re.findall(
        r"DriveAudit SM_NT_Run(\w+) road=[\d.]+ travel=([\d.]+) speed=([\d.]+)",log
    ):
        drives.setdefault(model,[]).append((float(distance)/100.,float(speed)))
    if drives:
        routes=json.loads((Path(__file__).parent/"circuits.json").read_text())
        assert drives.keys()==routes.keys()
        game["fleet"]={}
        for model,entries in drives.items():
            road=routes[model]
            length=sum(math.dist(p[:2],road[i-1][:2]) for i,p in enumerate(road))/100
            assert entries[-1][0]>1, (model, entries[-1])
            game["fleet"][model]=dict(
                meters=round(entries[-1][0],2),
                laps=round(entries[-1][0]/length,2),
                samples=len(entries),stops=sum(v<1 for _,v in entries[1:]),
                sample_interval_s=5,  # nominal reporting interval in simulation time
            )
        print(game["fleet"])
    for k in ("facades", "pavement", "all_views", "travel"):
        b = game[k]
        print(
            folder.name,
            k,
            *[
                b[x]
                for x in (
                    "fps",
                    "ms",
                    "p95",
                    "p99",
                    "over_16_67",
                    "over_100",
                    "max",
                    "gpu",
                    "physical_mib",
                )
            ],
        )
    print(
        game["slowest_non_capture"],
        game["fields"],
        game["vsm"],
        game["errors"],
        game["pawn_probes"],
    )
    counts = re.findall(
        r"pawnBlock=(\d) contacts=(\d)/(\d) stride=[^ ]+ clip=(A_P\d+)_", log
    )
    if counts:
        game["pawn_tests"] = dict(
            people=len(set(t[3] for t in counts)),
            entries=len(counts),
            blocked=sum(int(t[1]) for t in counts),
            clear_starts=sum(int(t[2]) for t in counts),
            failed=[t[3] for t in counts if t[0] == "0"],
        )
        print(game["pawn_tests"])
    if any("Input.+key W" in s for s in p["commands"]):
        first = next(int(s.split(":")[0]) for s in p["commands"] if "Input.+key W" in s)
        end = next(int(s.split(":")[0]) for s in p["commands"] if "Input.-key W" in s)
        with (folder / "results.csv").open() as f:
            frames = list(itertools.islice(csv.DictReader(f), first, end))
        assert len(frames) == end - first
        game["walk"] = summarize(frames)
        loc = [
            list(map(float, t))
            for t in re.findall(
                r"CharMoveComp.LastUpdateLocation = \(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)\)",
                log,
            )
        ]
        if len(loc) == 2:
            game["walk"]["displacement_m"] = round(math.dist(*loc) / 100, 2)
        game["walk"]["walking_samples"] = log.count(
            "CharMoveComp.MovementMode = MOVE_Walking"
        )
        print("W", game["walk"])
    return game


ref = json.loads((saved / "After03/protocol.json").read_text())
series = {k: inspect(saved / k, ref) for k in sys.argv[1:]}
(saved / sys.argv[-1] / "frames.json").write_text(json.dumps(series, indent=2) + "\n")
