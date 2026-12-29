"""Install immutable committed files in their original mount points. No merge or overwrite."""

from pathlib import Path
import json, hashlib, subprocess, shutil

root = Path(__file__).resolve().parents[3]


def read(p):
    return json.loads(p.read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*a):
    return subprocess.check_output(["git", *a], cwd=root)


def stage():
    inputs = [
        ("smolny-district", "SmolnyDistrict", "e75c12f0", "3456c5d6"),
        ("finland-station", "FinlandStation", "e437e647", "3456c5d6"),
        ("putilov-factory", "Putilov", "0012ff32", "3456c5d6"),
        ("nevsky-west", "NevskyWest", "6c861329", "bb58072b"),
    ]
    target = root / "Docs/Historical/Districts"
    files = {}
    receipts = {}
    levels = {}
    for branch, name, rev, base in inputs:
        work = Path("/private/tmp/ironfelix-" + branch)
        assert git("rev-parse", rev) == git(
            "rev-parse", "feat/" + branch + ("-1917" if name == "NevskyWest" else "")
        )
        allow = None
        if name == "Putilov":
            delivery = read(work / "Saved/Putilov/handoff.json")
            allow = {f["file"]: f["sha256"] for f in delivery["files"]}
            levels.update(
                {"Works_" + p.split("_")[2]: p for p in delivery["initial_visible"]}
            )
        if name == "FinlandStation":
            delivery = read(work / "Saved/FinlandStation/integration.json")
            allow = delivery["packages"]
            levels.update(
                {"Station_" + k: v["level"] for k, v in delivery["levels"].items()}
            )
        if name == "SmolnyDistrict":
            levels.update(
                {
                    "Smolny_" + k: p
                    for k, p in read(
                        work / "Docs/Historical/SmolnyDistrict/Manifest.json"
                    )["levels"].items()
                    if k != "Closure"
                }
            )
        if name == "NevskyWest":
            for n in ("NW17.json", "layout.json"):
                p = work / "Saved/NevskyWest" / n
                files["Saved/NevskyWest/" + n] = (p, sha(p))
        receipts[name] = dict(commit=git("rev-parse", rev).decode().strip(), hashes={})
        paths = (
            git("diff", "--name-only", "-z", base, rev)
            .decode()
            .rstrip("\0")
            .split("\0")
        )
        import io

        stream = io.BytesIO(
            subprocess.check_output(
                ["git", "cat-file", "--batch"],
                cwd=root,
                input="".join(rev + ":" + p + "\n" for p in paths).encode(),
            )
        )
        for path in paths:
            _, kind, length = stream.readline().split()
            assert kind == b"blob"
            obj = stream.read(int(length))
            assert stream.read(1) == b"\n"
            if path in ("Docs/PROGRESS.md", "Docs/DECISIONS.md"):
                continue
            assert path.startswith(
                (
                    "Docs/Historical/" + name,
                    "Scripts/PalaceArt/" + name + "/",
                    "Plugins/" + name + "/",
                    "Content/Environment/PalaceArt/" + name + "/",
                )
            ), path
            if allow is not None and path.startswith("Content/") and path not in allow:
                continue
            p = work / path
            assert p.is_file() and p.resolve().is_relative_to(work)
            digest = sha(p)
            if obj.startswith(b"version https://git-lfs.github.com/spec/v1"):
                assert (
                    f"oid sha256:{digest}\nsize {p.stat().st_size}\n".encode() in obj
                ), path
            else:
                assert hashlib.sha256(obj).hexdigest() == digest, path
            files[path] = (p, digest)
            receipts[name]["hashes"][path] = digest
        if allow:
            assert all(files[k][1] == v for k, v in allow.items())
    assert len(levels) == 18, levels
    assert all(
        not (root / k).exists() or sha(root / k) == digest
        for k, (_, digest) in files.items()
    )
    assert not (root / "Saved/Architecture/Integration.lock").exists()
    for key, (p, digest) in files.items():
        dest = root / key
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            with p.open("rb") as f, dest.open("xb") as g:
                shutil.copyfileobj(f, g)
            shutil.copymode(p, dest)
            assert sha(dest) == digest
    target.mkdir(exist_ok=True, parents=True)
    (target / "Inputs.json").write_text(
        json.dumps(dict(sources=receipts, levels=levels), indent=2) + "\n"
    )
    print(len(files), len(levels))


if __name__ == "__main__":
    stage()
