"""Run in the existing project. Mount only the isolated PF17 content while UE is alive."""

import sys, subprocess, shutil, contextlib, time, secrets
from pf_common import *


@contextlib.contextmanager
def session(profile):
    assert (PROJECT / "IronFelix.uproject").is_file() and (
        PROJECT / "Content/Cartography/Atlas.json"
    ).is_file()
    assert shutil.disk_usage(PROJECT).free > 7 * 1024**3
    lock = PROJECT / "Saved/Architecture/Integration.lock"
    lock.parent.mkdir(exist_ok=True, parents=True)
    tag = json.dumps(
        dict(pid=os.getpid(), owner="PF17", task="Putilov", token=secrets.token_hex(18), start=time.time())
    )
    src = ROOT / "Content" / BASE[6:]
    dst = PROJECT / "Content" / BASE[6:]
    assert src.is_dir()
    limit = time.monotonic() + 7200
    exclusive = {"UnrealEditor", "UnrealEditor-Cmd"}
    if profile:
        exclusive.add("Blender")
    # Read-only Gates/Review can be left open for manual inspection. Never
    # infer an exemption for another writer, benchmark or unknown game.
    review = int(sys.argv[sys.argv.index("--review-pid") + 1]) if "--review-pid" in sys.argv else None
    while True:
        if lock.exists():
            assert time.monotonic() < limit, "Integration.lock busy"
            time.sleep(0.15)
            continue
        names = subprocess.check_output(["ps", "-axo", "comm="], text=True).splitlines()
        running = sum(Path(n.strip()).name in exclusive for n in names)
        if running == 1 and review and not profile:
            line = subprocess.run(
                ["ps", "-p", str(review), "-o", "command="], text=True, capture_output=True
            ).stdout.strip()
            prefix = (
                "/UnrealEditor.app/Contents/MacOS/UnrealEditor "
                + str(PROJECT / "IronFelix.uproject")
                + " "
                + MAIN
                + " -game "
            )
            if (
                prefix in line
                and " -windowed " in line
                and "/Saved/Gates/Review/GameUserSettings.ini" in line
                and all(
                    s not in line.lower()
                    for s in ("unattended", "renderoffscreen", "csvprofile", "csvexec", "benchmark")
                )
            ):
                running = 0
                print("PF17: read-only review", review, flush=True)
        if not running and not lock.exists():
            try:
                stream = lock.open("x")
            except FileExistsError:
                continue
            break
        assert time.monotonic() < limit, "Editor in use"
        time.sleep(0.6)
    with stream as f:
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


def launch(mode, run, options=(), callback=None, active=None):
    assert run.isalnum()
    assert mode in ("import", "study", "verify", "game")
    validate_frame()
    folder = OUT / run
    editor = (
        Path(os.environ.get("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
        / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
    )
    game = mode == "game"
    with session(game) if active is None else contextlib.nullcontext(active) as tag:
        assert (PROJECT / "Saved/Architecture/Integration.lock").read_text() == tag
        assert json.loads(tag)["pid"] == os.getpid()
        folder.mkdir(exist_ok=False, parents=True)
        args = [
            str(editor),
            str(PROJECT / "IronFelix.uproject"),
            PREVIEW_LEVEL if game else "/Game/Maps/IronFelix_Menu",
            "-RenderOffScreen",
            "-NoStartupMovies",
            "-NoLoadingScreen",
            "-unattended",
            "-nosplash",
            "-nop4",
            "-ForceLogFlush",
            "-ModelContextProtocolPort=8562",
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
                    "-EnablePlugins=PythonScriptPlugin,SequencerScripting",
                    "-ExecutePythonScript=" + str(SRC / "editor.py"),
                    "-NoSound",
                    "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
                ]
            )
        t = time.monotonic()
        with (folder / "stdout.log").open("w") as stream:
            p = subprocess.Popen(
                args + list(options),
                env=dict(os.environ, PF17_TAG=tag, PF17_RUN=run, PF17_MODE=mode),
                cwd=PROJECT,
                stdout=stream,
                stderr=subprocess.STDOUT,
            )
            print("PF17_PROCESS", p.pid, mode, flush=True)
            if callback:
                callback(p, folder)
            status = p.wait()
        log = (folder / "ue.log").read_text(errors="replace")
        print("PF17_SECONDS", round(time.monotonic() - t, 2), "exit", status)
        if not game:
            for l in log.splitlines():
                if "LogPython: Error:" in l or "PF17_OK " in l:
                    print(l[:390])
            assert "PF17_OK " + mode in log
        assert status == 0 or (game and status == -15 and "CSV finalize time" in log)
        return folder


if __name__ == "__main__":
    launch(sys.argv[1], sys.argv[2])
