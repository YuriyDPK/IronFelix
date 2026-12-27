"""Prove the five exact deliveries. Stage additive, disjoint paths only into coordinator checkout."""

import subprocess as sp, json, hashlib, zipfile, sys, shutil
from pathlib import Path

src = Path(__file__).resolve().parent
repo = src.parents[2]
tmp = repo / "Saved/FullCity"
d = repo / "Docs/Historical/FullCity"
d.mkdir(parents=True, exist_ok=True)
apply = "--stage" in sys.argv


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def git(*a):
    return sp.check_output(["git", *a], cwd=repo).decode().strip()


def wt(p):
    return Path("/private/tmp/ironfelix-" + p)


def copy(a, b):
    if b.exists():
        assert sha(a) == sha(b), b
    elif apply:
        b.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(a, b)


if apply:
    # This step only adds local files. The engine step still requires a free M4.
    assert not (repo / "Saved/Architecture/Integration.lock").exists()
    processes = sp.check_output(["ps", "-Ao", "command="], text=True)
    assert not any(
        "UnrealEditor" in line and str(repo / "IronFelix.uproject") in line
        for line in processes.splitlines()
    )
meta = {}
for f, h in dict(
    zip(
        [
            "admiralty-district",
            "palace-embankment",
            "palace-bridge",
            "street-props",
            "vasilyevsky-island",
        ],
        "5a0ed75a 53cf8fcc 071f85b0 e8c7068f 32ec33b2".split(),
    )
).items():
    assert git("rev-parse", "feat/" + f).startswith(h)
    files = git(
        "diff", "--diff-filter=A", "--name-only", "8c0d955a..." + h
    ).splitlines()
    assert all(
        name.startswith(
            ("Content/Environment/", "Docs/", "Scripts/", "Plugins/PalaceEmbankment/")
        )
        for name in files
    )
    digests = {}
    for name in files:
        path = wt(f) / name
        assert (
            path.is_file()
            and not path.is_symlink()
            and path.resolve().is_relative_to(wt(f))
        ), name
        if path.suffix in (".uasset", ".umap"):
            assert path.read_bytes()[:4] == bytes.fromhex("c1832a9e"), name
        digests[name] = sha(path)
        if (repo / name).exists():
            assert digests[name] == sha(repo / name), name
    meta[f] = dict(head=git("rev-parse", h), files=digests)
    print(f, len(files))
    if apply:
        for name in files:
            copy(wt(f) / name, repo / name)
spdata = json.loads((wt("street-props") / "Docs/StreetProps/manifest.json").read_text())
for rel, digest in spdata["packages_sha256"].items():
    assert meta["street-props"]["files"][rel] == digest, rel
sd = wt("admiralty-district") / "Saved/AdmiraltyDistrict"
z = sd / "SD17.zip"
assert sha(z) == (sd / "SD17.sha256").read_text().split()[0]
sdm = json.loads((sd / "SD17.json").read_text())
with zipfile.ZipFile(z) as ar:
    for p, r in sdm["packages"].items():
        assert (
            p.startswith("Content/Environment/PalaceArt/AdmiraltyDistrict/")
            and ".." not in Path(p).parts
        )
        raw = ar.read(p)
        assert hashlib.sha256(raw).hexdigest() == r["sha256"] and raw[
            :4
        ] == bytes.fromhex("c1832a9e")
        dst = repo / p
        if dst.exists():
            assert sha(dst) == r["sha256"]
        elif apply:
            dst.parent.mkdir(exist_ok=True, parents=True)
            with dst.open("xb") as file:
                file.write(raw)
    print("SD17", len(sdm["packages"]), sha(z))
copy(sd / "SD17.json", d / "SD17.json")
pe = wt("palace-embankment") / "Saved/PalaceEmbankment/layout.json"
payload = {
    k: r["groups"]
    for k, r in json.loads(pe.read_text())["rows"].items()
    if r["mode"] == "candidate"
}
if apply:
    (d / "PE17poses.json").write_text(json.dumps(payload, separators=(",", ":")))
ci = wt("city-infrastructure") / "Docs/CityInfrastructure/Geography.json"
assert sha(ci) == sdm["seams"]["sha256"]
copy(ci, d / "CI17.json")
if apply:
    (d / "Handoff.json").write_text(
        json.dumps(
            dict(packages=meta, SD17=sha(z), PE17=sha(pe), CI17=sha(ci)), indent=1
        )
    )
print("READY", apply)
