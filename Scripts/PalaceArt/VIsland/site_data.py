"""Read-only V survey and PA17 drawing transform. All placements use centimetres in UE."""

from pathlib import Path
import math, json, hashlib, sys, os

src = Path(__file__).resolve().parent
repo = src.parents[2]
reference = Path(os.environ.get("VI17_REFERENCE", repo)).resolve()
nev = repo / "Scripts/Petrograd/Nevsky"
out = repo / "Saved/VIsland"
doc = repo / "Docs/Historical/VIsland"
sys.path[:0] = [str(nev), str(src.parent)]
from castle_terrain import point, ANGLE
import vasilyevsky_plan as v
from palette import palette

base = "/Game/Environment/PalaceArt/VIsland"
level = base + "/Levels/VI17_Strelka"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def cm(en, z=0):
    # Same ue() as PalaceArt/geometry.py, without importing its Blender entrypoint.
    x, y = point(*en)
    x -= 200
    y -= 26
    s, c = math.sin(ANGLE), math.cos(ANGLE)
    return [100 * (-s * x - c * y), 100 * (c * x - s * y), 100 * z]


keys = "Exchange Spit WarehouseNorth WarehouseSouth Kunstkamera Academy Customs Collegia Menshikov w28566717".split()
context = [
    "FPadExtVN" + str(k) + "_" + str(j)
    for k, js in ((1, [2]), (2, [1, 2, 3]), (3, range(4)), (4, range(4)))
    for j in js
]
context += ["FExtVBridgePalace", "FStreetExtVWater", "FExtVr1579977"] + [
    "FExtVBlock" + s
    for s in "12_11 12_9 13_10 14_10 14_9 15_9 13_12 15_10 13_8 14_11 12_8 12_10".split()
]


def geography():
    file = reference / "Saved/Continuous/V/Build/imported.json"
    d = json.loads(file.read_text())
    legacy = {}
    for k in keys:
        id = "FExtV" + k
        p = (-355, 735) if k == "Spit" else v.rings(id)[0][0]
        assert math.dist(cm(p), d[id]["location"]) < 0.05, id
        legacy[id] = {
            **d[id],
            "anchor_en_m": p,
            "ref": (
                [v.SURVEY[n]["properties"]["ref"] for n in v.SOURCE["rostral"]]
                if k == "Spit"
                else v.LOTS[id]["ref"]
            ),
        }
    joins = {}
    for k, (_, a, b, width) in v.BRIDGES.items():
        if k == "Nicholas":
            continue
        assert math.dist(cm(a), d["FExtVBridge" + k]["location"]) < 0.05
        joins[k] = dict(
            ends_en_m=[a, b], ends_cm=[cm(a, 0.054), cm(b, 0.054)], width_m=width
        )
    for i in [1, 3, 4]:
        title, line, width = v.ROADS[i]
        joins[title] = dict(
            axis_en_m=line, axis_cm=[cm(p) for p in line], width_m=width
        )
    shared = json.loads((doc / "seams.json").read_text())
    coast = shared["coast"]
    assert all(p in v.BANKS[0] for p in coast)
    assert math.dist(cm((0, 0))[:2], [100 * x for x in shared["offset"]]) < 0.01
    for a, b in zip(joins["Palace"]["ends_cm"], shared["bridge"]["xyz"]):
        assert math.dist(a, b) < 0.01
    joins["Palace"]["ends_cm"] = shared["bridge"]["xyz"]
    joins["Palace"]["FPadExtVN2_2"] = shared["PB17"]["join"]
    joins["Palace"]["source"] = shared["source"]
    assert shared["PB17"]["key"] == "FExtVBridgePalace"
    return dict(
        ci17=shared["sha256"],
        legacy=legacy,
        preview_only={k: d[k] for k in context},
        joints=joins,
        shoreline_en_m=coast,
        shared_manifest=dict(
            file="Saved/Continuous/V/Build/imported.json", sha256=sha(file)
        ),
        source="Scripts/Petrograd/Nevsky/vasilyevsky.json",
        origin_cm=cm((0, 0)),
        units="EN metres -> UE XYZ centimetres, yaw degrees, scale XYZ",
    )


# Template, target sRGB, roughness, metallic, relief
finishes = {
    "Gravel": ("Cobbles", "9a8675", 0.87, 0, 0.23),
    "Lime": ("Limestone", "ded4c2", 0.76, 0, 0.24),
    "Stone": ("Museum", "b9a98e", 0.82, 0, 0.48),
    "Pink": ("Quay", "957369", 0.63, 0, 0.44),
    "Grey": ("Granite", "9a9087", 0.72, 0, 0.48),
    "Ochre": ("Pavilion", "d3ae79", 0.77, 0, 0.37),
    "Academy": ("Pavilion", "dbc29c", 0.75, 0, 0.28),
    "Museum": ("OldLime", "94aaa3", 0.78, 0, 0.31),
    "Brick": ("Rossi", "af6551", 0.81, 0, 0.38),
    "Red": ("Rossi", "b54c38", 0.71, 0, 0.25),
    "Sheet": ("Roof", "53605c", 0.51, 0.31, 0.52),
    "Copper": ("Copper", "4b675f", 0.59, 0.48, 0.43),
    "Bronze": ("Bronze", "80603d", 0.45, 0.64, 0.31),
    "Iron": ("Iron", "353839", 0.54, 0.56, 0.45),
    "Oak": ("Wood", "594332", 0.7, 0, 0.3),
    "Glass": ("Glass", "344450", 0.21, 0.06, 0.10),
    "Sash": ("Painted", "92846f", 0.62, 0.06, 0.21),
    "Bark": ("Bark", "5a493e", 0.86, 0, 0.47),
}


def paints():
    means = json.loads((reference / "Saved/Art/means.json").read_text())
    result = {}
    for slot, (parent, rgb, r, m, s) in finishes.items():
        tile = palette[parent][0]
        paint = [
            (int(rgb[i * 2 : i * 2 + 2], 16) / v) ** 2.2
            for i, v in enumerate(means[tile])
        ]
        props = dict(
            parent="/Game/Environment/PalaceArt/Finishes/MI_PA_" + parent,
            Paint=paint,
            Rough=r,
            Metal=m,
            Strength=s,
        )
        stamp = hashlib.sha256(json.dumps(props, sort_keys=True).encode()).hexdigest()[
            :10
        ]
        result[slot] = dict(
            **props, path=base + "/Materials/MI_VI17_" + slot + "_" + stamp
        )
    return result
