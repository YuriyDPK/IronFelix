"""One short in-game probe for a single pedestrian after a local adjustment."""

import sys, os, re, json
from pathlib import Path

src = Path(__file__).resolve().parent
repo = Path(os.environ.get("AV_ROOT", src.parents[2]))
sys.path[:0] = [
    str(repo / "Scripts/PalaceArt" / x) for x in ("Ensemble", "City", "Districts")
]
import benchmark as b
from lease import lease
from city_views import short_retention, active

install, tag = sys.argv[1:]
assert all(re.fullmatch(r"[a-zA-Z0-9]+", v) for v in (install, tag))
work = repo / "Saved/Avenue1917"
source = work / install
name = "AV17_Citizen06"
row = json.loads((source / "installed.json").read_text())[name]
assert "AV17: DONE apply" in (source / "ue.log").read_text()
site = "3240 -13670 164 5 113 0"
cmds = [
    "80:BugItGo " + site,
    "160:BugItGo " + site,
    "163:Walk",
    "190:getall CapsuleComponent RelativeLocation",
    "364:getall CapsuleComponent RelativeLocation",
    "380:getall CharacterMovementComponent MovementMode",
]
out = work / tag
if not (out / "results.csv").is_file():
    with lease("AV17/" + tag):
        # Shared lock already serializes the projects. This is a contact test, not a timing run.
        b.quiet = lambda: None
        b.capture(
            out,
            cmds,
            [],
            400,
            [short_retention(), "-StreetAudit", "-ExecCmds=" + active],
            cold_cache=True,
        )
log = (out / "game.log").read_text(errors="replace")
b.verify_game(log)
hits = re.findall(
    r"StreetAudit "
    + re.escape(row["runtime"])
    + r" pawnBlock=(\d) contacts=(\d+)/(\d+)",
    log,
)
points = [
    line[-195:]
    for line in log.splitlines()
    if row["runtime"] in line and "RelativeLocation" in line
]
result = dict(actor=row["runtime"], contacts=hits, positions=points)
(out / "contact.json").write_text(json.dumps(result, indent=2))
print(result)
assert hits and all(ok == "1" and int(hit) > 0 for ok, hit, count in hits)
assert "MOVE_Walking" in log
