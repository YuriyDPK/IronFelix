"""Hand trace of the Suvorin detail for reading context, not a reconstruction survey."""

from axis import *
from xml.sax.saxutils import escape

# Source detail 1480 x 1290, inspection scaled to width 1100.
# Two controls do not establish the accuracy away from the highway.
road_joint = (616, 542)
rail_joint = (714, 344)
nw = [(615, 543), (344, 415), (342, 318), (353, 281), (457, 254), (558, 282), (615, 308), (714, 344)]
west = [(325, 292), (304, 273), (190, 284), (177, 368), (272, 378), (271, 393), (315, 398)]
water = [
    [(176, 375), (185, 278), (308, 265)],
    [(363, 277), (448, 253), (484, 256), (675, 331)],
    [(344, 324), (493, 387), (522, 406), (516, 440), (493, 454), (475, 477)],
    [(386, 279), (500, 334), (480, 396), (464, 435)],
    [(174, 377), (272, 390)],
]
spurs = [
    [(458, 239), (562, 278), (634, 306), (715, 345), (936, 442)],
    [(631, 310), (638, 352), (627, 366), (596, 359), (553, 344)],
    [(629, 310), (640, 357), (633, 383), (610, 397), (555, 396)],
    [(606, 397), (656, 421)],
    [(564, 445), (549, 434), (534, 408), (481, 380), (403, 331)],
]
lanes = [
    [(534, 681), (616, 542), (714, 344), (858, 96)],
    [(327, 410), (615, 543), (793, 618)],
    [(403, 53), (352, 280), (327, 334), (327, 414), (302, 476)],
    [(670, 444), (911, 562)],
    [(651, 489), (802, 557)],
    [(687, 400), (883, 492)],
    [(747, 367), (679, 482)],
]


def drawing(pt):
    x, y = pt[0] - road_joint[0], pt[1] - road_joint[1]
    u, v = rail_joint[0] - road_joint[0], rail_joint[1] - road_joint[1]
    a, b = highway(0), 0
    d = rail_y(1, 0)
    for i in range(4):
        d = rail_y(1, highway(d))
    c = highway(d)
    f = (u * x + v * y) / (u * u + v * v)
    g = (v * x - u * y) / (u * u + v * v)
    return [a + (c - a) * f + d * g, d * f - (c - a) * g]


def inverse(pt):
    a, b = drawing((0, 0))
    u, v = drawing((1, 0))
    w, t = drawing((0, 1))
    u -= a
    v -= b
    x, y = pt[0] - a, pt[1] - b
    return ((u * x + v * y) / (u * u + v * v), ((w - a) * x + (t - b) * y) / (u * u + v * v))


def render():
    origin = PROJECT / "Saved/Nevsky/Suvorin_1917.jpg"
    file = DOC / "Suvorin.json"
    anchors = [(k, pt, drawing(pt)) for k, pt in [("road", road_joint), ("rail", rail_joint)]]
    checked = [
        (k, v, [round(i, 2) for i in drawing(v)])
        for k, v in [("station", (622, 307)), ("church mark", (700, 429)), ("western edge", (342, 413))]
    ]
    outlines = [[list(map(round, drawing(pt))) for pt in contour] for contour in (nw, west)]
    for p in nw + west:
        assert math.dist(p, inverse(drawing(p))) < 0.001
    record = dict(
        schema="PF17.Suvorin.1",
        source="https://commons.wikimedia.org/wiki/File:Plan_Petrograd_Suvorin_1917.jpg",
        scanned_sheet=sha(origin) if origin.exists() else read(file)["scanned_sheet"],
        axes="CI17.1 via world(x,y), relative distances in metres only",
        status="interpretation for comparison, never spawn from this file",
        control=anchors,
        estimates_m=outlines,
        witness=checked,
        lines=dict(water=water, roads=lanes, rail=spurs),
        inspection_pixels=[1100, 959],
        industrial_areas=[nw, west],
    )
    write(file, record)
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1470" height="930" viewBox="0 0 1470 930">',
        '<rect width="100%" height="100%" fill="#f3efe3"/>',
    ]

    def line(pts, col, width=1, fill="none", dash=""):
        xy = " ".join("%.2f,%.2f" % (x, y) for x, y in pts)
        out.append(
            f'<polyline points="{xy}" stroke="{col}" stroke-width="{width}" fill="{fill}" stroke-dasharray="{dash}" stroke-linejoin="round"/>'
        )

    def label(x, y, t, size=17, col="#253734", font="Arial"):
        out.append(
            f'<text font-family="{font}" font-size="{size}" fill="{col}" x="{x}" y="{y}">{escape(t)}</text>'
        )

    label(45, 63, "Где проходила заводская граница", 43, "#253734", "Georgia")
    label(47, 102, "ПЛАН СУВОРИНА 1917 ГОДА    /    ЧТЕНИЕ ГОРОДСКОГО ЛИСТА    /    PF17", 17, "#9b462e")
    out.append('<g transform="translate(-60 82) scale(1.09)">')
    for pts in [nw, west]:
        line(pts + [pts[0]], "#a56b44", 1.8, "#e1c2a2", "5 4")
    for pts in water:
        line(pts, "#6d9fac", 7)
    for i, pts in enumerate(lanes):
        line(pts, "#fffdf7", 13 if i == 0 else 8)
    for i, pts in enumerate(lanes):
        line(pts, "#9d573c" if i == 0 else "#b2a898", 3 if i == 0 else 1.5)
    for pts in spurs:
        line(pts, "#494949", 2)
    box = [inverse(p) for p in [(-218, -41), (732, -41), (732, 454), (-218, 454)]]
    line(box + [box[0]], "#0c615b", 3, "none", "10 5")
    label(157, 243, "К гавани", 17)
    label(199, 335, "Завод", 18)
    label(371, 310, "Путиловский завод", 17)
    label(581, 280, "Пущино", 17)
    label(339, 501, "Емельяновка", 18)
    label(742, 514, "Рабочие улицы", 16)
    label(172, 564, "Верфь", 18)
    label(389, 459, "Шелков пер.", 14)
    out.append(
        '<text font-family="Arial" transform="translate(633 479) rotate(-63)" font-size="15" fill="#72361f">Петергофское ш.</text>'
    )
    for i, p in enumerate([road_joint, rail_joint]):
        out.append(f'<circle cx="{p[0]}" cy="{p[1]}" r="12" fill="#145d55"/>')
        label(p[0] - 4, p[1] + 5, str(i + 1), 14, "#fff")
    out.append("</g>")
    label(1016, 187, "Сопоставление", 31, "#263934", "Georgia")
    for i, (text, col) in enumerate(
        [
            ("Заводские участки", "#c8996e"),
            ("Железная дорога", "#444"),
            ("Каналы и протоки", "#6d9fac"),
            ("Игровая поставка", "#0c615b"),
        ]
    ):
        y = 234 + 38 * i
        line([(1016, y), (1054, y)], col, 6 if i < 3 else 3, "none", "8 3" if i == 3 else "")
        label(1073, y + 6, text, 19)
    for i, t in enumerate(
        [
            "Совмещены две точки на шоссе.",
            "1    Угол южного проезда",
            "2    Пересечение с железной дорогой",
            "",
            "Контуры проведены по подписям,",
            "дорогам и водным границам.",
            "Точность падает вдали от шоссе.",
            "",
            "Завод уходит к западу за пределы",
            "игровой плитки. Верфь обособлена.",
            "Здания и станки на городском",
            "листе не локализованы.",
        ]
    ):
        label(1016, 423 + 30 * i, t, 18)
    label(
        47,
        886,
        "Аналитическая прорисовка • Две опорные точки, без кадастровой точности • План игровой модели дан отдельно в Plan.svg",
        17,
    )
    out.append("</svg>")
    (DOC / "Suvorin.svg").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    render()
