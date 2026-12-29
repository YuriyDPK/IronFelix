"""Read the three signed-off local revisions. KC17 binaries are supplied separately."""

import hashlib, json, shutil, subprocess as sp, sys, zipfile
from pathlib import Path

src = Path(__file__).resolve().parent
repo = src.parents[2]
docs = repo / "Docs/Historical"
here = docs / "Trio"
inputs = {
    "kazan-cathedral": ("5155db26", "KazanCathedral"),
    "savior-on-blood": ("f6bb5137", "SaviorOnBlood"),
    "mikhailovsky-palace": ("d7779fd5", "Mikhailovsky"),
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text())


def git(*args):
    return sp.check_output(["git", *args], cwd=repo)


def stage():
    files = {}
    hashes = {}
    for name, (rev, sub) in inputs.items():
        w = Path("/private/tmp/ironfelix-" + name)
        commit = git("rev-parse", rev).decode().strip()
        assert git("rev-parse", "feat/" + name).decode().strip() == commit
        entries = {}
        for path in (
            git("diff", "--name-only", "-z", rev + "~", rev)
            .decode()
            .strip("\0")
            .split("\0")
        ):
            if path == "Docs/PROGRESS.md":
                continue
            assert path.startswith(
                (
                    "Docs/Historical/" + sub,
                    "Content/Environment/PalaceArt/" + sub + "/",
                    "Scripts/PalaceArt/" + sub + "/",
                )
            ), path
            p = w / path
            assert p.resolve().is_relative_to(w) and p.is_file()
            obj = git("show", rev + ":" + path)
            digest = sha(p)
            if obj.startswith(b"version https://git-lfs.github.com/spec/v1"):
                assert (
                    "oid sha256:" + digest + "\nsize " + str(p.stat().st_size) + "\n"
                ).encode() in obj, path
            else:
                assert hashlib.sha256(obj).hexdigest() == digest, path
            files[path] = p
            entries[path] = digest
        if name == "kazan-cathedral":
            kc = w / "Saved" / sub
            checksum = sha(kc / "KC17.zip")
            assert checksum in (kc / "KC17.sha256").read_text()
            with zipfile.ZipFile(kc / "KC17.zip") as archive:
                assert archive.testzip() is None
                data = read(kc / "KC17.json")
                assert len(data["packages"]) == 100
                for path, desc in data["packages"].items():
                    assert (
                        path.startswith("Content/Environment/PalaceArt/KazanCathedral/")
                        and ".." not in path
                    )
                    p = kc / "Stage" / path
                    assert (
                        sha(p)
                        == desc["sha256"]
                        == hashlib.sha256(archive.read(path)).hexdigest()
                    ), path
                    files[path] = p
                    entries[path] = desc["sha256"]
                rel = "Docs/Historical/Trio/KC17.json"
                files[rel] = kc / "KC17.json"
                entries[rel] = sha(files[rel])
        hashes[name] = dict(commit=commit, files=entries)
    for path, p in files.items():
        dest = repo / path
        assert dest.resolve().is_relative_to(repo) and (
            not dest.exists() or sha(dest) == sha(p)
        ), path
    manifest = (
        json.dumps(dict(inputs=hashes, archive=checksum), indent=1, sort_keys=True)
        + "\n"
    )
    index = here / "Packages.json"
    assert not index.exists() or index.read_text() == manifest
    for path, p in files.items():
        dest = repo / path
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
    if not index.exists():
        index.write_text(manifest)


def verify():
    hashes = read(here / "Packages.json")["inputs"]
    for rec in hashes.values():
        for path, checksum in rec["files"].items():
            assert sha(repo / path) == checksum, path
    K = read(here / "KC17.json")
    M = read(docs / "Mikhailovsky/integration.json")
    S = read(docs / "SaviorOnBlood/manifest.json")
    assert (
        K["frame"]["CI17_sha256"] == sha(docs / "FullCity/CI17.json") == M["ci_sha256"]
    )
    for table in (
        M["shared"],
        M["packages"],
        S["inputs"],
        S["packages"],
        {"Content/" + k: v for k, v in K["parent_sha256"].items()},
    ):
        for path, checksum in table.items():
            assert sha(repo / path) == checksum, path
    print(
        "TRIO_FILES",
        sum(len(r["files"]) for r in hashes.values()),
        "UE",
        sum(len(d["packages"]) for d in (K, M, S)),
    )


if __name__ == "__main__":
    if "--stage" in sys.argv:
        stage()
    verify()
