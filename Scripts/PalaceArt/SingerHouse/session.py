"""One writer at a time. Mount the separate plugin for this process only."""

import os, subprocess, sys, time, json, shutil, re
from pathlib import Path

src = Path(__file__).resolve().parent
main = Path(os.environ["PE_MAIN"]).resolve()
wt = src.parents[2]
plugin = wt / "Plugins/SingerHouse/SingerHouse.uplugin"
out = wt / "Saved/SingerHouse"
editor = Path(
    "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
)
project = main / "IronFelix.uproject"
lock = main / "Saved/Architecture/Integration.lock"
owner = json.dumps(dict(pid=os.getpid(), owner="SG17", start=time.time()))
mode = sys.argv[1]
folder = out / sys.argv[2]
folder.mkdir(exist_ok=False, parents=True)
log = folder / "session.log"
assert project.is_file() and plugin.is_file() and editor.is_file()
args = [
    str(editor),
    str(project),
    "-PLUGIN=" + str(plugin),
    "-EnablePlugins=SingerHouse,PythonScriptPlugin",
    "-NoStartupMovies",
    "-NoLoadingScreen",
    "-unattended",
    "-nosplash",
    "-nop4",
    "-ForceLogFlush",
    "-abslog=" + str(log),
    "-ModelContextProtocolPort=8618",
]
if mode in ("build", "stage"):
    if mode == "stage":
        args.append("-SG17StageTest")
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
elif mode in ("game", "views", "spawn", "ground"):
    sys.path.insert(0, str(main / "Scripts/PalaceArt/WinterPalace"))
    import check_game as wp
    from blocks import transform

    data = json.loads((out / "imported.json").read_text())
    views = {}
    cameras = [
        ("Nevsky", "E28", 22, 35.8, 130, 21, -100),
        ("Canal", "E28", 61, 3.4, 130, 22, -151),
        ("Entrance", "E28", 11.87, 5.52, 130, 8, -80),
        ("Corner", "E28", 32.1, 2.38, 130, 12, -135),
        ("Passage", "E28", 31, -48.06, 130, 6, 180),
    ]
    if mode == "views":
        cameras = [
            ("Front", "E28", 17, 37, 164, 18, -94),
            ("Tower", "E28", 37.7, 8.15, 2810, 8, -135),
            ("Profile", "E28", 53, 22, 153, 19, -128),
            ("Roof", "E28", 21, -20, 9021, -83, -113),
            ("Window", "E28", 7.01, 1.65, 144, 2, -69),
            ("Court", "E28", 15, -51, 169, 26, 125),
        ]
    for name, k, x, y, z, pitch, yaw in cameras:
        row = data["rows"][k]
        a, b, _ = transform(row, (x, y, 0))
        views[name] = f'{a:.0f} {b:.0f} {z} {pitch} {yaw+row["yaw"]:.3f} 0'
    cmds = ["55:ShowFlag.SkeletalMeshes 0"] if mode == "views" else []
    stride = 250
    for i, pose in enumerate(views.values()):
        cmds.append(f"{stride*i+95}:BugItGo {pose}")
        if mode == "ground":
            cmds.append(f"{stride*i+98}:Walk")
        cmds.append(f"{stride*i+234}:shot")
    if mode == "spawn":
        # Real player start and floor contact without cheats, control inputs or view overrides.
        views = {"PlayerStart": "default"}
        stride = 640
        cmds = ["590:shot"]
    (folder / "cameras.json").write_text(json.dumps(views, indent=2))
    args.insert(2, "/SingerHouse/Levels/L_SG17_Review")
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
            f"-csvCaptureFrames={stride*len(views)+50}",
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
    if mode in ("game", "views", "spawn", "ground"):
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
    if time.time() - start > 3600:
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
        "\n".join(l[:240] for l in txt.splitlines() if "SG17 " in l or ": Error:" in l)[
            -1700:
        ]
    )
    assert process.returncode == 0
    if mode in ("game", "views", "spawn", "ground"):
        material_errors = [
            line
            for line in txt.splitlines()
            if ("SingerHouse/" in line or "SG17_" in line)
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
    else:
        assert "SG17 DONE" in txt
finally:
    if lock.is_file() and lock.read_text() == owner:
        lock.unlink()
