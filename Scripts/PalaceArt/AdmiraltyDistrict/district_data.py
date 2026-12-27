"""EN plan, unchanged municipal projection. Dependencies are read from the pilot checkout."""

import json
import isaac_data
from geography import local
from castle_terrain import point
from continuous_plan import (
    ADDITIONS,
    LOTS,
    rings,
    gates,
    walls,
    outline,
    signed,
    source,
    straight,
    arcade,
)
from infill_plan import find_passages, gate_axis

ORIGIN = tuple((a + b) / 2 for a, b in zip(*arcade()))
PETER = local((30.30216, 59.936429))
OFFSET = (71.31259812982518, -188.65448138852693)
GEO_SHA = "0fc0efabb44dc79b2ce3152fb21a9692579c4f82e9076ea3e39ad6bf448ba5a8"
PILOT = ("Continuous/X/Full", "Isaac/Build")
BASE = "8c0d955aeca78f53d0d2fee24ffd646d4a445640"
FRONT = {
    "FExtASenate": 10,
    "FExtASynod": 17,
    "FExtBLandBank": 5,
    "FExtBDuke": 11,
    "FBlockr3084756": 4,
    "FBlockr2385722": 3,
    "FBlockw33112674": 7,
}
ENVELOPE = dict(
    FExtASenate="Plaster",
    FExtASynod="Plaster",
    FExtBLandBank="Bank",
    FExtBDuke="Ivory",
    FBlockr3084756="Grey",
    FBlockr2385722="Rose",
    FBlockw33112674="Smoke",
)
ADDITIONAL = [
    "FBlock" + k
    for k in (
        "r3084757",
        "r1403910",
        "r1403915",
        "w147400352",
        "w97805766",
        "w94946484",
        "w1468430731",
        "w61650353",
        "w69741418",
    )
] + [
    "IFr284113",
    "IFw69741401",
    "IFw69741370",
    "IFw171470722",
    "IFr1101408",
    "IFw69741391",
    "SD17r1403912",
    "SD17r1403913",
]


def xyz(p, z=0):
    return [(v + t) * 100 for v, t in zip(p[::-1], OFFSET)] + [z * 100]


def ordered(loops):
    return [r if (signed(r) > 0) == (i == 0) else r[::-1] for i, r in enumerate(loops)]


def collect(project):
    old = {}
    for sub in PILOT:
        old.update(json.loads((project / "Saved" / sub / "imported.json").read_text()))
    data = {}
    for j, k in enumerate([*FRONT, *ADDITIONAL, "I11"]):
        ref = None
        if k.startswith("I"):
            loops = ordered([[point(*p) for p in r] for r in isaac_data.survey()[k]])
            if k == "I11":
                r = loops[0]
                loops = [[r[i] for i in [0, 7, 11, 14]]]
                ref = None
            else:
                ref = k[2:]
            height = old[k]["bounds"][2] / 100
            n = max(2, round((height - 2) / 4.3))
            cfg = (
                dict(levels=[13.4], spacing=4.93, rise=3.84)
                if k == "I11"
                else dict(levels=[(height - 2.27) / n] * n, spacing=3.45, rise=2.1)
            )
        elif k.startswith("SD17"):
            ref = k[4:]
            loops = ordered([straight(r) for r in outline(ref)])
            cfg = dict(levels=(4.51, 4.87, 4.12), spacing=3.51, rise=2.14)
        else:
            cfg = (ADDITIONS if k in ADDITIONS else LOTS)[k]
            ref = cfg["ref"]
            loops = rings(k) if k in ADDITIONS else walls(k)
        if k == "FExtASynod":
            # Former courtyard below the modern library covering. Inferred interior wall line.
            r = loops[0]
            corners = [r[i] for i in (6, 9, 10, 11)]
            center = [sum(v) / 4 for v in zip(*corners)]
            loops = ordered(
                [
                    r,
                    [
                        tuple(c + (v - c) * 0.55 for c, v in zip(center, p))
                        for p in corners
                    ],
                ]
            )
        gateways = (
            gates(k)
            if k in ADDITIONS
            else [
                (gate_axis(way)[0], gate_axis(way)[-1]) for way in find_passages(loops)
            ]
        )
        ident = source()[ref]["properties"].get("address") if ref else "Манеж"
        data[k] = dict(
            address=ident,
            ref=ref,
            rings_en=loops,
            levels=(6.12, 5.57, 5.61)
            if k in ("FExtASenate", "FExtASynod")
            else cfg["levels"],
            spacing=cfg["spacing"],
            rise=cfg["rise"],
            gates=gateways,
            finish=ENVELOPE.get(
                k, ("Ivory", "Grey", "Stone", "Rose", "Plaster")[j % 5]
            ),
            front=FRONT.get(k),
            entrances=[],
            rows=[],
        )
    data["FExtAArch"] = dict(address="Галерная", ref="w357241749", anchors_en=arcade())
    data["SD17Peter"] = dict(address="Сенатская площадь", center_en=PETER)
    legacy = {k: old[k] for k in data if not k.startswith("SD17")}
    for k, v in legacy.items():
        file = project / "Content" / (v["path"][6:] + ".uasset")
        assert file.exists(), (k, file)
    return data, legacy
