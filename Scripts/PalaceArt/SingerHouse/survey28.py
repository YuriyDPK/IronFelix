"""Reproduce the E28 interface in the common city reference frame."""

import json, sys, os, hashlib
from pathlib import Path
from site28 import site, ue

src = Path(__file__).resolve().parent
repo = src.parents[2]
sys.path.insert(0, str(repo / "Scripts/Petrograd/Nevsky"))
from east_data import survey

s = survey()
ring = s["E28"][0]
row, local = site(ring[2], ring[5])


def write(p, v):
    txt = json.dumps(v, ensure_ascii=False, indent=2) + "\n"
    if not p.exists() or p.read_text() != txt:
        p.write_text(txt)


write(src / "survey.json", dict(row=row, ring=list(map(local, ring))))
audit = json.loads(
    (Path(os.environ["PE_MAIN"]) / "Saved/Completion/audit.json").read_text()
)
write(
    repo / "Docs/Historical/SingerHouse/Alignment.json",
    dict(
        origin="Scripts/Petrograd/Nevsky/east_data.py survey() | © OpenStreetMap contributors ODbL 1.0",
        id="NEV_E28",
        units="UE cm",
        placement=row,
        perimeter_cm=list(map(ue, ring)),
        ties_cm={k: list(map(ue, s[k])) for k in ("243947044", "181173664")},
        canal_west_cm=ue(s["left"][1]),
        neighbours_cm={k: audit[k]["pivot"] for k in ["EKazan", "E26", "E28"]},
        kazansky_bridge_cm=ue(s["Bridge"][0][0]),
        kazansky_drum_cm=ue(s["Drum"][0][0]),
    ),
)
