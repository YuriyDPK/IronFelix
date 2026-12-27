"""Read-only check against published CI17 and PB17 handoffs. No other worktree is edited."""

import json, math, sys
from pathlib import Path
from site_data import doc, sha, cm, v


def load(ci, pb):
    geo, bridge = (json.loads(p.read_text()) for p in (ci, pb))
    assert geo["schema"] == "CI17.1" and geo["frame"]["scale"] == 1
    deck = geo["bridges"]["Palace"]
    assert deck["width"] == v.BRIDGES["Palace"][3]
    assert all(
        list(a) == b for a, b in zip(v.BRIDGES["Palace"][1:3], deck["en"], strict=True)
    )
    for p, x, y in zip(deck["en"], deck["xyz"], bridge["axis_cm"], strict=True):
        assert math.dist(cm(p, 0.054), x) < 0.01 and math.dist(y[:2], x[:2]) < 0.01
    indices = [v.BANKS[0].index(p) for p in geo["island"]]
    assert indices == sorted(indices) and len(indices) == len(set(indices))
    assert math.dist(deck["xyz"][1], bridge["joins_cm"]["FPadExtVN2_2"]) < 221
    return dict(
        schema=geo["schema"],
        source="Docs/CityInfrastructure/Geography.json",
        sha256=sha(ci),
        coast=geo["island"],
        bridge=deck,
        offset=geo["frame"]["offset"],
        credits=geo["credits"],
        PB17=dict(
            source="Docs/PalaceBridge1917/layout.json",
            sha256=sha(pb),
            join=bridge["joins_cm"]["FPadExtVN2_2"],
            key=bridge["legacy_id"],
        ),
        views={k: geo["piers"][k] for k in ("Admiralty", "WinterW", "WinterE")},
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("VI17 requires enabled safety checks")
    check = sys.argv[1:2] == ["--check"]
    d = load(*map(Path, sys.argv[2:] if check else sys.argv[1:]))
    path = doc / "seams.json"
    if check:
        previous = json.loads(path.read_text())
        for old, new in ((previous, d), (previous["PB17"], d["PB17"])):
            if old["sha256"] != new["sha256"]:
                print(
                    "VI17 source revision", new["source"], old["sha256"], new["sha256"]
                )
                old["sha256"] = new["sha256"]
        assert previous == d, "VI17 interface changed, review before rebuilding"
        print("VI17 compatible", len(d["coast"]), "coast points and bridge joints")
    else:
        path.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
        print(d["schema"], len(d["coast"]), d["bridge"], d["PB17"])
