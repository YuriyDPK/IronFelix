"""Warm the Moika frontage in small batches. A cold run only revealed two misses at a time."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

src = Path(__file__).resolve().parent
repo = src.parents[2]
sys.path.insert(0, str(src.parent / "Trio"))
import warm_fields

paths = [
    "/Game/" + str(f.relative_to(repo / "Content").with_suffix(""))
    for f in sorted(
        (repo / "Content/Environment/Nevsky/Meshes").glob("*/SM_Nev_FMoika*.uasset")
    )
]
assert 4 <= len(paths) <= 48
# The return to Nevsky also loads these eleven meshes on the adjoining streets.
adjacent_names = [
    "SM_Nev_FBlockw100609367",
    "SM_Nev_FBlockw100645941",
    "SM_Nev_FBlockw234026870",
    "SM_Nev_FBlockw567780996",
    "SM_Nev_FBlockw632572959",
    "SM_Nev_FBlockw693924341",
    "SM_Nev_FKon05",
    "SM_Nev_FKon07",
    "SM_Nev_FMil30",
    "SM_Nev_FMil36",
    "SM_Nev_FMil36B",
]
adjacent = [
    "/Game/" + str(f.relative_to(repo / "Content").with_suffix(""))
    for f in sorted(
        (repo / "Content/Environment/Nevsky/Meshes").glob("*/SM_Nev_F*.uasset")
    )
    if f.stem in adjacent_names
]
assert len(adjacent) == len(adjacent_names)
if "--adjacent" in sys.argv:
    paths = adjacent
    sys.argv.remove("--adjacent")
else:
    paths += adjacent
assert len(paths) <= 64


def run():
    assert sys.argv[1:] in ([], ["--check"])
    fingerprint = hashlib.sha256()
    for path in paths:
        f = repo / "Content" / (path[len("/Game/") :] + ".uasset")
        data = f.read_bytes()
        assert len(data) > 1024 and not data.startswith(b"version https://git-lfs")
        fingerprint.update(data)
    if "--check" in sys.argv:
        print("Resolved", len(paths), "mesh packages", fingerprint.hexdigest()[:16])
        return
    if (repo / "Saved/Architecture/Integration.lock").exists() or any(
        subprocess.call(["pgrep", "-x", name], stdout=subprocess.DEVNULL) != 1
        for name in ("UnrealEditor", "UnrealEditor-Cmd")
    ):
        raise SystemExit("Unreal занят, второй сеанс не открыт.")
    tag = "GatesMoika" + str(int(time.time()))
    # Preserve the shared lease and the commandlet's guards against asset writes.
    warm_fields.targets = lambda _runs: paths.copy()
    warm_fields.prepare(tag)
    receipt = {"run": tag, "packages": paths, "sha256": fingerprint.hexdigest()}
    (warm_fields.saved / tag / "receipt.json").write_text(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    run()
