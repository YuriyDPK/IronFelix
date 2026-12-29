"""One writer at a time. Mount the separate plugin for this process only."""

import os, subprocess, sys, time, json, shutil, re
from pathlib import Path

src = Path(__file__).resolve().parent
main = Path(os.environ["PE_MAIN"]).resolve()
wt = src.parents[2]
plugin = wt / "Plugins/SmolnyDistrict/SmolnyDistrict.uplugin"
out = wt / "Saved/SmolnyDistrict"
editor = Path(
    "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
)
project = main / "IronFelix.uproject"
lock = main / "Saved/Architecture/Integration.lock"
owner = json.dumps(dict(pid=os.getpid(), owner="SMI17", start=time.time()))
mode = sys.argv[1]
folder = out / sys.argv[2]
folder.mkdir(exist_ok=False, parents=True)
log = folder / "session.log"
assert project.is_file() and plugin.is_file() and editor.is_file()
args = [
    str(editor),
    str(project),
    "-PLUGIN=" + str(plugin),
    "-EnablePlugins=SmolnyDistrict,PythonScriptPlugin",
    "-NoStartupMovies",
    "-NoLoadingScreen",
    "-unattended",
    "-nosplash",
    "-nop4",
    "-ForceLogFlush",
    "-abslog=" + str(log),
    "-ModelContextProtocolPort=8683",
]
modes = dict(
    ground="Exterior",
    views="Exterior",
    plan="Exterior",
    inside="Interior",
    rooms="Interior",
    guard="Guard",
    vrc="VRC",
)
if mode == "play":
    from handoff import verify

    data = verify(main)
    level = sys.argv[3] if len(sys.argv) > 3 else "Exterior"
    assert level in data["review"]
    args.remove("-unattended")
    args.insert(2, data["review"][level])
    args.extend(
        [
            "-game",
            "-windowed",
            "-ResX=1280",
            "-ResY=720",
            "-DeviceProfile=IronFelix_M4_Development",
            "-GameUserSettingsIni=" + str(folder / "PlaySettings.ini"),
        ]
    )
elif mode in ("build", "stage"):
    if mode == "stage":
        args.append("-SMI17StageTest")
    args.insert(2, "/Engine/Maps/Entry")
    args.extend(
        [
            "-ExecutePythonScript="
            + str(src / ("integrate.py" if mode == "stage" else "install.py")),
            "-RenderOffScreen",
            "-NoSound",
            "-GameUserSettingsIni=" + str(folder / "EditorSettings.ini"),
            "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
        ]
    )
elif mode in modes:
    sys.path.insert(0, str(main / "Scripts/PalaceArt/WinterPalace"))
    import check_game as wp
    from routes import I, C, cm
    from math import atan2, degrees

    views = {}

    def pose(name, v, x, y, h, u, t, pitch):
        a, b, z = cm(v, x, y, h)
        c, d, _ = cm(v, u, t, h)
        views[name] = f"{a:.0f} {b:.0f} {z:.0f} {pitch} {degrees(atan2(d-b,c-a)):.3f} 0"

    if mode == "ground":
        pose("Portico", I, 0, -49, 1.31, 0, 1, 8)
        pose("Cathedral", C, 0, -132, 1.31, 0, 0, 17)
        pose("Court", C, -37, -43, 1.3, 25, 11, 19)
    if mode == "plan":
        # Keep the snow-covered site in the metering area, without changing exposure.
        pose("Overview", I, -145, -160, 307, -145, -32, -66)
    if mode == "views":
        pose("Avenue", I, -8, -118, 2.1, 1, 0, 5)
        pose("Bird", I, -133, -452, 468, -133, -31, -48)
        pose("Towers", C, -66, -119, 47, 0, 0, -4)
    if mode == "inside":
        pose("Lobby", I, 0, 4.52, 2.68, -1, 18, 3)
        pose("Assembly", I, 98.69, 4.28, 7.53, 98.68, -28, 3)
        pose("Office", I, -94.62, -34.54, 12.85, -89.3, -35.34, -5)
    if mode == "rooms":
        pose("Cabinet", I, -93.75, -34.05, 12.96, -90.37, -35.6, -7)
        pose("Meeting", I, -102.3, -10.51, 13.07, -105.38, -15.58, -10)
        pose("White", I, 97.61, 4.52, 7.53, 99, -25, 6)
        pose("Stairs", I, -1.7, 11.38, 2.88, -1, 20, 10)
    if mode == "guard":
        pose("Guard", I, 4.36, 14.95, 2.74, 4, 21, -4)
    if mode == "vrc":
        pose("Committee", I, -2.94, 15.03, 12.91, -4.76, 21, -5)
    walking = mode in ("ground", "inside")
    cmds = [] if walking else ["55:ShowFlag.SkeletalMeshes 0"]
    # Wait for the loaded level and initial material permutations before sampling.
    # These pre-roll frames and their blocking work must not enter the stats.
    warmup = 600
    cmds.extend([
        "75:BugItGo " + next(iter(views.values())),
        "115:Editor.AsyncAssetCompilationFinishAll",
        "440:Editor.AsyncAssetCompilationFinishAll",
    ])
    (folder / "warmup.json").write_text(json.dumps({"frames": warmup}))
    stride = 250
    for i, pose in enumerate(views.values()):
        start = warmup + stride * i
        cmds.append(f"{start+95}:BugItGo {pose}")
        if walking:
            cmds.append(f"{start+98}:Walk")
        cmds.append(f"{start+234}:shot")
    (folder / "cameras.json").write_text(json.dumps(views, indent=2))
    args.insert(2, "/SmolnyDistrict/Levels/L_SMI17_" + modes[mode])
    args.extend(
        [
            "-game",
            "-RenderOffScreen",
            "-windowed",
            "-ResX=1280",
            "-ResY=720",
            "-DeviceProfile=" + wp.PROFILE,
            "-GameUserSettingsIni=" + str(wp.settings(folder)),
            "-ExitAfterCsvProfiling",
            "-csvGpuStats",
            f"-csvCaptureFrames={warmup + stride * len(views) + 50}",
            "-csvExecCmds=" + ",".join(cmds),
        ]
    )
else:
    raise ValueError(mode)


def busy():
    processes = subprocess.check_output(
        ["ps", "-A", "-o", "comm="], text=True
    ).splitlines()
    return [
        p.rsplit("/", 1)[-1]
        for p in processes
        if p.endswith(("/UnrealEditor", "/UnrealEditor-Cmd", "/Blender"))
    ]


def unavailable():
    # The import needs the project's lock and exclusive ownership of the main
    # editor. A non-project commandlet in a different checkout is not
    # a writer. Keep the Metal benchmark exclusive even in that case.
    if mode in modes or mode == "play":
        return busy()
    waiting = []
    for line in subprocess.check_output(
        ["ps", "-A", "-o", "pcpu=,rss=,command="],
        env=dict(os.environ, LC_ALL="C"),
        text=True,
    ).splitlines():
        bits = line.strip().split(None, 2)
        if len(bits) < 3:
            continue
        cpu, rss, cmd = bits
        if not (
            cmd.startswith("/Users/Shared/Epic Games/")
            or cmd.startswith("/Applications/Blender")
        ):
            continue
        if "/UnrealEditor.app/Contents/MacOS/UnrealEditor " in cmd:
            waiting.append("UnrealEditor")
        if "/Mac/UnrealEditor-Cmd " in cmd and (
            str(project) in cmd or int(rss) > 4100000
        ):
            waiting.append("Cmd")
        if "/MacOS/Blender " in cmd and float(cpu) > 12:
            waiting.append("Blender")
    return waiting


start = time.time()
previous = None
while True:
    active = ["Integration.lock"] if lock.exists() else unavailable()
    if time.time() - start > 10800:
        raise RuntimeError("No available window")
    if not active and not lock.exists():
        try:
            with lock.open("x") as f:
                f.write(owner)
            break
        except FileExistsError:
            pass
    if active != previous:
        print("Waiting", active, lock.exists(), flush=True)
        previous = active
    time.sleep(0.8 if lock.exists() else 2)
try:
    assert not unavailable()
    t = time.time()
    memory = []
    with (folder / "console.log").open("w") as stream:
        process = subprocess.Popen(
            args, cwd=main, stdout=stream, stderr=subprocess.STDOUT
        )
        while process.poll() is None:
            rss = subprocess.run(
                ["ps", "-p", str(process.pid), "-o", "rss="],
                capture_output=True,
                text=True,
            ).stdout.strip()
            if rss:
                memory.append([time.time() - t, int(rss), busy()])
            time.sleep(2)
        (folder / "usage.json").write_text(
            json.dumps(
                dict(seconds=time.time() - t, exit=process.returncode, mem=memory)
            )
        )
    txt = log.read_text(errors="replace")
    print(
        "\n".join(
            l[:240] for l in txt.splitlines() if "SMI17 " in l or ": Error:" in l
        )[-1700:]
    )
    assert process.returncode == 0
    if mode in modes:
        material_errors = [
            line
            for line in txt.splitlines()
            if ("SmolnyDistrict/" in line or "SMI17_" in line)
            and any(
                t in line
                for t in (
                    "missing usage flag",
                    "Failed to compile",
                    "Default Material will be used",
                    ": Error:",
                )
            )
        ]
        assert not material_errors, material_errors
        assert (
            "Selected Device Profile: [IronFelix_M4_Development]" in txt
            and "METAL_SM6" in txt
        )
        csv = Path(re.search(r"Writing CSV to file : (.*?\.csv)", txt)[1]).name

        def collect(relpath, dest):
            for base in [
                main / "Saved",
                Path.home() / "Library/Application Support/Epic/UnrealEngine/5.9/Saved",
            ]:
                p = base / relpath
                if p.is_file() and p.stat().st_mtime >= t - 1:
                    shutil.copyfile(p, dest)
                    return
            raise FileNotFoundError(relpath)

        collect(Path("Profiling/CSV") / csv, folder / "frames.csv")
        shots = re.findall(r'Tracing Screenshot "([^"]+)" taken with size:', txt)
        assert len(set(shots)) == len(views), shots
        for f, name in zip(shots, views):
            collect(
                Path("Screenshots/MacEditor") / (Path(f).name + ".png"),
                folder / (name + ".png"),
            )
    elif mode != "play":
        assert "SMI17 DONE" in txt
finally:
    if lock.is_file() and lock.read_text() == owner:
        lock.unlink()
