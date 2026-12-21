"""North-up overview on the same reference frame as the player's atlas."""

from collections import Counter
import json
from math import dist
from xml.sax.saxutils import escape
from expansion.coverage_grid import DX, DY
import industrial_plan as s
from continuous_install import SAVED


def overview(atlas, out):
    folder = SAVED / "Continuous/X"
    area = json.loads((folder / "surface.json").read_text())["area_m2"]
    ink, accent, stone, paper, sea = (
        "#192f38",
        "#a3472d",
        "#587074",
        "#fcf9f0",
        "#98bec5",
    )
    palette = [
        paper,
        sea,
        "#becba1",
        stone,
        "#e7d8ba",
        "#fffef9",
        stone,
        "#c7814b",
        accent,
    ]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="2090" height="2320" viewBox="0 0 2090 2320" lang="ru">',
        "<title>Петроград. Архитектурная реконструкция на конец декабря 1917 года</title>",
        f'<rect width="2090" height="2320" fill="{paper}"/>',
        f'<g font-family="Helvetica Neue, DejaVu Sans, sans-serif" fill="{ink}">',
    ]
    put = svg.append

    def pos(e, n):
        return 894 + 0.151 * e, 945 - 0.151 * n

    def txt(x, y, title, size=20, color=ink, bold=400, anchor="start"):
        put(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{bold}">{escape(str(title))}</text>'
        )

    def line(x, y, u, v, col=ink, w=1):
        put(f'<path d="M{x} {y}L{u} {v}" stroke="{col}" stroke-width="{w}"/>')

    def decimal(value):
        return f"{value:.2f}".replace(".", ",")

    txt(65, 65, "IRONFELIX    /    ИСТОРИЧЕСКАЯ РЕКОНСТРУКЦИЯ", 19, accent, 700)
    txt(65, 132, "Петроград", 62, ink, 700)
    txt(2030, 73, "КОНЕЦ ДЕКАБРЯ 1917 ГОДА", 22, ink, 700, "end")
    txt(2030, 128, "Город и промышленные районы", 26, stone, 400, "end")
    line(65, 162, 2030, 162, ink, 2)
    put('<rect x="65" y="188" width="1620" height="1960" fill="#efece2"/>')
    # This layer comes from the union of the exported support triangles.
    mask = (folder / "footprint.svgpath").read_text()
    put(
        f'<path d="{mask}" transform="translate(894 945)scale(.151 -.151)" fill="{sea}"/>'
    )
    put(
        f'<path d="{(folder/"dry.svgpath").read_text()}" transform="translate(894 945)scale(.151 -.151)" fill="#ddd1b8"/>'
    )
    counts = Counter()

    def collect(ps, i):
        counts[i] += 1
        if i in (0, 1, 6):
            return
        coords = []
        for p in ps:
            x, y = atlas.project(p)
            a, b = pos(x + DX, -y - DY)
            q = f"{a:.1f},{b:.1f}"
            if not coords or q != coords[-1]:
                coords.append(q)
        if len(coords) >= 3:
            put(f'<path fill="{palette[i]}" d="M{" ".join(coords)}Z"/>')

    points, roads = atlas.build(collect=collect)
    length = sum(dist(row[1:3], row[3:]) for row in roads)
    entries = dict(s.PLACES)
    locations = [
        ("Финляндский вокзал", "Финляндский вокзал"),
        ("Военно-медицинская академия", "Медицинская академия"),
        ("Сампсониевский собор", "Сампсониевский собор"),
        ("Завод «Эриксон»", "Завод «Эриксон»"),
        ("Завод «Новый Лесснер»", "«Новый Лесснер»"),
        ("Литейный мост", "Литейный мост"),
        ("Дом Розенштейна с башнями", "Дом с башнями"),
        ("Сампсониевский мост", "Сампсониевский мост"),
        ("Нарвские триумфальные ворота", "Нарвские ворота"),
        ("Бывшая чайная Травникова", "Чайная Травникова"),
        ("Екатерингофский дворец", "Екатерингофский дворец"),
        ("Путиловский завод", "Путиловский завод"),
        ("Портовая таможня", "Портовая таможня"),
        ("Торговый порт", "Торговый порт"),
        ("Путиловская верфь", "Путиловская верфь"),
    ]

    def number(x, y, i):
        put(
            f'<circle cx="{x}" cy="{y}" r="15" fill="{accent}" stroke="{paper}" stroke-width="2"/>'
        )
        txt(x, y + 5.5, i, 15, "white", 700, "middle")

    txt(1730, 244, "ОРИЕНТИРЫ", 23, accent, 700)
    for i, (name, small) in enumerate(locations, 1):
        x, y = pos(*entries[name])
        number(round(x), round(y), i)
        yy = 266 + 47 * i
        number(1744, yy - 6, i)
        txt(1772, yy, small, 17)
    line(1726, 1022, 2028, 1022)
    txt(1730, 1079, "ПЛОЩАДЬ", 21, accent, 700)
    for i, (key, title) in enumerate(
        [
            ("total", "вся территория"),
            ("ground", "суша и настилы"),
            ("water", "открытая вода"),
        ]
    ):
        yy = 1150 + 118 * i
        txt(1730, yy, decimal(area[key] / 1e6) + " км²", 37, ink, 700)
        txt(1730, yy + 33, title, 20, stone)
    line(1726, 1456, 2028, 1456)
    txt(1730, 1519, "УСЛОВНЫЕ ЗНАКИ", 21, accent, 700)
    for i, (color, title) in enumerate(
        [
            (stone, "Застройка"),
            (accent, "Особые здания"),
            ("#ddd1b8", "Суша и дворы"),
            (sea, "Реки и каналы"),
            ("#becba1", "Сады и парки"),
            ("#c7814b", "Мосты"),
            ("#efece2", "Вне застройки"),
        ]
    ):
        yy = 1579 + i * 49
        put(f'<rect x="1730" y="{yy-21}" width="41" height="21" fill="{color}"/>')
        txt(1790, yy - 3, title, 19)
    for e, n, name in [
        (-3330, 2730, "ПЕТРОГРАДСКАЯ СТОРОНА"),
        (3560, 3950, "ВЫБОРГСКАЯ СТОРОНА"),
        (-3550, 390, "ВАСИЛЬЕВСКИЙ ОСТРОВ"),
        (3070, -1970, "НЕВСКИЙ ПРОСПЕКТ"),
        (-4000, -1830, "КОЛОМНА"),
        (200, -4060, "НАРВСКАЯ ЗАСТАВА"),
        (350, -6180, "ПУТИЛОВСКИЕ ЦЕХА"),
    ]:
        x, y = pos(e, n)
        txt(round(x), round(y), name, 19, ink, 650, "middle")
    txt(132, 274, "С", 23, ink, 700, "middle")
    put(f'<path d="M132 293l-16 51 16-11 16 11Z" fill="{ink}"/>')
    # Two equal 500 m bars on the same scale as the plan.
    for i in range(2):
        put(
            f'<rect x="{1730+i*75.5}" y="2026" width="75.5" height="12" stroke="{ink}" fill="{ink if i==0 else paper}"/>'
        )
    txt(1730, 2072, "0", 18)
    txt(1805.5, 2072, "500 м", 18, ink, 400, "middle")
    txt(1881, 2072, "1 км", 18, ink, 400, "middle")
    line(65, 2182, 2030, 2182)
    txt(
        65,
        2233,
        "Геометрия игрового мира в масштабе 1:1. Улицы на краях листа открыты для продолжения.",
        23,
    )
    txt(
        65,
        2280,
        "Контуры и датировки предварительные. Подложка вычислена по проекции экспортированных поверхностей.",
        18,
        stone,
    )
    txt(2025, 2280, "© OpenStreetMap contributors · ODbL 1.0", 18, stone, 400, "end")
    put("</g></svg>")
    (out / "Petrograd_plan.svg").write_text("\n".join(svg))
    stats = dict(
        new_lots=len(s.LOTS),
        yards=sum(len(s.rings(k)) - 1 for k in s.LOTS),
        gates=sum(len(s.gates(k)) for k in s.LOTS),
        estimated=sum(v["ref"].startswith("estimate_") for v in s.LOTS.values()),
        dated=sum("survey_date" in v for v in s.LOTS.values()),
        places=len(s.PLACES),
        roads_m=sum(dist(a, b) for _, r, _ in s.ROADS for a, b in zip(r, r[1:])),
        decks_m=sum(dist(a, b) for _, a, b, _, _ in s.BRIDGES.values()),
        atlas_counts=counts,
        total_places=len(points),
        total_length=length,
        total_segments=len(roads),
        by_sheet={k: len(u["lots"]) for k, u in s.SHEETS.items()},
    )
    (folder / "stats.json").write_text(json.dumps(stats, indent=2))
    print(stats)
