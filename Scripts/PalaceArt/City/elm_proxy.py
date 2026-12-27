"""Rebake only the existing instance group whose tree prototype changed."""

from pathlib import Path
import re, sys, subprocess
from proxies import root, inventory, sources

folder = root / "Saved/FullCity"
tag = sys.argv[1]
assert re.fullmatch("[a-zA-Z0-9_-]+", tag)
assert "CITY_OK finish" in (folder / tag / "ue.log").read_text(errors="replace")
guid = "DFA3F27D9F46DC013DAF4A87DB11FA94"


def check():
    f, _, n = inventory()[guid]
    assert n == "HLOD_Instances/Petrograd_Blockout_MainPartition_L0_X-4_Y-4"
    buf = (sources / f).read_bytes()
    if b"SM_CI17_SquareElm" in buf:
        assert b"SM_Nev_ITrees" not in buf
        return True
    assert b"SM_Nev_ITrees" in buf
    return False


if not check():
    manifest = folder / tag / "build.ini"
    version = re.search(
        "LogInit: Engine Version: (.*)",
        (folder / tag / "ue.log").read_text(errors="replace"),
    )[1].strip()
    assert version.startswith("5.9.")
    manifest.write_text(
        "[General]\nEngineVersion="
        + version
        + "\n[HLODBuilder0]\n+HLODActorGuid="
        + guid
        + "\n"
    )
    subprocess.run(
        [
            sys.executable,
            "-B",
            str(Path(__file__).parent / "run.py"),
            "hlod",
            tag + "hlod",
            str(manifest),
        ],
        check=True,
    )
    assert check()
print("CITY_ELM_HLOD", guid)
