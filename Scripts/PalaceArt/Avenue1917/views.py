"""Reproducible Development captures in the actual game map."""

import os, sys, re, json, time
from pathlib import Path

src = Path(__file__).resolve().parent
repo = Path(os.environ.get("AV_ROOT", src.parents[2]))
sys.path[:0] = [
    str(repo / "Scripts/PalaceArt" / x) for x in ("Ensemble", "City", "Districts")
]
import benchmark as b
from lease import lease
from city_views import short_retention, active

sites = dict(
    Avenue="3240 -13670 164 5 113 0",
    Shops="855 -7240 158 7 125 0",
    Junker="-960 324 158 12 -23 0",
    Hotels="-41500 -42050 161 10 66 0",
    Embassy="-44400 -43850 159 10 -113 0",
)
tag = sys.argv[1]
assert re.fullmatch(r"[a-zA-Z0-9]+", tag)
out = repo / "Saved/Avenue1917" / tag
cmds = []
stride = 480
for i, site in enumerate(sites.values()):
    for f, cmd in [
        (0, "BugItGo " + site),
        (196, "BugItGo " + site),
        (199, "Walk"),
        (432, "getall CharacterMovementComponent MovementMode"),
        (455, "shot"),
    ]:
        cmds.append(str(120 + stride * i + f) + ":" + cmd)
count = 120 + len(sites) * stride


def quiet():
    for attempt in range(45):
        state = b.load()
        if (
            not state["unreal"]
            and state["blender"] < 10
            and state["build_cpu"] < 20
            and (state["other_cpu"] < 125 or attempt >= 35)
        ):
            return
        time.sleep(2)
    raise RuntimeError("Other render or build active")


if not (out / "results.csv").exists():
    with lease("AV17/" + tag):
        b.quiet = quiet
        b.capture(
            out,
            cmds,
            list(sites),
            count,
            [short_retention(), "-StreetAudit", "-ExecCmds=" + active],
            cold_cache=True,
        )
b.verify_game((out / "game.log").read_text(errors="replace"))
rows = b.read(out, count)
result = {}
for i, k in enumerate(sites):
    start = 120 + i * stride
    result[k] = b.summarize(rows[start + 270 : start + 420])
(out / "stats.json").write_text(json.dumps(result, indent=2))
