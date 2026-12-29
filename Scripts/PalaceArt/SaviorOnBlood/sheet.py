"""Readable overlay of low blocking footprints, Nevsky survey and validation lines."""

from layout import *
from html import escape


def generate():
    data = json.loads((OUT / "source.json").read_text())
    places = json.loads((OUT / "placement.json").read_text())
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1150" height="955" viewBox="0 0 1150 955">',
        '<rect width="1150" height="955" fill="#fcf9f1"/>',
    ]

    def caption(x, y, t, size=15, color="#233447", weight=400):
        svg.append(
            f'<text font-family="Helvetica, sans-serif" font-weight="{weight}" font-size="{size}" fill="{color}" x="{x}" y="{y}">{escape(t)}</text>'
        )

    def line(pts, color, width=2, fill="none", close=False):
        pts = list(pts)
        if close:
            pts.append(pts[0])
        coords = " ".join("%.2f,%.2f" % (x, y) for x, y in pts)
        svg.append(
            f'<polyline points="{coords}" stroke="{color}" stroke-width="{width}" fill="{fill}" stroke-linejoin="round"/>'
        )

    caption(36, 48, "Спас на Крови  ·  Стыки и проходы", 31, weight=700)
    caption(36, 79, "Петроград   /   декабрь 1917   /   схема привязки SB17", 17)
    line([(36, 103), (1114, 103)], "#bfaa86")

    # Rotate plan for legibility. Input and output positions are unchanged.
    def xy(x, y, *_):
        return (311 + 7.86 * x, 544 - 7.86 * y)

    svg.extend(
        [
            '<defs><clipPath id="window"><rect x="35" y="126" width="755" height="754"/></clipPath></defs>',
            '<g clip-path="url(#window)">',
        ]
    )
    for j in range(-5, 7):
        line([xy(j * 10, -60), xy(j * 10, 60)], "#e4ddcb", 1)
        line([xy(-40, j * 10), xy(70, j * 10)], "#e4ddcb", 1)
    for p in places:
        if p["zone"] == "Test":
            continue
        pos = point(0, 0, 0)
        q, r = [(a - b) / 100 for a, b in zip(p["at"][:2], pos)]
        a = radians(ANGLE)
        x, y = q * cos(a) + r * sin(a), q * sin(a) - r * cos(a)
        a -= radians(p["yaw"])
        for cx, cy, z, w, d, h, n, ang, rise in data[p["id"]]["ucx"]:
            if z - h / 2 > 1.3:
                continue
            hull = []
            for j in range(n):
                u = (
                    cos(tau * j / n + (pi / 4 if n == 4 else 0))
                    * (sqrt(2) if n == 4 else 1)
                    * w
                    / 2
                )
                v = (
                    sin(tau * j / n + (pi / 4 if n == 4 else 0))
                    * (sqrt(2) if n == 4 else 1)
                    * d
                    / 2
                )
                i = (cx + u * cos(ang) - v * sin(ang)) * p["scale"][0]
                k = cy + u * sin(ang) + v * cos(ang)
                hull.append(
                    xy(x + i * cos(a) - k * sin(a), y + i * sin(a) + k * cos(a))
                )
            line(hull, "#957559", 0.8, "#be9b76", True)
    for k, color in [("right", "#417a90"), ("C01", "#78372e"), ("C03", "#345d4a")]:
        line((xy(*local(p)) for p in survey[k]), color, 2.4, close=k == "C01")
    for k, route in routes().items():
        line([xy(*p) for p in route], "#1b958a", 2.4)
    svg.append("</g>")
    caption(86, 290, "Екатерининский канал", 14, "#417a90")
    caption(239, 545, "Храм", 18, "#38241b", 700)
    caption(505, 352, "Михайловский сад", 15, "#345d4a")
    caption(185, 757, "Южный подход", 15)
    caption(439, 161, "К ризнице ↑", 15)
    caption(825, 165, "УСЛОВНЫЕ ОБОЗНАЧЕНИЯ", 16, weight=700)
    for i, (name, col) in enumerate(
        [
            ("Контур C01", "#78372e"),
            ("Коллизии до 1,3 м", "#be9b76"),
            ("Линия сада C03", "#345d4a"),
            ("Кромка правого берега", "#417a90"),
            ("Ход проверки", "#1b958a"),
        ]
    ):
        a = 218 + i * 43
        line([(825, a - 5), (854, a - 5)], col, 5)
        caption(872, a, name)
    caption(825, 500, "ОСЕВЫЕ ВОРОТА", 16, weight=700)
    caption(825, 531, "Вершина 42 на контуре C03")
    caption(825, 557, "Разрыв между опорами 5,16 м")
    caption(825, 631, "ПЕРЕХОД К MP17", 16, weight=700)
    caption(825, 662, "Середина ребра 33–34")
    caption(825, 688, "Отметка сада +16,5 см")
    line([(825, 808), (903.6, 808)], "#233447", 3)
    caption(825, 835, "10 м вдоль оси храма")
    caption(
        36,
        918,
        "Метрическая основа Nevsky  ·  © OpenStreetMap contributors  ·  ODbL 1.0  ·  openstreetmap.org/copyright",
        13,
    )
    svg.append("</svg>")
    (DOC / "plan.svg").write_text("\n".join(svg) + "\n")


if __name__ == "__main__":
    generate()
