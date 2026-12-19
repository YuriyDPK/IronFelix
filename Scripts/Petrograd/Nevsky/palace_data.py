"""Rebuild the museum and Admiralty survey from an OSM XML extract."""

import sys, json
import xml.etree.ElementTree as ET
from geography import ROOT, load, orient, area, assemble
from plan import drawing
from plan_geometry import inside

URL = "https://api.openstreetmap.org/api/0.6/map?bbox=30.2925,59.9340,30.3240,59.9455"
PLACES = {
    "Garden": "r1604351",
    "Square": "r1947508",
    "Fence": "r11490013",
    "Fountain": "w74168797",
    "Pool": "w116045286",
    "Canal": "r3289867",
    "Bridge": "r3289868",
    "First": "r3289877",
    "Passage": "r8092295",
    "Tower": "r3229958",
    "Rear": "w102048766",
}
BANK = [
    835726183,
    835726185,
    835726186,
    835726192,
    835726189,
    835726190,
    835726201,
    835726198,
    835726202,
    242915007,
    242915037,
    242915039,
    242915033,
    242915035,
    242915006,
    243955593,
    1172603773,
    1164424316,
    1164424317,
    1172603772,
    1172603764,
    243332902,
    1164424314,
    1164424315,
    1172603765,
    835833946,
    1165248639,
    835833947,
    243332907,
    1178011621,
    1164424312,
    1164424313,
    1178011622,
    1178011613,
]


def extract(path):
    tree = ET.parse(path)
    nodes = {n.get("id"): (float(n.get("lon")), float(n.get("lat"))) for n in tree.findall("node")}
    objs = {w.tag[0] + w.get("id"): w for w in tree.getroot() if w.tag in ("way", "relation")}

    def way(k):
        return [nodes[n.get("ref")] for n in objs[k].findall("nd")]

    def shape(k):
        if k.startswith("w"):
            return [orient(way(k), True)]
        rings = []
        for role in ["outer", "inner"]:
            for r in assemble(
                [
                    way("w" + m.get("ref"))
                    for m in objs[k].findall("member")
                    if m.get("role") == role and m.get("type") == "way"
                ]
            ):
                rings.append(orient(r, role == "outer"))
        return sorted(rings, key=lambda r: -area(r))

    fs = []

    def add(k, ids, coords, kind="Polygon"):
        fs.append(
            dict(
                type="Feature",
                id=k,
                properties=dict(osm=ids),
                geometry=dict(type=kind, coordinates=coords),
            )
        )

    for k, c in load("palace.json").items():
        add(k, [c["osm"]], shape(c["osm"]))
    for k, i in PLACES.items():
        add(k, [i], shape(i))
    line = []
    for i in BANK:
        s = way("w" + str(i))
        if not line or line[-1] != s[0]:
            s.reverse()
        if line:
            assert line[-1] == s[0], i
        line += s[1:] if line else s
    add("Neva", ["w" + str(i) for i in BANK], line, "LineString")
    garden = list(map(drawing, shape(PLACES["Garden"])[0][:-1]))
    for k, o in objs.items():
        if not k.startswith("w") or o.find("tag[@k='highway']") is None:
            continue
        if o.find("tag[@k='highway']").get("v") not in ("path", "footway", "pedestrian"):
            continue
        s = way(k)
        if not 2 <= len(s) <= 100:
            continue
        if all(-590 < x < 0 and -130 < y < 430 for x, y in map(drawing, s)) and inside(
            drawing(s[len(s) // 2]), garden
        ):
            add("Path" + k, [k], s, "LineString")
    (ROOT / "palace.geojson").write_text(
        json.dumps(
            dict(
                type="FeatureCollection",
                source=URL,
                attribution="© OpenStreetMap contributors, ODbL 1.0",
                features=fs,
            ),
            ensure_ascii=False,
            indent=1,
        )
        + "\n"
    )


def survey():
    return {
        f["id"]: (
            [[drawing(p) for p in r[:-1]] for r in f["geometry"]["coordinates"]]
            if f["geometry"]["type"] == "Polygon"
            else list(map(drawing, f["geometry"]["coordinates"]))
        )
        for f in load("palace.geojson")["features"]
    }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        extract(sys.argv[1])
    d = survey()
    print(len(d), d["Neva"][0], d["Neva"][-1])
