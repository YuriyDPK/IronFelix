"""CI17 survey. Each local coordinate is north,east,altitude in metres."""

import json, math
from geography import load, local

BASE = "bb58072bd9f927fcee74cfad794da8c6ecb78311"
OFFSET = (71.31259812982518, -188.65448138852693)
GEO_SHA = "0fc0efabb44dc79b2ce3152fb21a9692579c4f82e9076ea3e39ad6bf448ba5a8"
PILOT = ("Nevsky/Build",)
yaw = 0
ORIGIN = (0, 0)
KEYS = ("03", "04", "05", "06", "07-09", "08", "10", "11", "12", "13", "15", "16", "18")
# Palette values are working choices rather than an attribution of a specific paint brand.
COATS = dict(
    zip(
        KEYS,
        (
            "Honey",
            "Linen",
            "Rose",
            "Sage",
            "Rock",
            "Corn",
            "Moss",
            "Sand",
            "Rapakiwi",
            "Pearl",
            "Umber",
            "Salmon",
            "Ochre",
        ),
    )
)
CONFIG = {k: v for k, v in load("profiles.json").items() if k in KEYS}


def ue(x, y, z=0):
    return [100 * (x + OFFSET[0]), 100 * (y + OFFSET[1]), 100 * z]


def outline(f):
    return [
        [local(p)[::-1] for p in ring[:-1]] for ring in f["geometry"]["coordinates"]
    ]


features = {
    f["id"][4:]: f
    for f in load("modern.geojson")["features"]
    if f["id"].startswith("NEV-")
}
RINGS = {k: outline(features[k]) for k in KEYS}


# Use the pilot's proxy court at 15. OSM records a later hotel alteration.
def from_drawing(x, y):
    angle = math.radians(13.3)
    return (
        -math.sin(angle) * x - math.cos(angle) * y,
        math.cos(angle) * x - math.sin(angle) * y,
    )


RINGS["15"][1:] = [
    [from_drawing(x, y) for x, y in [(341, 61), (375, 61), (372, 104), (333, 97)]]
]
RINGS["04"][0] = [v for i, v in enumerate(RINGS["04"][0]) if i not in (8, 22, 23, 24)]


def spans(k):
    cfg = CONFIG[k]
    return [[*cfg["front"], cfg["axes"]], *cfg.get("side", [])]


def pivot(k):
    return RINGS[k][0][CONFIG[k]["front"][0]]


def collect(project):
    old = json.loads((project / "Saved/Nevsky/Build/imported.json").read_text())
    old = {k: old[k] for k in KEYS}
    joins = {}
    survey = {}
    for k in KEYS:
        assert math.dist(old[k]["location"], ue(*pivot(k))) < 0.2, k
        a, b = CONFIG[k]["front"]
        row = RINGS[k][0]
        joins[k] = [ue(*row[i], 0.165) for i in [a, b]]
        survey[k] = dict(
            osm=features[k]["properties"]["osm"],
            rings=RINGS[k],
            runs=spans(k),
            height_m=sum(CONFIG[k]["storeys"]),
            coat=COATS[k],
            front_m=math.dist(row[a], row[b]),
        )
    for seq in [("03", "05", "07-09"), ("11", "13"), ("04", "06", "08", "10", "12")]:
        for a, b in zip(seq, seq[1:]):
            assert min(math.dist(x, y) for x in joins[a] for y in joins[b]) < 0.25, (
                a,
                b,
            )
    return dict(
        survey=survey,
        joins=joins,
        gap14=outline(features["14"])[0],
        entries={},
        passages={},
        fronts=[],
        signs=[],
    ), old
