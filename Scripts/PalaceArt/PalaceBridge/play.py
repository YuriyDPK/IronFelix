"""Offscreen Metal tests on the isolated level with the project's real pawn."""

from runner import *
import re, csv, statistics


def pose(x, y, h, tx, ty, tz):
    pitch = math.degrees(math.atan2(tz - h, math.hypot(tx - x, ty - y)))
    yaw = YAW + math.degrees(math.atan2(ty - y, tx - x))
    return "BugItGo " + " ".join("%.4f" % v for v in [*world(x, y, h), pitch, yaw, 0])


views = {
    "Overview": (-173, -70, 38, -30, 1, 1),
    "Profile": (0, 153, 6.6, 0, 0, 0.7),
    "Plan": (0, -8, 156, 0, 0, 0),
    "Deck": (-92, 7.5, z(-92) + 1.85, -70, 5.1, z(-70) - 0.42),
    "FromSpit": (152, 39, 14, 39, 0, 1.8),
    "Bearing": (-6, 46, 0.3, -30, 8, 1.7),
}


def protocol(walk, back=False):
    cmds = {34: "DisableAllScreenMessages", 62: "getall CharacterMovementComponent MaxWalkSpeed"}
    cmds[63] = "getall CapsuleComponent CapsuleHalfHeight"
    cmds[64] = "getall CapsuleComponent CapsuleRadius"
    shots = []
    if walk:
        # Fixed simulation clock only in the functional test, never in the benchmark.
        cmds[80] = pose(129, 12.47, 1.4, 9, 12.47, 1.4) if back else pose(-129, 4, 1.4, -9, 4, 1.4)
        cmds[81] = "Walk"
        cmds[120] = "Input.+key W true"
        # Sample at ~5.25 m regardless of which locomotion revision is loaded.
        speed = float(os.environ.get("PB17_ROUTE_SPEED", 440))
        duration = round(26150 * 20 / speed)
        for j in range(51):
            f = 117 + round((duration + 10) * j / 50)
            cmds[f] = "getall CharacterMovementComponent LastUpdateLocation"
            cmds[f + 1] = "getall CharacterMovementComponent MovementMode"
        for frac, name in [(0.15, "Crossing"), (0.47, "Midstream"), (0.83, "Arrival")]:
            f = 120 + round(frac * duration)
            while f in cmds:
                f += 1
            cmds[f] = "shot"
            shots.append(name)
        cmds[120 + duration] = "Input.-key W"
        n = 160 + duration
    else:
        cmds[105] = "getall CharacterMovementComponent MovementMode"
        cmds[106] = "getall CharacterMovementComponent LastUpdateLocation"
        cmds[321] = "shot"
        shots.append("PlayerStart")
        cmds[337] = "ShowFlag.SkeletalMeshes 0"
        for i, (name, ps) in enumerate(views.items()):
            start = 355 + i * 240
            cmds[start] = pose(*ps)
            cmds[start + 206] = "shot"
            shots.append(name)
        n = start + 236
    seq = ",".join(str(k) + ":" + cmds[k] for k in sorted(cmds))
    assert len(seq) < 13600
    return n, seq, shots


def waitgame(proc, folder):
    start = time.monotonic()
    log = folder / "ue.log"
    samples = []
    try:
        while proc.poll() is None:
            usage = subprocess.check_output(["ps", "-axo", "pid=,rss=,comm="], text=True)
            processes = [
                r.split(None, 2)
                for r in usage.splitlines()
                if r.endswith(("/UnrealEditor", "/UnrealEditor-Cmd"))
            ]
            samples.append(
                [
                    round(time.monotonic() - start, 1),
                    len(processes),
                    sum(int(m) for p, m, c in processes if p == str(proc.pid)),
                ]
            )
            if log.exists() and "CSV finalize time" in log.read_text(errors="replace"):
                time.sleep(2)
                return
            assert time.monotonic() - start < 870, "PB17 timeout"
            time.sleep(1)
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=100)
        write(folder / "memory.json", dict(elapsed_ue_count_rss_kb=samples))


def collect(folder, shots):
    log = (folder / "ue.log").read_text(errors="replace")
    assert "CSV finalize time" in log
    names = re.findall(r'Tracing Screenshot "([^"]+)" taken with size: (\d+ x \d+)', log)
    assert len(names) == len(shots), (names, shots)

    def source(rel):
        roots = [Path.home() / "Library/Application Support/Epic/UnrealEngine/5.9/Saved", PROJECT / "Saved"]
        minimum = (folder / "stdout.log").stat().st_birthtime
        found = [
            root / rel
            for root in roots
            if (root / rel).is_file() and (root / rel).stat().st_mtime >= minimum
        ]
        assert len(found) == 1, (found, rel)
        return found[0]

    assert len(set(names)) == len(shots)
    for (name, size), key in zip(names, shots):
        shutil.copy2(source("Screenshots/MacEditor/" + Path(name).name + ".png"), folder / (key + ".png"))
    csvname = Path(re.search(r"Writing CSV to file : (.*?\.csv)", log)[1]).name
    shutil.copy2(source("Profiling/CSV/" + csvname), folder / "results.csv")
    return log, names[0][1]


def movement(log, folder, back=False):
    locations = [
        tuple(map(float, p))
        for p in re.findall(r"LastUpdateLocation = \(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)", log)
    ]
    modes = re.findall(r"MovementMode = (MOVE_\w+)", log)
    path = []
    for (a, b, h), m in zip(locations, modes):
        x, y = local(a, b)
        floor_cm = z(x) * 100 + (15 if back else 0) if abs(x) <= END else (0 if x < 0 else -3.5)
        path.append([round(x, 3), round(y, 3), round(h - floor_cm, 2), m])
    write(folder / "route.json", dict(samples=path))
    print(len(path), path[:2], path[-2:])
    assert len(locations) == len(modes) == 51
    sign = -1 if back else 1
    assert sign * path[0][0] < -END and sign * path[-1][0] > END
    assert all(
        abs(y - (12.47 if back else 4)) < 0.42 and 85 < height < 109 and m == "MOVE_Walking"
        for x, y, height, m in path
    )
    assert all(0 < sign * (b[0] - a[0]) < 6 for a, b in zip(path, path[1:]))


def performance(folder, size):
    csv.field_size_limit(2**25)
    with (folder / "results.csv").open() as f:
        rows = list(csv.DictReader(f))
    out = {"size": size, "samples": {}}
    for i, name in enumerate(["PlayerStart", *views]):
        start = 115 + i * 240
        if i:
            assert "BugItGo" in rows[start - 1]["EVENTS"]
        window = rows[start + 84 : start + 204]
        assert len(window) == 120 and all("CsvExecCommand" not in row["EVENTS"] for row in window)
        stats = {}
        for field in (
            "FrameTime",
            "GameThreadTime",
            "RenderThreadTime",
            "GPUTime",
            "PhysicalUsedMB",
            "DrawCalls",
            "PrimitivesDrawn",
        ):
            if field not in window[0]:
                continue
            val = sorted(float(r[field]) for r in window)
            stats[field] = [round(statistics.mean(val), 3), round(val[113], 3), round(max(val), 3)]
        stats["fps"] = round(1000 / stats["FrameTime"][0], 1)
        out["samples"][name] = stats
        print(name, stats["fps"], stats["FrameTime"])
    write(folder / "perf.json", out)


if __name__ == "__main__":
    run = sys.argv[1]
    walk = run.startswith("Walk")
    back = run.startswith("WalkBack")
    n, cmds, names = protocol(walk, back)
    args = ["-csvGpuStats", "-csvCaptureFrames=" + str(n), "-csvExecCmds=" + cmds]
    if walk:
        args += ["-UseFixedTimeStep", "-FPS=20"]
    folder = OUT / run
    if "--report" not in sys.argv:
        launch("game", run, args, waitgame)
    log, size = collect(folder, names)
    if walk:
        movement(log, folder, back)
    else:
        performance(folder, size)
