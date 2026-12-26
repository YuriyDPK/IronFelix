"""Rebuild only affected existing proxies via UE's native build manifest."""

import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

from integrate import ENGINE, LOCK, OUT, PROJECT

staff = {
    "HLOD_Monuments/Petrograd_Blockout_MainPartition_L1_X0_Y0": (
        "A5894ADD2B4BD955CD8794AE2EFBF74E",
        "6/MA/4OQJGSSZ070CLW1GYFAMJL",
        ("SM_GS17_ShellWest", "SM_GS17_ShellEast"),
    ),
    "HLOD_Blocks/Petrograd_Blockout_MainPartition_L1_X0_Y-1": (
        "923522AC054E914F829D8396CA7B3EEB",
        "A/JG/7WVGP724HJGI2LBSMP0L0N",
        ("SM_GS17_ShellReturn",),
    ),
    "HLOD_Monuments/Petrograd_Blockout_MainPartition_L0_X1_Y0": (
        "A4E9171AEB4D1A5CB4E0B9BB29DA6686",
        "E/K4/XWJ4F0GPV0I4KJR4EP9TNV",
        ("SM_GS17_ShellArch",),
    ),
}
museum = {
    "HLOD_Monuments/Petrograd_Blockout_MainPartition_L1_X2_Y0": (
        "76005ADED44FE6DB63AF2992216D3953",
        "A/IX/7O1QG3KQ8RSSEO8S6C69R0",
        ("SM_NH17_Shell",),
    ),
}
court = {
    "HLOD_Monuments/Petrograd_Blockout_MainPartition_L0_X2_Y0": (
        "46981E297F464A47658E2F84D3C97501", "3/1J/KC5MDWQNY13RZ5KKDZJXBN", ("SM_PA_Victory",),
    ),
    "HLOD_Blocks/Petrograd_Blockout_MainPartition_L3_X0_Y-1": (
        "AE8A656ED541A539B06014B8C05D5575", "E/LA/IFKICXUGIF8MT36Q3ODG6B", ("SM_PA_WinterGround",),
    ),
    "HLOD_Instances/Petrograd_Blockout_MainPartition_L3_X-1_Y-1": (
        "CEE3FB7B5D46BF17AAC279A18DC2613B", "0/SB/GQU1MG7EKUS0PLJFUO2P0V", ("SM_PA_ParkElm",),
    ),
}
base = PROJECT / "Content/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout"


def run(install, tag):
    assert (
        __debug__
        and tag.isalnum()
        and install.isalnum()
        and (PROJECT / ".git").is_dir()
    )
    assert shutil.disk_usage(PROJECT).free > 7 * 1024**3
    deadline = time.monotonic() + 1200
    idle = 0
    while idle < 5:
        code = subprocess.run(
            ["pgrep", "-x", "UnrealEditor"], stdout=subprocess.DEVNULL
        ).returncode
        idle = idle + 1 if code == 1 and not LOCK.exists() else 0
        if code not in (0, 1) or time.monotonic() > deadline:
            raise RuntimeError("busy")
        if idle < 5:
            time.sleep(3)
    log = (OUT / install / "editor.log").read_text(errors="replace")
    labels = museum if "ENSEMBLE_OK union" in log else staff
    if "ENSEMBLE_OK refresh" in log:
        labels = court
    assert labels is museum or labels is court or "ENSEMBLE_OK place" in log
    assert "Log file closed" in log and "LogPython: Error:" not in log
    version = re.search("LogInit: Engine Version: (.*)", log)[1].strip()
    assert version.startswith("5.9.")
    d = OUT / tag
    d.mkdir()
    manifest = d / "proxies.ini"
    files = []
    for label, (guid, p, meshes) in labels.items():
        path = base / (p + ".uasset")
        with path.open("rb") as f:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            header = f.read(131072)
        assert ("\tGuid:" + guid + "\n").encode() in header and (
            "Label:" + label + "\n"
        ).encode() in header
        files.append(path)

    def digests():
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}

    manifest.write_text(
        "[General]\nEngineVersion="
        + version
        + "\n[HLODBuilder0]\n"
        + "".join("+HLODActorGuid=" + v[0] + "\n" for v in labels.values())
    )
    args = [
        str(ENGINE / "Engine/Binaries/Mac/UnrealEditor-Cmd"),
        str(PROJECT / "IronFelix.uproject"),
        "/Game/Maps/Petrograd/Main/Petrograd_Blockout",
        "-run=WorldPartitionBuilderCommandlet",
        "-Builder=WorldPartitionHLODsBuilder",
        "-BuildHLODs",
        "-BuilderIdx=0",
        "-BuildManifest=" + str(manifest),
        "-AllowCommandletRendering",
        "-SCCProvider=None",
        "-unattended",
        "-nop4",
        "-NoSound",
        "-nosplash",
        "-FORCELOGFLUSH",
        "-abslog=" + str(d / "hlod.log"),
    ]
    receipt = {"before": digests()}
    with LOCK.open("x") as stream:
        ino = os.fstat(stream.fileno()).st_ino
        try:
            stream.write(
                json.dumps(
                    dict(owner="EnsembleHLOD", pid=os.getpid(), start=time.time())
                )
            )
            stream.flush()
            with (d / "run.out").open("w") as f:
                subprocess.run(
                    args, cwd=PROJECT, stdout=f, stderr=subprocess.STDOUT, check=True
                )
            data = (d / "hlod.log").read_text(errors="replace")
            receipt["after"] = digests()
            (d / "digest.json").write_text(json.dumps(receipt, indent=2))
            assert f"Building {len(labels)} HLOD actor" in data and "Log file closed" in data
            for label, (_, p, meshes) in labels.items():
                with (base / (p + ".uasset")).open("rb") as f:
                    header = f.read(131072)
                assert all(k.encode() in header for k in meshes), label
                if labels is museum:
                    assert b"SM_Nev_PNew" not in header, label
            print(
                "ENSEMBLE_PROXY_OK",
                sum(receipt["after"][k] != v for k, v in receipt["before"].items()),
            )
        finally:
            if LOCK.exists() and LOCK.stat().st_ino == ino:
                LOCK.unlink()


if __name__ == "__main__":
    run(*sys.argv[1:])
