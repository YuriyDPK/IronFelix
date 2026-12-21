"""Taurida and Smolny. All generator and HUD geometry in shared EN survey metres."""

from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
from math import dist
from random import Random

from geography import local
from infill_plan import straight, mouth
from north_plan import tiles, strip
from parcel_plan import parcel_rules
from plan_geometry import inside
from liteiny_plan import LOTS as WEST, COAST as WEST_BANK

HERE = Path(__file__).resolve().parent
SURVEY = HERE.parents[2] / "Docs/Historical/Taurida_preparation.geojson"
FEATURES = {f["id"]: f["geometry"]["coordinates"] for f in json.loads(SURVEY.read_text())["features"]}


def polygon(key):
    return [[local(p) for p in ring[:-1]] for ring in FEATURES[key]]


SOURCE = json.loads((HERE / "taurida.json").read_text())
LOTS = SOURCE["lots"]
for item in LOTS.values():
    if "feature" in item:
        item["loops"] = polygon(item["feature"])


# These boundaries abut other parcels or gate returns within the straightening tolerance.
KEEP_SURVEY = {
    "r384824",
    "w133173314",
    "w133173311",
    "w134799981",
    "r1946890",
    "w30198394",
    "r941781",
    "w61649306",
    "r957553",
    "w97548384",
    "w97548383",
    "w97700439",
    "r1402937",
    "w97700479",
    "r1402935",
    "w97722100",
    "r1403225",
}

# Adjacent pieces of a facade often share a survey vertex exactly at the doorway.
for k, row in LOTS.items():
    if k.startswith(("FExtTr", "FExtTw")) and row["ref"] not in KEEP_SURVEY:
        row["loops"] = [straight(list(map(tuple, r))) for r in row["loops"]]
ADJACENT = {k: v for k, v in WEST.items() if max(p[0] for p in v["loops"][0]) >= 2430}
rings, blocked, auto_passages, _ = parcel_rules(
    SOURCE, lambda p: 0.015 * abs(p[1] - 1282), adjacent=ADJACENT
)


def passages(k):
    found = auto_passages(k)
    if k != "FExtTr1403227":
        return found
    # Keep the four 19–25 m² light wells. A vault would punch a second wall in them.
    loops = rings(k)
    return [
        (ref, (a, b))
        for ref, (a, b) in found
        if all(mouth(p, q, loops)[0] not in (1, 2, 3, 4) for p, q in ((a, b), (b, a)))
    ]


def gates(k):
    return [p for _, p in passages(k)]


COAST = list(map(local, FEATURES["TBank"]))
assert COAST[0] == WEST_BANK[0]
LAND = [(COAST[0][0], 646), (COAST[-1][0], 646)] + COAST[::-1]
WATER = [COAST[0], (COAST[0][0], 2430), (5180, 2430), (5180, 646), (COAST[-1][0], 646)] + COAST[:0:-1]
BEDS = [(3940, 1565, 140, 205), (4130, 1625, 80, 150), (4152, 1985, 148, 73)]
GARDEN = polygon("TGarden")[0]
PONDS = [polygon(k) for k in ("TPond1", "TPond2")]
PATHS = [list(map(local, q)) for k, q in FEATURES.items() if k.startswith("TWalk")]
ROADS = [
    ("Шпалерная улица", [tuple(round(x, 3) for x in p) for p in map(local, FEATURES["TShpalernaya"])], 11),
    (
        "Воскресенская набережная",
        [(2433, 1395), (2637, 1385), (2752, 1381), (2959, 1392), (3115, 1434), (3225, 1474), (3459, 1604)],
        9,
    ),
    (
        "Смольная набережная",
        [
            (3459, 1604),
            (3654, 1737),
            (3791, 1837),
            (3978, 1989),
            (4076, 2064),
            (4150, 2093),
            (4220, 2104),
            (4287, 2097),
            (4370, 2067),
            (4440, 2029),
            (4577, 1910),
            (4711, 1789),
            (4784, 1704),
            (4853, 1594),
            (4890, 1498),
            (4905, 1425),
            (4906, 1340),
            (4897, 1258),
            (4884, 1205),
            (4845, 1031),
            (4810, 840),
            (4803, 799),
            (4792, 709),
        ],
        9,
    ),
    (
        "Воскресенский проспект",
        [(2622, 741), (2624, 879), (2629, 1022), (2633, 1165), (2643, 1302), (2637, 1385)],
        11,
    ),
    ("Фурштатская улица", [(2433, 884), (2624, 879), (2746, 876), (3086, 870)], 10),
    (
        "Кирочная улица",
        [(2417, 745), (2622, 741), (2710, 738), (2810, 736), (3078, 728), (3246, 723), (3674, 710)],
        10,
    ),
    ("Сергиевская улица", [(2434, 1026), (2629, 1022), (3093, 1010)], 9),
    ("Захарьевская улица", [(2433, 1169), (2633, 1165), (3101, 1151)], 8),
    ("Мелитопольский переулок", [(2745, 737), (2746, 876)], 5),
    (
        "Потёмкинская улица",
        [(3078, 728), (3086, 870), (3093, 1010), (3101, 1151), (3108, 1290), (3115, 1434)],
        9,
    ),
    ("Водопроводный переулок", [(3455, 1282), (3459, 1430), (3459, 1604)], 5),
    ("Таврическая улица", [(3674, 710), (3685, 1078), (3688, 1277), (3696, 1423)], 9),
    (
        "Таврический переулок",
        [
            (3696, 1423),
            (3704, 1433),
            (3865, 1438),
            (3897, 1463),
            (3952, 1459),
            (4106, 1454),
            (4203, 1452),
            (4292, 1496),
            (4333, 1497),
            (4379, 1491),
        ],
        6,
    ),
    (
        "Кавалергардская улица",
        [(3933, 687), (3935, 804), (3937, 904), (3941, 1072), (3947, 1270), (3952, 1459), (3953, 1499)],
        9,
    ),
    ("Калужский переулок", [(3845, 806), (3854, 1074)], 6),
    (
        "Тверская улица",
        [(3685, 1078), (3854, 1074), (3941, 1072), (4112, 1067), (4195, 1064), (4325, 1062), (4368, 1062)],
        9,
    ),
    ("Ставропольская улица", [(4112, 1067), (4113, 1265), (4115, 1454)], 7),
    ("Одесская улица", [(4185, 842), (4189, 899), (4195, 1064)], 6),
    (
        "Лафонская улица",
        [(4361, 834), (4363, 948), (4366, 1015), (4368, 1062), (4374, 1259), (4376, 1344), (4379, 1491)],
        9,
    ),
    ("Орловская улица", [(4333, 1497), (4333, 1784)], 7),
    (
        "Пальменбахская улица",
        [(4376, 1344), (4411, 1375), (4595, 1515), (4656, 1561), (4706, 1585), (4849, 1594), (4853, 1594)],
        7,
    ),
    ("Суворовский проспект", [(4135, 791), (4185, 842), (4246, 904), (4299, 959), (4366, 1015)], 11),
    ("Леонтьевская аллея", [(4366, 1015), (4413, 1015), (4443, 1014), (4637, 1006), (4681, 1005)], 9),
    ("Леонтьевская улица", [(4640, 805), (4640, 832), (4637, 1006)], 7),
    ("Смольный переулок", [(4378, 1259), (4488, 1159), (4523, 1131)], 6),
    ("Екатерининская площадь", [(4378, 1259), (4419, 1273), (4474, 1294), (4534, 1294), (4592, 1295)], 9),
    (
        "Лафонская площадь",
        [
            (4317, 968),
            (4350, 960),
            (4390, 973),
            (4413, 1015),
            (4398, 1047),
            (4368, 1062),
            (4332, 1053),
            (4317, 1022),
            (4317, 968),
        ],
        7,
    ),
    ("Очаковская улица", [(3937, 904), (4189, 899)], 7),
    ("Мариинский проезд", [(3700, 673), (3785, 807), (3845, 806), (3906, 805)], 5),
    ("Ярославская улица", [(4210, 681), (4334, 804), (4361, 834)], 7),
    ("Тульская улица", [(4185, 842), (4273, 743), (4348, 683)], 8),
    ("Смольный проспект", [(4361, 834), (4387, 802), (4450, 805), (4640, 805), (4803, 799)], 8),
]

TITLES = {
    "FExtTPalace": ("Таврический дворец", (3559, 1194)),
    "FExtTInstitute": ("Смольный институт", (4702, 1004)),
    "FExtTCathedral": ("Смольный собор", (4647, 1296)),
    "FExtTConvent": ("Смольный монастырь", (4594, 1386)),
    "FExtTTower": ("Водонапорная башня", (3565, 1386)),
    "FExtTGuards": ("Казармы Кавалергардского полка", (2910, 1273)),
    "FExtTKikin": ("Кикины палаты", (4158, 1381)),
    "FExtTSorrow": ("Скорбященская церковь", (2606, 1282)),
    "FExtTSign": ("Знаменская старообрядческая церковь", (3838, 1101)),
    "FExtTArakcheev": ("Аракчеевские казармы", (4028, 1244)),
}
PLACES = [
    ("Таврический сад", (3407, 909)),
    ("Лафонская площадь", (4366, 1015)),
    ("Екатерининская площадь", (4420, 1282)),
    ("Шпалерная улица", (3260, 1287)),
]
# Courtyard of honour, cathedral forecourt, institute forecourt and public square.
SQUARES = [
    [(3494, 1210), (3624, 1207), (3626, 1280), (3497, 1283)],
    [
        (4378, 1254),
        (4462, 1236),
        (4485, 1280),
        (4542, 1280),
        (4571, 1240),
        (4663, 1240),
        (4703, 1278),
        (4706, 1317),
        (4673, 1350),
        (4557, 1344),
        (4546, 1314),
        (4482, 1314),
        (4467, 1340),
        (4382, 1342),
    ],
    [(4628, 952), (4696, 950), (4699, 1057), (4632, 1060)],
    ROADS[26][1][:-1],
]
ALLEYS = [
    [(4421, 1024), (4632, 1016)],
    [(4421, 1006), (4632, 996)],
    [(4455, 930), (4458, 1093)],
    [(4581, 928), (4585, 1095)],
]


@lru_cache(None)
def clusters():
    groups = defaultdict(list)
    for k in LOTS:
        (x, X), (y, Y) = [(min(q), max(q)) for q in zip(*rings(k)[0])]
        owner = (
            k
            if k in TITLES or max(X - x, Y - y) > 130
            else f"FExtTBlock{int((x+X)//224)}_{int((y+Y)//224)}"
        )
        groups[owner].append(k)
    return dict(groups)


@lru_cache(None)
def pads():
    result = defaultdict(list)
    for (x, y), tile in tiles([LAND]):
        result[x // 2, y // 2].append(tile)
    return result


def pad(x, y):
    return f"FPadExtT{x}_{y}"


def water_at(p):
    return any(inside(p, r[0]) and not any(inside(p, h) for h in r[1:]) for r in PONDS)


@lru_cache(None)
def trees():
    # Keep the trunk collision of the existing winter tree out of all paths and clear the sight lines.
    groups = defaultdict(list)
    lanes = [strip(line, w + 3) for _, line, w in ROADS] + [strip(line, 5.5) for line in PATHS + ALLEYS]
    obstacles = [r for r in lanes + SQUARES + [rings(k)[0] for k in LOTS]]
    masks = [
        (min(a) - 1, max(a) + 1, min(b) - 1, max(b) + 1, r) for r in obstacles for a, b in [list(zip(*r))]
    ]
    rng = Random(19171231)

    def plant(x, y):
        if abs(x - 3557) < 3 and 1037 < y < 1091:
            return
        if water_at((x, y)) or any(inside((x, y), r) for u, v, s, t, r in masks if u < x < v and s < y < t):
            return
        groups[int(x // 210), int(y // 210)].append(
            (round(x, 3), round(y, 3), rng.randrange(360), round(rng.uniform(0.72, 1.22), 3))
        )

    for east in range(3100, 3680, 12):
        for north in range(721, 1190, 12):
            x, y = east + rng.uniform(-4, 4), north + rng.uniform(-4, 4)
            if inside((x, y), GARDEN) and not (3300 < x < 3448 and 806 < y < 894) and rng.random() < 0.78:
                plant(x, y)
    for x in range(4437, 4627, 12):
        for y in (968, 990, 1030, 1051):
            plant(x, y - 0.04 * (x - 4437))
    for x in range(4376, 4720, 19):
        for y in range(1612, 1960, 18):
            p = x + rng.uniform(-4, 4), y + rng.uniform(-4, 4)
            if inside(p, LAND) and rng.random() < 0.62 and min(dist(p, q) for q in COAST) > 28:
                plant(*p)
    return {f"FExtT{x}_{y}Trees": rows for (x, y), rows in groups.items()}


def expected():
    return (
        set(clusters())
        | {pad(*ij) for ij in pads()}
        | set(trees())
        | {"FStreetExtTNeva", "FExtTGarden", "FExtTWorks"}
    )
