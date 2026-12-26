"""Main checkout only, sequential use of verified handoffs."""

import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

SRC = Path(__file__).resolve().parent
PROJECT = SRC.parents[2]
OUT = PROJECT / "Saved/Architecture/Ensemble"
LOCK = OUT.parent / "Integration.lock"
ENGINE = Path(os.environ.get("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9"))


def main(action, tag):
    assert __debug__ and tag.isalnum() and (PROJECT / ".git").is_dir()
    assert (PROJECT / "Content/Maps/Petrograd/Main/Petrograd_Blockout.umap").is_file()
    assert shutil.disk_usage(PROJECT).free > 7 * 1024**3
    pairs = {
        "place": [("Admiralty", "check"), ("GeneralStaff", "verify")],
        "union": [("IsaacCathedral", "verify"), ("NewHermitage", "check")],
    }
    if action in pairs:
        for name, check in pairs[action]:
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SRC.parent / name / "integrate.py"),
                    check,
                    "--project",
                    str(PROJECT),
                ],
                check=True,
            )
    deadline = time.monotonic() + 1200
    while True:
        code = subprocess.run(
            ["pgrep", "-x", "UnrealEditor"], stdout=subprocess.DEVNULL
        ).returncode
        if code == 1 and not LOCK.exists():
            break
        if code not in (0, 1) or time.monotonic() > deadline:
            raise RuntimeError("busy")
        time.sleep(3)
    d = OUT / tag
    d.mkdir(exist_ok=False, parents=True)
    token = secrets.token_hex(16)
    # AD17 and GS17 check the exact same lock through different fields.
    owner = json.dumps(
        dict(
            owner="NH17" if action == "union" else "AD17",
            mode="import",
            coordinator="Ensemble",
            pid=os.getpid(),
            start=time.time(),
            token=token,
        )
    )
    with LOCK.open("x") as stream:
        ino = os.fstat(stream.fileno()).st_ino
        try:
            stream.write(owner)
            stream.flush()
            env = dict(
                os.environ,
                AD17_OWNER=owner,
                AD17_MAIN=str(PROJECT),
                GS17_TOKEN=token,
                GS17_MODE="import",
                IC17_TOKEN=token,
                IC17_MODE="import",
                NH17_OWNER=owner,
                NH17_MAIN=str(PROJECT),
                ENSEMBLE_ACTION=action,
                ENSEMBLE_OUT=str(d),
            )
            log = d / "editor.log"
            cmd = [
                str(
                    ENGINE
                    / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
                ),
                str(PROJECT / "IronFelix.uproject"),
                "/Game/Maps/IronFelix_Menu",
                "-ExecutePythonScript=" + str(SRC / "editor.py"),
                "-RenderOffScreen",
                *(["-StreetMotion"] if action == "motion" else []),
                "-EnablePlugins=PythonScriptPlugin",
                "-GameUserSettingsIni=" + str(d / "settings.ini"),
                "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorLoadingSavingSettings]:bAutoSaveEnable=False",
                "-unattended",
                "-NoSound",
                "-nop4",
                "-nosplash",
                "-FullStdOutLogOutput",
                "-FORCELOGFLUSH",
                "-abslog=" + str(log),
            ]
            with (d / "run.out").open("w") as f:
                subprocess.run(
                    cmd,
                    cwd=PROJECT,
                    env=env,
                    stdout=f,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            data = log.read_text(errors="replace")
            assert (
                "ENSEMBLE_OK " + action in data
                and "Log file closed" in data
                and "LogPython: Error:" not in data
            ), log
            if action == "unionreview":
                assert "ENSEMBLE_READBACK" in data
                audit = json.loads((d / "audit.json").read_text())
                assert len(audit["carriers"]) == 8 and sum(audit["shared"].values()) == 566
            if action == "review":
                assert "ENSEMBLE_VIEW_ERROR" not in data and "ENSEMBLE_ROUTE" in data, (
                    log
                )
                assert all(
                    (d / (shot + ".png")).is_file()
                    for shot in ("Panorama", "Staff", "Winter", "Admiralty")
                )
                audit = json.loads((d / "audit.json").read_text())
                assert not audit["issues"] and not audit["missing"], d
                route = audit["route"]
                assert route["steps"] and route["probes"] == 3 * route["steps"]
                assert not route["unsupported"] and not route["blocked"], d
            print("ENSEMBLE_DONE", tag)
        finally:
            if LOCK.exists() and LOCK.stat().st_ino == ino:
                LOCK.unlink()


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["place", "review", "union", "unionreview", "motion", "refresh"])
    cli.add_argument("tag")
    a = cli.parse_args()
    main(a.action, a.tag)
