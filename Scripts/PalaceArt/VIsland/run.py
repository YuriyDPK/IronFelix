"""Entrypoint for the VI17 worktree. Only an isolated project with no main map can be written."""

from pathlib import Path
from contextlib import contextmanager
import time, os, subprocess, sys, shutil
from site_data import src, repo, out, reference

editor = (
    Path(os.environ.get("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))
    / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
)


@contextmanager
def locomotion_dependency():
    # The current precompiled editor module references two clips newer than HEAD.
    # This optional directory link never enters the VI17 package or the Git index.
    relative = Path("Content/Characters/Dzerzhinsky/Animation/Street")
    target = repo / relative
    source = reference / relative
    if target.exists() or not source.is_dir():
        yield
        return
    target.symlink_to(source, target_is_directory=True)
    identity = target.lstat().st_ino
    try:
        yield
    finally:
        if (
            target.is_symlink()
            and target.lstat().st_ino == identity
            and target.readlink() == source
        ):
            target.unlink()


def run(mode):
    if not __debug__ or mode not in ("scene", "check", "game", "play"):
        raise ValueError(mode)
    assert (repo / ".git").is_file() and not (
        repo / "Content/Maps/Petrograd/Main/Petrograd_Blockout.umap"
    ).exists()
    assert (
        subprocess.check_output(
            ["git", "branch", "--show-current"], cwd=repo, text=True
        ).strip()
        == "feat/vasilyevsky-island"
    )
    assert reference != repo and (reference / ".git").is_dir()
    deadline = time.monotonic() + 900
    while True:
        assert shutil.disk_usage(repo).free > 10 * 1024**3
        lock = (reference / "Saved/Architecture/Integration.lock").exists()
        processes = [
            subprocess.run(["pgrep", "-x", app], stdout=subprocess.DEVNULL).returncode
            for app in ("UnrealEditor", "UnrealEditor-Cmd", "Blender")
        ]
        assert set(processes) <= {0, 1}
        if not lock and all(processes):
            break
        if time.monotonic() > deadline:
            raise TimeoutError("No free session")
        print("VI17 wait", lock, processes, flush=True)
        time.sleep(8)
    out.mkdir(exist_ok=True, parents=True)
    tag = mode + "-" + time.strftime("%m%d-%H%M%S")
    d = out / tag
    d.mkdir()
    log = d / "editor.log"
    settings = d / "GameUserSettings.ini"
    args = [str(editor), str(repo / "IronFelix.uproject")]
    game = mode == "game"
    if game or mode == "play":
        from shots import capture

        args += capture(d, settings, mode)
    else:
        script = src / "install.py"
        args += [
            "/Engine/Maps/Entry",
            "-ExecutePythonScript=" + str(script),
            "-EnablePlugins=PythonScriptPlugin",
            "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
        ]
    if mode != "play":
        args += ["-RenderOffScreen", "-NoSound", "-unattended"]
    args += [
        "-NoLoadingScreen",
        "-NoStartupMovies",
        "-nop4",
        "-nosplash",
        "-GameUserSettingsIni=" + str(settings),
        "-FullStdOutLogOutput",
        "-FORCELOGFLUSH",
        "-abslog=" + str(log),
    ]
    print(tag, flush=True)
    start = time.monotonic()
    with locomotion_dependency(), (d / "console.log").open("w") as stream:
        proc = subprocess.Popen(
            args,
            cwd=repo,
            env=dict(os.environ, VI17_MODE=mode, VI17_RUN=str(d)),
            stdout=stream,
            stderr=subprocess.STDOUT,
        )
        if game:
            from shots import monitor

            monitor(proc, d, log)
        code = proc.wait()
    print("Elapsed seconds", round(time.monotonic() - start, 2), "code", code)
    if game:
        from shots import report

        report(d)
    elif mode == "play":
        sys.exit(code)
    else:
        assert code == 0 and "VI17_OK " + mode in log.read_text(errors="replace"), log


if __name__ == "__main__":
    run(sys.argv[1])
