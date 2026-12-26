"""One coordinator writes the main map. Keep both earlier versions recoverable."""

from pathlib import Path
import os, json, subprocess, sys, time, argparse, fcntl, shutil

ROOT = Path(__file__).resolve().parents[3]
PACKAGE = ROOT / "Saved/WinterPalace"
OUT = PACKAGE / "Exterior"
MAIN = ROOT / "Content/Maps/Petrograd/Main/Petrograd_Blockout.umap"
ENTRY = Path(__file__).with_name("install.py")
LOCK = ROOT / "Saved/Architecture/Integration.lock"
UE = (
    Path(os.environ.get("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
    / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
)


def run(which, views):
    restore = which == "restore"
    views = views and not restore
    if not MAIN.is_file() or not (ROOT / ".git").is_dir():
        raise RuntimeError("Only the coordinator's main checkout can integrate")
    if (
        subprocess.run(
            ["pgrep", "-x", "UnrealEditor"], stdout=subprocess.DEVNULL
        ).returncode
        != 1
    ):
        raise RuntimeError(
            "Another Unreal session is open. Do not write to its packages."
        )
    if shutil.disk_usage(ROOT).free < 6 * 1024**3:
        raise RuntimeError("Insufficient headroom for Metal and derived data")
    OUT.mkdir(exist_ok=True, parents=True)
    layout = OUT / "layout.json"
    if which == "exterior":
        with (OUT / "quality.json").open("w") as stream:
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(ENTRY.with_name("quality.py")),
                    str(layout),
                    str(PACKAGE / "layout.json"),
                ],
                check=True,
                stdout=stream,
            )
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    env = dict(
        os.environ,
        WINTER_EXTERIOR=str(int(which == "exterior")),
        WINTER_RESTORE=str(int(restore)),
        WINTER_IMPORT_ONLY="0",
        WINTER_NO_VIEWS=str(int(not views)),
    )
    with LOCK.open("x") as token:
        fcntl.flock(token, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ident = os.fstat(token.fileno()).st_ino
        try:
            token.write(
                json.dumps(dict(owner="WP17", pid=os.getpid(), start=time.time()))
            )
            token.flush()
            log = OUT / (which + ".log")
            args = [
                str(UE),
                str(ROOT / "IronFelix.uproject"),
                "/Game/Maps/IronFelix_Menu",
                "-ExecutePythonScript=" + str(ENTRY),
                "-RenderOffScreen",
                "-EnablePlugins=PythonScriptPlugin",
                "-GameUserSettingsIni=" + str(OUT / "EditorSettings.ini"),
                "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
                "-unattended",
                "-NoSound",
                "-nop4",
                "-nosplash",
                "-FullStdOutLogOutput",
                "-FORCELOGFLUSH",
                "-abslog=" + str(log),
            ]
            with (OUT / (which + ".out")).open("w") as stream:
                subprocess.run(
                    args,
                    cwd=ROOT,
                    env=env,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            data = log.read_text(errors="replace")
            markers = [f"WP17_SAVED {restore}", "OTHER_DIRTY 0", "Log file closed"]
            if not restore:
                markers.append("WP17_PASSAGE_OK")
            if which == "exterior":
                markers.append("WP17_WALLS_OK")
            for marker in markers:
                if marker not in data:
                    raise RuntimeError("Check log. Missing " + marker)
            if views and data.count("Tracing Screenshot") < 5:
                raise RuntimeError("Incomplete view capture")
            print("WP17_INSTALLED", which, log)
        finally:
            if LOCK.exists() and LOCK.stat().st_ino == ident:
                LOCK.unlink()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("variant", choices=["exterior", "pilot", "restore"])
    cli.add_argument("--skip-views", action="store_true")
    args = cli.parse_args()
    run(args.variant, not args.skip_views)
