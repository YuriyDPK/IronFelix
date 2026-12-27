"""Run in the existing project. Mount only the isolated PB17 content while UE is alive."""

import sys, subprocess, shutil, contextlib, time
from bridge import *


@contextlib.contextmanager
def session():
    assert (PROJECT / "IronFelix.uproject").is_file() and (
        PROJECT / "Content/Cartography/Atlas.json"
    ).is_file()
    assert shutil.disk_usage(PROJECT).free > 7 * 1024**3
    lock = PROJECT / "Saved/Architecture/Integration.lock"
    lock.parent.mkdir(exist_ok=True, parents=True)
    tag = json.dumps(dict(pid=os.getpid(), owner="PB17", start=time.time()))
    src = ROOT / "Content" / BASE[6:]
    dst = PROJECT / "Content" / BASE[6:]
    assert src.is_dir()
    limit = time.monotonic() + 540
    while True:
        names = subprocess.check_output(["ps", "-axo", "comm="], text=True).splitlines()
        running = any(
            Path(n.strip()).name in ("UnrealEditor", "UnrealEditor-Cmd", "Blender") for n in names
        )
        if not running and not lock.exists():
            break
        assert time.monotonic() < limit, "Editor in use"
        time.sleep(4)
    with lock.open("x") as f:
        f.write(tag)
        f.flush()
        manage = False
        try:
            # Decide after acquiring the lock. A previous job may just have unmounted.
            if not dst.exists():
                dst.symlink_to(src, target_is_directory=True)
                manage = True
            assert dst.samefile(src), dst
            yield tag
        finally:
            if manage and dst.is_symlink() and dst.resolve() == src.resolve():
                dst.unlink()
            if lock.read_text() == tag:
                lock.unlink()


def launch(mode, run, options=(), callback=None):
    assert run.isalnum()
    assert mode in ("import", "study", "verify", "game")
    validate_survey()
    folder = OUT / run
    editor = (
        Path(os.environ.get("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
        / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
    )
    game = mode == "game"
    with session() as tag:
        folder.mkdir(exist_ok=False, parents=True)
        args = [
            str(editor),
            str(PROJECT / "IronFelix.uproject"),
            MAP if game else "/Game/Maps/IronFelix_Menu",
            "-RenderOffScreen",
            "-NoStartupMovies",
            "-NoLoadingScreen",
            "-unattended",
            "-nosplash",
            "-nop4",
            "-ForceLogFlush",
            "-ModelContextProtocolPort=8536",
            "-abslog=" + str(folder / "ue.log"),
            "-GameUserSettingsIni=" + str(folder / "GameUserSettings.ini"),
        ]
        if game:
            args.extend(
                ["-game", "-windowed", "-ResX=1600", "-ResY=900", "-DeviceProfile=IronFelix_M4_Development"]
            )
        else:
            args.extend(
                [
                    "-EnablePlugins=PythonScriptPlugin",
                    "-ExecutePythonScript=" + str(SRC / "editor.py"),
                    "-NoSound",
                    "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
                ]
            )
        t = time.monotonic()
        with (folder / "stdout.log").open("w") as stream:
            p = subprocess.Popen(
                args + list(options),
                env=dict(os.environ, PB17_TAG=tag, PB17_RUN=run, PB17_MODE=mode),
                cwd=PROJECT,
                stdout=stream,
                stderr=subprocess.STDOUT,
            )
            print("PB17_PROCESS", p.pid, mode, flush=True)
            if callback:
                callback(p, folder)
            status = p.wait()
        log = (folder / "ue.log").read_text(errors="replace")
        print("PB17_SECONDS", round(time.monotonic() - t, 2), "exit", status)
        if not game:
            for l in log.splitlines():
                if "LogPython: Error:" in l or "PB17_OK " in l:
                    print(l[:390])
            assert "PB17_OK " + mode in log
        assert status == 0 or (game and status == -15 and "CSV finalize time" in log)
        return folder


if __name__ == "__main__":
    launch(sys.argv[1], sys.argv[2])
