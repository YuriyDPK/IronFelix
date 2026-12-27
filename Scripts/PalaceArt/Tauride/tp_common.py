"""TP17. Threshold datum in metres, X west and Y north, mapped through CI17."""

import os, json, math, hashlib
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[2]
PROJECT = Path(os.environ.get("TP_PROJECT", ROOT)).resolve()
OUT = ROOT / "Saved/Tauride"
DOC = ROOT / "Docs/Historical/Tauride"
ART = "/Game/Environment/PalaceArt"
BASE = ART + "/Tauride"
ENSEMBLE = "/Game/Environment/PalaceArt/Tauride/L_TP17_Exterior_1917_R3"
PREVIEW_LEVEL = "/Game/Environment/PalaceArt/Tauride/L_TP17_Winter_1917_R3"
MAIN = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
INTERIORS = BASE + "/L_TP17_Interiors_1917_R2"
YAW = -88.625
E, N = 3558.46, 1208.0
U, V = math.cos(math.radians(YAW)), math.sin(math.radians(YAW))
OFFSET = (71.31259812982518, -188.65448138852693)


def world(x, y=0, h=0):
    a, b = x, y
    return [round(100 * t, 5) for t in (N + a * U - b * V + OFFSET[0], E + a * V + b * U + OFFSET[1], h)]


def local(x, y):
    a, b = x / 100 - OFFSET[0] - N, y / 100 - OFFSET[1] - E
    return a * U + b * V, -a * V + b * U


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
    survey = PROJECT / "Docs/Historical/Taurida_preparation.geojson"
    assert sha(survey) == read(DOC / "survey.json")["source_sha256"]
    return d["schema"]
