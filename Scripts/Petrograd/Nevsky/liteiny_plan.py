"""EN survey metres. Active Liteiny envelope ends on the left bank of the Neva."""

import json
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
from north_plan import source, tiles, HOUSES, outline
from geography import local
from continuous_plan import ADDITIONS, rings as old_rings
from znamenskaya_plan import LOTS as EAST
from parcel_plan import parcel_rules

SOURCE = json.loads(Path(__file__).with_name("liteiny.json").read_text())
LOTS = SOURCE["lots"]
ADJACENT = {
    **EAST,
    **{k: dict(loops=old_rings(k)) for k in ADDITIONS if k.startswith("FExtC")},
    **{
        k: dict(loops=outline(ref))
        for k, ref, *_ in HOUSES
        if k in ("DSalt", "DChurch", "DStieglitz", "DLaw", "DPestel5", "DPestel7")
    },
}
rings, blocked, auto_passages, _ = parcel_rules(
    SOURCE, lambda p: 0.053 * abs(p[0] - 2006 - 0.033 * p[1]), adjacent=ADJACENT
)


def passages(key):
    if key == "FExtLCourt":
        # Reconstructed shell, centred opening through the surviving walls.
        return [("estimate", ((2067.5, 1250.5), (2084, 1249)))]
    return auto_passages(key)


def gates(key):
    return [line for _, line in passages(key)]


COAST = [local(p) for p in source()["r2599821"]["geometry"]["coordinates"][0][1398:1437]]
LAND = [(1820, 130), (1960, 130), (1960, -160), (COAST[0][0], -160)] + COAST + [(1625, 1309), (1820, 1288)]
WATER = [(1625, 1420), (1625, 1690), (COAST[0][0], 1690)] + COAST
ROADS = [
    (
        "Литейный проспект",
        [
            (2000, -209),
            (2002, -138),
            (2009, 107),
            (2012, 195),
            (2021, 459),
            (2026, 621),
            (2030, 752),
            (2035, 893),
            (2038, 1034),
            (2042, 1177),
            (2048, 1316),
            (2053, 1407),
        ],
        20,
    ),
    ("Симеоновская улица", [(1877, 106), (2009, 107)], 9),
    ("Пантелеймоновская улица", [(1671, 588), (1732, 593), (1848, 604), (2026, 621), (2132, 630)], 9),
    ("Моховая улица", [(1833, 106), (1835, 226), (1841, 405), (1848, 604), (1826, 1037)], 8),
    ("Гагаринская улица", [(1732, 593), (1696, 1038), (1693, 1074), (1649, 1196), (1614, 1290)], 7),
    (
        "Сергиевская улица",
        [(1595, 1036), (1696, 1038), (1826, 1037), (2038, 1034), (2143, 1032), (2434, 1026)],
        9,
    ),
    (
        "Шпалерная улица",
        [(1649, 1196), (1742, 1227), (1899, 1278), (1956, 1294), (2048, 1316), (2431, 1307)],
        9,
    ),
    (
        "Французская набережная",
        [
            (1377, 1184),
            (1542, 1259),
            (1614, 1290),
            (1637, 1299),
            (1882, 1350),
            (1938, 1366),
            (2034, 1398),
            (2053, 1407),
        ],
        10,
    ),
    (
        "Воскресенская набережная",
        [(2053, 1407), (2088, 1410), (2155, 1419), (2176, 1420), (2253, 1412), (2433, 1395)],
        10,
    ),
    ("Захарьевская улица", [(2042, 1177), (2433, 1169)], 9),
    ("Фурштатская улица", [(2035, 893), (2083, 893), (2433, 884)], 12),
    ("Кирочная улица", [(2030, 752), (2070, 751), (2417, 745)], 10),
    ("Бассейная улица", [(2012, 195), (2399, 175), (2430, 174)], 10),
    ("Басков переулок", [(2124, 263), (2428, 253)], 6),
    ("Артиллерийский переулок", [(2021, 459), (2131, 458)], 6),
    ("Артиллерийская улица", [(2131, 508), (2410, 501)], 7),
    ("Баскова улица", [(2121, 192), (2124, 263), (2129, 379), (2131, 458), (2132, 630)], 7),
    (
        "Преображенская площадь",
        [
            (2132, 630),
            (2197, 600),
            (2241, 588),
            (2259, 592),
            (2280, 600),
            (2293, 616),
            (2297, 636),
            (2292, 654),
            (2288, 664),
            (2275, 676),
            (2255, 684),
            (2236, 685),
            (2218, 680),
            (2191, 661),
            (2132, 630),
        ],
        6,
    ),
    ("Манежный переулок", [(2288, 664), (2420, 657)], 6),
    ("Спасская улица", [(2241, 588), (2412, 581)], 6),
    ("Улица Жуковского", [(2002, -138), (2243, -147), (2388, -151), (2434, -152)], 9),
    ("Эртелев переулок", [(2264, -148), (2272, 185)], 7),
    ("Рыночная улица", [(1620, 851), (1708, 856)], 6),
    ("Надеждинская улица", [(2377, -305), (2388, -151), (2399, 175), (2410, 501), (2417, 745)], 8),
    ("Друскеникский переулок", [(2200, 889), (2206, 1030)], 5.5),
]

TITLES = {
    "FExtLArsenal": ("Новый Арсенал", (1990, 1177)),
    "FExtLCourt": ("Окружной суд", (2074, 1247)),
    "FExtLTransfiguration": ("Спасо-Преображенский собор", (2248, 639)),
    "FExtLHospital": ("Мариинская больница", (2066, -241)),
    "FExtLSimeon": ("Церковь Симеона и Анны", (1872, 146)),
    "FExtLSergius": ("Сергиевский собор", (2083, 1058)),
    "FExtLAnnenkirche": ("Церковь Святой Анны", (2224, 829)),
    "FExtLYusupova": ("Особняк Юсуповой", (2035, 110)),
    "FExtLMuruzi": ("Дом Мурузи", (2050, 593)),
    "FExtLOfficers": ("Офицерское собрание", (2050, 722)),
    "FExtLAppanages": ("Департамент уделов", (1985, 274)),
    "FExtLPel": ("Дом Пеля", (2032, 35)),
    "FExtLMarble": ("Малый Мраморный дворец", (1630, 1164)),
    "FExtLNaryshkin": ("Особняк Трубецких-Нарышкиных", (2234, 993)),
}


@lru_cache(None)
def clusters():
    """Group nearby secondary plots by a stable 80 m grid. No simplified geometry."""
    groups = defaultdict(list)
    for k in LOTS:
        (x, X), (y, Y) = [(min(q), max(q)) for q in zip(*rings(k)[0])]
        owner = (
            k
            if k in TITLES or max(X - x, Y - y) > 109
            else f"FExtLBlock{int((x+X)//160)}_{int((y+Y)//160)}".replace("-", "N")
        )
        groups[owner].append(k)
    return dict(groups)


def pads():
    grouped = defaultdict(list)
    for (x, y), tile in tiles([LAND]):
        grouped[x // 2, y // 2].append(tile)
    return grouped


def pad(x, y):
    return f"FPadExtL{x}_{y}".replace("-", "N")


def expected():
    return set(clusters()) | {pad(*ij) for ij in pads()} | {"FStreetExtLNeva"}
