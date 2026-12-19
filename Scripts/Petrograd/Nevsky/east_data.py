"""Reproduce the east snapshot and survey from an OSM XML map export."""

from geography import ROOT, orient, assemble, load
from plan import drawing, DOCS
import xml.etree.ElementTree as ET
import json, sys

URL = "https://api.openstreetmap.org/api/0.6/map?bbox=30.3190,59.9288,30.3398,59.9390"
CANAL = {
    "left": [
        "w372374354",
        "w243947076",
        "w1164455851",
        "w1178761303",
        "w1178761301",
        "w1178761304",
        "w1164455849",
        "w1164455850",
        "w1164455852",
        "w243947064",
        "w385625267",
    ],
    "right": ["w243947055", "w243947074", "w1228803532", "w385625265"],
}
ROADS = [
    145493881,
    145320643,
    159746238,
    121643101,
    137208780,
    1086013686,
    1249001373,
    243947044,
    181173664,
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
                [way("w" + m.get("ref")) for m in objs[k].findall("member") if m.get("role") == role]
            ):
                rings.append(orient(r, role == "outer"))
        return rings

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

    for k, c in load("east.json").items():
        if c.get("osm"):
            add(k, [c["osm"]], shape(c["osm"]))
    for k, i in [
        ("Park", "w115318448"),
        ("Bridge", "r3298109"),
        ("Drum", "w827660972"),
        ("Tower", "w256711798"),
        ("Gallery", "r9241917"),
        ("Core", "r8605230"),
        ("Portico", "w53610231"),
    ]:
        add(k, [i], shape(i))
    for k, ids in CANAL.items():
        line = []
        for i in ids:
            s = way(i)
            if not line:
                line = sorted(s, key=lambda p: drawing(p)[1])
            else:
                if line[-1] != s[0]:
                    s.reverse()
                assert line[-1] == s[0]
                line += s[1:]
        add(k, ids, line, "LineString")
    for r in ROADS:
        add(str(r), ["w" + str(r)], way("w" + str(r)), "LineString")
    (ROOT / "east.geojson").write_text(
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
    fs = {f["id"]: f["geometry"] for f in load("east.geojson")["features"]}
    return {
        k: (
            [[drawing(x) for x in r[:-1]] for r in g["coordinates"]]
            if g["type"] == "Polygon"
            else list(map(drawing, g["coordinates"]))
        )
        for k, g in fs.items()
    }


def plan():
    data = survey()
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="390 -224 996 670" width="1992" height="1340"><rect x="390" y="-224" width="996" height="670" fill="#f3f0e7"/>',
        '<g font-family="Arial" fill="#183942"><text x="425" y="-194" font-size="16">ПЕТРОГРАД   /   1917    ·    ОТ МОЙКИ ДО САДОВОЙ</text>',
    ]

    def path(r, color, closed=True, stroke="none"):
        svg.append(
            '<path fill-rule="evenodd" d="'
            + "".join(
                "M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in a) + ("Z" if closed else "") for a in r
            )
            + '" fill="'
            + color
            + '" stroke="'
            + stroke
            + '" stroke-width=".45"/>'
        )

    path([data["left"] + data["right"][::-1]], "#7aabbe")
    path(data["Bridge"], "#c9b391")
    path(data["Park"], "#becfb7")
    for i in ROADS:
        path([data[str(i)]], "none", False, "#bd9269")
    for k, c in load("east.json").items():
        rs = data[k]
        path(rs, "#aa4a32" if c["category"] == "Landmark" else "#405862", True, "#faf6e9")
        if "front" in c:
            a, b = [rs[0][j] for j in c["front"]]
            x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            svg.append(
                f'<text font-size="6" text-anchor="middle" x="{x}" y="{y+(7 if y<20 else -2)}">{k[1:]}</text>'
            )
    for x, y, t in [
        (699, 86, "Казанская пл."),
        (700, 225, "Казанский собор"),
        (1060, 55, "Большой Гостиный двор"),
        (440, 29, "Невский проспект"),
        (770, -54, "Зингер"),
        (795, -150, "Екатерининский канал"),
        (427, 163, "← К Мойке"),
        (1308, 40, "Садовая"),
    ]:
        svg.append(f'<text font-size="8" x="{x}" y="{y}">{t}</text>')
    svg += [
        '<path stroke="#183942" stroke-width="2" d="M445,376h100"/><text x="445" y="370" font-size="9">100 м</text><text x="445" y="405" font-size="9">Контуры современной основы · © OpenStreetMap contributors · ODbL 1.0</text></g></svg>'
    ]
    (DOCS / "East_plan.svg").write_text("\n".join(svg) + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        extract(sys.argv[1])
    plan()
