"""Selected blocks between accepted sectors, in the shared local east/north frame."""

from functools import lru_cache
from math import dist
from pathlib import Path
import json

from north_plan import HOUSES, source, outline, signed, axis, strip
from geography import local
from plan_geometry import inside, edges, cross

HERE = Path(__file__).resolve().parent
LABELS = {
    "FKon08D": "Церковь Святой Марии",
    "FGuards": "Торговый дом Гвардейского экономического общества",
    "FChoir": "Придворная певческая капелла",
    "FPost09": "Главный почтамт",
    "FMoika12": "Дом Волконских",
    "FMil27": "Дворец великого князя Владимира Александровича",
}
SOURCES = {
    "FKon08D": "https://dvorspb.ru/sights/architecture/worship-places/church-saint-mary/",
    "FGuards": "https://walkspb.ru/istoriya-peterburga/zd/dlt",
    "FChoir": "https://walkspb.ru/istoriya-peterburga/zd/moyka20",
    "FPost09": "https://peterburg.ru/sights/glavnyy-pochtamt",
    "FMoika12": "https://walkspb.ru/istoriya-peterburga/zd/moyka12",
    "FMil27": "https://xn--c1acndtdamdoc1ib.xn--p1ai/kuda-shodit/mesta/dvorets-velikogo-knyazya-vladimira-aleksandrovicha/",
}
# Heights in metres are model parameters, not documentary measurements.
LEVELS = {
    "order": (4.45, 4.65, 3.85, 3.76, 3.56),
    "arched": (4.55, 4.24, 3.96, 3.77, 3.65, 3.44),
    "hotel": (4.66, 4.25, 4.02, 3.81, 3.61, 3.53),
    "plain": (4.08, 3.91, 3.76, 3.55, 3.49),
    "palace": (4.58, 5.35, 4.25, 3.85),
    "gables": (4.25, 4.36, 3.92, 3.78, 3.68),
    "store": (5.66, 5.34, 4.84, 4.47, 4.05),
}


def profiles():
    rows = {}
    seen = {ref for _, ref, *_ in HOUSES}
    files = ("infill.tsv", "quarters.tsv")
    for line in (line for name in files for line in (HERE / name).read_text(encoding="utf8").splitlines()):
        if line.startswith("#") or not line.strip():
            continue
        key, ref, district, floors, style, spacing, rise = line.split()
        assert key not in rows and ref not in seen and key.startswith("F"), key
        p = source()[ref]["properties"]
        assert p["kind"] == "building" and p["central"] and not p["edge"] and p["coverage"] == 0
        assert p["address"] and not p["notes"], ref
        heights = LEVELS[style][: int(floors)]
        assert len(heights) == int(floors), key
        rows[key] = dict(
            ref=ref,
            district=district,
            levels=heights,
            style=style,
            spacing=float(spacing),
            rise=float(rise),
        )
        seen.add(ref)
    return rows


LOTS = profiles()


def project(p, a, b):
    length = dist(a, b)
    along = sum((x - y) * (z - y) for x, y, z in zip(p, a, b)) / length
    return along, abs(cross(a, b, p)) / length


def straight(ring):
    # Remove intermediate survey vertices only along straight stretches of masonry.
    r = list(ring)
    i = 0
    while i < len(r) and len(r) > 3:
        a, b = r[i - 1], r[(i + 1) % len(r)]
        if dist(a, b) > 0.05:
            along, offset = project(r[i], a, b)
            if 0 < along < dist(a, b) and offset < 0.045:
                del r[i]
                i = max(0, i - 1)
                continue
        i += 1
    return r


@lru_cache(None)
def junctions():
    seen, shared = set(), set()
    for lot in LOTS.values():
        points = {p for ring in outline(lot["ref"]) for p in ring}
        shared.update(seen & points)
        seen.update(points)
    return shared


@lru_cache(None)
def walls(key):
    rings = outline(LOTS[key]["ref"])
    result = []
    for i, loop in enumerate(rings):
        ring = loop if (signed(loop) > 0) == (i == 0) else loop[::-1]
        # Retain shared survey vertices on both sides of new party walls.
        run = straight(ring)
        if key.startswith("FBlock"):
            run = [p for p in ring if p in run or p in junctions()]
        if key == "FSad14" and i == 0:
            # Keep the shared cadastral corner with No. 12 on the party wall.
            common = set(loop).intersection(walls("FSad12")[0])
            run = [p for p in ring if p in run or p in common]
        result.append(run)
    return result


def gate_axis(way):
    line = axis(way)
    # Centre the courtyard ends within the two corner piers, by less than 0.7 m.
    if way in (690924015, 690924016):
        a, b = walls("FMoika12")[1][:2]
        t = 2.08 / dist(a, b)
        if way == 690924015:
            t = 1 - t
        line[0] = tuple(x + (y - x) * t for x, y in zip(a, b))
    return line


def mouth(p, q, rings):
    for j, r in enumerate(rings):
        for i, (a, b) in enumerate(edges(r)):
            length = dist(a, b)
            x, offset = project(p, a, b)
            if offset > 0.06 or min(x, length - x) < 2.03:
                continue
            # The tunnel needs enough width through the entire depth of the wall.
            if project(q, a, b)[1] < 0.95 * dist(p, q):
                continue
            return j, i, x


@lru_cache(None)
def passage_ways():
    return [
        (int(k[1:]), gate_axis(int(k[1:])))
        for k, f in source().items()
        if f["properties"]["kind"] == "passage" and f["properties"]["central"]
    ]


@lru_cache(None)
def tunnels(key):
    return find_passages(walls(key))


def find_passages(rings):
    xs, ys = zip(*rings[0])
    bounds = min(xs) - 0.1, max(xs) + 0.1, min(ys) - 0.1, max(ys) + 0.1
    result = {}
    openings = []
    for way, line in passage_ways():
        x, y = line[0]
        if not (bounds[0] < x < bounds[1] and bounds[2] < y < bounds[3]):
            continue
        a, b = line[0], line[-1]
        if not 3.8 < dist(a, b) < 40 or any(project(p, a, b)[1] > 0.22 for p in line[1:-1]):
            continue
        pair = mouth(a, b, rings), mouth(b, a, rings)
        if not all(pair) or any(m[:2] == o[:2] and abs(m[2] - o[2]) < 4.2 for m in pair for o in openings):
            continue
        if not all(
            sum(inside(tuple(u + (v - u) * t for u, v in zip(a, b)), r) for r in rings) == 1
            for t in (0.1, 0.25, 0.5, 0.75, 0.9)
        ):
            continue
        result[way] = pair
        openings.extend(pair)
    return result


def apron():
    # The accepted sheets leave a wedge open by Volynsky Lane. Stitch on the land side.
    bank = source()["r1201708"]["geometry"]["coordinates"][0]
    return [(434.5, 15), (500, 15), (500, 212), (404, 212)] + [local(bank[i]) for i in range(324, 331)]


@lru_cache(None)
def palace_seam():
    """Shared surveyed bank, missing river surface and western road extension (EN metres)."""
    from north_plan import geography, road_axes, point
    from palace_data import survey

    coast = source()["r2599821"]["geometry"]["coordinates"][0]
    bank = [local(p) for p in coast[1528:1539]]
    land, _, parapets = geography()
    assert bank[:2] == land[1][0][-2:] and bank[0] == parapets[-1][-1]
    assert dist(bank[-1], point(*survey()["Neva"][-1])) < .001
    # Underlap the three existing sheets of water. Do not extend the land over the river.
    water = bank[1:] + [(342, 811), (441, 792)]
    road, width = next((p, w) for name, p, w in road_axes() if name == "Дворцовая набережная")
    a, b = road[:2]
    start = tuple(x + 24 * (x - y) / dist(a, b) for x, y in zip(a, b))
    return bank, water, (start, a, width)


def edge_support():
    # Extend beneath the old cut edges, without overlaying navigable water.
    return {
        "FPadMarine": [
            (-723, -452),
            (-709, -626),
            (-616, -706),
            (-477, -718),
            (-409, -711),
            (-401, -658),
            (-578, -620),
            (-682, -452),
        ],
        "FPadCanal": [(548, -514), (555, -630), (597, -616), (653, -584), (682, -566), (688, -537)],
        "FPadSad": [(1273, -337), (1390, -362), (1468, -315), (1498, -60), (1480, -38), (1332, -48)],
        # Retain the accepted pivot. Extend the old 10x7 m apron to the actual bank.
        "FPadMil": [(436, 698), (446, 698), (446, 705), (439.2, 725.5),
                    *palace_seam()[0][1:], (425.2, 717.95)],
        "FPadQuay": [(469, 9), (494, 9), (494, 21), (469, 21)],
    }


def streets():
    def inset(line, delta):
        return strip(line, 0, delta)[: len(line)]

    # Keep one centreline for both halves of Bolshaya Konyushennaya.
    return [
        ("Большая Конюшенная улица", [(561, -108), (619, 126), (684, 390), (692, 426)], 13),
        ("Волынский переулок", axis(72515657), 8),
        ("Садовая улица", [(1278, -330), (1325, -130), (1334, -80), (1345, 6)], 10),
        ("Конюшенный переулок", axis(608580349, 31396222, 172299698), 8),
        ("Набережная Мойки", inset(axis(746648368, 1006485319, 121643159, 337186713, 337186712)[5:], 1), 7),
        (
            "Набережная Мойки",
            [
                (
                    x + (1.15 if 421 < x < 465 else 1.35 if x < 418 else 0),
                    y + (0.42 if 490 < x < 585 else 0),
                )
                for x, y in axis(172299705, 31395914, 1463792010)
            ],
            6,
        ),
        ("Набережная Мойки", inset(axis(31395712, 1463792002, 1463792001), -1.6), 6),
    ]


def quarter_ground():
    # Clipped OSM outer coastlines, relations 3298110, 3298216 and 3298123.
    return json.loads((HERE / "quarter_ground.json").read_text())


def quarter_roads():
    result = []
    for line in (HERE / "quarter_roads.tsv").read_text(encoding="utf8").splitlines():
        ref, width, title = line.split("\t")
        road = source()[ref]["properties"]
        assert road["kind"] == "street" and not road["bridge"] and not road["tunnel"]
        path = axis(int(ref[1:]))
        # Clip edge ways to the supported part of the survey, including the road shoulders.
        for dim, low in ((0, -738), (1, -923)):
            for idx, neighbour in ((0, 1), (-1, -2)):
                while len(path) >= 2 and path[idx][dim] < low:
                    a, b = path[idx], path[neighbour]
                    if b[dim] <= low:
                        path.pop(idx)
                    else:
                        t = (low - a[dim]) / (b[dim] - a[dim])
                        path[idx] = tuple(low if i == dim else x + t * (y - x)
                                          for i, (x, y) in enumerate(zip(a, b)))
        assert len(path) > 1 and all(x >= -738 and y >= -923 for x, y in path), ref
        result.append((title, path, int(width)))
    return result


def registry():
    records = []
    for key, cfg in LOTS.items():
        ref = cfg["ref"]
        p = source()[ref]["properties"]
        tags = dict(
            id=key,
            **cfg,
            address=p["address"],
            title=LABELS.get(key),
            ue_cm=p["ue_cm"],
            modern_levels=p["modern_levels"],
            hint=p["start_date_hint"],
            courtyards=len(walls(key)) - 1,
            passages=["w" + str(k) for k in tunnels(key)],
            status="survey outline, provisional massing and elevation, 1917 yard use unverified",
            sources=[
                "https://www.openstreetmap.org/" + ("way/" if ref[0] == "w" else "relation/") + ref[1:],
                "https://commons.wikimedia.org/wiki/File:Plan_Petrograd_Suvorin_1917.jpg",
            ]
            + ([SOURCES[key]] if key in SOURCES else [])
        )
        records.append(dict(type="Feature", id=key, properties=tags, geometry=source()[ref]["geometry"]))
    return dict(
        type="FeatureCollection", attribution="© OpenStreetMap contributors · ODbL 1.0", features=records
    )


if __name__ == "__main__":
    features = registry()
    dest = HERE.parents[2] / "Docs/Historical/Infill_register.geojson"
    dest.write_text(json.dumps(features, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(
        len(LOTS),
        "buildings",
        sum(len(walls(k)) - 1 for k in LOTS),
        "yards",
        sum(len(tunnels(k)) for k in LOTS),
        "passages",
        len(streets() + quarter_roads()),
        "street lines",
    )
