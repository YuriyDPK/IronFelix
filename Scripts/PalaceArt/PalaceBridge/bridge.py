"""Shared survey, in metres along the crossing. UE world positions are centimetres."""

import os, json, math, hashlib
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[2]
PROJECT = Path(os.environ.get("PB17_PROJECT", ROOT)).resolve()
OUT = ROOT / "Saved/PalaceBridge1917"
DOC = ROOT / "Docs/PalaceBridge1917"
ART = "/Game/Environment/PalaceArt"
BASE = ART + "/PalaceBridge"
MAP = BASE + "/L_PB17_Study"
MAIN = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
LEGACY = "FExtVBridgePalace"
ORIGINAL = "/Game/Environment/Nevsky/Meshes/755612020cdc/SM_Nev_FExtVBridgePalace"
A = (40471.25981298252, -34865.4481388527)
D = (20160.0, -14900.0)
L = math.hypot(*D) / 100
B = tuple(x + y for x, y in zip(A, D))
U, V = (x / (100 * L) for x in D)
YAW = math.degrees(math.atan2(V, U))
END = 127.525
HZ = 3.63
PIN = HZ - 1.48
# x from mid-lock, not from either bank. Linear abutment-to-crown grades.
SECTIONS = [(-END, 0.054), (-124.25, 0.054), (-85.62, 1.79), (-38.5, 3.54), (-29.30, HZ), (0, HZ)]


def z(x):
    for (a, za), (b, zb) in zip(SECTIONS, SECTIONS[1:]):
        if -abs(x) <= b:
            return za + (zb - za) * max(0.0, -abs(x) - a) / (b - a)
    raise ValueError(x)


def world(x, y=0, h=None):
    if h is None:
        h = z(x)
    return [
        round(v, 5)
        for v in (A[0] + 100 * ((L / 2 + x) * U - y * V), A[1] + 100 * ((L / 2 + x) * V + y * U), 100 * h)
    ]


def local(x, y):
    i, j = (x - A[0]) / 100, (y - A[1]) / 100
    return (U * i + V * j - L / 2, -V * i + U * j)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    val = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text() != val:
        path.write_text(val, encoding="utf-8")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_survey():
    atlas = read(PROJECT / "Content/Cartography/Atlas.json")
    roads = [r for r in atlas["roads"] if r[0] == "Дворцовый мост"]
    assert len(roads) == 1 and all(
        math.dist(p, (-y * 100, x * 100)) < 0.1 for p, (x, y) in zip((A, B), (roads[0][1:3], roads[0][3:]))
    ), roads
    info = PROJECT / "Saved/Continuous/X/Full/imported.json"
    if info.exists():
        rec = read(info)[LEGACY]
        assert rec["path"] == ORIGINAL and math.dist(rec["location"], [*A, 0]) < 0.1
    assert all(abs(local(*world(x, y)[:2])[0] - x) < 0.00001 for x, y in [(-END, 0), (0, 5), (END, -3)])
    return roads[0]
