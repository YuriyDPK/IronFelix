"""VI17 standalone scene views. Uses stock console poses and an isolated M4 settings file."""

import csv, json, math, re, time, shutil, statistics, subprocess
from pathlib import Path
from site_data import level, doc, repo, cm, v

PROFILE = "IronFelix_M4_Development"
STRIDE = 370
SAMPLE = 160


def views():
    piers = json.loads((doc / "seams.json").read_text())["views"]

    def pose(p, z, target, pitch):
        direction = math.degrees(math.atan2(target[0] - p[0], target[1] - p[1]))
        return " ".join(str(round(x, 3)) for x in [*cm(p, z), pitch, direction, 0])

    return {
        "Square": (pose((-330, 688), 1.16, (-421, 695), 10.5), 80),
        "Winter": (pose(piers["WinterW"], 1.59, (-413, 688), 1.45), 36),
        "Admiralty": (pose(piers["Admiralty"], 1.58, (-462, 463), 2.3), 44),
        "Bridge": (pose((-284, 501), 1.37, (-374, 664), 3.7), 68),
        "Aerial": (pose((-131, 571), 277, (-465, 639), -39), 77),
    }


def capture(d, settings, mode):
    assert (repo / ("Content/" + level[6:] + ".umap")).is_file()
    profile = (
        (repo / "Config/DefaultDeviceProfiles.ini")
        .read_text()
        .split("[" + PROFILE + " DeviceProfile]")[1]
        .split("\n[", 1)[0]
    )
    levels = re.findall(r"^\+CVars=(sg\.\w+=\d+)$", profile, re.M)
    assert len(levels) == 11
    settings.write_text("[ScalabilityGroups]\n" + "\n".join(levels) + "\n")
    common = [
        level,
        "-game",
        "-windowed",
        "-ResX=1280",
        "-ResY=720",
        "-DeviceProfile=" + PROFILE,
    ]
    if mode == "play":
        return common
    cameras = views()
    (d / "poses.json").write_text(json.dumps(cameras, indent=2))
    commands = []
    for i, (p, fov) in enumerate(cameras.values()):
        t = i * STRIDE
        commands.extend([f"{t+42}:BugItGo {p}", f"{t+52}:FOV {fov}", f"{t+168}:shot"])
        if i == 0:
            commands.extend(["43:Walk", "351:ShowFlag.SkeletalMeshes 0"])
    # Enter the flight from the east and also sample real walking on the shared quay.
    center = v.centre("Exchange")
    angle = math.radians(30.778)
    routes = [
        ((-565, 341), (-669, 277)),
        ((center[0] + 56 * math.cos(angle), center[1] + 56 * math.sin(angle)), center),
    ]
    commands.append(f"{STRIDE*len(cameras)}:ShowFlag.SkeletalMeshes 1")
    for j, (p, q) in enumerate(routes):
        t = STRIDE * (len(cameras) + j)
        yaw = math.degrees(math.atan2(q[0] - p[0], q[1] - p[1]))
        x, y, _ = cm(p)
        commands.extend(
            f"{t+i}:{command}"
            for i, command in [
                (20, f"BugItGo {x:.2f} {y:.2f} 146 0 {yaw:.3f} 0"),
                (21, "Walk"),
                (22, "FOV 85"),
                (76, "getall CharacterMovementComponent LastUpdateLocation"),
                (79, "Input.+key W true"),
                (284, "Input.-key W"),
                (320, "getall CharacterMovementComponent MovementMode"),
                (321, "getall CharacterMovementComponent LastUpdateLocation"),
            ]
        )
    commands.sort(key=lambda c: int(c.split(":", 1)[0]))
    return common + [
        "-csvCaptureFrames=" + str(STRIDE * (len(cameras) + 2) + 22),
        "-csvExecCmds=" + ",".join(commands),
    ]


def monitor(proc, d, log):
    start = time.monotonic()
    samples = []
    try:
        while proc.poll() is None:
            elapsed = time.monotonic() - start
            if not samples or elapsed - samples[-1]["s"] > 4:
                counts = {}
                for app in ("Blender", "UnrealEditor", "UnrealEditor-Cmd"):
                    pids = subprocess.run(
                        ["pgrep", "-x", app], capture_output=True, text=True
                    )
                    counts[app] = len(set(pids.stdout.split()) - {str(proc.pid)})
                samples.append(dict(s=round(elapsed, 2), **counts))
            if log.exists() and "CSV finalize time" in log.read_text(errors="replace"):
                time.sleep(2)
                break
            if time.monotonic() - start > 540:
                raise TimeoutError(log)
            time.sleep(0.8)
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=55)
        (d / "concurrent.json").write_text(json.dumps(samples, indent=1))


def report(d):
    t = (d / "editor.log").read_text(errors="replace")
    assert (
        "CSV finalize time" in t
        and "Apple M4" in t
        and f"Selected Device Profile: [{PROFILE}]" in t
    )
    g = Path.home() / "Library/Application Support/Epic/UnrealEngine/5.9/Saved"

    def take(name, target):
        f = next(
            p / name
            for p in (repo / "Saved", g)
            if (p / name).is_file()
            and (p / name).stat().st_mtime >= (d / "poses.json").stat().st_mtime
        )
        shutil.copyfile(f, d / target)

    file = Path(re.search(r"Writing CSV to file : (.*?\.csv)", t)[1]).name
    take(Path("Profiling/CSV") / file, "results.csv")
    shots = re.findall(r'Tracing Screenshot "([^"]+)" taken with size: 1280 x 720', t)
    poses = json.loads((d / "poses.json").read_text())
    assert len(shots) == len(poses), shots
    csv.field_size_limit(2**25)
    with (d / "results.csv").open() as f:
        reader = csv.DictReader(f)
        rows = [next(reader) for _ in range((len(poses) + 2) * STRIDE)]
    result = {}
    for i, name in enumerate([*poses, "Walk", "Stairs"]):
        if i < len(poses):
            shot = shots[i]
            take(
                Path("Screenshots/MacEditor") / (Path(shot).name + ".png"),
                name + ".png",
            )
        offset = 182 if i < len(poses) else 102
        assert "BugItGo" in rows[i * STRIDE + (41 if i < len(poses) else 19)]["EVENTS"]
        samples = rows[i * STRIDE + offset : i * STRIDE + offset + SAMPLE]
        assert len(samples) == SAMPLE and not any(
            "CsvExecCommand" in r["EVENTS"] for r in samples
        )

        def series(k):
            return [float(r[k]) for r in samples]

        f = series("FrameTime")
        result[name] = dict(
            frames=SAMPLE,
            mean_ms=round(statistics.mean(f), 2),
            fps=round(1000 / statistics.mean(f), 2),
            p95_ms=round(sorted(f)[math.ceil(0.95 * SAMPLE) - 1], 2),
            over_budget_pct=round(100 * sum(q > 1000 / 60 for q in f) / SAMPLE, 2),
            gpu_ms=round(statistics.mean(series("GPUTime")), 2),
            peak_MiB=round(max(series("PhysicalUsedMB")), 1),
        )
    legs = t.split("BugItGo to: X=")[-2:]
    for name, log in zip(("Walk", "Stairs"), legs):
        positions = [
            list(map(float, items))
            for items in re.findall(
                r"LastUpdateLocation = \(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)", log
            )
        ]
        result[name]["positions"] = positions
        result[name]["mode"] = re.findall(r"MovementMode = (MOVE_\w+)", log)
        if len(positions) == 2:
            result[name]["travel_m"] = round(
                math.dist(positions[0][:2], positions[1][:2]) / 100, 2
            )
            result[name]["rise_m"] = round((positions[1][2] - positions[0][2]) / 100, 2)
    (d / "summary.json").write_text(json.dumps(result, indent=2))
    print(result)
