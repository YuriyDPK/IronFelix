"""PF17. Threshold datum in metres, X west and Y north, mapped through CI17."""

import os, json, math, hashlib
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[2]
PROJECT = Path(os.environ.get("PF_PROJECT", ROOT)).resolve()
OUT = ROOT / "Saved/Putilov"
DOC = ROOT / "Docs/Historical/Putilov"
ART = "/Game/Environment/PalaceArt"
BASE = ART + "/Putilov"
MAIN = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
LEVELS = {
    k: BASE + "/L_PF17_" + k + "_1917"
    for k in (
        "Works",
        "Sheds",
        "HLOD",
        "Shops",
        "Settlement",
        "Admin",
        "Motion",
        "Effects",
        "People",
        "Winter",
    )
}
LEVELS["Works"] += "_R2"
for key in ("Shops", "Admin", "Winter"):
    LEVELS[key] += "_R3"
PREVIEW_LEVEL = LEVELS["Winter"]
YAW = math.degrees(math.atan2(-491, 226))
E, N = -2749.0, -6161.0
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
    assert d["schema"] == "CI17.1"
    return d["schema"]


def group(k):
    if k.startswith("Range") or k in ("Arcade", "CargoDoor", "Chimney"):
        return "Sheds"
    if k.startswith("Far_"):
        return "HLOD"
    if k.startswith("A_") or k == "I_Belt":
        return "Motion"
    if k in ("Smoke", "Steam", "I_Sparks"):
        return "Effects"
    return storage(k)


def storage(k):
    if k.startswith("Far_"):
        return "HLOD"
    if k.startswith("D_"):
        return "Admin"
    return "Shops" if k.startswith(("I_", "A_")) else "Settlement" if k.startswith("W_") else "Works"
