"""Generate the B register and local review. Do not copy reference photographs to Content."""

from html import escape
import json
from math import dist, radians, cos, sin

from geography import ROOT, load
from isaac_data import survey

PROJECT = ROOT.parents[2]
DOC = PROJECT / "Docs/Historical"
SAVED = PROJECT / "Saved/Isaac"
VIEWS = [
    (
        "Plaza",
        12874,
        "Ось площади",
        "1900-е · МАММ / МДФ",
        "Памятник правее собора, перед портиком сквер. Сопоставьте раскрытие площади и крайние звонницы. Высота и плотность крон условны.",
    ),
    (
        "Perspective",
        239322,
        "Купол с бокового подхода",
        "1900–1905 · собрание А. Н. Одинокова",
        "Сравните соотношение барабана, купола и фонаря. Деревья не повторяют сезон открытки. Фонари и малые формы не восстановлены.",
    ),
    (
        "Portico",
        145851,
        "Масштаб портика",
        "Июнь 1917 · МАММ / МДФ",
        "Сопоставление колонн и высоты соседней застройки. Положение фотографа оценочное, скульптура фронтона не воспроизведена.",
    ),
    (
        "Side",
        230836,
        "Памятник Николаю I",
        "31 мая 1906 · И. Кузнецов · ГМИИ им. А. С. Пушкина",
        "На стереопаре различимы ограда, конная фигура и ярусы постамента. В модели условны рельефы, поза, пропорции всадника и решётка.",
    ),
    (
        "Entrance",
        237854,
        "Мариинский дворец",
        "1969 · издательство ЛИК · собрание А. Н. Одинокова",
        "Поздний контроль ризалитов и арок. Фотография не подтверждает облик 1917 года. Упрощены балкон, парапет, въезд и боковые пандусы.",
    ),
]


def register():
    atlas = json.loads((DOC / "Expansion_register.json").read_text())
    cfg = load("isaac.json")
    assets = json.loads((SAVED / "Build/manifest.json").read_text())["assets"]
    extra = {f["id"]: f["properties"] for f in load("isaac_fronts.geojson")["features"]}
    records = {}
    d = survey()
    for key in sorted({k for k in atlas["sites"] if k.startswith("I")} | set(extra)):
        if key in extra:
            r = extra[key]
            record = dict(
                title=r["address"],
                osm=r["osm"],
                confidence="C",
                note="Современный контур для заполнения фронта. Состояние и адрес 1917 года не установлены.",
            )
        else:
            r = atlas["sites"][key]
            record = {k: r[k] for k in ("title", "osm", "confidence", "sources", "decision")}
        m = assets[key]
        if key in cfg or key in ("I03", "I06"):
            x, y = d[key] if key == "I03" else d[key][0][0]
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
            ), key
        records[key] = dict(
            record,
            mesh=m["mesh"],
            pivot_ue_cm=[round(x, 2) for x in m["location"]],
            model_bounds_cm=[round(x, 2) for x in m["bounds"]],
            model_profile=cfg.get(key),
            model_openings=m["openings"],
            source_triangles=m["triangles"],
        )
    assert len(records) == 88 and set(assets) - set(records) == {"IMoika", "IRoad", "ITrees"}
    result = dict(
        epoch=atlas["epoch"],
        map="/Game/Maps/Petrograd/Main/Petrograd_Blockout",
        attribution=atlas["attribution"],
        sources="Expansion_register.json",
        note="Параметры модели в метрах, габариты и опорные точки FBX в см. Не архивные обмеры. Координата актора может отличаться от центра здания.",
        comparisons=[
            dict(view=v, photo=f"https://russiainphoto.ru/photos/{n}/", subject=t, credit=c, limits=l)
            for v, n, t, c, l in VIEWS
        ],
        positions=records,
    )
    (DOC / "Isaac_register.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


def gallery():
    html = [
        """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Петроград · Исаакиевская площадь</title>
<style>
*{box-sizing:border-box}body{max-width:1420px;margin:auto;background:#f8f5ed;color:#17383f;font:17px/1.53 system-ui;padding:4vw}
a,small{color:#8f3823}header{border-top:5px solid #17383f;padding-top:1.6em}
h1,h2,h3{font:normal clamp(34px,5vw,81px)/1.08 Georgia,serif;margin:.45em 0;letter-spacing:-.03em}
h2{font-size:clamp(28px,3vw,49px);border-top:1px solid;padding-top:1em;margin-top:1.5em}
h3{font-size:28px;margin-top:1.4em}p{max-width:80ch}figure{margin:0}img{display:block;width:100%;height:auto}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px;align-items:center}
figcaption{padding:9px 0 16px;font-size:15px}small{font-weight:600;letter-spacing:.13em}
@media(max-width:740px){.grid{grid-template-columns:1fr}}
</style><header><small>IRONFELIX　 / 　ПЕТРОГРАД　 / 　ЭТАП B</small>
<h1>Исаакиевская площадь</h1>
<p>Конец декабря 1917 года по старому стилю. От Невского через Гороховую к Мойке и Мариинскому дворцу. Выберите кадр для просмотра в полном разрешении.</p>
<a href="../../Docs/Historical/Expansion_1917.html">Атлас</a>　<a href="#walk">Улица</a>　<a href="#compare">Архив</a>　<a href="../../Docs/Historical/Isaac_register.json">88 позиций</a></header>"""
    ]

    def image(name, caption, url=None):
        path = str(name) + ".jpg" if url else "Renders/" + name + ".png"
        if not (SAVED / path).is_file():
            if url:
                return f'<a href="{url}">{escape(caption)}</a>'
            raise FileNotFoundError(path)
        return f'<figure><a href="{url or path}"><img loading="lazy" src="{path}" alt="{escape(caption)}"></a><figcaption>{escape(caption)}</figcaption></figure>'

    if (SAVED / "Renders/Arrival.png").is_file():
        html.append('<h2>От Синего моста к собору</h2>')
        html.append(image("Arrival", "Metal PIE · штатная камера персонажа, вид через Мариинскую площадь"))
    html.append("<h2>Панорама города</h2>")
    html.append(image("PIE_Aerial", "Metal PIE · основная карта, вид с юго-востока"))
    html.append(
        '<div class="grid">'
        + image("PIE_Map", "Metal PIE · границы и соединения")
        + image("Overview", "Blender · изолированная геометрия сектора B")
        + "</div>"
    )
    html.append(
        '<h2 id="walk">С уровня улицы</h2><p>Unreal Engine 5.9, Metal PIE. Камера на высоте 1,67 м. Здесь сохранены освещение и материалы основной карты.</p><div class="grid">'
    )
    for key, title in [
        ("Cheka", "Гороховая, 2 · ВЧК"),
        ("Gorokh", "Перспектива Гороховой"),
        ("Red", "Красный мост"),
        ("Blue", "Синий мост"),
        ("Square", "Со стороны Мойки"),
        ("Cathedral", "Собор вблизи"),
        ("Horse", "Монумент"),
        ("Mariinsky", "Мариинская площадь"),
    ]:
        html.append(image("PIE_" + key, title))
    html.append(
        '</div><h2 id="compare">Пять ориентиров</h2><p>Слева архивные материалы проекта «История России в фотографиях», справа контрольные виды исходной геометрии в Blender. Направления подобраны по деталям архитектуры. Точные параметры исторических камер неизвестны.</p>'
    )
    for i, (v, n, t, c, l) in enumerate(VIEWS, 1):
        html.append(
            f'<h3>0{i}　{t}</h3><div class="grid">'
            + image(n, c, f"https://russiainphoto.ru/photos/{n}/")
            + image(v, "Модель · без финальных текстур")
            + "</div><p>"
            + l
            + "</p>"
        )
    html.append(
        '<h2>Геометрия площади</h2><div class="grid">'
        + image("Square", "Портики, сквер, мост и дворец")
        + image("Dome", "Колоннада и завершение барабана")
        + '</div><p>Подоснова © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · ODbL 1.0</p></html>'
    )
    (SAVED / "Review.html").write_text("\n".join(html))


if __name__ == "__main__":
    import sys

    register()
    if "--register-only" not in sys.argv:
        gallery()
