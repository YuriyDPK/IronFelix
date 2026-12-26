"""Local-only comparisons to the historical catalogue. No reference embedded in assets."""

from html import escape
from pathlib import Path
import json
from hashlib import sha256

out = Path(__file__).resolve().parents[3] / "Saved/Admiralty"
refs = out / "Refs"
gallery = out / "Renders"
photos = {p["cid"]: p for p in json.loads((refs / "photos.json").read_text())}

views = [
    (
        "Gate",
        "Проезд со стороны сада",
        114060,
        "Сравните ширину простенка между нимфами и аркой, высоту пят, парные Славы и венки. На снимке створки в глубине закрыты. В модели они раскрыты. Рисунок трофеев и металлической решётки приближённый.",
    ),
    (
        "Tower",
        "Башня и игла",
        114061,
        "Горизонтали обмеров проходят через венчающий карниз на 16,51 м, пол колоннады на 23,09 м и основание шпиля на 44,08 м. Вершина кораблика находится на 72 м. Часы и направление флюгера условны.",
    ),
    (
        "Portico",
        "Западный портик со стороны сада",
        2116854,
        "Двенадцать колонн над тремя дверями. Козырёк, крест и две ниши сверены с фотографией 1906 года. Иконопись оставлена без реконструкции. Сюжет тимпана передан в общих чертах.",
    ),
    (
        "Neva",
        "Восточный павильон от Невы",
        1063002,
        "Два крыла с пятью колоннами и арка между ними. На крыше три дельфина и флагшток. Пьедесталы уже пусты. Обрамляющие дома набережной и вода находятся вне контура этой библиотеки.",
    ),
    (
        "Court",
        "Дворы, переход и кровли",
        301603,
        "Общий вид с реки раскрывает оба ряда корпусов. На фотографии с башни виден только восточный двор. Сопоставляются трубы, скаты и крытый переход. Планировка западных мастерских и проёмы дворов предположительны.",
    ),
]
style = """
*{box-sizing:border-box}body{background:#f4f1e9;color:#262d2f;margin:auto;max-width:1680px;padding:3.5vw;font:17px/1.53 -apple-system,sans-serif}
header{padding-top:2rem}h1,h2{font:normal clamp(32px,4vw,70px)/1.07 Georgia,serif;margin:.5em 0;letter-spacing:-.02em}h2{font-size:clamp(26px,3vw,47px)}
a{color:#754729}nav{display:flex;flex-wrap:wrap;gap:1em;padding:1.2em 0}
p{max-width:82ch}.kicker,small{font-size:13px;font-weight:600;letter-spacing:.07em;color:#844c28}section{border-top:1px solid #b5ab95;margin-top:3em;padding-top:1em}
.grid{display:grid;grid-template-columns:4fr 6fr;align-items:start;gap:18px}img{width:100%;height:auto;display:block;margin-bottom:12px}
figure{margin:0}figcaption{font-size:14px}footer{margin-top:5em;border-top:1px solid #b5ab95;padding:1.4em 0}
@media(max-width:780px){.grid{grid-template-columns:1fr}body{padding:18px}}
"""
page = (
    f"""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Адмиралтейство • сравнение</title><style>{style}</style>
<header><div class="kicker">IRONFELIX　 /　 AD17　 /　 ПЕТРОГРАД</div>
<h1>Главное Адмиралтейство</h1>
<p>Конец декабря 1917 года по старому стилю. Архивные виды и пять рендеров Blender Cycles. Положение камер приблизительное. Нейтральная плоскость служит для проверки контакта с землёй. На снимках модели нет города и игрового освещения.</p></header>
<nav>"""
    + "".join(
        f'<a href="#{key}">{i:02} · {title}</a>'
        for i, (key, title, _, _) in enumerate(views, 1)
    )
    + "</nav>"
)
for i, (key, title, cid, description) in enumerate(views, 1):
    p = photos[cid]
    assert sha256((refs / p["image"]).read_bytes()).hexdigest() == p["sha256"]
    assert (gallery / (key + ".png")).stat().st_size > 10000
    image = "Refs/" + p["image"]
    render = "Renders/" + key + ".png"
    page += f'''<section id="{key}"><small>{i:02} / 05</small><h2>{title}</h2><div class="grid">
    <figure><a href="{image}"><img alt="{escape(p["subject"])}" src="{image}"></a><figcaption>{escape(p["date"])} · {escape(p["credit"])} · <a href="{escape(p["url"])}">PastVu № {cid}</a></figcaption></figure>
    <figure><a href="{render}"><img alt="{title}" src="{render}"></a><figcaption>AD17 · <a href="{render}">Полное разрешение</a></figcaption></figure>
    </div><p>{description}</p></section>'''
page += """<footer><a href="Refs/index.html">20 снимков и атрибуция</a> · <a href="../../Docs/Historical/AdmiraltySources.md">Источники</a> · <a href="layout.json">Манифест</a>
<p>Снимки и сканы для внутренней сверки. Право публикации подлежит отдельной проверке. Привязка © OpenStreetMap contributors, ODbL 1.0.</p></footer></html>"""
(out / "Compare.html").write_text(page)
print("AD17_COMPARE", len(views))
