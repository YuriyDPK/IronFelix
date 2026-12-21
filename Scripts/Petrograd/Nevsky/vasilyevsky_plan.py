"""Eastern Vasilyevsky Island. Survey metres east and north, December 1917."""

import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from random import Random
from north_plan import strip, tiles
from parcel_plan import parcel_rules
from plan_geometry import inside

HERE = Path(__file__).parent
SOURCE = json.loads((HERE / "vasilyevsky.json").read_text())
SURVEY = {
    f["id"][2:]: f
    for f in json.loads(
        (
            HERE.parents[2] / "Docs/Historical/Vasilyevsky_preparation.geojson"
        ).read_text()
    )["features"]
}
assert (
    len(SURVEY) == 511
    and SURVEY["ExchangeBridge"]["properties"]["rule"] == "exclude_axis"
)
LOTS = SOURCE["lots"]
# The small second yard on Galernaya can exit directly through its angled facade.
SOURCE["passages"]["estimate"] = [[-744.85865, -212.60345], [-761.22825, -183.0372]]
LAND = SOURCE["land"]
BANKS = SOURCE["banks"]
GREEN = SOURCE["green"] + [[(-970, 250), (-895, 291), (-933, 358), (-1008, 316)]]
rings, blocked, _passages, _gates = parcel_rules(
    SOURCE, lambda a: 0.004 * abs(a[1] - 432)
)


def passages(key):
    # The 2.57 m air shaft is not a carriage court. An estimated tunnel
    # to ring 1 would cross the walls of surveyed passage w92109432.
    if key != "FExtVr1242816":
        return _passages(key)
    from infill_plan import mouth

    return [
        (ref, pair)
        for ref, pair in _passages(key)
        if ref != "estimate" or mouth(*pair, rings(key))[0] != 1
    ]


def gates(key):
    return [pair for _, pair in passages(key)]


PATCHES = {"PQuay", "FPadExtPN2_4"}
# Separately interpreted centre lines. Exclude current bridge polygons from construction.
BRIDGES = {
    "Palace": ("Дворцовый мост", (-160, 333.4), (-309, 535), 27.6),
    "Exchange": ("Биржевой мост", (-418, 837), (-414, 1165), 21),
    "Nicholas": ("Николаевский мост", (-1196, -429), (-1339, -128), 20.3),
}
ROADS = [
    ("Дворцовый проезд", [(-117, 275), (-160, 333.4)], 16),
    (
        "Университетская набережная",
        [
            (-309, 535),
            (-335, 557),
            (-363, 533),
            (-393, 486),
            (-437, 436),
            (-508, 380),
            (-565, 341),
            (-669, 277),
            (-946, 119),
            (-1001, 99),
            (-1142, 21),
            (-1303, -73),
            (-1339, -128),
        ],
        13,
    ),
    (
        "Николаевская набережная",
        [(-1339, -128), (-1386, -90), (-1445, -105), (-1510, -135)],
        9,
    ),
    (
        "Биржевая площадь",
        [
            (-335, 557),
            (-327, 583),
            (-332, 612),
            (-344, 659),
            (-346, 690),
            (-357, 722),
            (-391, 765),
            (-420, 800),
            (-425, 821),
            (-418, 837),
        ],
        14,
    ),
    (
        "Тучкова набережная",
        [
            (-418, 837),
            (-466, 843),
            (-531, 853),
            (-605, 866),
            (-666, 881),
            (-994, 920),
            (-1109, 951),
            (-1280, 1017),
            (-1449, 1100),
            (-1517, 1159),
            (-1630, 1210),
        ],
        11,
    ),
    (
        "Мытнинская набережная",
        [
            (-414, 1165),
            (-411, 1200),
            (-391, 1211),
            (-373, 1220),
            (-363, 1226),
            (-354, 1234),
            (-330, 1262),
            (-285, 1312),
        ],
        9,
    ),
    (
        "Зоологический переулок",
        [(-414, 1165), (-412, 1224), (-416, 1288), (-420, 1353)],
        7,
    ),
    (
        "Кадетская и 1-я линии",
        [
            (-1001, 99),
            (-1071, 219),
            (-1206, 464),
            (-1359, 728),
            (-1463, 901),
            (-1584, 1114),
            (-1590, 1139),
            (-1579, 1183),
        ],
        12,
    ),
    ("2-я и 3-я линии", [(-1204, 139), (-1347, 381), (-1590, 800), (-1744, 1064)], 10),
    (
        "4-я и 5-я линии",
        [
            (-1286, -48),
            (-1302, -27),
            (-1353, 63),
            (-1489, 298),
            (-1740, 732),
            (-1880, 974),
            (-1951, 1096),
        ],
        10,
    ),
    (
        "6-я и 7-я линии",
        [(-1445, -105), (-1628, 216), (-1882, 650), (-1958, 778), (-2083, 995)],
        12,
    ),
    (
        "Большой проспект",
        [(-1206, 464), (-1347, 381), (-1489, 298), (-1628, 216), (-1683, 185)],
        15,
    ),
    (
        "Средний проспект",
        [
            (-1271, 1011),
            (-1385, 942),
            (-1463, 901),
            (-1596, 815),
            (-1742, 732),
            (-1882, 650),
            (-1945, 613),
        ],
        13,
    ),
    ("Академический переулок", [(-1353, 63), (-1499, -21)], 6),
    ("Бугский переулок", [(-1390, 126), (-1528, 44)], 5.4),
    ("Волжский переулок", [(-1540, 220), (-1464, 89)], 5.2),
    ("Румянцевская площадь", [(-1142, 21), (-1204, 139), (-1071, 219)], 7),
    (
        "Соловьёвский переулок",
        [(-1140, 189), (-1254, 384), (-1297, 458), (-1525, 847)],
        3.3,
    ),
    ("Двинский переулок", [(-1229, 665), (-1304, 624)], 5.5),
    ("Тучков переулок", [(-1229, 665), (-1280, 758), (-1391, 952), (-1463, 1076)], 6),
    ("Волховский переулок", [(-1312, 814), (-1168, 895)], 5.4),
    ("Кубанский переулок", [(-1349, 720), (-1288, 754)], 5.4),
    ("Университетская линия", [(-565, 341), (-635, 432), (-798, 718), (-861, 686)], 12),
    ("Таможенный переулок", [(-459, 411), (-531, 506)], 5),
    (
        "Биржевой проезд",
        [(-635, 432), (-544, 492), (-483, 581), (-462, 605), (-372, 659), (-344, 659)],
        7,
    ),
    (
        "Биржевой проезд",
        [(-462, 605), (-494, 649), (-499, 709), (-433, 750), (-421, 771)],
        8,
    ),
    ("Биржевая линия", [(-868, 684), (-994, 914)], 9),
    ("Тифлисская улица", [(-798, 718), (-688, 782), (-666, 881)], 7),
    ("Тифлисский переулок", [(-688, 782), (-644, 696)], 5.6),
    ("Биржевой переулок", [(-981, 867), (-1033, 876), (-1099, 887), (-1153, 900)], 4.4),
    (
        "Биржевой проезд",
        [
            (-747, 632),
            (-691, 660),
            (-631, 689),
            (-599, 696),
            (-582, 698),
            (-536, 691),
            (-518, 697),
            (-499, 709),
        ],
        7,
    ),
    (
        "Английская набережная",
        [
            (-1257, -475),
            (-1196, -446),
            (-1069, -373),
            (-961, -306),
            (-782, -181),
            (-688, -117),
            (-603, -63),
        ],
        11,
    ),
    ("Благовещенская площадь", [(-1196, -429), (-1196, -446), (-1167, -539)], 13),
    ("Галерная улица", [(-1243, -584), (-1167, -539), (-909, -387), (-703, -263)], 6.5),
    ("Замятин переулок", [(-961, -306), (-909, -387)], 6),
]
PATHS = [
    [(-344, 659), (-287, 698), (-319, 753), (-395, 719)],
    [(-418, 837), (-437, 804), (-462, 778)],
    [(-1119, 60), (-1072, 111), (-1038, 92)],
    [(-1113, 149), (-1072, 111), (-1005, 150)],
    [(-1665, 270), (-1640, 253), (-1584, 248)],
]
TITLES = {
    "Exchange": "Биржа",
    "RostralSouth": "Южная Ростральная колонна",
    "RostralNorth": "Северная Ростральная колонна",
    "Kunstkamera": "Кунсткамера",
    "Collegia": "Двенадцать коллегий",
    "Menshikov": "Меншиковский дворец",
    "Academy": "Академия наук",
    "Art": "Академия художеств",
    "WarehouseSouth": "Южный пакгауз",
    "WarehouseNorth": "Северный пакгауз",
    "Customs": "Портовая таможня",
    "Market": "Андреевский рынок",
    "Cathedral": "Андреевский собор",
    "Three": "Церковь Трёх святителей",
}


def centre(key):
    r = SOURCE["rostral"][key] if key in SOURCE["rostral"] else rings("FExtV" + key)[0]
    return tuple((min(a) + max(a)) / 2 for a in zip(*r))


PLACES = [(title, centre(key)) for key, title in TITLES.items()] + [
    ("Стрелка Васильевского острова", (-279, 732)),
    ("Биржевая площадь", (-360, 762)),
    ("Университетская набережная", (-817, 192)),
    ("Румянцевский сад", (-1103, 120)),
    ("Благовещенская площадь", (-1167, -539)),
]
PLACES.extend(
    (title, tuple((x + y) / 2 for x, y in zip(a, b)))
    for title, a, b, _ in BRIDGES.values()
)


@lru_cache(None)
def clusters():
    out = defaultdict(list)
    for k in LOTS:
        (x, X), (y, Y) = [(min(q), max(q)) for q in zip(*rings(k)[0])]
        owner = (
            k
            if k[5:] in TITLES or max(X - x, Y - y) > 160
            else f"FExtVBlock{int((x + X + 4600) // 244)}_{int((y + Y + 1400) // 244)}"
        )
        out[owner].append(k)
    return dict(out)


@lru_cache(None)
def pads():
    out = defaultdict(list)
    for r in LAND:
        for (x, y), tile in tiles([r]):
            out[x // 2, y // 2].append(tile)
    return dict(out)


def pad(x, y):
    return f"FPadExtV{x}_{y}".replace("-", "N")


@lru_cache(None)
def trees():
    rng = Random(19171227)
    out = defaultdict(list)
    for i, r in enumerate(GREEN):
        for x in range(int(min(p[0] for p in r)), int(max(p[0] for p in r)), 10):
            for y in range(int(min(p[1] for p in r)), int(max(p[1] for p in r)), 10):
                q = x + rng.uniform(-2, 2), y + rng.uniform(-2, 2)
                if i == 0:
                    continue
                if (
                    not inside(q, r)
                    or any(inside(q, strip(a, 7)) for a in PATHS)
                    or any(inside(q, rings(k)[0]) for k in LOTS)
                ):
                    continue
                out[f"FExtVGarden{i}Trees"].append(
                    (*q, rng.randrange(360), rng.uniform(0.68, 1.08))
                )
    return dict(out)


def expected():
    return (
        set(clusters())
        | {pad(*q) for q in pads()}
        | set(trees())
        | {"FExtVBridge" + k for k in BRIDGES}
        | {"FStreetExtVWater", "FExtVSpit"}
        | PATCHES
    )
