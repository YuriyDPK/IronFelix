"""One fixed camera check, external RSS and Unreal CSV profiler in the real Mac game."""

from pathlib import Path
import re, subprocess, sys, time, os, shutil

root = Path(__file__).resolve().parents[3]
editor = (
    Path(os.getenv("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
    / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
)
out = root / "Saved/WinterPalace" / sys.argv[1]
out.mkdir(parents=True, exist_ok=False)
profile = (root / "Config/DefaultDeviceProfiles.ini").read_text()
groups = profile.split("[IronFelix_M4_Development DeviceProfile]", 1)[1].split(
    "\n[", 1
)[0]
levels = dict(re.findall(r"^\+CVars=(sg\.\w+)=(\d+)$", groups, re.M))
assert len(levels) == 11
s = (root / "Saved/Config/MacEditor/GameUserSettings.ini").read_text()
pre, sep, tail = s.partition("[ScalabilityGroups]")
block, boundary, tail = tail.partition("\n[")
assert sep
for key, value in levels.items():
    block, count = re.subn(
        "^" + re.escape(key) + "=.*$", key + "=" + value, block, flags=re.M
    )
    if not count:
        block += "\n" + key + "=" + value + "\n"
ini = out / "GameUserSettings.ini"
ini.write_text(pre + sep + block + boundary + tail)
commands = [
    "115:BugItGo 32537 -3463 146 12 -36.08 0",
    "350:shot",
    "365:stat fps",
    "370:stat fps",
    "660:shot",
]
args = [
    str(editor),
    str(root / "IronFelix.uproject"),
    "/Game/Maps/Petrograd/Main/Petrograd_Blockout",
    "-NoLoadingScreen",
    "-NoStartupMovies",
    "-abslog=" + str(out / "game.log"),
    "-game",
    "-windowed",
    "-ResX=1280",
    "-ResY=720",
    "-DeviceProfile=IronFelix_M4_Development",
    "-GameUserSettingsIni=" + str(ini),
    "-nosplash",
    "-nop4",
    "-unattended",
    "-csvCaptureFrames=675",
    "-csvExecCmds=" + ",".join(commands),
    "-ForceLogFlush",
]
start = time.time()
with (out / "console.log").open("w") as stream, (out / "rss.csv").open("w") as rss:
    proc = subprocess.Popen(args, stdout=stream, stderr=subprocess.STDOUT, cwd=root)
    print(proc.pid, flush=True)
    while proc.poll() is None:
        mem = subprocess.run(
            ["ps", "-p", str(proc.pid), "-o", "rss="], capture_output=True, text=True
        ).stdout.strip()
        if mem:
            print(round(time.time() - start, 3), mem, sep=",", file=rss, flush=True)
        if time.time() - start > 210:
            proc.terminate()
            raise TimeoutError("Check running game")
        log = out / "game.log"
        if log.exists() and "CSV finalize time" in log.read_text(errors="replace"):
            time.sleep(2)
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=45)
            break
        time.sleep(0.5)
logtext = log.read_text(errors="replace")
base = Path.home() / "Library/Application Support/Epic/UnrealEngine/5.9/Saved"
file = Path(re.search(r"Writing CSV to file : (.*?\.csv)", logtext)[1]).name
pictures = re.findall(r'Tracing Screenshot "(.*?)"', logtext)
for item in [Path("Profiling/CSV") / file] + [
    Path("Screenshots/MacEditor") / (name + ".png") for name in pictures
]:
    source = next(
        f
        for path in [base, root / "Saved"]
        if (f := path / item).exists() and f.stat().st_mtime > start
    )
    shutil.copyfile(
        source, out / ("results.csv" if item.suffix == ".csv" else item.name)
    )
assert "BugItGo to: X=32537" in logtext and len(pictures) == 2
print("game result", proc.returncode)
