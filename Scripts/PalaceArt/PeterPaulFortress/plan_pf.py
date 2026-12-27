"""An orthographic plan from the real collision solids, not a tracing of the postcard."""

from blocks import *
from routes import checks
from html import escape

dest = SRC.parents[2] / "Docs/Historical/PeterPaulFortress/Plan.svg"
rows, models = generate()
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1060" viewBox="0 0 1600 1060" font-family="Arial,sans-serif"><rect width="100%" height="100%" fill="#f3f0e8"/>'
]


def line(x, y, z, t, s="#adb5ac", d=1):
    svg.append(f'<path d="M{x},{y}L{z},{t}" stroke="{s}" stroke-width="{d}"/>')


def text(x, y, t, size=16, ink="#1e343d", font="Arial", anchor="start"):
    svg.append(
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{font}" font-size="{size}" fill="{ink}">{escape(t)}</text>'
    )


def pos(e, n):
    return (65 + 1.316 * (e + 196), 908 - 1.316 * (n - 1161))


def en(p):
    x, y = SURVEY["frame"]["offset"]
    return (p[1] * 0.01 - y, p[0] * 0.01 - x)


def points(p):
    return " ".join("%.1f,%.1f" % pos(*q) for q in p)


def poly(p, col, tip="", stroke="none", width=0.3):
    svg.append(
        f'<polygon points="{points(p)}" fill="{col}" stroke="{stroke}" stroke-width="{width}"><title>{escape(tip)}</title></polygon>'
    )


def circle(p, r, col, stroke="#f3f0e8", w=1.6):
    x, y = pos(*p)
    svg.append(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" stroke="{stroke}" stroke-width="{w}"/>'
    )


text(42, 43, "IRONFELIX    /    ПЕТРОГРАД     •     ДЕКАБРЬ 1917", 16, "#926442")
text(41, 102, "Петропавловская крепость", 53, "#1b363e", "Georgia")
text(
    1553,
    96,
    "PF17     /     ГЕНЕРАЛЬНЫЙ ПЛАН     /     01",
    16,
    "#926442",
    "Arial",
    "end",
)
svg.append('<rect x="41" y="133" width="1107" height="821" rx="3" fill="#dbe5e4"/>')
for e in range(-100, 601, 100):
    x, y = pos(e, 1161)
    line(x, 134, x, 952, "#c2d2cf")
    text(x, 943, str(e), 12, "#5b797d", "Arial", "middle")
for n in range(1200, 1701, 100):
    x, y = pos(-196, n)
    line(42, y, 1147, y, "#c2d2cf")
    text(48, y - 4, str(n), 11, "#5b797d")
poly(CITY["land"][2], "#e6dcc0", "r1576188", "#9f9878", 2)
for k, r in rows.items():
    if r["far"] or r["section"] in ("Ground", "Trees"):
        continue
    for h in models[k].hulls:
        p = [en(transform(r, a)) for a in h[: len(h) // 2]]
        col = (
            "#7a5141"
            if r["ref"] in ("r227969", "r2594690", "r2594679")
            else "#a6895a" if r["section"] == "Cathedral" else "#566a64"
        )
        poly(p, col, k + "  ·  " + r["ref"], col, 0.5)
for r in rows.values():
    if r["section"] == "Trees":
        for a in models[r["model"]].hulls:
            circle(en(transform(r, a[0])), 2.46, "#96a37f", "none")
for k, (clear, a, b) in checks()[0].items():
    if clear and not k.startswith(
        tuple(g + str(i) + "_" for g in GATES for i in [-1, 0, 1])
    ):
        line(*pos(*en(a)), *pos(*en(b)), "#bf6d32", 2.5)
for k, (a, b, title) in GATES.items():
    line(*pos(*a), *pos(*b), "#fff5d5", 4)
    circle(mix(a, b), 5.5, "#c67534")
text(386, 234, "КРОНВЕРКСКИЙ ПРОЛИВ", 16, "#5c797c", "Georgia")
text(768, 839, "Н   Е   В   А", 23, "#5c797c", "Georgia")
for a in [(113, 155, 113, 216), (105, 175, 113, 154), (121, 175, 113, 154)]:
    line(*a, "#223b3e", 2)
text(113, 233, "С", 15, "#223b3e", "Arial", "middle")
line(868, 893, 999.6, 893, "#1e343d", 3)
for i in range(3):
    line(868 + i * 65.8, 887, 868 + i * 65.8, 899, "#1e343d", 2)
text(864, 880, "0", 13)
text(997, 880, "100 м", 13, "#1e343d", "Arial", "middle")
items = [
    ("Иоанновский мост", 565, 1657),
    ("Иоанновский равелин", 558, 1529),
    ("Петровские ворота", 442, 1504),
    ("Инженерный дом", 385, 1437),
    ("Гауптвахта", 335, 1386),
    ("Комендантский дом", 244, 1367),
    ("Собор Петра и Павла", 223, 1434),
    ("Великокняжеская усыпальница", 282, 1491),
    ("Ботный дом", 170, 1454),
    ("Монетный двор", 127, 1369),
    ("Казармы", 335, 1528),
    ("Тюрьма Трубецкого бастиона", 58, 1244),
    ("Архивы Военного министерства", -46, 1299),
    ("Алексеевский равелин", -91, 1274),
    ("Невские ворота и пристань", 352, 1324),
    ("Нарышкин бастион", 295, 1254),
    ("Меншиков бастион", 425, 1606),
    ("Государев бастион", 465, 1429),
    ("Головкин бастион", 190, 1617),
    ("Зотов бастион", -9, 1417),
]
text(1190, 163, "Объекты", 30, "#1b363e", "Georgia")
for i, (title, e, n) in enumerate(items, 1):
    circle((e, n), 12.8, "#18363e")
    x, y = pos(e, n)
    text(x, y + 4.4, str(i), 13, "white", "Arial", "middle")
    y = 176 + i * 32
    text(1191, y, "%02d" % i, 16, "#966537")
    text(1231, y, title, 17)
line(1190, 844, 1553, 844)
for j, (c, label) in enumerate(
    [
        ("#7a5141", "Бастионы, куртины, равелины"),
        ("#566a64", "Исторические корпуса и мост"),
        ("#bf6d32", "Проверяемые маршруты и ворота"),
    ]
):
    y = 874 + j * 30
    line(1190, y - 5, 1215, y - 5, c, 6)
    text(1230, y, label, 16)
text(
    42,
    993,
    "Сетка в метрах от начала координат IronFelix    /    Контур острова и оси в масштабе 1 к 1    /    Схема игровых коллизий",
    17,
)
text(
    42,
    1024,
    "Геоданные © OpenStreetMap contributors, ODbL 1.0    •    Историческая интерпретация PF17    •    Вода на плане служит ориентиром.",
    15,
    "#5d726f",
)
dest.write_text("".join(svg) + "</svg>")
