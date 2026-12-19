"""Generate the plan, historical register and a local-only photo contact sheet."""

from html import escape
from palace_data import survey, load, ROOT
from plan import DOCS

out = ROOT.parents[2] / "Saved/Palace"
config = load("palace.json")
geometry = survey()
photos = [
    (
        "Winter",
        "PWinter",
        239305,
        "Апрель 1903",
        "Силуэт корпусов, парные колонны, ризалиты и линия кровли",
    ),
    ("Gate", "PWinter", 219435, "26 октября 1917", "Три арочных входа со стороны площади"),
    ("Arch", "PArch", 66214, "1896–1898", "Арка, боковые колонны и колесница"),
    ("Through", "PAlexander", 3789, "1867–1869", "Ось прохода, колонна и Зимний дворец"),
    ("Fountain", "PAdmiralty", 12867, "1900-е", "Вид через фонтан на башню и шпиль"),
    ("Alexander", "PAlexander", 14320, "1900-е", "Масштаб колонны в окружении площади, различный фон"),
    ("Atlas", "PNew", 230844, "1 июня 1906", "Выступ портика над Миллионной улицей"),
    ("Atlas", "PNew", 237660, "1929 · поздний ориентир", "Сопоставление пропорций портика и лестницы"),
]


def plan():
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1720" height="1520" viewBox="-880 -900 1520 1350"><rect x="-880" y="-900" width="1520" height="1350" fill="#f3f1e8"/>'
    ]

    def path(loops, color, stroke="none", width=0.7, close=True):
        lines = "".join(
            "M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in loop) + (" Z" if close else "")
            for loop in loops
        )
        svg.append(
            f'<path d="{lines}" fill="{color}" stroke="{stroke}" stroke-width="{width}" fill-rule="evenodd"/>'
        )

    def label(x, y, t, size=13, color="#183840"):
        svg.append(
            f'<text font-family="Helvetica,Arial" x="{x}" y="{y}" fill="{color}" font-size="{size}">{escape(t)}</text>'
        )

    d = geometry
    path([d["Neva"] + [(-100, -900), (-880, -900), (-880, 90)]], "#b4d2dc")
    path(d["Canal"], "#88b4c4")
    for k in ["Bridge", "First", "Passage"]:
        path(d[k], "#b8a799")
    for k in ("Fence", "Garden"):
        path(d[k], "#b1c8b7")
    path(d["Square"], "#e7d0ac")
    for k, v in d.items():
        if k.startswith("Path"):
            path([v], "none", "#fbfbef", 2.8, False)
    for k in ["Fountain", "Pool"]:
        path(d[k], "#6696ac")
    from plan import drawing

    for f in load("modern.geojson")["features"]:
        if f["id"].startswith("NEV-") and f["geometry"]["type"] == "Polygon" and f["id"] != "NEV-14":
            path(
                [[drawing(x) for x in ring] for ring in f["geometry"]["coordinates"]],
                "#afad9e",
                "#faf7e9",
            )
    for k, c in config.items():
        path(
            d[k],
            "#aa4936" if k in ["PWinter", "PAdmiralty", "PArch", "PAlexander", "PNew"] else "#375866",
            "#fcf7ed",
        )
    label(-835, -824, "ПЕТРОГРАД   /   1917      ·      02", 19)
    label(-835, -768, "Дворцовая площадь", 42)
    label(-835, -725, "и Эрмитаж", 42)
    label(-835, -680, "Схема современной метрической основы", 16)
    label(-430, -395, "Н Е В А", 22, "#345e76")
    for i, (k, x, y) in enumerate(
        [
            ("PWinter", 68, -287),
            ("PSmall", 80, -479),
            ("POld", 77, -571),
            ("PNew", 180, -492),
            ("PTheatre", 170, -656),
            ("PGuard", 204, -365),
            ("PStaffEast", 278, -246),
            ("PArch", 249, -149),
            ("PAlexander", 148, -235),
            ("PAdmiralty", -198, 32),
            ("Garden", -259, 176),
            ("Canal", 161, -601),
        ]
    ):
        svg.append(f'<circle cx="{x}" cy="{y}" r="11" fill="#162d36" stroke="#fff"/>')
        label(x - 6, y + 4, f"{i+1:02}", 11, "white")
        title = (
            config[k]["name"]
            if k in config
            else ("Александровский сад" if k == "Garden" else "Зимняя канавка")
        )
        label(76, 120 + i * 23, f"{i+1:02}    {title}", 15)
    label(72, 40, "Невский проспект → участок №1", 14)
    label(-834, 388, "100 м", 14)
    svg.append('<path d="M-834 397h100" stroke="#203946" stroke-width="3"/>')
    label(
        -834, 428, "© OpenStreetMap contributors · ODbL 1.0   /   Север повёрнут относительно листа", 13
    )
    (DOCS / "Palace_plan.svg").write_text("\n".join(svg + ["</svg>"]) + "\n")


def register():
    lines = [
        """# Реестр участка №2 · Дворцовая площадь и Эрмитаж

[Метрическая схема](Palace_plan.svg) · [источники и оговорки](Palace_sources.md) · [профили](../../Scripts/Petrograd/Nevsky/palace.json) · [сравнение](../../Saved/Palace/Review.html)

В таблице учтены 17 объектов и частей ансамблей. Одно здание может состоять из нескольких мешей. Идентификатор ведёт к современной основе OSM. Уровни указаны в метрах как параметры генератора. Для монумента и арки приведён ориентир высоты, для Адмиралтейства — только основной корпус. Параметры не являются историческими обмерами.

**B** — есть опора для исторической формы и расположения. **C** — предварительная оболочка, конфигурация на 1917 год подтверждена частично.

| Ключ | Сооружение | Ярусы | Опора и отклонения |
|---|---|---|---|"""
    ]
    for k, c in config.items():
        osm = c["osm"]
        link = "https://www.openstreetmap.org/" + ("relation" if osm[0] == "r" else "way") + "/" + osm[1:]
        heights = " + ".join(str(h) for h in c["storeys"])
        lines.append(f'| [{k}]({link}) | {c["name"]} | {heights} | {c["confidence"]} · {c["note"]} |')
    lines += [
        "",
        "PQuay охватывает территорию, набережную, воду и мосты. PGarden включает дорожки, фонтаны и фрагменты ограды. PTrees хранит одну форму кроны со стволом. Расстановка деревьев и высоты воды оценочные.",
    ]
    (DOCS / "Palace_1917.md").write_text("\n".join(lines) + "\n")


def gallery():
    out.mkdir(exist_ok=True, parents=True)

    def img(f, label):
        return (
            f'<figure><a href="{f}"><img loading="lazy" src="{f}" alt="{escape(label)}"></a><figcaption>{escape(label)}</figcaption></figure>'
            if (out / f).is_file()
            else ""
        )

    html = [
        """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>02 · Дворцовая площадь</title>
<style>body{background:#f5f2ea;color:#1c313d;max-width:1280px;margin:4vw auto;padding:0 4vw;font:17px/1.5 system-ui}h1,h2{font:normal clamp(38px,5vw,76px)/1.07 Georgia;margin:20px 0}h2{font-size:clamp(24px,3vw,44px)}a{color:#883b29}section{border-top:1px solid #b2b4a9;margin-top:45px;padding:15px 0}div{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(465px,100%),1fr));gap:18px}figure{margin:0}img{display:block;width:100%;height:auto}div img{aspect-ratio:1.55;object-fit:contain;background:#e6e2d9}figcaption,small{font-size:14px}figcaption{padding:9px 0 16px}p{max-width:80ch}</style>
<main><small>IRONFELIX　 /　 ПЕТРОГРАД　 /　 1917　　　02</small><h1>Дворцовая площадь<br>и Эрмитаж</h1>
<p>Архитектурный макет. Точки съёмки и фокусные расстояния приблизительны. Сравните силуэты и крупные членения. Нажмите на изображение для полного размера.</p><a href="#pie">Просмотр в Unreal Engine ↓</a>""",
        img(
            "Renders/Overview.png",
            "Только новый сектор в Blender. На месте выреза подключается принятый Невский.",
        ),
    ]
    for name, key, ref, date, title in photos:
        html.extend(
            [
                f'<section><small>{key}　/　{date}</small><h2>{config[key]["name"]}</h2><p>{title}. {config[key]["note"]}</p><div>',
                img(f"{ref}.jpg", date),
                img(f"Renders/{name}.png", "Blender · архитектурный макет"),
                f'</div><a href="https://russiainphoto.ru/photos/{ref}/">История России в фотографиях</a></section>',
            ]
        )
    html.append("<section><h2>Панорамы и детали</h2><div>")
    for n, title in [
        ("Square", "Дворцовая площадь"),
        ("Admiralty", "Перспектива Невского"),
        ("Hermitage", "Панорама с Невы"),
        ("Canal", "Зимняя канавка"),
        ("Court", "Большой двор"),
    ]:
        html.append(img("Renders/" + n + ".png", title + " · Blender"))
    html.append('</div></section><section id="pie"><h2>Unreal Engine · Metal PIE</h2><div>')
    for n, title in [
        ("Player", "Точка старта"),
        ("Winter", "Дворец"),
        ("Admiralty", "Адмиралтейство"),
        ("Arch", "Главный штаб"),
        ("Column", "Колонна"),
        ("Court", "Большой двор"),
        ("Gate", "Ворота дворца"),
        ("Atlas", "Новый Эрмитаж"),
        ("Canal", "Зимняя канавка"),
        ("Fountain", "Александровский сад"),
        ("Through", "Вид из арки"),
    ]:
        html.append(img("Renders/PIE_" + n + ".png", title))
    html.append(
        '</div></section><small>© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · ODbL 1.0. Снимки для локальной сверки. Все права у соответствующих владельцев.</small></main></html>'
    )
    (out / "Review.html").write_text("\n".join(html) + "\n")


if __name__ == "__main__":
    plan()
    register()
    gallery()
