"""Short Metal test with UE's default pawn. Runs only in the locked, standalone review host."""

import csv, json, statistics, math, hashlib, subprocess, time, shutil
from walk import world


def summary(values):
    return {
        "n": len(values),
        "median_ms": statistics.median(values),
        "p95_ms": sorted(values)[math.ceil(len(values) * 0.95) - 1],
        "over_33_33": sum(v > 1000 / 30 for v in values),
    }


def play(editor, host, stage, out):
    assert stage == out / "Stage" and host == stage / "STG17.uproject"
    saved = stage / "Saved"
    trial = json.loads((out / "trial.json").read_text())
    plan = json.loads((out / "layout.json").read_text())
    main = json.loads((out / "integration.json").read_text())
    assert trial["level"] == main["level"] and trial["fixture"].startswith(
        "/Game/STG17Review/Trial_"
    )
    views = [
        ("Prospect", (86.68, 16.88, 1.77), (51.76, 0, 8.228)),
        ("Corner", (121.415, 44.887, 8.16), (41.063, -30.237, 13.787)),
        ("Portal", (36.78, 10.36, 1.77), (36.78, 0, 4.817)),
        ("Garden", (14.794, -40.61, 1.77), (43, -14.45, 7.237)),
        ("Above", (89.12, 35.944, 95), (37.91, -26.44, 6.53)),
    ]
    cuts = []

    def files(ext):
        return {p: p.stat().st_mtime_ns for p in saved.rglob("*." + ext) if p.is_file()}

    before = {**files("png"), **files("csv")}
    for i, (name, p, q) in enumerate(views):
        pos = world(plan, p)
        dx, dy, dz = [v - u for u, v in zip(pos, world(plan, q))]
        yaw = math.degrees(math.atan2(dy, dx))
        pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
        frame = 160 + i * 165
        cuts.append(
            f"{frame}:BugItGo " + " ".join(f"{n:.3f}" for n in (*pos, pitch, yaw, 0))
        )
        cuts.append(f"{frame + 143}:shot")
    cmd = [
        str(editor),
        str(host),
        trial["fixture"],
        "-game",
        "-RenderOffScreen",
        "-windowed",
        "-ResX=1500",
        "-ResY=900",
        "-NoSound",
        "-Unattended",
        "-NoSplash",
        "-NoAutoSave",
        "-NoLiveCoding",
        "-nop4",
        "-NoZenAutoLaunch",
        "-ddc=(EnginePak,Local)",
        "-LocalDataCachePath=" + str(stage / "FileDDC"),
        "-UserDir=" + str(stage) + "/",
        "-GameUserSettingsIni=" + str(saved / "STG17User.ini"),
        f"-csvCaptureFrames={170 + 165 * len(views)}",
        "-ExitAfterCsvProfiling",
        # macOS UE quotes arguments containing spaces when constructing the command line.
        "-csvExecCmds=" + ",".join(cuts),
        "-stdout",
        "-FullStdOutLogOutput",
        "-corelimit=4",
    ]
    tic = time.monotonic()
    subprocess.run(cmd, cwd=stage, check=True, timeout=900)
    print("STG17_STANDALONE", time.monotonic() - tic)

    def changed(ext):
        return sorted(
            [p for p, t in files(ext).items() if before.get(p) != t],
            key=lambda p: p.stat().st_mtime_ns,
        )

    png = [p for p in changed("png") if "Screenshots" in p.parts]
    csvs = [p for p in changed("csv") if "Profiling" in p.parts]
    print("STG17_RECORDS", png, csvs)
    assert len(png) == len(views) and csvs

    def sha(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    assert len(set(map(sha, png))) == len(views)
    frame_data = []
    # UE records shader events in a single CSV cell on machines with cold caches.
    csv.field_size_limit(64 * 1024**2)
    with csvs[-1].open(encoding="utf-8-sig", errors="replace") as f:
        reader = csv.reader(f)
        header = next(reader)
        col = header.index("FrameTime")
        values = {
            v: []
            for v in (
                "RenderThreadTime",
                "GameThreadTime",
                "GPUTime",
                "RHI/DrawCalls",
                "RHI/PrimitivesDrawn",
                "RenderTargetPool/PeakUsedMB",
                "MemoryFreeMB",
            )
            if v in header
        }
        fields = {v: header.index(v) for v in values}
        for r in reader:
            if len(r) <= col:
                continue
            try:
                v = float(r[col])
            except ValueError:
                continue
            frame_data.append(v)
            for k, idx in fields.items():
                values[k].append(float(r[idx] or 0))
    values = {k: v for k, v in values.items() if any(v)}
    assert len(frame_data) >= 160 + 165 * (len(views) - 1) + 145
    windows = {}
    for i, (name, p, q) in enumerate(views):
        file = out / ("Game_" + name + ".png")
        shutil.copyfile(png[i], file)
        f = 160 + i * 165 + 40
        sample = frame_data[f : f + 100]
        assert len(sample) == 100 and min(sample) > 0
        windows[name] = dict(
            eye_local_m=p,
            aim_local_m=q,
            window_start=f,
            **summary(sample),
            medians={
                k: statistics.median(data[f : f + 100]) for k, data in values.items()
            },
            sha256=sha(file),
        )
    report = dict(
        **trial,
        layout=main["layout_sha256"],
        game="UE 5.9 default pawn, STG17 standalone content review",
        csv_sha256=sha(csvs[-1]),
        exec_commands=cuts,
        frame_ms=frame_data,
        windows=windows,
    )
    (out / "game.json").write_text(json.dumps(report, indent=2))
    print("STG17_GAME", windows)
