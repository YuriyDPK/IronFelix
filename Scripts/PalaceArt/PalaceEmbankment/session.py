"""One writer at a time. Mount the separate plugin for this process only."""

import os, subprocess, sys, time, json, shutil, re
from pathlib import Path

src = Path(__file__).resolve().parent
main = Path(os.environ["PE_MAIN"]).resolve()
wt = src.parents[2]
plugin = wt / "Plugins/PalaceEmbankment/PalaceEmbankment.uplugin"
out = wt / "Saved/PalaceEmbankment"
editor = Path(
    "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
)
project = main / "IronFelix.uproject"
lock = main / "Saved/Architecture/Integration.lock"
owner = json.dumps(dict(pid=os.getpid(), owner="PE17", start=time.time()))
mode = sys.argv[1]
folder = out / sys.argv[2]
folder.mkdir(exist_ok=False, parents=True)
log = folder / "session.log"
assert project.is_file() and plugin.is_file() and editor.is_file()
args = [
    str(editor),
    str(project),
    "-PLUGIN=" + str(plugin),
    "-EnablePlugins=PalaceEmbankment,PythonScriptPlugin",
    "-NoStartupMovies",
    "-NoLoadingScreen",
    "-unattended",
    "-nosplash",
    "-nop4",
    "-ForceLogFlush",
    "-abslog=" + str(log),
    "-ModelContextProtocolPort=8597",
]
if mode in ("build", "stage"):
    if mode == "stage":
        args.append("-PE17StageTest")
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
        ("Theatre", "32", -13, -22, 146, 14, 39),
        ("Vladimir", "26", 18, -24, 146, 15, 80),
        ("Michael", "18", 13, -22, 146, 16, 43),
        ("Marble", "06A", 96, -26, 146, 13, 136),
        ("Court", "06G", 21, 19, 146, 12, 202),
        ("Aerial", "18", 46, -147, 48400, -70, 90),
    ]
    if mode == "ground":
        cameras = [
            ("Theatre", "32", -9, -26, 122, 12, 39),
            ("Vladimir", "26", 8, -23, 122, 13, 70),
            ("Michael", "18", 25, -25, 122, 13, 64),
            ("Marble", "06A", 98, -29, 122, 12, 133),
            ("Court", "06G", 21, 30, 122, 9, 161),
            ("Street", "12", 24, -18, 122, 13, 26),
        ]
    if mode == "views":
        cameras = [
            ("Panorama", "18", 12, -236, 71600, -70, 90),
            ("Overhead", "18", 21, 13, 15700, -83, 90),
            ("Colonnade", "32", 12, -27, 146, 14, 55),
            ("Arcade", "26", 29, -25, 146, 14, 102),
            ("Risalit", "18", 59, -24, 146, 15, 118),
            ("Enfilade", "16", 2, -26, 146, 13, 35),
            ("Gateway", "06G", 14, -19, 146, 9, 97),
            ("MarbleCourt", "06G", 25, 31, 146, 11, 173),
            ("East", "06", 93, -35, 146, 10, 140),
            ("Roofs", "26", 25, -55, 7800, -46, 90),
            ("Front", "18", -108, -55, 2750, -10, 21),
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
    args.insert(2, "/PalaceEmbankment/Levels/L_PE17_Review")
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
while True:
    active = unavailable()
    if time.time() - start > 1200:
        raise RuntimeError("No available window")
    if not active and not lock.exists():
        try:
            with lock.open("x") as f:
                f.write(owner)
            break
        except FileExistsError:
            pass
    print("Waiting", active, lock.exists(), flush=True)
    time.sleep(2)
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
        "\n".join(l[:240] for l in txt.splitlines() if "PE17 " in l or ": Error:" in l)[
            -1700:
        ]
    )
    assert process.returncode == 0
    if mode in ("game", "views", "spawn", "ground"):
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
        assert "PE17 DONE" in txt
finally:
    if lock.is_file() and lock.read_text() == owner:
        lock.unlink()
