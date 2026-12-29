"""Town plan: a frame aligned with UE X and Y in metres before the CI17 offset."""

import json, math
from geography import load, local

BASE = "3456c5d6b8f697fae82094fc16d4463e6dfdcd2c"
OFFSET = (71.31259812982518, -188.65448138852693)
GEO_SHA = "0fc0efabb44dc79b2ce3152fb21a9692579c4f82e9076ea3e39ad6bf448ba5a8"
PILOT = ("Nevsky/Build", "Palace/Build")
yaw = 0
ORIGIN = (0, 0)


def ue(x, y, z=0):
    return [100 * (x + OFFSET[0]), 100 * (y + OFFSET[1]), 100 * z]


def outline(file, k):
    obj = next(f for f in load(file + ".geojson")["features"] if f["id"] == k)
    ring = obj["geometry"]["coordinates"][0]
    assert ring[0] == ring[-1]
    return [local(p)[::-1] for p in ring[:-1]]


BANK = outline("modern", "NEV-01")
HOUSE = outline("modern", "NEV-02")
GUARD = outline("palace", "PGuard")
REFS = {"01": BANK, "02": HOUSE, "PGuard": GUARD}


# OSM represents the rotunda of the bank as a single chord.
def bow(a, b, length, rise):
    dx, dy = b[0] - a[0], b[1] - a[1]
    span = math.hypot(dx, dy)
    radius = span * span / (8 * rise) + rise / 2
    phi = math.asin(0.5 * span / radius)
    points = []
    for j in range(length + 1):
        angle = phi * (2 * j / length - 1)
        x = span / 2 + radius * math.sin(angle)
        d = rise - radius * (1 - math.cos(angle))
        points.append(
            (a[0] + (x * dx - d * dy) / span, a[1] + (x * dy + d * dx) / span)
        )
    return points


ARC = bow(BANK[1], BANK[2], 6, 1.35)


# One entrance, centred at the existing turn of the chamfered corner.
def along(a, b, d):
    l = math.dist(a, b)
    return tuple(x + d * (y - x) / l for x, y in zip(a, b))


TURN = [along(HOUSE[2], HOUSE[1], 1.96), along(HOUSE[2], HOUSE[3], 1.96)]


def point(a, b, x, d):
    l = math.dist(a, b)
    u, v = (b[0] - a[0]) / l, (b[1] - a[1]) / l
    return a[0] + x * u - d * v, a[1] + x * v + d * u


def collect(project):
    old = {}
    for path in PILOT:
        src = json.loads((project / "Saved" / path / "imported.json").read_text())
        old.update({k: v for k, v in src.items() if k in REFS})
    assert set(REFS) == set(old)
    for k, r in REFS.items():
        assert math.dist(old[k]["location"], ue(*r[3 if k=="02" else 0])) < 0.2, (
            k,
            old[k]["location"],
            ue(*r[3 if k=="02" else 0]),
        )
    joins = {
        "CornerBank": BANK[1],
        "Nevsky03": BANK[0],
        "Admiralteysky": BANK[4],
        "Nevsky04": HOUSE[5],
        "StaffReturn": HOUSE[0],
        "PalaceSquare": GUARD[3],
        "Pevchesky": GUARD[6],
        "GuardReturn": GUARD[0],
    }
    return dict(
        survey=REFS,
        arc=ARC,
        turn=TURN,
        entries={},
        joins={
            n: dict(local_m=[*p, 0.165], ue_cm=ue(*p, 0.165)) for n, p in joins.items()
        },
    ), old
