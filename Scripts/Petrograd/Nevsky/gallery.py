"""Generate the durable discrepancy ledger and a private, local comparison sheet."""

from html import escape
from plan import load, DOCS

out = DOCS.parents[1] / "Saved/Nevsky"
out.mkdir(parents=True, exist_ok=True)
history = load("history.json")
profiles = load("profiles.json")
pages = dict(
    zip(
        (
            "01",
            "03",
            "05",
            "07-09",
            "11",
            "13",
            "15",
            "02",
            "04",
            "06",
            "08",
            "10",
            "12",
            "14",
            "16",
            "18",
        ),
        range(16305, 16321),
    )
)
f1 = "https://russiainphoto.ru/photos/21475/"
f2 = "https://russiainphoto.ru/photos/237969/"
bank = "https://finlibrary.ru/files/original/085d2670b23510e8967e89d7012c72da02902f64.pdf#page=20"
ledger = [
    """# Невский проспект в 1917 году · ведомость расхождений C–D

[План](Nevsky_1917.md) · [источники A–B](sources.md) · [локальные пары видов](../../Saved/Nevsky/Review.html)

В таблице приведены параметры модели. Числа описывают рабочую гипотезу. Исторический обмер этажей, число осей, ширина витрин и проходов, профили карнизов, радиусы, отметки воды и коньков не установлены. Оси указаны для основной лицевой плоскости. Высоты этажей перечислены снизу вверх в метрах от условного основания +0,12 м. У №7–9 второй ряд аркады удвоен. №1 имеет отдельный скруглённый участок.

Прямые ссылки ведут к иллюстрированным главам по адресам. Снимки относятся к разным датам. Для №1, 2, 3, 4 и 12 нет отдельной фотографии, надёжно показывающей весь нужный фасад после последних изменений к 1917 году. Для №6 виден фрагмент. №14 показан только для проверки отсутствия старого дома. Современные изображения используются для сравнения, их даты указаны.

| Адрес и глава | Этажей в модели | Высоты, м | Осей | Вид, основание и расхождения |
|---|---:|---|---:|---|"""
]
html = [
    """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Невский · архитектурная сверка</title>
<style>
*{box-sizing:border-box}body{max-width:1450px;margin:auto;padding:3vw;background:#f6f3eb;color:#213b42;font:17px/1.5 system-ui}
h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.15}h1{font-size:clamp(36px,6vw,82px);margin:.3em 0}h2{font-size:32px}
section{padding:26px 0;border-top:1px solid #b5b7aa;scroll-margin-top:76px}a{color:#8e351d}nav{position:sticky;top:0;background:#f6f3eb;padding:12px 0;display:flex;gap:14px;overflow:auto;white-space:nowrap;z-index:1}
figure{margin:0}img{width:100%;display:block;background:#e6e3da}figcaption,small{font-size:14px;letter-spacing:.03em}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:15px;margin-bottom:20px}.pair img{aspect-ratio:1.56;object-fit:contain}
p{max-width:95ch}summary{cursor:pointer;color:#8e351d}details img{max-width:1060px;margin:12px auto}
@media(max-width:720px){.pair{grid-template-columns:1fr}}
</style><body><small>IRONFELIX　 /　 ПЕТРОГРАД　 /　 07 C–D</small><h1>Невский проспект, 1917</h1>
<p>От Адмиралтейского проспекта до Мойки. Предварительная реконструкция в масштабе 1:1. Архивные виды и модель сопоставлены визуально, без калибровки объектива. Нажмите на изображение для просмотра оригинала.</p>
<a href="../../Docs/Historical/Nevsky_1917.html">План участков</a> · © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · ODbL
<nav><a href="#pie">В игре</a><a href="#pairs">Ориентиры</a>"""
]
html += [f'<a href="#n{k}">{k}</a>' for k in profiles]


def image(src, title, url=None):
    if not (out / src).is_file():
        return f'<p>Локальный вид отсутствует. <a href="{url or src}">{escape(title)}</a></p>'
    return f'<figure><a href="{src}"><img loading="lazy" src="{src}" alt="{escape(title)}"></a><figcaption><a href="{url or src}">{escape(title)}</a></figcaption></figure>'


def view(key, title):
    return image("Renders/" + key + ".png", title)


def pair(a, b):
    return '<div class="pair">' + a + b + "</div>"


html += [
    "</nav>",
    view("Overview", "Blender · весь участок, Мойка справа"),
    '<section id="pie"><h2>Unreal Engine · Metal PIE</h2>',
]
for a, b, x, y in [
    ("Player", "Bank", "Исходная точка с персонажем", "Банк Вавельберга"),
    ("West", "East", "К Адмиралтейству", "В сторону Мойки"),
    ("Bridge", "Kotomin", "Полицейский мост", "Со стороны реки"),
]:
    html.append(pair(view("PIE_" + a, x), view("PIE_" + b, y)))
html += [
    '</section><section id="pairs"><h2>Исторические виды и модель Blender</h2>',
    pair(
        image("start.jpg", "F1 · 1900–1907, до перестроек", f1),
        view("Admiralty", "Перспектива к Адмиралтейству. Шпиль вне участка"),
    ),
    pair(
        image("bridge.jpg", "F2 · 1903, до расширения моста", f2),
        view("Kotomin", "Дом Котомина от моста"),
    ),
    pair(
        image("387654_6_i_010.jpg", "Торговый банк · 1914, также см. с. 20", bank),
        view("Wawelberg", "Угловой портал. Шаг простенков приближён"),
    ),
    pair(view("Bridge", "В сторону моста"), view("Moika", "Набережная и пролёт")),
    "</section>",
]
for k, c in profiles.items():
    addr, name, note, _, _ = history["NEV-" + k]
    title = addr + " · " + name
    url = "https://culture.wikireading.ru/" + str(pages[k])
    levels = " / ".join(str(v) for v in c.get("storeys", [])) or "—"
    num = c.get("axes", "—")
    ledger.append(
        f"| [{title}]({url}) | {len(c.get('storeys',[])) or '—'} | {levels} | {num} | {c['limit']} |"
    )
    photo = c["ref"]
    src = "start.jpg" if photo == "start" else "387654_" + photo + ".jpg"
    caption = {
        "01": "1901 · предшественник",
        "02": "F1 · общий вид",
        "03": "2004 · современный вид",
        "04": "F1 · общий вид",
        "05": "В книге датировано 1903, спорно",
        "06": "1897 · фрагмент",
        "07-09": "1914",
        "12": "До строительства банка",
        "14": "До сноса",
        "16": "1900-е · дата перестройки требует сверки",
    }.get(k, "1900-е")
    match = (
        "Match_" + k
        if k in ("05", "08", "10", "11", "13", "15", "16", "18")
        else ("Wawelberg" if k == "07-09" else "Nev_" + k)
    )
    html += [
        f'<section id="n{k}"><small>NEV-{k}　 /　 <a href="{url}">Глава по адресу</a></small><h2>{escape(title)}</h2>',
        pair(
            image(src, caption, f1 if photo == "start" else url),
            view(match, "Модель · " + ("фронтальный вид" if match.startswith("Nev_") else "перспектива")),
        ),
        "<p>" + escape(note) + "</p><p>" + escape(c["limit"]) + "</p>",
    ]
    if k != "14":
        html.append(f"<p>Проектные высоты, м　{levels}　 ·　 Осей　{num}</p>")
    if match != "Nev_" + k:
        html.append(
            "<details><summary>Посмотреть фасад целиком</summary>"
            + view("Nev_" + k, title)
            + "</details>"
        )
    html.append("</section>")
ledger += [
    f"""
### Контрольные точки

- [Вид от начала проспекта F1]({f1}) и [вид на №18 F2]({f2}) дают перспективу рядов. Второй снимок старше расширения моста. [Банк Вавельберга]({bank}) показан на с. 20. Повтор одного изображения в двух изданиях не считается независимым свидетельством.
- Участок Мойки обрезан границами модели. Берега и ширина моста взяты по современному плану. Высота арки, рисунок решётки, выносы тротуаров, профиль откоса и глубина воды условны. Подмостовое пространство не предназначено для движения.
- Дворы воспроизведены по имеющимся кольцам и вырезам. Замкнутых дворов нет там, где их не даёт подоснова. №15 имеет условный просвет. Выходы во дворы №3 и №5 моделируют проходы для игры. Их местоположение и размеры требуют подтверждения.
- Вдоль лицевых стен применены хорды. Общая стена №4 и №6 выровнена по №6, расхождение исходных линий около 0,11 м. Ширина улицы по фасадам следует плану. Точные отметки мостовой, мелкие переломы, скаты и брандмауэры требуют обмеров. Модель не включает фоновую застройку за границами реестра, шпиль Адмиралтейства, вывески или скульптуры.
"""
]
(DOCS / "Nevsky_CD.md").write_text("\n".join(ledger).strip() + "\n")
(out / "Review.html").write_text("\n".join(html) + "</body></html>\n")
