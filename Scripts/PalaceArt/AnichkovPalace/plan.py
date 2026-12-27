"""Reproducible review diagram in the same frame and metre scale as the estate."""

from layout import *
from preflight import items, drawing
from xml.etree import ElementTree as ET

doc = ET.Element(
    "svg",
    xmlns="http://www.w3.org/2000/svg",
    width="1560",
    height="1110",
    viewBox="0 0 1560 1110",
)


def el(tag, **attrs):
    return ET.SubElement(
        doc, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()}
    )


ink = "#21394b"
muted = "#536578"
ochre = "#c37324"
blue = "#246c95"


def rect(x, y, w, h, t):
    el("rect", x=x, y=y, width=w, height=h, fill=t)


def title(x, y, value, size=17, col=ink, bold=400):
    el(
        "text",
        x=x,
        y=y,
        font_family="Helvetica Neue,Arial,sans-serif",
        font_size=size,
        font_weight=bold,
        fill=col,
    ).text = value


def xy(p):
    return (78 + (p[0] - 1483) * 3.25, 145 + (p[1] - 22) * 3.25)


def path(pts, t=ink, w=1.5, fill="none", close=False, opacity=1):
    d = "M" + " L".join("%.2f,%.2f" % xy(p) for p in pts) + (" Z" if close else "")
    el(
        "path",
        d=d,
        fill=fill,
        stroke=t,
        stroke_width=w,
        stroke_linejoin="round",
        stroke_linecap="round",
        opacity=opacity,
    )


def dot(p, r, t):
    x, y = xy(p)
    el("circle", cx=x, cy=y, r=r, fill=t)


def caption(p, s, color):
    x, y = xy(p)
    dot(p, 14, color)
    title(x - 9, y + 5, s, 15, "#ffffff", 700)


rect(0, 0, 1560, 1110, "#faf7f0")
title(60, 63, "Аничков дворец", 40, ink, 700)
title(
    60,
    99,
    "Петроград   /   декабрь 1917 года   /   схема ансамбля и проверяемые пути",
    21,
    muted,
)
title(1321, 62, "AP17    /    01", 22, ochre, 600)
rect(60, 117, 1440, 2, "#acb8b6")
path([(1483, 21), (1768, 21), (1767, 56), (1483, 55)], "none", 0, "#ede5d9", True)
path(survey["Bank"][1:3] + [(1782, 18), (1782, 259)], "none", 0, "#c0d8dd", True)
path(survey["Bank"][1:3], blue, 2.4)
path(
    [(1766.8, 59.3), (1769.5, 15.8), (1782, 16), (1782, 57)], muted, 1, "#e4ded2", True
)
path(survey["Garden"], "#809184", 1, "#dbe5d1", True)
for p in items:
    if p["id"].startswith("Linden"):
        c = drawing(p["at"])
        dot(c, 7, "#a0b49b")
        dot(c, 1.8, "#3d6652")
for k in ["Anichkov", "West", "East", "Stable", "WingK", "WingZ", "Link"]:
    path(survey[k], ink, 1.7, "#d0ac83" if k == "Anichkov" else "#dcc9a9", True)
for _, x, y, u, v in service_bounds():
    path([(x, y), (x, v), (u, v), (u, y)], ink, 1.5, "#cfa487", True)
for ring in [
    [
        (1662, 103.9),
        (1674.6, 104.1),
        (1674.9, 73.8),
        (1729, 75.2),
        (1725.7, 105.15),
        (1740.9, 105.4),
        (1746.2, 57.8),
        (1662.3, 56.5),
    ],
    [
        (1660.62, 169.91),
        (1733.61, 171.78),
        (1739, 123.2),
        (1723.71, 122.79),
        (1719.7, 155.4),
        (1672, 153.4),
        (1674.9, 121.58),
        (1663.13, 121.31),
    ],
]:
    path(ring, ink, 1.7, "#dcc9a9", True)
for p in items:
    if p["id"] == "Ionic":
        dot(drawing(p["at"]), 2.25, ink)
for k in joins()["interior_reserves"]:
    x, y = drawing(k["centre_cm"])
    w, d, _ = k["clear_box_m"]
    path(
        [
            (x - w / 2, y - d / 2),
            (x + w / 2, y - d / 2),
            (x + w / 2, y + d / 2),
            (x - w / 2, y + d / 2),
        ],
        "#864333",
        1.3,
        "#a65242",
        True,
        0.54,
    )
for line in [
    survey["Garden"][8:15],
    [
        (1631.4, 69.8),
        (1636.06, 60.728),
        (1640.57, 57.74),
        (1653, 57.71),
        (1662.66, 56.98),
    ],
    survey["Garden"][:8],
    [(1631.1, 154.27), (1639.43, 164.61), (1651.95, 164.54), (1661.4, 164.37)],
]:
    path(line, ink, 2.25)
for line in routes().values():
    path(line, "white", 6.4)
    path(line, blue, 3.55)
for pt in joins()["gates"].values():
    dot(drawing(pt), 8.35, "white")
    dot(drawing(pt), 5.7, ochre)
codes = [
    ((1603, 92), "Главный корпус"),
    ((1625, 107), "Парадный подъезд и зимний сад"),
    ((1609, 209), "Сервизный корпус"),
    ((1694, 65), "Кабинет, северный корпус"),
    ((1699, 162), "Кабинет, южный корпус"),
    ((1736, 118), "Колоннада на Фонтанке"),
    ((1668, 198), "Конюшни"),
    ((1674, 253), "Служебный флигель З"),
    ((1511, 68), "Северный павильон"),
    ((1511, 158), "Южный павильон"),
    ((1559, 190), "Дворцовый сад"),
    ((1629, 229), "Прачечный корпус"),
    ((1622, 257), "Электростанция"),
]
title(1114, 177, "Корпуса и сад", 26, ink, 600)
for i, (c, name) in enumerate(codes):
    no = str(i + 1).zfill(2)
    caption(c, no, ink)
    title(1114, 219 + 33 * i, no, 17, ochre, 600)
    title(1151, 219 + 33 * i, name, 17)
title(*xy((1554, 34)), "Н Е В С К І Й   П Р О С П Е К Т Ъ", 17, muted, 500)
title(*xy((1730, 269)), "Фонтанка", 19, blue)
title(1114, 681, "Условные обозначения", 23, ink, 600)
for j, (color, s) in enumerate(
    [
        (blue, "17 маршрутов капсулы"),
        (ochre, "Ворота и точки стыковки"),
        ("#a65242", "Резерв для интерьеров"),
        ("#a0b49b", "Зимние посадки"),
        ("#dcc9a9", "Архитектурный контур"),
    ]
):
    rect(1115, 708 + 35 * j, 17, 16, color)
    title(1151, 722 + 35 * j, s)
title(1115, 943, "Система координат Nevsky", 17, ink, 500)
title(1115, 971, "1 м = 100 см UE", 17, muted)
for i in range(5):
    rect(83 + 32.5 * i, 972, 32.5, 7, ink if i % 2 == 0 else "#b8aa91")
title(83, 962, "0", 15)
title(222, 962, "50 м", 15)
rect(60, 1004, 1440, 1, "#acb8b6")
title(
    60,
    1040,
    "Линия берега и край моста даны для стыковки. Размеры и оговорки к историческим источникам приведены в ведомости AP17.",
    17,
    muted,
)
title(
    60,
    1072,
    "Основа привязки © OpenStreetMap contributors · ODbL 1.0   /   IronFelix · Continuous   /   Параметрическая реконструкция фасадов и дворов",
    15,
    muted,
)
ET.indent(doc)
ET.ElementTree(doc).write(DOC / "plan.svg", encoding="utf-8", xml_declaration=True)
