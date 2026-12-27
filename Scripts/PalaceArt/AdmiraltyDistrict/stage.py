"""Launch a content-only SD17 asset host. No game project, borrowed map, Zen store or gameplay modules."""

from pathlib import Path
import os, json, hashlib, subprocess, time, fcntl, shutil, sys

src = Path(__file__).resolve().parent
out = src.parents[2] / "Saved/AdmiraltyDistrict"
pilot = Path(os.environ["SD17_PROJECT"]).resolve()
stage = out / "Stage"
host = stage / "SD17.uproject"
editor = Path(
    os.getenv(
        "SD17_EDITOR",
        "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor-Cmd",
    )
)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run():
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
    capture = "--capture" in sys.argv
    if capture:
        assert not (pilot / "Saved/Architecture/Integration.lock").exists()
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
    print("SD17_START", flush=True)
    result = subprocess.run(cmd, cwd=stage)
    print("SD17_TIME", round(time.monotonic() - start, 3), flush=True)
    assert not result.returncode, result
    for rel, h in deps.items():
        assert digest(stage / "Content" / rel) == h
    manifest = json.loads((out / "integration.json").read_text())
    assert manifest["layout_sha256"] == digest(out / "layout.json")
    assert (stage / "Content" / (manifest["level"][6:] + ".umap")).is_file()
    print("SD17_SUCCESS", manifest["level"])


if __name__ == "__main__":
    with (out / "Stage.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run()
