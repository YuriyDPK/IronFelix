"""Local HLOD input audit by actual mesh references. Use the existing WP cell manifest for a targeted build."""

from pathlib import Path
import sys, os, json, re, subprocess

src = Path(__file__).resolve().parent
repo = Path(os.environ.get("AV_ROOT", src.parents[2]))
sys.path.insert(0, str(repo / "Scripts/PalaceArt/City"))
import proxies as p

base = json.loads((src / "baseline.json").read_text())
names = {k: row["mesh"].rsplit(".", 1)[-1] for k, row in base.items()}
buildings = ("I02", "I07", "I08", "I09", "I10")
# A second material pass can already reference a new mesh in the previous HLOD.
selection = set(base)
if len(sys.argv) > 1:
    assert len(sys.argv) == 3 and all(
        re.fullmatch(r"[a-zA-Z0-9]+", v) for v in sys.argv[1:]
    )
    modified = repo / "Saved/Avenue1917" / sys.argv[1] / "modified.json"
    selection.intersection_update(json.loads(modified.read_text())["actors"])
    if not selection:
        print("No HLOD sources changed")
        sys.exit(0)
p.sources_before = lambda: {names[k] for k in selection} | {
    "SM_Nev_AV17_" + k for k in buildings if "NEV_" + k in selection
}
before = p.inventory()
dirty = p.affected(before)
print(
    len(before),
    len(dirty),
    list((before[k][2], h[:4]) for k, h in dirty.items())[:12],
    flush=True,
)
if len(sys.argv) > 1:
    # IDs, source actors, layers and grid locations are unchanged. The only new actors
    # (window inserts and walkers) explicitly opt out of HLOD. No global Setup pass.
    import shutil

    installation, tag = sys.argv[1:]
    assert re.fullmatch(r"[a-zA-Z0-9]+", tag)
    installed = repo / "Saved/Avenue1917" / installation
    assert "AV17: DONE apply" in (installed / "ue.log").read_text(errors="replace")
    checked = json.loads((installed / "installed.json").read_text())
    assert set(base) <= checked.keys()
    for k in base:
        assert (
            base[k]["guid"] == checked[k]["guid"]
            and base[k]["position"] == checked[k]["position"]
        )
    assert 0 < len(dirty) <= 28 and shutil.disk_usage(repo).free > 10 * 1024**3
    folder = repo / "Saved/Avenue1917" / tag
    folder.mkdir(exist_ok=False)
    (folder / "inputs.json").write_text(
        json.dumps(
            {
                guid: dict(file=before[guid][0], label=before[guid][2], mesh=hits)
                for guid, hits in dirty.items()
            },
            indent=2,
        )
    )
    for guid in dirty:
        path = p.sources / before[guid][0]
        dest = folder / "Before" / before[guid][0]
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(path, dest)
    engine = re.search(
        "LogInit: Engine Version: (.*)", (installed / "ue.log").read_text()
    )[1].strip()
    assert engine.startswith("5.9.")
    manifest = folder / "build.ini"
    manifest.write_text(
        "[General]\nEngineVersion="
        + engine
        + "\n[HLODBuilder0]\n"
        + "".join("+HLODActorGuid=" + k + "\n" for k in sorted(dirty))
    )
    subprocess.run(
        [
            sys.executable,
            "-B",
            str(repo / "Scripts/PalaceArt/City/run.py"),
            "hlod",
            tag,
            str(manifest),
        ],
        cwd=repo,
        check=True,
    )
    log = (repo / "Saved/FullCity" / tag / "ue.log").read_text(errors="replace")
    after = p.inventory()
    retired = {names["NEV_" + k] for k in buildings}
    p.sources_before = lambda: retired
    stale = p.affected(after)
    for guid, hits in dirty.items():
        proxy = (p.sources / after[guid][0]).read_bytes()
        if hits == [names["NEV_I06"]]:
            assert all(
                slot in proxy
                for slot in (b"MI_PA_Granite", b"MI_PA_Limestone", b"MI_PA_Earth")
            ), guid
        else:
            assert b"MI_AV17_" in proxy, guid
        for key in buildings:
            if names["NEV_" + key] in hits:
                assert ("SM_Nev_AV17_" + key).encode() in proxy, guid
    result = dict(
        selected=len(dirty),
        rebuilt=sum(before[g] != after[g] for g in dirty),
        stale=stale,
    )
    (folder / "summary.json").write_text(json.dumps(result, indent=2))
    print(result)
    assert (
        not stale
        and f"Built {len(dirty)} HLOD actors" in log
        and "Success - 0 error" in log
    )
