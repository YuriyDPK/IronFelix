"""Rebuild stage C catalogue and local comparisons without packaging any archive media."""

import json
from html import escape
from math import cos, dist, radians, sin
from pathlib import Path

from mikhail_data import load, survey

ROOT = Path(__file__).resolve().parents[3]
DOC = ROOT / "Docs/Historical"
SAVED = ROOT / "Saved/Mikhail"
VIEWS = [
    (
        "Temple",
        239307,
        "Набережная Екатерининского канала",
        "Март – сентябрь 1913",
        "Ось канала проходит левее шатра. Колокольня стоит у воды. На модели видна грань широкого настила. Декор, ограды и точка съёмки приблизительны.",
    ),
    (
        "PIE_Canal",
        146291,
        "С Невского к Спасу",
        "1913 · Яков Штейнберг · МАММ / МДФ",
        "Сравниваем перспективу берегов и силуэт за мостом. Передний план и людская толпа не воспроизводились.",
    ),
    (
        "Museum",
        59703,
        "Русский музей со стороны площади",
        "1901–1902 · Государственный Русский музей",
        "Портик, линия ограды и боковые флигели. В глубине виден храм. Деревья и размещение кулис влияют на видимость куполов.",
    ),
    (
        "PIE_Mikhail",
        237616,
        "Ось Михайловской улицы",
        "1926–1934 · Владимир Пресняков",
        "Поздний ракурс для проверки раскрытия площади и масштаба гостиницы. Детали фасадов, вывески и названия улиц на 1917 год по нему не определялись.",
    ),
    (
        "North",
        237615,
        "Вид от Трёхмостья",
        "1926–1934 · Владимир Пресняков",
        "Контроль северного силуэта и длины открытого зеркала канала. Поздний снимок не использован как доказательство конструкции деревянного моста.",
    ),
    (
        "Court",
        237858,
        "Главный вход во дворец",
        "1969 · поздний контроль",
        "Ширина портика и ритм колонн. Скульптура, капители, рисунок решётки и лестничные детали упрощены.",
    ),
]


def catalogue():
    atlas = json.loads((DOC / "Expansion_register.json").read_text())
    cfg = load("mikhail.json")
    assets = json.loads((SAVED / "Build/manifest.json").read_text())["assets"]
    extra = {f["id"]: f["properties"] for f in load("mikhail_fronts.geojson")["features"]}
    records = {}
    d = survey()
    for k in sorted({i for i in atlas["sites"] if i.startswith("C")} | set(extra)):
        if k in extra:
            r = extra[k]
            record = dict(
                title=r["address"],
                osm=r["osm"],
                confidence="C",
                note="Ориентир по современной подоснове. Состояние, адрес и размеры на декабрь 1917 года не подтверждены.",
            )
        else:
            record = {i: atlas["sites"][k][i] for i in ("title", "osm", "confidence", "sources", "decision")}
        records[k] = record
        if k in ("C07", "C15", "C16"):
            assert k not in assets
            record["status"] = "excluded" if k == "C16" else "on_hold"
            continue
        if k == "CPond":
            record.update(status="integrated", parts=["CEast", "C03"])
            continue
        m = assets[k]
        if k in cfg:
            x, y = d[k][0][0]
            a = radians(13.3)
            assert (
                dist(
                    m["location"][:2],
                    [
                        -100 * (sin(a) * (x - 200) + cos(a) * (y - 26)),
                        100 * (cos(a) * (x - 200) - sin(a) * (y - 26)),
                    ],
                )
                < 0.1
            ), k
        record.update(
            status="modelled",
            mesh=m["mesh"],
            pivot_ue_cm=[round(x, 2) for x in m["location"]],
            model_bounds_cm=[round(x, 2) for x in m["bounds"]],
            model_profile=cfg.get(k),
            model_openings=m["openings"],
            source_triangles=m["triangles"],
        )
    support = sorted(set(assets) - set(records))
    assert len(records) == 65 and support == ["CCourt", "CEast", "CTrees", "CWater", "CWest"]
    result = dict(
        epoch=atlas["epoch"],
        map="/Game/Maps/Petrograd/Main/Petrograd_Blockout",
        attribution=atlas["attribution"],
        sources="Expansion_register.json",
        support=support,
        note="Параметры модели в метрах. Размеры и опорные точки FBX в см. Уровень уверенности относится к месту, а не ко всем деталям геометрии.",
        comparisons=[
            dict(view=v, photo=f"https://russiainphoto.ru/photos/{n}/", subject=t, credit=c, limits=l)
            for v, n, t, c, l in VIEWS
        ],
        positions=records,
    )
    (DOC / "Mikhail_register.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


def image(name, caption, url=None):
    path = str(name) + ".jpg" if url else "Renders/" + name + ".png"
    if not (SAVED / path).is_file():
        if url:
            return f'<a href="{url}">{escape(caption)}</a>'
        raise FileNotFoundError(path)
    return f'<figure><a href="{url or path}"><img loading="lazy" src="{path}" alt="{escape(caption)}"></a><figcaption>{escape(caption)}</figcaption></figure>'


def gallery():
    html = [
        """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Петроград · Екатерининский канал и Михайловская площадь</title>
<style>
*{box-sizing:border-box}body{max-width:1450px;margin:auto;background:#f8f6ef;color:#143a42;font:17px/1.53 system-ui;padding:4vw}
a,small{color:#883c25}header{border-top:5px solid #153941;padding:1.6em 0}
h1,h2,h3{font:normal clamp(34px,5vw,81px)/1.08 Georgia,serif;margin:.45em 0;letter-spacing:-.03em}
h2{font-size:clamp(28px,3vw,49px);border-top:1px solid;padding-top:1em;margin-top:1.5em}
h3{font-size:28px;margin-top:1.4em}p{max-width:82ch}figure{margin:0}img{display:block;width:100%;height:auto}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px;align-items:center}
figcaption{padding:9px 0 16px;font-size:15px}small{font-weight:600;letter-spacing:.13em}
@media(max-width:740px){.grid{grid-template-columns:1fr}}
</style><header><small>IRONFELIX　 / 　ПЕТРОГРАД　 / 　ЭТАП C</small>
<h1>От Невского до Мойки</h1>
<p>Екатерининский канал и Михайловская площадь. Конец декабря 1917 года по старому стилю. Геометрия до отделки и сезонного оформления. Нажмите на вид, чтобы открыть его в полном размере.</p>
<a href="#walk">С уровня улицы</a>　<a href="#compare">Архив</a>　<a href="../../Docs/Historical/Expansion_C.svg">Схема</a>　<a href="../../Docs/Historical/Mikhail_register.json">65 позиций</a></header>""",
        image("PIE_Aerial", "Панорама · основная карта, Metal PIE"),
        '<div class="grid">'
        + image("PIE_Map", "Стык с Невским и границы участка · Metal PIE")
        + image("Overview", "Только новый сектор · Blender")
        + "</div>",
        '<h2 id="walk">Два пути от Невского</h2>',
        image("PIE_Arrival", "У канала · штатная камера персонажа, Metal PIE"),
        '<div class="grid">',
    ]
    for k, t in [
        ("Canal", "От Казанского моста"),
        ("Temple", "В сторону Спаса"),
        ("Spas", "Подход по набережной"),
        ("North", "Трёхмостье"),
        ("Mikhail", "Михайловская улица"),
        ("Square", "Сквер"),
        ("Museum", "Музей с площади"),
        ("Court", "Курдонёр"),
        ("Garden", "Садовый фасад"),
        ("Pavilion", "Павильон Росси"),
    ]:
        html.append(image("PIE_" + k, t + " · Metal PIE"))
    html.append(
        '</div><h2 id="compare">Шесть фотосопоставлений</h2><p>Слева архивные фотографии проекта «История России в фотографиях». Ссылки открывают карточки источников. Справа близкие направления съёмки. Положение исторических камер и фокусные расстояния неизвестны.</p>'
    )
    for i, (v, n, t, c, l) in enumerate(VIEWS, 1):
        engine = "Metal PIE" if v.startswith("PIE_") else "Blender"
        html.append(
            f'<h3>0{i}　{t}</h3><div class="grid">'
            + image(n, c, f"https://russiainphoto.ru/photos/{n}/")
            + image(v, engine + " · реконструкция")
            + "</div><p>"
            + l
            + "</p>"
        )
    html.append(
        '<h2>Детали модели</h2><div class="grid">'
        + image("Domes", "Главы и кокошники · Blender")
        + image("Pavilion", "Павильон · Blender")
        + '</div><p>Подоснова © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · ODbL 1.0</p></html>'
    )
    (SAVED / "Review.html").write_text("\n".join(html))


if __name__ == "__main__":
    import sys

    catalogue()
    if "--register-only" not in sys.argv:
        gallery()
