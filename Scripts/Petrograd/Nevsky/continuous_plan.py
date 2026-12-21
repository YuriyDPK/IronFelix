"""Reviewed extensions of the existing infill layer. All distances in survey metres."""

from functools import lru_cache
from math import dist
import json
from infill_plan import HERE, LOTS, straight, mouth, walls, streets, quarter_roads
from north_plan import HOUSES, source, outline, signed, axis, strip
from plan_geometry import edges, inside

SOURCES = {
    "ap": "https://www.saintcapybaras.com/Home/GetStateExamination/7118?page=59#page=174",
    "row": "https://www.gov.spb.ru/gov/otrasl/c_govcontrol/news/305140/",
    "bank": "https://www.culture.ru/institutes/13670/assignacionnyi-bank",
    "vor": "https://www.saintcapybaras.com/Home/GetStateExamination/8886?page=81#page=72",
    "small": "https://ilovepetersburg.ru/content/malyi-gostinyi-dvor",
    "line": "https://base.garant.ru/412984153/",
    "senate": "https://www.prlib.ru/node/1894320",
}
TITLES = {
    "FExtA01a": "Апраксин двор",
    "FExtA18": "Пассаж Щукина двора",
    "FExtABank": "Государственный банк",
    "FExtAPages": "Пажеский корпус",
    "FExtASmall": "Малый Гостиный двор",
    "FExtASenate": "Правительствующий сенат",
    "FExtASynod": "Святейший синод",
}
SOURCES.update(
    {
        "theatre": "https://alexandrinsky.ru/o-teatre/istorija-teatra/",
        "library": "https://www.archivistus.ru/product/imperatorskaya-publichnaya-biblioteka-v-sankt-peterburge/",
        "square": "https://www.prlib.ru/history/619787",
        "pavilion": "https://www.gov.spb.ru/gov/otrasl/c_govcontrol/news/115797/",
        "palace": "https://anichkov.ru/uploads/Anichkov_diktant_pravilnye_otvety2023.pdf#page=1",
        "cabinet": "https://plany.by/48795.html",
        "eliseev": "https://vitroart.ru/articles/SPb_stained_glass/Nevsliy_56/",
        "ushakov": "https://walkspb.ru/istoriya-peterburga/zd/nevskiy54",
        "shuvalov": "https://ru.wikipedia.org/wiki/%D0%94%D0%B2%D0%BE%D1%80%D0%B5%D1%86_%D0%A8%D1%83%D0%B2%D0%B0%D0%BB%D0%BE%D0%B2%D0%B0",
        "piccadilly": "https://www.gov.spb.ru/gov/otrasl/c_govcontrol/news/258951/",
        "rossi": "https://www.cbr.ru/cash_circulation/memorable_coins/coins_base/showcoins/?cat_num=5115-0088",
        "beloselsky": "https://visit-petersburg.ru/leisure/places/tp-196850-dvorets-beloselskikh-belozerskikh/",
        "anichkov": "https://mostotrest-spb.krti.gov.spb.ru/bridges/anichkov",
        "sheremetev": "https://academy-spb.ru/sheremetevskij-dvorec",
        "fontanka": "https://fabergemuseum.ru/o-muzee/shuvalovskiy-dvorets/istoriya-dvortca",
        "simeon": "https://mostotrest-spb.krti.gov.spb.ru/bridges/belinskogo",
        "pashkov": "https://sankt_peterburg.academic.ru/1679/%D0%9F%D0%B0%D1%88%D0%BA%D0%BE%D0%B2%D1%8B%D1%85_%D0%B4%D0%BE%D0%BC",
        "golitsyn": "https://www.gov.spb.ru/gov/otrasl/c_govcontrol/news/312316/",
        "plan": "https://commons.wikimedia.org/wiki/File%3APlan_Petrograd_Suvorin_1916.jpg",
        "street": "https://ru.wikipedia.org/wiki/%D0%9C%D0%B0%D0%BB%D0%B0%D1%8F_%D0%A1%D0%B0%D0%B4%D0%BE%D0%B2%D0%B0%D1%8F_%D1%83%D0%BB%D0%B8%D1%86%D0%B0_%28%D0%A1%D0%B0%D0%BD%D0%BA%D1%82-%D0%9F%D0%B5%D1%82%D0%B5%D1%80%D0%B1%D1%83%D1%80%D0%B3%29",
    }
)
TITLES.update(
    {
        "FExtBTheatre": "Александринский театр",
        "FExtBLibrary": "Императорская Публичная библиотека",
        "FExtBAnichkov": "Аничков дворец",
        "FExtBCabinet": "Кабинет Его Императорского Величества",
        "FExtBEliseev": "Магазин товарищества братьев Елисеевых",
        "FExtBShuvalov": "Дворец И. И. Шувалова",
        "FExtBPiccadilly": "Кинематограф «Пикадилли»",
        "FExtBBeloselsky": "Дворец Белосельских-Белозерских",
        "FExtCSheremetev": "Шереметевский дворец",
        "FExtCShuvalov": "Дворец Нарышкиных-Шуваловых",
        "FExtCPashkov": "Дом Пашковых",
        "FExtCGolitsyn": "Дом Голицына",
    }
)
SOURCES["manezh"] = (
    "https://sankt_peterburg.academic.ru/1356/%D0%9C%D0%B8%D1%85%D0%B0%D0%B9%D0%BB%D0%BE%D0%B2%D1%81%D0%BA%D0%B8%D0%B9_%D0%BC%D0%B0%D0%BD%D0%B5%D0%B6"
)
TITLES["FExtBManezh"] = "Михайловский манеж"
SOURCES.update(
    {
        "post": "https://www.academia.edu/82689092/%D0%9D%D0%B8%D0%BA%D0%BE%D0%BB%D0%B0%D0%B5%D0%B2%D0%B0_%D0%A2_%D0%98_%D0%90%D1%80%D1%85%D0%B8%D1%82%D0%B5%D0%BA%D1%82%D1%83%D1%80%D0%BD%D0%B0%D1%8F_%D0%BF%D0%B0%D0%BB%D0%B8%D1%82%D1%80%D0%B0_%D0%BF%D0%BE%D1%87%D1%82%D0%BE%D0%B2%D0%BE%D0%B3%D0%BE_%D0%9F%D0%B5%D1%82%D0%B5%D1%80%D0%B1%D1%83%D1%80%D0%B3%D0%B0_Terra_artis_%D0%98%D1%81%D0%BA%D1%83%D1%81%D1%81%D1%82%D0%B2%D0%BE_%D0%B8_%D0%B4%D0%B8%D0%B7%D0%B0%D0%B9%D0%BD_2021_4_%D0%A1_6_18",
        "control": "https://info.wikireading.ru/41269",
        "adm12": "https://walkspb.ru/istoriya-peterburga/zd/admiralteyskaya12-14",
        "adm8": "https://walkspb.ru/istoriya-peterburga/zd/admiralteyskaya8",
        "kry": "https://sites.google.com/prod/view/spb1703/%D1%83%D0%BB%D0%B8%D1%86%D1%8B/%D1%81%D0%B0%D0%B4%D0%BE%D0%B2%D0%B0%D1%8F-%D1%83%D0%BB/%D0%B4%D0%BE%D0%BC-%D0%BA%D1%80%D1%8B%D0%BB%D0%BE%D0%B2%D0%B0",
        "per": "https://pastvu.com/p/813024",
        "estate": "https://saintcapybaras.com/Home/GetStateExamination/9460?page=82#page=104",
        "med": "https://www.medicina-peterburg.ru/meditsinskie-organizatsii-i-uchrezhdeniya/397-gorodskaya-bolnitsa-28-maksimilianovskaya-spb",
        "stable": "https://remfasad.com/objects/29",
        "wings": "https://base.garant.ru/22942175/53f89421bbdaf741eb2d1ecc4ddb4c33/",
    }
)
TITLES.update(
    {
        "FExtBLandBank": "Дворянский земельный банк",
        "FExtBDuke": "Мало-Михайловский дворец",
        "FExtBPerin": "Перинные ряды",
        "FExtBClinic": "Максимилиановская лечебница",
        "FExtBControl": "Государственный контроль",
    }
)
STAGES = "ABC"
BATCHES = ("A", "BC", "Z", "L", "T", "P", "V", "W", "S", "X")


def read_lots():
    used = {c["ref"] for c in LOTS.values()} | {ref for _, ref, *_ in HOUSES}
    result = {}
    for line in (HERE / "continuous.tsv").read_text(encoding="utf8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, ref, floors, style, bay, rise, citation = line.split()
        assert key.startswith("FExt") and key[4] in STAGES and key not in result and ref not in used
        assert citation in SOURCES and source()[ref]["properties"]["kind"] == "building"
        result[key] = dict(
            ref=ref,
            levels=tuple(map(float, floors.split(","))),
            style=style,
            spacing=float(bay),
            rise=float(rise),
            source=SOURCES[citation],
        )
        used.add(ref)
    return result


SOURCES.update({"lopatin":"https://lsr-pm.ru/upload/iblock/9de/fx39c7xbq3j2t3jdrps5pucvqx3k4n01.pdf#page=5","stepanov":"https://petersburg24.ru/place/dohodnyj-dom-stepanova","institute":"https://base.garant.ru/408225999/53f89421bbdaf741eb2d1ecc4ddb4c33/","starov":"https://photoprogulki.narod.ru/spb_fontanka8a.htm","opposite":"https://www.photoprogulki.narod.ru/spb_fontanka7.htm"})
TITLES.update({"FExtCLopatin":"Дом Лопатина","FExtCStarov":"Дом Старова","FExtCInstitute":"Екатерининский институт","FExtCStepanov":"Доходный дом Степанова"})
ADDITIONS = read_lots()


@lru_cache(None)
def rings(key):
    result = []
    for i, loop in enumerate(outline(ADDITIONS[key]["ref"])):
        run = straight(loop)
        if key == "FExtBEliseev" and not i:
            run = [p for p in loop if p in run or p == loop[8]]
        result.append(run if (signed(run) > 0) == (i == 0) else run[::-1])
    return result


def midway(a, b, t=0.5):
    return tuple(i + (j - i) * t for i, j in zip(a, b))


# Positions on the two opposite walls. The axes of the vaults are estimates.
COURT_GATES = {
    "FExtCStarov": ((3, .39, 1, 14, .44),),
    "FExtCF30": ((6, .70, 1, 3, .54),),
    "FExtBCabinet": ((0, 0.65073, 1, 5, 0.25),),
    "FExtBBeloselsky": ((6, 0.58507, 1, 1, 0.5), (5, 0.68765, 2, 0, 0.75)),
    "FExtCShuvalov": ((4, 0.54447, 1, 2, 0.5),),
}
GATES = {
    "FExtCLopatin": ((9, .62, 2, .60),),
    "FExtA17": ((0, 0.5, 2, 0.5),),
    "FExtA20": ((0, 0.5, 2, 0.5),),
    "FExtA01a": ((6, 0.77538, 8, 0.453), (6, 0.35188, 1, 0.115)),
}


@lru_cache(None)
def gates(key):
    edges0 = list(edges(rings(key)[0]))
    result = []
    from infill_plan import find_passages, gate_axis

    if key[4] != "A":
        for way in find_passages(rings(key)):
            line = gate_axis(way)
            result.append((line[0], line[-1]))
    for a, t, j, b, u in COURT_GATES.get(key, ()):
        p, q = midway(*edges0[a], t), midway(*list(edges(rings(key)[j]))[b], u)
        assert mouth(p, q, rings(key)) and mouth(q, p, rings(key)), key
        result.append((p, q))
    for a, t, b, u in GATES.get(key, ()):
        p, q = midway(*edges0[a], t), midway(*edges0[b], u)
        assert mouth(p, q, rings(key)) and mouth(q, p, rings(key)), key
        result.append((p, q))
    return result


def roads(stage):
    if stage == "A":
        return [
            ("Чернышёв переулок", axis(-124457098, 754027647, 4457512), 8),
            ("Аничков переулок", axis(1279476415, 4455986, 1164660131), 6),
            ("Галерная улица", axis(357241747, 357241748), 8),
            ("Банковский переулок", axis(166121961), 7),
        ]
    if stage == "B":
        square = "Александринская площадь"
        return [
            (
                "Невский проспект",
                [
                    (1278, -337),
                    (1441, -377.5),
                    (1603, -417),
                    (1701, -441),
                    (1739, -450.5),
                    (1772, -459),
                    (1858, -480.5),
                ],
                21,
            ),
            ("Садовая улица", axis(1249001373, 1086013691), 9),
            (square, axis(121643160), 8),
            (square, axis(131597080), 9),
            (square, axis(312391381, 31397287, 819100775, 288750468), 9),
            (square, [axis(121643160)[-1], axis(312391381)[-2]], 7),
            (square, [axis(131597080)[-1], axis(312391381)[0]], 8),
            ("Театральная улица", axis(4461342), 11),
        ]
    if stage == "C":
        emb = "Набережная Фонтанки"
        return [
            (
                emb,
                axis(490726490, 490726491, 551070581)
                + axis(1084498024)
                + axis(1123461488, 362129344, 31376271)
                + [(1620, 203)],
                9,
            ),
            (emb, axis(460000669, 31367323, 519228620, 519231683), 9),
            ("Симеоновский мост", axis(-375582789, -375582775, -11980122), 10),
            ("Симеоновская улица",axis(31366747)[10:][::-1],9),
            ("Симеоновская площадь", [(1640, 47), (1661, 55), (1691, 79)], 7),
        ]
    raise KeyError(stage)


def gallery():
    a, b, c, d = rings("FExtA18")[0]
    return (midway(a, d), midway(b, c))


def arcade():
    # Keep Galernaya open under Rossi's link. End wall planes come from the surveyed returns.
    return ((-593.0, -186.5), (-584.5, -198.3))


def registry():
    records = []
    for key, cfg in ADDITIONS.items():
        feature = source()[cfg["ref"]]
        records.append(
            dict(
                type="Feature",
                id=key,
                geometry=feature["geometry"],
                properties=dict(
                    **cfg,
                    stage=key[4],
                    title=TITLES.get(key, feature["properties"]["address"]),
                    gates_en_m=gates(key),
                    status="1917 existence reviewed, dimensions provisional",
                    outline_source="OSM / Completion_A",
                    height_type="model metres"
                ),
            )
        )
    return dict(
        type="FeatureCollection", attribution="OpenStreetMap contributors • ODbL 1.0", features=records
    )


if __name__ == "__main__":
    dest = HERE.parents[2] / "Docs/Historical/Continuous.geojson"
    dest.write_text(json.dumps(registry(), ensure_ascii=False, indent=1) + "\n")

# Survey nodes kept in their original order for the bridge side indices.
from geography import local


def surveyed(ref):
    return list(map(local, source()[ref]["geometry"]["coordinates"][0][:-1]))


DECKS = {
    "B": ("r5537267", (5, 10), (0, 15), "Аничков мост", "anichkov"),
    "C": ("r5589456", (0, 13), (6, 7), "Симеоновский мост", "simeon"),
}
GARDENS = {"r8280619": "Екатерининский сквер", "r1770781": "Сад Аничкова дворца"}
MONUMENT = (1379, -441)


def shore(stage):
    f = surveyed("r1201709")
    if stage == "B":
        # The west bank shares nodes with the existing infill pads.
        return (
            [f[243:259] + [(1880, -665), (1880, -68)]],
            [f[161:176] + f[243:259]],
            [f[161:163], f[167:177], f[243:251], f[255:259]],
        )
    if stage == "C":
        return ([[(1880,-470),(1960,-470),(1960,130),(1820,130),(1820,-68),(1880,-68)]], [], [])
    return [], [], []


# Approximate winter paths in the two surveyed enclosures.
PATHS = {
    "r8280619": [
        ([(1392, -388), (1358, -526)], 7),
        ([(1349, -434), (1409, -449)], 5),
        ([(1380, -385), (1362, -450), (1348, -518)], 3.6),
        ([(1408, -392), (1392, -457), (1375, -526)], 3.6),
    ],
    "r1770781": [
        ([(1482, -411), (1443, -573)], 4.5),
        ([(1430, -494), (1516, -514)], 4),
        ([(1510, -425), (1482, -561)], 3.8),
    ],
}
