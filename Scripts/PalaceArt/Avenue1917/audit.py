"""Reconcile saved and reloaded WP identities with actual game contacts and the two character wardrobes."""

from pathlib import Path
import sys, os, json, math, re

src = Path(__file__).resolve().parent
repo = Path(os.environ.get("AV_ROOT", src.parents[2]))
root = repo / "Saved/Avenue1917"
install, verify, game = sys.argv[1:]


def get(tag, file):
    return json.loads((root / tag / (file + ".json")).read_text())


base = json.loads((src / "baseline.json").read_text())
issued = get(install, "installed")
snapshot = get(verify, "snapshot")
assert get(verify, "modified") == {"actors": [], "packages": []}
assert all(m["cached"] for m in get(verify, "meshes").values())
for label, row in issued.items():
    c = snapshot[label]
    assert (
        c["guid"] == row["guid"]
        and c["position"] == row["position"]
        and not c["hidden"]
    ), label
    assert row.get("materials") == c.get("materials"), label
    assert row.get("mesh") == c.get("mesh"), label
    if label in base:
        assert c["guid"] == base[label]["guid"]
        assert c["position"] == base[label]["position"]
        assert c["materials"] != base[label]["materials"], label
for k in ["NEV_I01", "NEV_I11"]:
    assert get(install, "snapshot")[k] == snapshot[k], k
walks = get(verify, "walks")
assert walks == get(install, "walks")
rows = {}
for name, route in walks.items():
    row = snapshot[name]
    source = snapshot[route["model"]]
    assert row["rig"] == source["rig"] and row["clip"] == source["clip"]
    assert row["path"] == route["points"], name
    rows[name] = dict(
        zone="Isaac" if route["address"].isalpha() else "Nevsky",
        address=route["address"],
        role=source["tags"][-1],
        rig=row["rig"],
        clip=row["clip"],
        samples=len(row["path"]),
        metres=round(
            sum(math.dist(p, q) for p, q in zip(row["path"], row["path"][1:])) * 0.01, 2
        ),
    )
log = (root / game / "game.log").read_text(errors="replace")
seen = re.findall(
    r"StreetAudit (\S+) pawnBlock=(\d) contacts=(\d+)/(\d+).*? clip=(\S+)", log
)
assert seen
for name, row in rows.items():
    row["probes"] = [
        [int(x), int(y)]
        for actor, ok, x, y, clip in seen
        if actor == snapshot[name]["runtime"] and clip == row["clip"]
    ]
report = dict(
    preserved=len(base),
    walks=rows,
    distinct_rigs=len({r["rig"] for r in rows.values()}),
    length_m=round(sum(r["metres"] for r in rows.values()), 2),
    samples=sum(r["samples"] for r in rows.values()),
    in_game=sum(bool(r["probes"]) for r in rows.values()),
    blocked=sum(any(t[0] for t in r["probes"]) for r in rows.values()),
)
(root / game / "audit.json").write_text(
    json.dumps(report, indent=2, ensure_ascii=False)
)
print({k: v for k, v in report.items() if k != "walks"})
