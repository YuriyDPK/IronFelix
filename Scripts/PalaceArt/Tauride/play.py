"""Offscreen Metal tests on the isolated level with the project's real pawn."""

from runner import *
import re, csv, statistics


def pose(x, y, h, tx, ty, tz):
    pitch = math.degrees(math.atan2(tz - h, math.hypot(tx - x, ty - y)))
    yaw = YAW + math.degrees(math.atan2(ty - y, tx - x))
    return "BugItGo " + " ".join("%.4f" % v for v in [*world(x, y, h), pitch, yaw, 0])


from paths import routes, ground

views = {
    "Facade": (6, 54, 2.41, 0, -6, 9.843),
    "Portico": (30, 24, 2.37, 0, 3.8, 6.323),
    "Gate": (-50, 67, 2.54, -39, 31, 4.59),
    "Garden": (20, -125, 6.01, 1, -87, 12.31),
    "Birdseye": (59, 162, 162, 0, -23, 0),
    "Vestibule": (0, -5, 2.15, 0, -21, 4.3),
    "Dome": (-2, -20, 2.293, 2, -30, 8.34),
    "Catherine": (-29, -47.33, 2.64, 9, -49, 5.147),
    "Duma": (0, -69, 5.452, 0, -89, 6.824),
    "Tribune": (-5, -87, 3.247, 3, -70, 5.279),
    "Office": (26, -23.5, 2.51, 17, -23.83, 3),
}
count = 10


def protocol(walk):
    cmds = {34: "DisableAllScreenMessages", 62: "getall CharacterMovementComponent MaxWalkSpeed"}
    cmds[22] = "Editor.AsyncTextureCompilationFinishAll"
    cmds[63] = "getall CapsuleComponent CapsuleHalfHeight"
    cmds[64] = "getall CapsuleComponent CapsuleRadius"
    shots = []
    if walk:
        n = 80
        speed = float(os.environ.get("TP17_ROUTE_SPEED", 440))
        for name, x, y, a, b in routes:
            cmds[n] = pose(x, y, ground(x, y) + 1.31, a, b, ground(x, y) + 1.31)
            cmds[n + 1] = "Walk"
            n += 32
            cmds[n] = "Input.+key W true"
            frames = round(2000 * math.hypot(a - x, b - y) / speed)
            for i in range(count):
                f = n - 3 + round((frames + 2) * i / (count - 1))
                if f + 1 == n + frames:
                    f -= 1
                cmds[f] = "getall CharacterMovementComponent LastUpdateLocation"
                cmds[f + 1] = "getall CharacterMovementComponent MovementMode"
            f = n + round(frames * 0.644)
            while f in cmds:
                f += 1
            cmds[f] = "shot"
            shots.append(name)
            n += frames
            cmds[n] = "Input.-key W"
            n += 24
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
            assert time.monotonic() - start < 1650, "TP17 timeout"
            time.sleep(1)
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=330)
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


def movement(log, folder):
    locations = [
        tuple(map(float, p))
        for p in re.findall(r"LastUpdateLocation = \(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)", log)
    ]
    modes = re.findall(r"MovementMode = (MOVE_\w+)", log)
    paths = {}
    assert len(locations) == len(modes) == len(routes) * count, (len(locations), len(modes))
    failed = []
    for i, (name, x, y, a, b) in enumerate(routes):
        path = []
        length = math.hypot(a - x, b - y)
        u, v = (a - x) / length, (b - y) / length
        for j in range(i * count, (i + 1) * count):
            xx, yy, h = locations[j]
            px, py = local(xx, yy)
            path.append([round(px, 3), round(py, 3), round(h, 2), modes[j]])
            if (
                abs((px - x) * v - (py - y) * u) > 0.6
                or abs(h - 100 * ground(px, py) - 93) > 34
                or modes[j] != "MOVE_Walking"
            ):
                failed.append((name, j, "capsule", path[-1]))
        travel = (path[-1][0] - x) * u + (path[-1][1] - y) * v
        print(name, round(travel, 2), path[0], path[-1])
        if math.dist((x, y), path[0][:2]) > 0.41 or abs(travel - length) > 2.4:
            failed.append([name, "progress", travel])
        if name == "WestStairs" and path[-1][2] < 500:
            failed.append([name, "flight"])
        if name == "Rake" and max(r[2] for r in path) < 366:
            failed.append([name, "rake"])
        paths[name] = path
    write(folder / "route.json", dict(samples=paths, failed=failed))
    assert not failed, failed[:10]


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
        stats["over_budget_pct"] = round(
            100 * sum(float(r["FrameTime"]) > 1000 / 60 for r in window) / len(window), 1
        )
        stats["fps"] = round(1000 / stats["FrameTime"][0], 1)
        out["samples"][name] = stats
        print(name, stats["fps"], stats["FrameTime"])
    write(folder / "perf.json", out)


def run_game(run, active=None):
    walk = run.startswith("Walk")
    n, cmds, names = protocol(walk)
    args = [
        "-AsyncTextureCompilation=0",
        "-csvGpuStats",
        "-csvCaptureFrames=" + str(n),
        "-csvExecCmds=" + cmds,
    ]
    if walk:
        args += ["-UseFixedTimeStep", "-FPS=20"]
    folder = OUT / run
    if "--report" not in sys.argv:
        launch("game", run, args, waitgame, active)
    log, size = collect(folder, names)
    if walk:
        movement(log, folder)
    else:
        performance(folder, size)

    return log


if __name__ == "__main__":
    key = sys.argv[1]
    if key.startswith(("Suite", "Replay")):
        suffix = key.removeprefix("Suite").removeprefix("Replay")
        with session(True) as active:
            if "--study" in sys.argv:
                launch("study", "Build" + suffix, active=active)
            if key.startswith("Suite"):
                launch("verify", "Review" + suffix, active=active)
            else:
                from handoff import check_integration

                for layer in ("Exterior", "Interiors"):
                    check_integration(layer)
                for path, h in read(DOC / "preview.json")["packages"].items():
                    assert sha(ROOT / path) == h, path
            log = run_game("Views" + suffix, active)
            speeds = re.findall(r"MaxWalkSpeed = ([.0-9]+)", log)
            if speeds:
                os.environ["TP17_ROUTE_SPEED"] = speeds[-1]
            run_game("Walk" + suffix, active)
    else:
        run_game(key)
