"""One writer at a time. Mount the separate plugin for this process only."""

import os, subprocess, sys, time, json, shutil, re
from pathlib import Path

src = Path(__file__).resolve().parent
main = Path(os.environ["PE_MAIN"]).resolve()
wt = src.parents[2]
plugin = wt / "Plugins/PeterPaulFortress/PeterPaulFortress.uplugin"
out = wt / "Saved/PeterPaulFortress"
editor = Path(
    "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
)
project = main / "IronFelix.uproject"
lock = main / "Saved/Architecture/Integration.lock"
owner = json.dumps(dict(pid=os.getpid(), owner="PF17", start=time.time()))
mode = sys.argv[1]
folder = out / sys.argv[2]
folder.mkdir(exist_ok=False, parents=True)
log = folder / "session.log"
assert project.is_file() and plugin.is_file() and editor.is_file()
args = [
    str(editor),
    str(project),
    "-PLUGIN=" + str(plugin),
    "-EnablePlugins=PeterPaulFortress,PythonScriptPlugin",
    "-NoStartupMovies",
    "-NoLoadingScreen",
    "-unattended",
    "-nosplash",
    "-nop4",
    "-ForceLogFlush",
    "-abslog=" + str(log),
    "-ModelContextProtocolPort=8652",
]
# First-frame mouse capture on Mac can override PlayerStart orientation.
# Recenter once after input initialization, then restore walking.
entry = ["30:BugItGo 159031 29235 130 11 -113.429 0", "33:Walk"]
if mode == "play":
    from handoff import verify

    manifest = verify(main)
    args.remove("-unattended")
    args.insert(2, manifest["review"])
    args.extend(
        [
            "-game",
            "-windowed",
            "-ResX=1280",
            "-ResY=720",
            "-DeviceProfile=IronFelix_M4_Development",
            "-GameUserSettingsIni=" + str(folder / "PlaySettings.ini"),
            "-csvCaptureFrames=40",
            "-csvExecCmds=" + ",".join(entry),
        ]
    )
elif mode in ("build", "stage"):
    if mode == "stage":
        args.append("-PF17StageTest")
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
elif mode in ("far", "views", "survey", "preview", "spawn", "ground"):
    sys.path.insert(0, str(main / "Scripts/PalaceArt/WinterPalace"))
    import check_game as wp
    from base import ue
    from math import atan2, degrees

    views = {}
    cameras = [
        ("Peter", 481, 1519, 1.3, 451, 1506, 11),
        ("Nave", 193, 1402, 1.3, 226, 1435, 24),
        ("John", 561, 1646, 1.3, 533, 1564, 4),
        ("Courts", 305, 1408, 1.3, 244, 1370, 7),
        ("Mint", 175, 1406, 1.3, 133, 1370, 6),
    ]
    if mode in ("views", "far"):
        cameras = [
            ("Palace", 282, 631, 1.76, 210, 1410, 2.4),
            ("Strelka", -279, 732, 1.76, 208, 1420, 2.6),
            ("Neva", 383, 1056, 0.22, 214, 1430, 5),
        ]
        if mode == "views":
            cameras += [
                ("Island", 189, 1346, 549, 221, 1421, -81),
                ("Bell", 182, 1351, 21, 222, 1444, 16),
                ("Gate", 475, 1515, 1.68, 451, 1506, 11),
            ]
    if mode == "survey":
        cameras = [
            ("Plan", 243, 1420, 794, 224, 1463, -88),
            ("Tower", 139, 1253, 37, 232, 1441, 6),
            ("Ensemble", 516, 964, 316, 237, 1440, -28),
            ("West", 38, 1337, 42, 226, 1445, 4),
        ]
    for name, e, n, h, x, y, pitch in cameras:
        a, b, z = ue(e, n, h)
        views[name] = (
            f"{a:.0f} {b:.0f} {z:.0f} {pitch} {degrees(atan2(x - e, y - n)):.3f} 0"
        )
    cmds = (
        ["55:ShowFlag.SkeletalMeshes 0"] if mode in ("views", "far", "survey") else []
    )
    stride = 250
    for i, pose in enumerate(views.values()):
        cmds.append(f"{stride * i + 95}:BugItGo {pose}")
        if mode == "ground":
            cmds.append(f"{stride * i + 98}:Walk")
        cmds.append(f"{stride * i + 234}:shot")
    if mode in ("spawn", "preview"):
        # The spawn baseline has no view override. The preview checks the launcher pose.
        views = {"PlayerStart": "default"}
        stride = 640
        cmds = (entry if mode == "preview" else []) + ["590:shot"]
    (folder / "cameras.json").write_text(json.dumps(views, indent=2))
    args.insert(
        2,
        "/PeterPaulFortress/Levels/L_PF17_"
        + ("FarReview" if mode == "far" else "Review"),
    )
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
            f"-csvCaptureFrames={stride * len(views) + 50}",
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
    if mode in ("far", "views", "survey", "preview", "spawn", "ground", "play"):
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
        "\n".join(l[:240] for l in txt.splitlines() if "PF17 " in l or ": Error:" in l)[
            -1700:
        ]
    )
    assert process.returncode == 0
    if mode in ("far", "views", "survey", "preview", "spawn", "ground"):
        material_errors = [
            line
            for line in txt.splitlines()
            if ("PeterPaulFortress/" in line or "PF17_" in line)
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
        assert "PF17 DONE" in txt
finally:
    if lock.is_file() and lock.read_text() == owner:
        lock.unlink()
