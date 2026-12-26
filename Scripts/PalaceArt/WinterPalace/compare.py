"""Local contact sheets for review. Reference photos stay outside Content and Git."""

from pathlib import Path
from html import escape
import json, sys

out = Path(__file__).resolve().parents[3] / "Saved/WinterPalace"
game = sorted(
    (out / (sys.argv[1] if len(sys.argv) > 1 else "Final")).glob("ScreenShot*.png")
)[-1]
pairs = [
    (
        "Главный въезд",
        "../Palace/219435.jpg",
        "26 октября 1917 · И. Кобозев · Союз фотохудожников России",
        "Gates.png",
        "Рендер Blender · вход со стороны площади",
        "Сверяйте отношение ширины арок и пары колонн. В игре створки средней арки открыты для проезда. Вензеля и золочение требуют сверки.",
        "https://russiainphoto.ru/photos/219435/",
    ),
    (
        "Рисунок окон",
        "../Palace/146007.jpg",
        "26 октября 1917 · Пётр Новицкий · МАММ / МДФ",
        "Sash.png",
        "Рендер Blender · правый фланг портика",
        "Сравнение типа переплёта и рельефа под подоконником. На снимке три окна. В пилот входит соседняя с порталом пара, точка съёмки оригинала не установлена.",
        "https://russiainphoto.ru/photos/146007/",
    ),
    (
        "Пропорции портала",
        "Refs/1377779505_winterpalace-07.jpg",
        "Архитектурная Фотограмметрия · обмеры 2008 года",
        "Elevation.png",
        "Рендер Blender · предварительная окраска",
        "Над тремя арками пять окон. Масштаб оценён по публикации и высотам городской модели. Визуализация обмеров показывает современную окраску.",
        "https://photogrammetria.ru/155-arhitekturnye-obmery-ermitazh-yuzhnyy-fasad.html",
    ),
    (
        "Часы и скульптуры",
        "Refs/thumbs/attic.jpg",
        "Фрагмент современной панорамы · Wikimedia Commons",
        "Gable.png",
        "Рендер Blender · фронтон крупно",
        "Сопоставление силуэта. Лица и драпировки упрощены. Рельеф под часами и состояние навершия в декабре 1917 года требуют уточнения.",
        "https://commons.wikimedia.org/wiki/File:Ermitage_South_facade_Saint_Petersburg.jpg",
    ),
    (
        "Вид из игры",
        "Before/view.png",
        "До · Petrograd_Blockout",
        game.relative_to(out).as_posix(),
        "После · Petrograd_Blockout",
        "Два запуска -game. Одинаковая позиция, направление взгляда и профиль Apple M4.",
        "Before/view.png",
    ),
]
page = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Зимний дворец · IronFelix</title><style>
*{box-sizing:border-box}body{margin:0 auto;background:#eeeae0;color:#27211f;max-width:1550px;padding:4vw;font:16px/1.46 system-ui}header{font-weight:600;letter-spacing:.14em;color:#853422}h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.04}h1{font-size:clamp(36px,5.2vw,86px);margin:18px 0 25px}h2{font-size:clamp(26px,3vw,48px);margin:20px 0}article{border-top:1px solid #ac9f8c;margin-top:3em}section{display:grid;grid-template-columns:1fr 1fr;gap:1em;align-items:center}figure{margin:0}img{width:100%;display:block}figcaption{font-size:.88em;margin:8px 0;color:#663e33}p{max-width:78ch}a{color:inherit}small{color:#953922;font:14px system-ui;letter-spacing:.1em;vertical-align:middle;margin-right:1em}@media(max-width:720px){section{grid-template-columns:1fr}}</style>
<header>IRONFELIX　 /　 ПЕТРОГРАД　 /　 12.1917</header><h1>Зимний дворец</h1><p>Южный портик со стороны Дворцовой площади. Ракурсы подобраны по видимым ориентирам. Для полного размера нажмите на кадр.</p>"""
for i, (title, a, cap, b, label, note, src) in enumerate(pairs, 1):
    assert (out / a).exists() and (out / b).exists()
    page += f'<article><h2><small>0{i}</small>{title}</h2><section><figure><a href="{a}"><img alt="{cap}" src="{a}"></a><figcaption><a href="{src}">{cap}</a></figcaption></figure><figure><a href="{b}"><img alt="{label}" src="{b}"></a><figcaption>{label}</figcaption></figure></section><p>{escape(note)}</p></article>'
page += "<article><h2><small>06</small>С уровня глаз в Unreal Engine</h2><p>Petrograd_Blockout · камеры на высоте от 1,66 до 1,73 м. Для сравнения с архивом крупные планы сняты с площади.</p>"
for image, caption in [
    ("SouthEye", "Центр фасада и оба стыка с прежней застройкой"),
    ("Gate1917", "Пролёты, парные колонны и балкон"),
    ("Windows1917", "Переплёты, маскароны и раковины"),
    ("Detail", "Капители, карнизы и фронтон"),
    ("Ironwork", "Решётка бокового проезда"),
]:
    assert (out / (image + ".png")).is_file()
    if image == "Gate1917":
        page += "<section>"
    page += f'<figure><a href="{image}.png"><img loading="lazy" alt="{caption}" src="{image}.png"></a><figcaption>{caption}</figcaption></figure>'
page += """</section></article><article><h2><small>07</small>Фотографии деталей</h2>
<p>Современные снимки помогают прочесть форму. Зелёную окраску и реставрационные детали нельзя автоматически переносить в 1917 год. Для каждого кадра доступны оригинал и сведения об авторе и лицензии.</p><ul>"""
survey = json.loads(Path(__file__).with_name("survey.json").read_text())
commons = [s for s in survey["references"] if "commons.wikimedia.org" in s]
subjects = [
    "Свод проезда",
    "Воротная решётка",
    "Наличник и подоконный рельеф",
    "Южный фасад с площади",
    "Волюты и лепнина",
    "Главный въезд",
    "Пластика декора",
    "Панорама фасада в полном разрешении",
    "Капители, аттик и фигуры над часами",
]
assert len(commons) == len(subjects)
for i, subject in enumerate(subjects):
    photo = f"Refs/ref{i}.jpg"
    url = escape(commons[i])
    target = photo if (out / photo).is_file() else url
    page += f'<li><a href="{target}">{subject}</a> · <a href="{url}">Wikimedia Commons</a></li>'
(out / "Compare.html").write_text(page + "</ul></article></html>")
