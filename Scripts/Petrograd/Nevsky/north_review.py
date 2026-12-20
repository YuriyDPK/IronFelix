"""Generate a local review from real captures. Missing or partial runs fail closed."""

import csv
from html import escape
import json
from math import isfinite, ceil
from pathlib import Path
import re
from statistics import mean

ROOT = Path(__file__).resolve().parents[3]
SAVED = ROOT / "Saved"
WORK = SAVED / "Castle"
VIEWS = {
    "CastleApproach": "Площадь у замка",
    "Panteleimon": "Пантелеймоновский мост",
    "Field": "Марсово поле",
    "Garden": "Летний сад",
    "Million": "Миллионная улица",
    "Saltykov": "Дворы дома Салтыкова",
    "SaltTown": "Соляной городок",
    "Voskresensky": "Южный вход в замок",
    "Courtyard": "Восьмиугольный двор",
    "Summer": "Летний дворец",
    "Canal": "Верхний Лебяжий мост",
    "Laundry": "Прачечный мост",
    "Engineer": "Первый Инженерный мост",
    "Sadovy": "Михайловский мост",
    "Lower": "Нижний Лебяжий мост",
}
VISTAS = {
    "NorthOverview": "Панорама участка",
    "CastleAerial": "Инженерный замок",
    "SouthClose": "Южный портик",
    "CastleNorth": "Терраса над Мойкой",
    "NorthIsland": "Стрелка Фонтанки и Мойки",
    "NorthGarden": "Летний сад",
    "NorthField": "Открытое поле",
    "NorthMillion": "Кварталы Миллионной",
    "Saltykov": "Ось двух подворотен",
}
ARCHIVE = {
    "SouthClose": (
        "https://igardens.ru/mikhailovsky_castle/",
        "Вид из собрания Русского музея. Сравнить портал и подход без современного канала.",
    ),
    "CastleNorth": (
        "https://www.hellopiter.ru/Mihajlovsky_lock_photo_old.html",
        "Старые виды замка. Сравнить выступы северного фасада и лестницу.",
    ),
    "NorthField": (
        "https://www.prlib.ru/item/680147",
        "Марсово поле в 1917 году. Положение земляных насыпей приблизительное.",
    ),
    "NorthGarden": (
        "https://igardens.ru/счастливое-спасение-у-летнего-сада/",
        "Ограда и часовня. Размеры часовни требуют обмеров.",
    ),
    "NorthMillion": (
        "https://walkspb.ru/istoriya-peterburga/zd/dvortsovaya12-16",
        "История смежных участков набережной. Высоты и разбиение фасадов предварительные.",
    ),
}


def stats(file):
    csv.field_size_limit(10000000)
    keys = ("FrameTime", "GameThreadTime", "RenderThreadTime", "GPUTime", "PhysicalUsedMB")
    values = {k: [] for k in keys}
    with file.open(encoding="utf-8-sig") as src:
        for row in csv.DictReader(src):
            for key, seq in values.items():
                try:
                    value = float(row[key])
                except (TypeError, KeyError, ValueError):
                    continue
                if isfinite(value) and value > 0:
                    seq.append(value)
    times = values["FrameTime"]
    assert times and all(values.values()), file
    return dict(
        csv=file.name,
        n=len(times),
        fps=round(1000 / mean(times), 2),
        p95=round(sorted(times)[ceil(0.95 * len(times)) - 1], 2),
        **{k: round(mean(seq), 6 if k == "RenderThreadTime" else 2) for k, seq in values.items()},
    )


def capture(name):
    log = (SAVED / "Logs" / (name + ".log")).read_text(errors="replace")
    matches = re.findall(r"Writing CSV to file.*?/(Profile[^\n]+?\.csv)", log)
    labels = re.findall(r"NORTH_SAMPLE \w+ (\w+)", log)
    assert len(matches) == 4 and labels == list(VIEWS)[:4] and "CASTLE_PIE_ERROR" not in log
    expected = list(VIEWS)[:4] if name == "NorthBefore" else list(VIEWS)
    floors = re.findall(r"CASTLE_PIE_FLOOR (\w+) .*? (True|False)", log)
    paths = re.findall(r"CASTLE_PIE_PATH (\w+) (True|False)", log)
    assert [key for key, _ in floors] == [key for key in expected for _ in range(2)]
    assert [key for key, _ in paths] == expected
    assert f"CASTLE_PIE_RESULT {3 * len(expected)} " in log
    size = re.search(r"CASTLE_PIE_PLAYER \S+ (\([0-9, ]+\))", log).group(1)
    return dict(
        resolution=size,
        views={k: stats(SAVED / "Profiling/CSV" / f) for k, f in zip(labels, matches)},
        paths=dict(paths),
        missed=re.findall(r"CASTLE_PIE_FLOOR (.*?False)", log),
        vsm=len(re.findall(
            r"Non.Nanite Marking Job Queue overflow|\[VSM\] Переполнение очереди заданий для маркировки \(кроме Nanite\)",
            log, re.I,
        )),
    )


def page():
    before, after = capture("NorthBefore"), capture("NorthAfter")
    assert before["resolution"] == after["resolution"]
    detail = (SAVED / "Logs/NorthDetail.log").read_text(errors="replace")
    assert "CASTLE_PIE_RESULT 9 " in detail and "CASTLE_PIE_ERROR" not in detail
    assert "CASTLE_PIE_PATH PalaceSouth True" in detail
    assert detail.count("CASTLE_PIE_FLOOR PalaceSouth ") == 2 and not re.search(
        r"CASTLE_PIE_FLOOR PalaceSouth .*False", detail
    )
    early = re.findall(r"CASTLE_PIE_FLOOR Summer .*?False", detail)
    (WORK / "metrics.json").write_text(json.dumps(dict(before=before, after=after), indent=2))
    tables = []
    for key in before["views"]:
        for title, run in (("До", before), ("После", after)):
            entry = run["views"][key]
            row = [VIEWS[key], title] + [
                ("н/д" if entry[k] < 0.01 else round(entry[k], 2)) if k == "RenderThreadTime" else entry[k]
                for k in (
                    "fps",
                    "FrameTime",
                    "p95",
                    "GameThreadTime",
                    "RenderThreadTime",
                    "GPUTime",
                    "PhysicalUsedMB",
                    "n",
                )
            ]
            print(" | ".join(map(str, row)))
            tables.append("<tr>" + "".join("<td>" + str(k) + "</td>" for k in row) + "</tr>")

    def picture(file, title, group):
        dest = group + "/" + file + ".png"
        assert (WORK / dest).is_file(), dest
        return f'<a href="{dest}"><img loading="lazy" src="{dest}" alt="{escape(title)}"></a>'

    html = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Петроград · Северная часть</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:3vw;max-width:1480px;background:#efece3;color:#202627;font:16px/1.5 system-ui}
h1,h2{font:normal clamp(32px,4vw,70px)/1.07 Georgia;margin:20px 0}h2{font-size:clamp(28px,3vw,44px);margin-top:54px}
h3{font-weight:520;margin:22px 0 7px}b,small{font-size:13px;font-weight:650;letter-spacing:1px;color:#8a4228}
a{color:#7d3925}img{width:100%;display:block;border-radius:4px}p{max-width:78ch}section{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
article:first-child.wide{grid-column:1/-1}nav{display:flex;flex-wrap:wrap;gap:25px;border-block:1px solid #bbb4a5;padding:12px 0}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{padding:9px;text-align:right;white-space:nowrap}td:first-child,th:first-child{text-align:left}
tr:nth-child(even){background:#e2ded1}th{border-bottom:1px solid #555}@media(max-width:780px){section{grid-template-columns:1fr}}
</style>
<b>IRONFELIX &nbsp; / &nbsp; ДЕКАБРЬ 1917 &nbsp; / &nbsp; ПРЕДВАРИТЕЛЬНАЯ МОДЕЛЬ</b>
<h1>Петроград от замка до Невы</h1>
<p>Основной уровень Petrograd_Blockout. Откройте снимок, чтобы рассмотреть его в полном размере. Дата среза указана по старому стилю.</p>
<nav><a href="#diff">До и после</a><a href="#street">Улицы и дворы</a><a href="#aerial">Геометрия и источники</a><a href="#fps">Замеры M4</a></nav>
<h2 id="diff">До и после в Unreal Engine</h2>
<p>Одна и та же позиция камеры. На исходной карте в двух северных точках отсутствовала поверхность. Эти позиции показывают новое покрытие и не подходят для оценки выигрыша FPS.</p>"""
    for key in before["views"]:
        html += f"<h3>{VIEWS[key]}</h3><section>"
        for title, group in (("ДО", "before"), ("ПОСЛЕ", "review")):
            html += (
                f"<article><small>{title}</small>"
                + picture(key + "_main", VIEWS[key], group)
                + "</article>"
            )
        html += "</section>"
    failed = [VIEWS[key] for key, value in after["paths"].items() if value == "False"]
    html += '<h2 id="street">Уровень глаз · Metal PIE</h2>'
    html += (
        f'<p>Локальные пути NavMesh после обновления — {len(VIEWS)-len(failed)} из {len(VIEWS)}. '
        f'Проверки поверхности без попадания — {len(after["missed"])}. '
        'Камера перемещалась между точками. Сквозная поездка требует отдельной проверки.</p>'
    )
    if failed:
        html += '<p>Неполные или недоступные пути — ' + ', '.join(failed) + '.</p>'
    html += (
        '<p>Для Летнего дворца выбран южный фасад после загрузки. Дополнительный вид Соляного городка '
        'снят с Фонтанки, камера над водой. Эти два ракурса не входят в четыре замера и 15 основных путей.</p>'
    )
    if early:
        html += (
            f'<details><summary>Задержка стриминга у Летнего дворца · {len(early)} промаха при повторной съёмке</summary>'
            '<p>При дальнем переносе персонажа мир ещё подгружался. В этой точке Recast уже вернул маршрут, '
            'хотя проверка коллизии ещё не нашла поверхность. Технический кадр до загрузки показан ниже.</p>'
            + picture("Summer_main", "До загрузки ячейки", "detail") + '</details>'
        )
    html += "<section>"
    for key, title in list(VIEWS.items())[4:]:
        if key == "Summer":
            html += "<article><h3>Южный фасад Летнего дворца</h3>" + picture("PalaceSouth_main", title, "detail") + "</article>"
        else:
            html += f"<article><h3>{title}</h3>" + picture(key + "_main", title, "review") + "</article>"
    html += "<article><h3>Соляной городок с Фонтанки</h3>" + picture("SaltQuay_main", "Соляной городок", "detail") + "</article>"
    html += '</section><h2 id="aerial">Модель и исторические ориентиры</h2><p>Здесь показана исходная геометрия Blender только северного сектора. Остальной город на этих видах скрыт. Ссылки открывают страницы источников. Привязка фасадов по фото пока приблизительная.</p><section>'
    for key, title in VISTAS.items():
        html += f'<article class="wide"><h3>{title}</h3>' + picture(key, title, "Renders")
        if key in ARCHIVE:
            url, text = ARCHIVE[key]
            html += f'<p><a href="{url}">Источник</a> · {text}</p>'
        html += "</article>"
    html += (
        f"""</section><h2 id="fps">Apple M4 · Metal PIE</h2>
<p>Окно {before['resolution']}, Screen Percentage 75%. Фиксированный вид, прогрев 10 с, запись около 6 с. Время в миллисекундах, память процесса редактора в МиБ. Одна серия на вид.</p>
<div style="overflow:auto"><table><thead><tr><th>Точка</th><th>Серия</th><th>FPS</th><th>Кадр</th><th>p95</th><th>GT</th><th>RT</th><th>GPU</th><th>Память</th><th>Кадры</th></tr></thead><tbody>"""
        + "".join(tables)
        + f"""</tbody></table></div>
<p>н/д — среднее RenderThreadTime в CSV ниже 0,01 мс, что не позволяет оценить полное время этого потока в сцене. Исходные средние доступны в <a href="metrics.json">metrics.json</a>.</p>
<p>Предупреждения VSM о переполнении очереди для геометрии без Nanite за весь сеанс — {before['vsm']} до и {after['vsm']} после.
Продолжительность сессий разная. Счётчик сообщений не даёт частоты переполнения по кадрам.</p>
<p>Контуры © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · ODbL 1.0</p></html>"""
    )
    (WORK / "Review.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    page()
