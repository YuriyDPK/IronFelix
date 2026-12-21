"""Print the whole world from the HUD vector primitives, with a separate planning overlay."""

import json
from pathlib import Path
import sys
from xml.sax.saxutils import escape

from geography import ORIGIN, local
from expansion.coverage_grid import DX, DY
import vasilyevsky_plan as v
import peterside_plan as side
import taurida_plan as taurida

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "Interface"))
import atlas

OUT = HERE.parents[2] / "Docs/Historical"
# Editorial envelopes in survey EN. These are not shipping bounds or a navigation mask.
BOUNDARY = [
    (-2250, 1040),
    (-1700, 1325),
    (-1060, 1165),
    (-570, 1070),
    (-558, 2425),
    (1270, 2425),
    (1560, 1870),
    (1550, 1440),
    (2160, 1550),
    (2910, 1510),
    (3475, 1710),
    (4200, 2220),
    (4460, 2200),
    (4800, 1900),
    (4940, 1630),
    (4940, 690),
    (4210, 560),
    (3190, -515),
    (3110, -1010),
    (1880, -1010),
    (1100, -985),
    (-765, -985),
    (-925, -645),
    (-1330, -635),
    (-1595, -203),
    (-2250, 1040),
]
GAPS = [
    (
        "01",
        "Знаменская — Кирочная",
        [(2500, -334), (2810, -350), (3040, -422), (3160, 610), (2540, 611)],
    ),
    ("02", "Суворовский проспект", [(3210, -312), (4010, 536), (3200, 594)]),
    ("03", "Южнее Невского", [(2100, -666), (2650, -832), (2640, -943), (2070, -888)]),
    (
        "04",
        "За Галерной улицей",
        [(-1115, -533), (-740, -320), (-764, -437), (-905, -565)],
    ),
    (
        "05",
        "Дворы у Литейного",
        [(2120, -201), (2346, -213), (2332, -363), (2160, -329)],
    ),
]
STUBS = [
    ("1", "Средний проспект", (-1945, 613), (-100, -60)),
    ("2", "Каменноостровский проспект", (352, 2373), (-33, 112)),
    ("3", "Литейный проспект", (2053, 1407), (9, 132)),
    ("4", "Знаменская улица", (2677, -342), (0, 155)),
    ("5", "Суворовский проспект", (4135, 791), (-112, -94)),
    ("6", "Садовая улица", (613, -923), (-51, -98)),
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
SCALE = 0.30


def xy(pt):
    e, n = pt
    return (775 + e * SCALE, 995 - n * SCALE)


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

    add("proposed_boundary", "Проект границы", BOUNDARY, "Polygon")
    for number, name, ring in GAPS:
        add("gap", name, ring, "Polygon", number=number)
    for number, name, pt, _ in STUBS:
        add("road_end", name, pt, "Point", number=number)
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
    if atlas.latest != "V":
        raise ValueError("Use NEV_ADDITION=V")
    s = []
    put = s.append
    put(f"""<svg xmlns="http://www.w3.org/2000/svg" width="2380" height="1740" viewBox="0 0 2380 1740" lang="ru">
    <title>Петроград. Территория IronFelix после этапа 5</title>
    <desc>Декабрь 1917 года. Проектная граница, построенные кварталы, пробелы, обрывы улиц и исторические допущения.</desc>
    <defs>
      <pattern id="gaps" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(32)">
       <rect width="12" height="12" fill="#f3d9a1" opacity=".8"/><path d="M1 0V12" stroke="#cf9142" stroke-width="2.5"/>
      </pattern>
      <clipPath id="bounds"><polygon points="{path(BOUNDARY)}"/></clipPath>
    </defs>
    <rect width="2380" height="1740" fill="{PAPER}"/>
    <g font-family="Arial, Helvetica, sans-serif">""")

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
    label(2308, 62, "ЭТАП  05     /     ВАСИЛЬЕВСКИЙ ОСТРОВ", 21, TEAL, "end", True)
    label(2308, 117, "Рабочий план застройки и границ", 30, INK, "end")
    line(70, 156, 2310, 156, INK, 2)
    put('<rect x="70" y="185" width="2240" height="1160" fill="#ecebe4"/>')
    put(
        '<g clip-path="url(#bounds)"><rect x="70" y="185" width="2240" height="1160" fill="#fbf8ee"/>'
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
    assert len(points) == 184 and len(roads) == 1520
    put("</g>")
    put(
        f'<polygon points="{path(BOUNDARY)}" fill="none" stroke="{TEAL}" stroke-width="3.6" stroke-dasharray="14 8"/>'
    )
    for num, name, ring in GAPS:
        put(
            f'<polygon points="{path(ring)}" fill="url(#gaps)" stroke="{OCHRE}" stroke-width="1.8"><title>{escape(name)}</title></polygon>'
        )
        dot(*xy(tuple(sum(a) / len(a) for a in zip(*ring))), num, OCHRE, 19)
    for num, name, q, (e, n) in STUBS:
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
        (-507, 616, "Стрелка"),
        (420, 2157, "Петроградская сторона"),
        (154, 1416, "Крепость"),
        (-38, 137, "Адмиралтейство"),
        (-225, -742, "Исаакиевская площадь"),
        (1012, 212, "Михайловский дворец"),
        (1160, -663, "Садовая"),
        (1470, -315, "Невский проспект"),
        (2000, 916, "Литейный"),
        (3493, 932, "Таврический сад"),
        (4450, 1524, "Смольный"),
        (2713, -541, "Знаменская площадь"),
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
    label(147, 553, "Предлагаемая граница", 19)
    for i in range(2):
        put(
            f'<rect x="{100 + 75 * i}" y="1281" width="75" height="9" stroke="{INK}" fill="{INK if not i else PAPER}"/>'
        )
    label(100, 1316, "0", 17)
    label(250, 1316, "500 м", 17, anchor="end")
    label(
        2277,
        1300,
        "Контур для обсуждения. Игровые ограничения не менялись.",
        18,
        INK,
        "end",
    )
    line(70, 1372, 2310, 1372, INK, 2)
    for x, title, col in [
        (74, "ПРОБЕЛЫ ЗАСТРОЙКИ", OCHRE),
        (816, "КОНЦЫ УЛИЦ", RED),
        (1556, "ТРЕБУЕТ СВЕРКИ", BLUE),
    ]:
        label(x, 1421, title, 22, col, bold=True)
    for i, (num, name, _) in enumerate(GAPS):
        y = 1464 + i * 31
        label(74, y, num, 19, OCHRE, bold=True)
        label(121, y, name, 21)
    for i, (num, name, *_) in enumerate(STUBS):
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
        "План составлен по общей геометрии обеих карт игры. Штриховка показывает зоны для исследования.",
        19,
    )
    label(2308, 1700, "© OpenStreetMap contributors · ODbL 1.0", 19, TEAL, "end")
    put("</g></svg>")
    (OUT / "Petrograd_plan.svg").write_text("\n".join(s) + "\n")


if __name__ == "__main__":
    draw()
    geojson()
