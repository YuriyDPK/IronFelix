"""Print the whole world from the HUD vector primitives, with a separate planning overlay."""

import json
from pathlib import Path
import sys
from xml.sax.saxutils import escape

from geography import ORIGIN, local
from expansion.coverage_grid import DX, DY
import vasilyevsky_plan as v
import density_plan as w
import southwest_plan as sw
import peterside_plan as side
import taurida_plan as taurida

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "Interface"))
import atlas

OUT = HERE.parents[2] / "Docs/Historical"
# Index of work packages. No polygon here is a limit on the playable area.
DIRECTIONS = [
    ("Линии острова", (-2024, 566), (-2180, 479)),
    ("К северу от Дивенской", (308, 2468), (238, 2628)),
    ("К Выборгской стороне", (2053, 1407), (2061, 1640)),
    ("Продолжение Садовой", (-1542, -2212), (-1700, -2290)),
    ("К Александро-Невской лавре", (3186, -887), (3420, -1035)),
]
AREAS = [
    (
        "01",
        "Знаменская — Кирочная",
        [
            (2405, -155),
            (2680, -340),
            (2880, -435),
            (3265, 282),
            (3289, 718),
            (2417, 745),
        ],
    ),
    (
        "02",
        "Суворовский проспект",
        [
            (2910, -407),
            (3012, -750),
            (3450, -465),
            (3995, 437),
            (4135, 791),
            (3290, 707),
            (3266, 281),
        ],
    ),
    (
        "03",
        "Южнее Невского",
        [(1982, -636), (2670, -805), (2640, -989), (2308, -1003), (1983, -925)],
    ),
    (
        "04",
        "За Галерной улицей",
        [(-1167, -539), (-740, -320), (-663, -561), (-914, -781), (-1111, -673)],
    ),
    (
        "05",
        "Дворы у Литейного",
        [(2090, -206), (2366, -194), (2351, -351), (2150, -305)],
    ),
]
JOINS = [
    ("1", "Средний проспект", (-1945, 613), (-100, -60)),
    ("2", "Каменноостровский проспект", (352, 2373), (-33, 112)),
    ("3", "Литейный проспект", (2053, 1407), (9, 132)),
    ("4", "Знаменская улица", (2677, -342), (-91, 150)),
    ("5", "Суворовский проспект", (4135, 791), (-112, -94)),
    ("6", "Садовая улица", (613, -923), (-80, -118)),
    ("7", "Невский проспект", (3026, -770), (117, -56)),
]
REVIEW = [
    ("А", "Андреевский рынок · состав корпусов", v.centre("Market")),
    ("Б", "Биржевой мост · положения устоев", (-416, 1001)),
    ("В", "Троицкая площадь · ряды и часовня", (900, 1757)),
    ("Г", "Николаевский вокзал · проём", (2783, -795)),
    ("Д", "Таврический сектор · контур r1402933", (3060, 962)),
    ("Е", "Николаевский мост · опора и часовня", (-1319, -160)),
]
INK = "#14363e"
RED = "#b54930"
BLUE = "#166087"
OCHRE = "#915708"
TEAL = "#006c68"
PAPER = "#f8f6ef"
SCALE = 0.218


def xy(pt):
    e, n = pt
    return (900 + e * SCALE, 804 - n * SCALE)


def path(pts):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in map(xy, pts))


def wgs(q):
    lon, lat = ORIGIN
    for _ in range(5):
        e, n = local((lon, lat))
        lon += (q[0] - e) / 55900
        lat += (q[1] - n) / 111400
    return [round(lon, 7), round(lat, 7)]


def geojson():
    rows = []

    def add(kind, label, points, geom, **more):
        if geom == "Point":
            coords = wgs(points)
        elif geom == "LineString":
            coords = list(map(wgs, points))
        elif geom == "Polygon":
            ring = list(points)
            if ring[-1] != ring[0]:
                ring.append(ring[0])
            if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(ring, ring[1:])) < 0:
                ring.reverse()
            coords = [list(map(wgs, ring))]
        rows.append(
            dict(
                type="Feature",
                properties=dict(layer=kind, name=label, **more),
                geometry=dict(type=geom, coordinates=coords),
            )
        )

    if atlas.latest == "X":
        import industrial_plan as extension
        for sector,data in extension.SHEETS.items():
            for k,cfg in data["lots"].items():
                outer,*holes=extension.rings(k)
                add("building_X", k, outer, "Polygon", sector=sector.upper(), ref=cfg["ref"],
                    title=extension.TITLES.get(k), survey_date=cfg.get("survey_date"),
                    historical_review=True, footprint="estimate" if cfg["ref"].startswith("estimate_") else "survey")
                for ring in holes:
                    rows[-1]["geometry"]["coordinates"].append([wgs(pt) for pt in ring+[ring[0]]])
                for ref,axis in extension.passages(k):add("passage_X",k,axis,"LineString",ref=ref)
            for name,line,width in data["roads"]:add("street_X",name,line,"LineString",width_m=width)
            for line in data["rails"]:add("rail_X","Подъездной путь",line,"LineString")
            for ring in data["water"]:add("water_X",sector,ring,"Polygon")
        for title,a,b,width,form in extension.BRIDGES.values():
            add("bridge_X",title,[a,b],"LineString",width_m=width,structure=form)
        for title,pt in extension.PLACES:add("place_X",title,pt,"Point")
        for part in extension.piers():add("pier_X","Нарвские ворота",part,"Polygon")
    for title, a, b in ([] if atlas.latest=="X" else DIRECTIONS):
        add("possible_extension", title, [a, b], "LineString")
    for suffix, plan in (("W", w), ("S", sw)):
        for title, line, width in plan.ROADS:
            add(f"street_{suffix}", title, line, "LineString", width_m=width)
        for k, item in plan.LOTS.items():
            loops = plan.rings(k)
            add(
                f"building_{suffix}",
                k,
                loops[0],
                "Polygon",
                zone=item["zone"],
                ref=item["ref"],
                survey_date=item.get("survey_date"),
                historical_review=True,
            )
            for hole in loops[1:]:
                rows[-1]["geometry"]["coordinates"].append(
                    [wgs(q) for q in hole + [hole[0]]]
                )
            for ref, line in plan.passages(k):
                add(f"passage_{suffix}", k, line, "LineString", ref=ref)
    for title, a, b, width, kind in sw.BRIDGES.values():
        add("bridge_S", title, [a, b], "LineString", width_m=width, structure=kind)
    for number, name, ring in AREAS:
        add("infill", name, ring, "Polygon", number=number)
    for number, name, pt, _ in JOINS:
        add("connection", name, pt, "Point", number=number)
    for number, name, pt in REVIEW:
        add("review", name, pt, "Point", number=number)
    for plan, reason in [
        (v, "нет датировки в паспорте"),
        (taurida, "приближённый контур"),
        (side, "расчётный объём"),
    ]:
        for k, r in plan.LOTS.items():
            if (
                (plan is v and not r.get("date"))
                or (plan is taurida and r.get("proxy"))
                or (plan is side and r["ref"].startswith("inferred:"))
            ):
                outer = plan.rings(k)[0]
                centre = tuple(sum(a) / len(a) for a in zip(*outer))
                add("research", k, centre, "Point", reason=reason, ref=r.get("ref", k))
    data = dict(
        type="FeatureCollection",
        attribution="© OpenStreetMap contributors · ODbL 1.0",
        features=rows,
    )
    (OUT / "Petrograd_plan.geojson").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
    )


def draw():
    if atlas.latest != "S":
        raise ValueError("Use NEV_ADDITION=S")
    s = []
    put = s.append
    put(
        f"""<svg xmlns="http://www.w3.org/2000/svg" width="2380" height="1740" viewBox="0 0 2380 1740" lang="ru">
    <title>Петроград. Территория IronFelix после этапа 7</title>
    <desc>Декабрь 1917 года. Уплотнение застройки, соединения улиц, направления роста и исторические допущения.</desc>
    <defs>
      <clipPath id="frame"><rect x="70" y="185" width="2240" height="1160"/></clipPath>
      <marker id="arrow" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
        <path d="M0 0L6 3L0 6Z" fill="{TEAL}"/>
      </marker>
    </defs>
    <rect width="2380" height="1740" fill="{PAPER}"/>
    <g font-family="Arial, Helvetica, sans-serif">"""
    )

    def label(x, y, t, size=21, fill=INK, anchor="start", bold=False, extra=""):
        put(
            f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" font-weight="{700 if bold else 400}" font-size="{size}" fill="{fill}" {extra}>{escape(t)}</text>'
        )

    def line(x, y, u, r, col=INK, width=1):
        put(f'<path d="M{x} {y}L{u} {r}" stroke="{col}" stroke-width="{width}"/>')

    def dot(x, y, t, fill, r=18, diamond=False):
        if diamond:
            put(
                f'<rect x="{x - r * 0.8}" y="{y - r * 0.8}" width="{1.6 * r}" height="{1.6 * r}" transform="rotate(45 {x} {y})" fill="{fill}" stroke="white" stroke-width="2"/>'
            )
        else:
            put(
                f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="white" stroke-width="2"/>'
            )
        label(x, y + 6, t, 18, "white", "middle", True)

    label(
        72,
        59,
        "I R O N F E L I X     /     Г Е О Г Р А Ф И Я   М И Р А",
        20,
        TEAL,
        bold=True,
    )
    label(70, 124, "Петроград", 61, INK, bold=True)
    label(440, 121, "Конец декабря 1917 года", 33)
    label(2308, 62, "ЭТАП  07     /     ЮГО-ЗАПАД", 21, TEAL, "end", True)
    label(2308, 117, "От Сенной площади до Коломны", 30, INK, "end")
    line(70, 156, 2310, 156, INK, 2)
    put('<rect x="70" y="185" width="2240" height="1160" fill="#ecebe4"/>')
    put(
        '<g clip-path="url(#frame)"><rect x="70" y="185" width="2240" height="1160" fill="#fbf8ee"/>'
    )
    palette = [
        "#fbf8ee",
        "#a9cacf",
        "#bfd2aa",
        "#617276",
        "#e3daca",
        "#ffffff",
        "#465456",
        "#b8814d",
        "#984e3e",
    ]

    def collect(ps, i):
        if i == 6:
            return
        coords = []
        for p in ps:
            x, y = atlas.project(p)
            a, b = xy((x + DX, -y - DY))
            coord = f"{a:.1f},{b:.1f}"
            if not coords or coords[-1] != coord:
                coords.append(coord)
        if len(coords) >= 3:
            put(f'<path fill="{palette[i]}" d="M{" ".join(coords)}Z"/>')

    points, roads = atlas.build(collect=collect)
    assert len(points) == 184 + len(w.PLACES) + len(sw.PLACES)
    # Includes the extra Palace Embankment segment and driveable bridges.
    segments = sum(len(line) - 1 for _, line, _ in w.ROADS + sw.ROADS)
    assert len(roads) == 1521 + segments + sum(
        width > 4 for _, _, _, width, _ in sw.BRIDGES.values()
    )
    put("</g>")
    for title, a, b in DIRECTIONS:
        x, y = xy(a)
        u, v = xy(b)
        put(
            f'<path d="M{x} {y}L{u} {v}" stroke="{TEAL}" stroke-width="3.6" stroke-dasharray="8 4" marker-end="url(#arrow)"><title>{escape(title)}</title></path>'
        )
    for num, name, ring in AREAS:
        put(
            f'<polygon points="{path(ring)}" fill="#e69f33" fill-opacity=".09" stroke="{OCHRE}" stroke-width="1.9" stroke-dasharray="5 3"><title>{escape(name)}</title></polygon>'
        )
        dot(*xy(tuple(sum(a) / len(a) for a in zip(*ring))), num, OCHRE, 19)
    for num, name, q, (e, n) in JOINS:
        assert any(
            t == name and abs(x + DX - q[0]) < 1.1 and abs(-y - DY - q[1]) < 1.1
            for t, a, b, c, d in roads
            for x, y in ((a, b), (c, d))
        )
        x, y = xy(q)
        line(x, y, x + e * 0.3, y - n * 0.3, RED, 4)
        put(f'<circle cx="{x}" cy="{y}" r="5" fill="{RED}"/>')
        dot(x + e * 0.3, y - n * 0.3, num, RED, 16)
    for num, name, p in REVIEW:
        dot(*xy(p), num, BLUE, 19, True)

    def tag(e, n, text):
        x, y = xy((e, n))
        w = 12 * len(text) + 26
        put(
            f'<rect x="{x - w / 2}" y="{y - 18}" width="{w}" height="34" rx="4" fill="{INK}" fill-opacity=".92"/>'
        )
        label(x, y + 6, text, 19, "white", "middle", True)

    for args in [
        (-1530, 787, "Васильевский остров"),
        (-507, 525, "Стрелка"),
        (420, 2157, "Петроградская сторона"),
        (154, 1416, "Крепость"),
        (-38, 137, "Адмиралтейство"),
        (-160, -742, "Исаакиевская площадь"),
        (-1410, -1630, "Коломна"),
        (226, -1265, "Сенная площадь"),
        (-852, -1286, "Театральная площадь"),
        (45, -1585, "Юсуповский сад"),
        (1012, 212, "Михайловский дворец"),
        (1160, -663, "Садовая"),
        (1470, -315, "Невский проспект"),
        (2000, 916, "Литейный"),
        (3653, 932, "Таврический сад"),
        (4450, 1524, "Смольный"),
        (2550, -596, "Знаменская площадь"),
    ]:
        tag(*args)
    x, y = xy((605, 930))
    label(
        x,
        y,
        "Н Е В А",
        20,
        "#335b64",
        "middle",
        True,
        'transform="rotate(-28 %.1f %.1f)"' % (x, y),
    )
    label(133, 238, "С", 24, INK, "middle", True)
    put(f'<path d="M133 249L116 311L133 299L150 311Z" fill="{INK}"/>')
    label(100, 356, "УСЛОВНЫЕ ОБОЗНАЧЕНИЯ", 17, TEAL, bold=True)
    for i, (t, col) in enumerate(
        [
            ("Рядовая застройка", palette[3]),
            ("Достопримечательности", palette[8]),
            ("Сады и парки", palette[2]),
            ("Реки и каналы", palette[1]),
            ("Мосты", palette[7]),
        ]
    ):
        y = 390 + 32 * i
        put(f'<rect x="100" y="{y - 17}" width="33" height="17" fill="{col}"/>')
        label(147, y, t, 19)
    put(
        f'<path d="M99 547H135" stroke="{TEAL}" stroke-width="3" stroke-dasharray="10 5"/>'
    )
    label(147, 553, "Возможное продолжение", 19)
    for i in range(2):
        put(
            f'<rect x="{100 + 250 * SCALE * i}" y="1281" width="{250 * SCALE}" height="9" stroke="{INK}" fill="{INK if not i else PAPER}"/>'
        )
    label(100, 1316, "0", 17)
    label(100 + 500 * SCALE, 1316, "500 м", 17, anchor="end")
    label(
        2277,
        1300,
        "Стрелки показывают возможное развитие сети улиц.",
        18,
        INK,
        "end",
    )
    line(70, 1372, 2310, 1372, INK, 2)
    for x, title, col in [
        (74, "ЗОНЫ УПЛОТНЕНИЯ", OCHRE),
        (816, "СОЕДИНЕНИЯ УЛИЦ", RED),
        (1556, "ТРЕБУЕТ СВЕРКИ", BLUE),
    ]:
        label(x, 1421, title, 22, col, bold=True)
    for i, (num, name, _) in enumerate(AREAS):
        y = 1464 + i * 31
        label(74, y, num, 19, OCHRE, bold=True)
        label(121, y, name, 21)
    for i, (num, name, *_) in enumerate(JOINS):
        x, y = 816 + (i // 4) * 343, 1464 + (i % 4) * 37
        label(x, y, num, 19, RED, bold=True)
        label(x + 30, y, name, 18)
    for i, (num, name, _) in enumerate(REVIEW):
        y = 1464 + i * 30
        label(1556, y, num, 19, BLUE, bold=True)
        label(1596, y, name, 20)
    line(70, 1650, 2310, 1650, INK, 1)
    label(
        72,
        1700,
        "Обе игровые карты используют единый атлас. Контуры зон на плане ориентировочные.",
        19,
    )
    label(2308, 1700, "© OpenStreetMap contributors · ODbL 1.0", 19, TEAL, "end")
    put("</g></svg>")
    (OUT / "Petrograd_plan.svg").write_text("\n".join(s) + "\n")


if __name__ == "__main__":
    if atlas.latest=="X":
        from industrial_map import overview
        overview(atlas, OUT)
    else:
        draw()
    geojson()
