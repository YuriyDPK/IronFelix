"""MP17. Stage C drawing in metres, relative to the C02 pivot, mapped through CI17."""

import os, json, math, hashlib
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[2]
PROJECT = Path(os.environ.get("MP_PROJECT", ROOT)).resolve()
OUT = ROOT / "Saved/Mikhailovsky"
DOC = ROOT / "Docs/Historical/Mikhailovsky"
ART = "/Game/Environment/PalaceArt"
BASE = ART + "/Mikhailovsky"
ENSEMBLE = "/Game/Environment/PalaceArt/Mikhailovsky/L_MP17_Ensemble_1917"
PREVIEW_LEVEL = "/Game/Environment/PalaceArt/Mikhailovsky/L_MP17_Winter_1917"
MAIN = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
YAW = 103.3
U, V = math.cos(math.radians(YAW)), math.sin(math.radians(YAW))
OFFSET = (71.31259812982518, -188.65448138852693)


def world(x, y=0, h=0):
    a, b = x + 1053, y - 416
    return [round(100 * t, 5) for t in (a * U - b * V + OFFSET[0], a * V + b * U + OFFSET[1], h)]


def local(x, y):
    a, b = x / 100 - OFFSET[0], y / 100 - OFFSET[1]
    return a * U + b * V - 1053, -a * V + b * U + 416


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    val = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text() != val:
        path.write_text(val, encoding="utf-8")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_frame():
    ci = PROJECT / "Docs/Historical/FullCity/CI17.json"
    d = read(ci)
    assert d["frame"]["scale"] == 1 and math.dist(OFFSET, d["frame"]["offset"]) < 1e-6
    assert math.dist(d["frame"]["origin_lon_lat"], [30.3122811, 59.9372941]) < 1e-8
    for k, p in read(DOC / "survey.json")["anchors"].items():
        assert math.dist(world(*p), read(DOC / "survey.json")["legacy"][k]["location"]) < 0.2, k
    return d["schema"]
