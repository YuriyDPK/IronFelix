"""Materialize only the accepted Git trees and the checksum-verified STG17 delivery."""

from pathlib import Path
import hashlib, json, subprocess as sp, sys, shutil, zipfile

repo = Path(__file__).resolve().parents[3]
doc = repo / "Docs/Historical/Union"
inputs = {
    "peter-paul-fortress": "50cf09d9",
    "stroganov-palace": "8bc9be702da6",
    "anichkov-palace": "226c2d5b",
    "tauride-palace": "c9bb6770",
    "singer-house": "f71b5c11",
}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: json.loads(p.read_text())


def git(w, *args):
    return sp.check_output(["git", "-C", str(w), *args])


def check(write=False):
    staged = {}
    info = {}
    for name, rev in inputs.items():
        w = Path("/private/tmp/ironfelix-" + name)
        commit = git(w, "rev-parse", rev).decode().strip()
        assert git(w, "rev-parse", "HEAD").decode().strip() == commit
        base = git(w, "merge-base", "ac7f5fc7", rev).decode().strip()
        paths = git(w, "diff", "--name-only", base, rev, "--").decode().splitlines()
        hashes = {}
        for path in paths:
            if path in ("Docs/DECISIONS.md", "Docs/PROGRESS.md"):
                continue
            assert path.startswith(
                (
                    "Docs/Historical/",
                    "Content/Environment/PalaceArt/",
                    "Plugins/",
                    "Scripts/PalaceArt/",
                )
            ), path
            p = w / path
            assert p.resolve().is_relative_to(w) and p.is_file()
            obj = git(w, "show", rev + ":" + path)
            digest = sha(p)
            if obj.startswith(b"version https://git-lfs.github.com/spec/v1"):
                assert (
                    "oid sha256:" + digest + "\nsize " + str(p.stat().st_size) + "\n"
                ).encode() in obj, path
            else:
                assert hashlib.sha256(obj).hexdigest() == digest, path
            hashes[path] = digest
            staged[path] = p
        if name == "stroganov-palace":
            src = w / "Saved/StroganovPalace"
            sp.run(
                [
                    sys.executable,
                    "-B",
                    str(w / "Scripts/PalaceArt/StroganovPalace/integrate.py"),
                    "check",
                    "--project",
                    str(repo),
                ],
                check=True,
            )
            data = read(src / "STG17.json")
            with zipfile.ZipFile(src / "STG17.zip") as z:
                assert z.testzip() is None
                for path, desc in data["packages"].items():
                    p = src / "Stage" / path
                    assert sha(p) == desc["sha256"]
                    assert hashlib.sha256(z.read(path)).hexdigest() == desc["sha256"]
                    staged[path] = p
                    hashes[path] = desc["sha256"]
            rel = "Docs/Historical/Union/STG17.json"
            staged[rel] = src / "STG17.json"
            hashes[rel] = sha(staged[rel])
        info[name] = {"commit": commit, "files": hashes}
        print(name, len(hashes))
    for path, p in staged.items():
        dest = repo / path
        assert dest.resolve().is_relative_to(repo) and (
            not dest.exists() or sha(p) == sha(dest)
        ), path
    if write:
        for path, p in staged.items():
            dest = repo / path
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, dest)
        (doc / "Packages.json").write_text(
            json.dumps(info, indent=1, sort_keys=True) + "\n"
        )
    verify()


def verify():
    for record in read(doc / "Packages.json").values():
        for path, h in record["files"].items():
            assert sha(repo / path) == h, path
    for name in ("SingerHouse", "PeterPaulFortress"):
        for path, h in read(repo / f"Docs/Historical/{name}/Manifest.json")[
            "dependency_hashes"
        ].items():
            assert sha(repo / ("Content/" + path[6:] + ".uasset")) == h, path
    for layer in ("Exterior", "Interiors"):
        d = read(repo / f"Docs/Historical/Tauride/{layer}.json")
        for p, h in (d["packages"] | d["shared"]).items():
            assert sha(repo / p) == h, p
    d = read(repo / "Docs/Historical/AnichkovPalace/manifest.json")
    for p, h in (d["packages"] | d["inputs"]).items():
        assert sha(repo / p) == h, p
    print("UNION_PACKAGES_OK")


if __name__ == "__main__":
    if "--stage" in sys.argv:
        check(True)
    else:
        verify()
