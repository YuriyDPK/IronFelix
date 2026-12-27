"""Re-associate cells first, then pass the changed source cells to the native HLOD builder."""

from pathlib import Path
import json, re, subprocess, sys

root = Path(__file__).resolve().parents[3]
sources = root / "Content/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout"
d = root / "Docs/Historical"


def inventory():
    result = {}
    for p in sources.glob("*/*/*.uasset"):
        with p.open("rb") as f:
            header = f.read(131072)
            if len(header) == 131072 and b"\tLabel:" not in header:
                header += f.read()
        label = re.search(rb"\tLabel:(HLOD_\S+)", header)
        if not label:
            continue
        guid = re.search(rb"\tGuid:([A-F0-9]{32})", header)[1].decode()
        result[guid] = (
            str(p.relative_to(sources)),
            p.stat().st_mtime_ns,
            label[1].decode(),
        )
    return result


def sources_before():
    sd = json.loads((d / "FullCity/SD17.json").read_text())
    vi = json.loads((d / "VIsland/manifest.json").read_text())
    pe = json.loads((d / "PalaceEmbankment/Manifest.json").read_text())
    pb = json.loads((root / "Docs/PalaceBridge1917/legacy.json").read_text())
    mesh = [
        r["path"]
        for r in list(sd["replace_by_id"].values()) + list(vi["legacy"].values())
    ]
    for r in pe["addresses"].values():
        if r["mode"] == "candidate":
            mesh.extend(r.get("legacy_candidates", []))
    mesh.extend(r["mesh"] for k, r in pb.items() if k.startswith("NEV_"))
    return {s.split("/")[-1] for s in mesh}


def affected(data):
    old = sources_before()
    pattern = re.compile(rb"\b(?:" + b"|".join(s.encode() for s in old) + rb")\b")
    rows = {}
    for guid, (rel, _, label) in data.items():
        with (sources / rel).open("rb") as f:
            hits = set(pattern.findall(f.read()))
        if hits:
            rows[guid] = sorted(v.decode() for v in hits)
    return rows


def build(tag):
    f = root / "Saved/FullCity" / tag
    f.mkdir(exist_ok=False)
    before = inventory()
    dirty = affected(before)
    print("CITY_HLOD_INPUT", len(before), len(dirty), flush=True)
    assert before and dirty
    (f / "inputs.json").write_text(json.dumps(dirty, indent=1))

    def run(mode):
        subprocess.run(
            [
                sys.executable,
                "-B",
                str(Path(__file__).parent / "run.py"),
                mode,
                tag + mode,
                str(f / "build.ini"),
            ],
            check=True,
        )
        return (f.parent / (tag + mode) / "ue.log").read_text(errors="replace")

    log = run("setup")
    after = inventory()
    need = {k for k in after if k in dirty or after[k] != before.get(k)}
    assert need
    # Native setup can remove a proxy for an empty cell. Never build a removed GUID.
    print("CITY_HLOD_TARGET", len(after), len(need), flush=True)
    version = re.search("LogInit: Engine Version: (.*)", log)[1].strip()
    assert version.startswith("5.9.")
    manifest = (
        "[General]\nEngineVersion="
        + version
        + "\n[HLODBuilder0]\n"
        + "".join("+HLODActorGuid=" + k + "\n" for k in sorted(need))
    )
    (f / "build.ini").write_text(manifest)
    result = run("hlod")
    final = inventory()
    stale = affected(final)
    summary = dict(
        before=len(before),
        after=len(after),
        selected=len(need),
        rebuilt=sum(final[k] != after[k] for k in need),
        stale=stale,
    )
    (f / "result.json").write_text(json.dumps(summary, indent=1))
    print("CITY_HLOD_DONE", str(summary)[:340])
    assert (
        f"Built {len(need)} HLOD actors" in result
        and "Success - 0 error" in result
        and "Log file closed" in result
        and not stale
    )


if __name__ == "__main__":
    build(sys.argv[1])
