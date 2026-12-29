"""Publish only measured windows. Keep the comparison honest when the main binary changed."""

from pathlib import Path
import json, sys, os, re, hashlib

av = (
    Path(os.environ.get("AV_ROOT", Path(__file__).resolve().parents[3]))
    / "Saved/Avenue1917"
)


def read(p):
    return json.loads(p.read_text())


def group(tag):
    out = av / tag
    protocol = read(out / "protocol.json")
    stats = read(out / "stats.json")
    log = (out / "game.log").read_text(errors="replace")
    profile = protocol["profile"]
    assert log.count("CharMoveComp.MovementMode = MOVE_Walking") == len(stats)
    assert "Street: incomplete placement" not in log and "Fatal error:" not in log
    audits = re.findall(r"StreetAudit (\S+) pawnBlock=(\d) contacts=(\d+)/(\d+)", log)
    print(tag, profile, len(audits), "blocked", sum(int(x[1]) for x in audits))
    return dict(
        binary=protocol["hashes"],
        settings=profile,
        times={
            name: {
                k: s[k]
                for k in [
                    "FrameTime",
                    "fps",
                    "p95_ms",
                    "GPUTime",
                    "peak_MiB",
                    "over_budget_pct",
                ]
            }
            for name, s in stats.items()
        },
        csv_sha256=hashlib.sha256((out / "results.csv").read_bytes()).hexdigest(),
        contacts=audits,
        command=protocol["commands"],
    )


first, second = sys.argv[1:]
a, b = group(first), group(second)
assert a["command"] == b["command"] and a["settings"] == b["settings"]
print("Same binary:", a["binary"] == b["binary"])
for k in a["times"]:
    print(k, a["times"][k]["fps"], b["times"][k])
(av / second / "pair.json").write_text(json.dumps({first: a, second: b}, indent=2))
