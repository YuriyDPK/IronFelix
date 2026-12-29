"""Launch a content-only NW17 asset host. No game project, borrowed map, Zen store or gameplay modules."""

from pathlib import Path
import os, json, hashlib, subprocess, time, fcntl, shutil, sys

src = Path(__file__).resolve().parent
out = src.parents[2] / "Saved/NevskyWest"
pilot = Path(os.environ["NW17_PROJECT"]).resolve()
stage = out / "Stage"
host = stage / "NW17.uproject"
editor = Path(
    os.getenv(
        "NW17_EDITOR",
        "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor-Cmd",
    )
)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(mode):
    assert shutil.disk_usage(out).free > 4 * 1024**3
    stage.mkdir(exist_ok=True)
    if not host.exists():
        host.write_text(
            json.dumps(
                {
                    "FileVersion": 3,
                    "EngineAssociation": "5.9",
                    "Plugins": [{"Name": "PythonScriptPlugin", "Enabled": True}],
                }
            )
        )
    assert (
        host.resolve().parent == stage
        and stage != pilot
        and not (stage / "IronFelix.uproject").exists()
    )
    d = json.loads((out / "layout.json").read_text())
    assert not json.loads((out / "checks.json").read_text())["errors"]
    assert (
        json.loads((out / "seams.json").read_text())["sha256"]
        == d["frame"]["CI17_sha256"]
    )
    files = [p[6:] + ".uasset" for p in d["dependencies"]] + [
        "Environment/PalaceArt/Tiles/" + Path(p).stem + ".uasset"
        for p in d["texture_inputs"]
    ]
    # Minimal immutable read snapshot. Never link writable packages to the pilot.
    deps = {}
    for rel in files:
        a = pilot / "Content" / rel
        b = stage / "Content" / rel
        assert b.resolve().is_relative_to(stage / "Content")
        b.parent.mkdir(exist_ok=True, parents=True)
        if not b.exists():
            subprocess.run(["cp", "-c", str(a), str(b)], check=True)
            b.chmod(0o444)
        assert digest(a) == digest(b), rel
        deps[rel] = digest(a)
    (out / "parents.json").write_text(json.dumps(deps, indent=2))
    cmd = [
        str(editor),
        str(host),
        "-run=pythonscript",
        f'-script="{src / "install.py"}"',
        "-NullRHI",
        "-nosound",
        "-unattended",
        "-nop4",
        "-NoSplash",
        "-NoLiveCoding",
        "-NoAutoSave",
        "-NoAssetRegistryCache",
        "-ddc=(Local)",
        "-LocalDataCachePath=" + str(stage / "FileDDC"),
        "-NoZenAutoLaunch",
        "-NoShaderCompile",
        "-NoLogTimes",
        "-stdout",
        "-FullStdOutLogOutput",
        "-corelimit=4",
    ]
    capture = mode == "--capture"
    if mode == "--walk":
        cmd = [s for s in cmd if not s.startswith("-script=")]
        cmd.append(f'-script="{src / "character.py"}"')
    trial = mode == "--play"
    if trial:
        cmd = [s for s in cmd if not s.startswith("-script=")]
        cmd.append(f'-script="{src / "capture.py"}"')
    if capture:
        assert (pilot / "Saved/Architecture/Integration.lock").exists()
        cmd = [
            s
            for s in cmd
            if not s.startswith(("-script=", "-ddc=", "-NullRHI", "-NoShaderCompile"))
        ]
        cmd.extend(
            [
                f'-script="{src / "capture.py"}"',
                "-AllowCommandletRendering",
                "-RenderOffScreen",
                "-ddc=(EnginePak,Local)",
            ]
        )
    start = time.monotonic()
    print("NW17_START", flush=True)
    result = subprocess.run(
        cmd, cwd=stage, env=dict(os.environ, NW17_CREATE_TRIAL="1" if trial else "0")
    )
    print("NW17_TIME", round(time.monotonic() - start, 3), flush=True)
    assert not result.returncode, result
    for rel, h in deps.items():
        assert digest(stage / "Content" / rel) == h
    manifest = json.loads((out / "integration.json").read_text())
    assert manifest["layout_sha256"] == digest(out / "layout.json")
    assert (stage / "Content" / (manifest["level"][6:] + ".umap")).is_file()
    if trial:
        from play import play

        play(editor, host, stage, out)
    print("NW17_SUCCESS", manifest["level"])


if __name__ == "__main__":
    with (out / "Stage.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        import secrets

        root = pilot / "Saved/Architecture/Integration.lock"
        deadline = time.monotonic() + int(os.getenv("NW17_QUEUE_SECONDS", "10800"))
        owner = None
        while True:
            if time.monotonic() > deadline:
                raise RuntimeError("Shared editor busy")
            if root.exists():
                try:
                    current = json.loads(root.read_text()).get("owner", "unknown")
                    if owner != current:
                        print("Busy", current, flush=True)
                        owner = current
                except (ValueError, FileNotFoundError):
                    pass
                time.sleep(1)
                continue
            if (
                subprocess.run(
                    ["pgrep", "-x", "UnrealEditor|UnrealEditor-Cmd|Blender"],
                    stdout=subprocess.DEVNULL,
                ).returncode
                != 1
            ):
                time.sleep(1)
                continue
            try:
                session = root.open("x")
            except FileExistsError:
                continue
            break
        with session:
            ino = os.fstat(session.fileno()).st_ino
            try:
                json.dump(
                    dict(
                        owner="NW17",
                        pid=os.getpid(),
                        start=time.time(),
                        mode="isolated",
                        token=secrets.token_hex(16),
                    ),
                    session,
                )
                session.flush()
                mode = sys.argv[1:] or ["--import"]
                if mode in (["--plates"], ["--showcase"]):
                    # Reserve the same render slot for Blender before a Metal run.
                    blender = os.getenv(
                        "NW17_BLENDER",
                        "/Applications/Blender.app/Contents/MacOS/Blender",
                    )
                    subprocess.run(
                        [
                            blender,
                            "-b",
                            out / "NevskyWest1917.blend",
                            "-t",
                            "4",
                            "--python-exit-code",
                            "1",
                            "--python",
                            src / "render.py",
                        ],
                        check=True,
                        cwd=src.parents[2],
                    )
                    if mode == ["--plates"]:
                        sys.exit(0)
                    mode = ["--acceptance"]
                assert mode in (
                    ["--import"],
                    ["--walk"],
                    ["--capture"],
                    ["--play"],
                    ["--validate"],
                    ["--media"],
                    ["--acceptance"],
                )
                if mode == ["--validate"]:
                    run("--import")
                    if not json.loads((out / "integration.json").read_text())[
                        "level_cached"
                    ]:
                        run("--import")
                    run("--walk")
                elif mode == ["--acceptance"]:
                    run("--import")
                    if not json.loads((out / "integration.json").read_text())[
                        "level_cached"
                    ]:
                        run("--import")
                    run("--walk")
                    path = (
                        stage
                        / "Content"
                        / (
                            json.loads((out / "integration.json").read_text())["level"][
                                6:
                            ]
                            + ".umap"
                        )
                    )
                    baseline = digest(path)
                    run("--capture")
                    run("--play")
                    assert baseline == digest(path)
                elif mode == ["--media"]:
                    path = (
                        stage
                        / "Content"
                        / (
                            json.loads((out / "integration.json").read_text())["level"][
                                6:
                            ]
                            + ".umap"
                        )
                    )
                    baseline = digest(path)
                    run("--capture")
                    run("--play")
                    assert baseline == digest(path)
                else:
                    run(mode[0])
            finally:
                if root.is_file() and root.stat().st_ino == ino:
                    root.unlink()
