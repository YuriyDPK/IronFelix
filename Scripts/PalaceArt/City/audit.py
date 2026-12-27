"""Read the Git object database and local UE packages, never write to it or download LFS blobs."""

import hashlib, json, subprocess
from pathlib import Path

base = Path(__file__).resolve().parents[3]
data = base / "Docs/Historical/FullCity"


def load(p):
    return json.loads((base / p).read_text())


def blob(rel):
    return (base / rel).read_bytes()


def sha(p):
    return hashlib.sha256(blob(p)).hexdigest()


report = load(data / "Handoff.json")
jobs = []
for name, rev in report["packages"].items():
    for path, digest in rev["files"].items():
        assert sha(path) == digest, path
        jobs.append((rev["head"] + ":" + path, path, digest))
raw = subprocess.check_output(
    ["git", "cat-file", "--batch"],
    cwd=base,
    input="".join(p + "\n" for p, _, _ in jobs).encode(),
)
i = 0
lfs = 0
total = 0
for key, path, digest in jobs:
    end = raw.index(b"\n", i)
    h, typ, size = raw[i:end].split()
    assert typ == b"blob"
    payload = raw[end + 1 : end + 1 + int(size)]
    i = end + 2 + int(size)
    if payload.startswith(b"version https://git-lfs.github.com/spec/v1"):
        assert (
            "oid sha256:"
            + digest
            + "\nsize "
            + str((base / path).stat().st_size)
            + "\n"
        ).encode() in payload, path
        lfs += 1
    else:
        assert hashlib.sha256(payload).hexdigest() == digest, path
    total += (base / path).stat().st_size
sd = load(data / "SD17.json")
for k, info in sd["packages"].items():
    assert sha(k) == info["sha256"]
    total += (base / k).stat().st_size
pb = load("Docs/PalaceBridge1917/integration.json")
for field in ("packages", "sources", "dependencies"):
    for k, v in pb[field].items():
        assert sha(k) == v, k
assert sha(data / "CI17.json") == sd["seams"]["sha256"]
print(
    "CITY_AUDIT_OK",
    len(jobs),
    "git files",
    lfs,
    "LFS pointers resolved,",
    len(sd["packages"]),
    "SD17 packages,",
    total,
    "bytes",
)
