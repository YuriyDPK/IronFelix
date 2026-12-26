"""Verify the approved transfers. Materialize only upstream sources and local art inputs."""

import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Saved/Architecture/Ensemble"
city = (
    (
        "IsaacCathedral", "isaac", "6e645a96", "IC17-transfer.zip",
        "01639c22aae4926869b663244f689ad1204f6b390abdbdd574c384aa71cc187c",
    ),
    (
        "NewHermitage", "new-hermitage", "3d2257be", "NH17-1917.zip",
        "69e18e35edbd76bd79fd7262ef47391447cadf208b3159151913314b811ae701",
    ),
)
deliveries = (
    (
        "Admiralty",
        "admiralty",
        "0baf2e62",
        "AD17-1917.zip",
        "5a942b3bd09c062b2de5f290dab8ea9ea1ced5dfcfe791a5d76724515659a30e",
    ),
    (
        "GeneralStaff",
        "general-staff",
        "fc31fac8",
        "GS17-transfer.zip",
        "796f148c67b5eab4aef95daf1b8ae402da6d04bf4b89eb8c2deefefacfecc599",
    ),
)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def verify(building, source, rev, filename, expected):
    branch = "reconstruction/" + source + "-1917"
    commit = git("rev-parse", rev + "^{commit}").decode().strip()
    assert git("rev-parse", branch).decode().strip() == commit
    package = Path("/private/tmp/ironfelix-" + source) / "Saved" / building / filename
    with package.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == expected
    extended = building in {item[0] for item in city}
    base = "0306d833" if extended else commit + "^"
    paths = git("diff", "--name-only", base, commit).decode().splitlines()
    doc = "Docs/Historical/" + building
    out = "Saved/" + building + "/"
    with zipfile.ZipFile(package) as z:
        assert len(z.namelist()) == len(set(z.namelist())) and not z.testzip()
        if building == "IsaacCathedral":
            manifest = json.loads(z.read("IC17-MANIFEST.json"))
            assert manifest["revision"] == commit
            checks = manifest["sha256"]
            assert checks.keys() == set(z.namelist()) - {"IC17-MANIFEST.json"}
        elif "SHA256SUMS" in z.namelist():
            checks = {
                p.strip().lstrip("*"): h
                for h, p in (
                    s.split(maxsplit=1)
                    for s in z.read("SHA256SUMS").decode().splitlines()
                )
            }
            assert checks.keys() == set(z.namelist()) - {"SHA256SUMS"}
        else:
            assert not extended
            checks = {}
        if extended:
            assert {p for p in checks if not p.startswith(out)} == set(paths) - {"Docs/PROGRESS.md"}
            assert package.with_suffix(".sha256").read_text().split()[0] == expected
        for p, h in checks.items():
            assert hashlib.sha256(z.read(p)).hexdigest() == h
        for p in paths:
            if p == "Docs/PROGRESS.md":
                continue
            assert p.startswith(("Scripts/PalaceArt/" + building + "/", doc))
            val = git("show", commit + ":" + p)
            if p in z.namelist():
                assert z.read(p) == val or (
                    p == doc + ".md" and z.read(p).rstrip() == val.rstrip()
                ), p
            write(p, val)
        for p in z.namelist():
            if not p.startswith(out):
                continue
            if extended or Path(p).suffix in {
                ".fbx",
                ".sha256",
                ".json",
                ".blend",
            } and not p.startswith(out + "Renders/"):
                write(p, z.read(p))
    check = "check" if building in {"Admiralty", "NewHermitage"} else "verify"
    subprocess.run(
        [
            "python3",
            "-B",
            str(ROOT / "Scripts/PalaceArt" / building / "integrate.py"),
            check,
            "--project",
            str(ROOT),
        ],
        check=True,
    )
    return dict(commit=commit, archive=filename, sha256=expected)


def write(p, val):
    dest = ROOT / p
    assert dest.resolve().is_relative_to(ROOT) and ".." not in Path(p).parts
    if dest.exists():
        assert dest.read_bytes() == val, p
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as f:
            f.write(val)


if __name__ == "__main__":
    assert __debug__ and (ROOT / ".git").is_dir()
    OUT.mkdir(parents=True, exist_ok=True)
    cli = argparse.ArgumentParser()
    cli.add_argument("--city", action="store_true")
    args = cli.parse_args()
    result = {d[0]: verify(*d) for d in (city if args.city else deliveries)}
    receipt = "city-sources.json" if args.city else "sources.json"
    (OUT / receipt).write_text(json.dumps(result, indent=2))
    print(result)
