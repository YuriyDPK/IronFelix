"""Generate the register and a local comparison sheet without redistributing photos."""

from pathlib import Path
from html import escape
import json

root = Path(__file__).resolve().parents[3]
out = root / "Saved/East"
docs = root / "Docs/Historical"
profiles = json.loads(Path(__file__).with_name("east.json").read_text())
photos = {
    "040": "1900-е",
    "050": "1913",
    "057": "1910-е",
    "059": "2004 · современный вид",
    "065": "1900-е",
    "068": "1900-е",
    "072": "1900-е",
    "075": "1900-е",
    "079": "1913",
    "082": "1900-е",
    "kazan": "1900–1902",
    "087": "1910-е",
    "090": "1900-е",
    "093": "2012 · современный вид",
    "094": "1900-е",
    "098": "1900-е",
    "116": "1900-е",
    "118": "1900-е",
    "124": "1900-е",
    "132": "1900-е",
    "134": "1900-е",
    "135": "дата требует сверки",
    "139": "1900-е",
    "142": "1910-е",
    "149": "проект 1901",
    "156": "1916",
    "160": "начало 1910-х",
}


def source(c):
    return "https://culture.wikireading.ru/" + str(c["page"])


def ref(c):
    return "https://russiainphoto.ru/photos/8927/" if c["photo"] == "kazan" else source(c)


def register():
    lines = [
        """# Невский проспект от Полицейского моста до Садовой

[План](East_plan.svg) · [Источники и границы точности](East_sources.md) · [Локальная галерея](../../Saved/East/Review.html) · [Западная часть](Nevsky_CD.md)

32 профиля описывают лицевые корпуса и ансамбли. Идентификаторы E относятся к сектору, числа соответствуют адресам на Невском. OSM указывает на современную опору плана. В колонке «Ритм» приведены параметры модели в метрах по ярусам и число основных осей. Это оценки, а не обмеры. Для уникальных форм определяющей служит геометрия Blender.

**B** — известен характерный исторический вид или размеры, детали оценочные. **C** — существенно неопределённые части, более поздняя опора или неполный вид. Дата иллюстрации приводится по подписи в источнике. Дореволюционное фото само по себе не подтверждает состояние на конкретный день 1917 года.

| ID · план | Здание и история | Тип | Вид | Ритм модели | Доверие и отклонения |
|---|---|---|---|---|---|"""
    ]
    for k, c in profiles.items():
        osm = c["osm"]
        url = "https://www.openstreetmap.org/" + ("way" if osm[0] == "w" else "relation") + "/" + osm[1:]
        pic = c["photo"]
        view = f"[{photos[pic]}]({ref(c)})" if pic else "нет снимка"
        rhythm = " + ".join(str(h) for h in c["storeys"]) + " / " + str(c["axes"])
        if k in ("EKazan", "ERows", "E35"):
            rhythm = "индивидуальная форма"
        lines.append(
            f'| [{k}]({url}) | [{c["name"]}]({source(c)}) | {c["category"]} | {view} | {rhythm} | {c["confidence"]} · {c["note"]} |'
        )
    (docs / "East_1917.md").write_text("\n".join(lines) + "\n")


def image(p, label):
    if not p or not p.exists():
        return ""
    src = escape(p.relative_to(out).as_posix())
    return f'<figure><a href="{src}"><img loading="lazy" src="{src}" alt="{escape(label)}"></a><figcaption>{escape(label)}</figcaption></figure>'


def render(name, label):
    return image(out / "Renders" / (name + ".png"), label)


def gallery():
    out.mkdir(parents=True, exist_ok=True)
    parts = [
        """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Невский · Мойка — Садовая</title>
<style>body{background:#f4f1eb;color:#1b3439;max-width:1280px;margin:4vw auto;padding:0 4vw;font:17px/1.5 system-ui}h1,h2{font:normal clamp(32px,4.4vw,70px)/1.07 Georgia;margin:20px 0}h2{font-size:clamp(25px,3vw,44px)}a{color:#88442d}section{border-top:1px solid #b2b4a9;margin-top:45px;padding:15px 0}div{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(410px,100%),1fr));gap:18px}figure{margin:0}img{display:block;width:100%;height:auto}div img{aspect-ratio:1.55;object-fit:contain;background:#e6e2d9}figcaption,small{font-size:14px}figcaption{padding:9px 0 16px}p{max-width:80ch}</style>
<main><small>IRONFELIX　 /　 ПЕТРОГРАД　 /　 1917　　　01</small><h1>Невский проспект<br>от Мойки до Садовой</h1>
<p>Архитектурный макет. Сравните силуэт, ритм проёмов и форму кровли. Точки съёмки подобраны приблизительно. Нажмите на изображение для полного размера.</p><a href="#pie">Перейти к кадрам из игры ↓</a>""",
        render("Overview", "План участка с высоты · Blender · Невский идёт слева направо"),
    ]
    for key, name, feature in [
        ("EKazan", "Kazan", "Купол, фронтон и изгиб четырёх рядов колонн"),
        ("E28", "Singer", "Башня с глобусом и скруглённый угол у моста"),
        ("E35", "Gostiny", "Двойная галерея и центральный акцент Невской линии"),
        ("E17", "Stroganov", "Центральный ризалит и парные колонны"),
        ("E21", "Mertens", "Три арочных витрины"),
        ("EPeter", "Peter", "Две башни в глубине участка"),
        ("E48", "Passage", "Центральный фронтон и ритм окон"),
    ]:
        c = profiles[key]
        n = c["photo"]
        p = out / "kazan.jpg" if n == "kazan" else next(out.glob(f"*_i_{n}.jpg"), None)
        parts.extend(
            [
                f'<section><small>{key}　/　{c["category"]}　·　{c["confidence"]}</small><h2>{escape(c["name"])}</h2><p>{feature}. {escape(c["note"])}</p><div>',
                image(p, "Фото · " + photos[n]),
                render(name, "Макет · Blender"),
                f'</div><a href="{ref(c)}">Источник изображения</a> · <a href="{source(c)}">История здания</a></section>',
            ]
        )
    parts.append("<section><h2>Площадь и линия застройки</h2><div>")
    for n, label in [
        ("Square", "Казанская площадь"),
        ("Canal", "Екатерининский канал"),
        ("Duma", "Городская дума"),
        ("Gallery", "Галерея Гостиного двора"),
    ]:
        parts.append(render(n, label + " · Blender"))
    parts.append('</div></section><section id="pie"><h2>Unreal Engine · PIE</h2><div>')
    for n, label in [
        ("Player", "Исходная точка с персонажем"),
        ("Seam", "От Полицейского моста"),
        ("Kazan", "Казанский собор"),
        ("Singer", "Дом Зингера"),
        ("Gostiny", "Большой Гостиный двор"),
        ("Duma", "В сторону Думы"),
        ("Colonnade", "Колоннада"),
        ("Canal", "Казанский мост"),
        ("Arcade", "Галерея"),
        ("West", "К Мойке"),
    ]:
        parts.append(render("PIE_" + n, label))
    parts.append(
        '</div></section><small>Планировка © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · ODbL 1.0. Фото для локальной сверки, права у соответствующих владельцев.</small></main></html>'
    )
    (out / "Review.html").write_text("\n".join(parts) + "\n")


if __name__ == "__main__":
    register()
    gallery()
