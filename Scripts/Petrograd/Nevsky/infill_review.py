"""Join the recorded sessions, not synthetic timings. All image links stay local."""

import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from html import escape
from north_review import SAVED, WORK, VIEWS, stats

OUT = SAVED / "Infill"
NEW = {
    "SummerArrival": "Летний дворец после подгрузки",
    "Sadovaya": "Садовая улица",
    "Guards": "Торговый дом на углу Волынского переулка",
    "Maria": "Церковь Святой Марии",
    "Volyn": "Волынский переулок",
    "Quay": "Набережная Мойки",
    "Volkonsky": "Подход к дому Волконских",
    "Courts": "Двор со стороны Мойки",
    "Konyushennaya": "Большая Конюшенная",
    "Archway": "Из двора в проезд",
    "Post": "Въезд у Главного почтамта",
    "Marine": "Большая Морская",
    "Canal": "У Екатерининского канала",
}
PANOS = {
    "Infill": "Участки по обе стороны Мойки",
    "Moika": "Западная сторона квартала",
    "Guards": "Торговый дом Гвардейского экономического общества",
    "Yards": "Дворовые корпуса",
    "Post": "У Почтамта",
    "Canal": "Казанская и канал",
}
SAMPLES = list(VIEWS)[:4]


def street_plan(cameras, titles=NEW, quarters=False):
    """Use the game atlas transform and the positions actually visited in PIE."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Interface"))
    from atlas import en_point, pixel, size
    from infill_plan import LOTS, walls, gate_axis, tunnels, source

    def pos(q):
        return pixel(en_point(*q))

    def path(line):
        return "M" + " ".join("%d,%d" % tuple(pos(p)) for p in line)

    def extent(points):
        xs, ys = zip(*points)
        w = max(540, max(xs) - min(xs) + 230, (max(ys) - min(ys) + 210) * 1.65)
        h = w / 1.65
        return "%d %d %d %d" % ((max(xs) + min(xs) - w) / 2, (max(ys) + min(ys) - h) / 2, w, h)

    districts = {"K": "Волынский", "Q": "Мойка", "M": "Миллионная", "R": "Садовая",
                 "I": "Почтамт", "S": "Казанская"}
    if quarters:
        districts = {"S": "Южная часть", "I": "Исаакиевская", "R": "Садовая",
                     "P": "Дворцовая", "N": "Конюшенные", "T": "У дворца"}
    corners = {k: [] for k in districts}
    shapes, gates = [], []
    for key, desc in LOTS.items():
        if key.startswith("FBlock") != quarters:
            continue
        rings = walls(key)
        corners[desc["district"]].extend(map(pos, rings[0]))
        addr = source()[desc["ref"]]["properties"]["address"]
        title = escape(f'{addr} · {key} · проездов {len(tunnels(key))}')
        d = "".join(path(line) + "Z" for line in rings)
        shapes.append(f'<path d="{d}"><title>{title}</title></path>')
        gates.extend(f'<path d="{path(gate_axis(g))}"/>' for g in tunnels(key))
    markers = {name: pos(xy) for name, xy in cameras.items()}
    overview = extent(sum(corners.values(), []) + list(markers.values()))
    boxes = {"Весь участок": overview, **{d: extent(corners[k]) for k, d in districts.items()}}
    buttons = "".join(f'<button data-box="{b}" aria-pressed="{str(b==overview).lower()}">{n}</button>'
                      for n, b in boxes.items())
    assert (SAVED / "Interface/T_CityPlan.png").is_file()
    result = f"""<h2>Где смотреть</h2>
    <p>Бордовая заливка выделяет новые корпуса, светлые линии показывают проезды.
    Наведите курсор на дом, чтобы увидеть современный адрес. Кружки открывают кадры из игры.</p>
    <div id="areas">{buttons}</div>
    <svg id="plan" width="100%" viewBox="{overview}" aria-label="Обзор застройки, север сверху">
    <image href="../Interface/T_CityPlan.png" width="{size}" height="{size}"/>
    <g fill="#8d2418" fill-opacity=".92" fill-rule="evenodd" stroke="#542821" stroke-width=".8">{''.join(shapes)}</g>
    <g stroke="#ffefbc" stroke-width="5" fill="none" pointer-events="none">{''.join(gates)}</g>"""
    for k, (x, y) in markers.items():
        result += (f'<a href="#view-{k}"><title>{escape(titles[k])}</title>'
                   f'<circle cx="{x}" cy="{y}" r="16" stroke="#fff4e0" stroke-width="5" fill="#133f43"/></a>')
    return result + """</svg>
    <script>
    const buttons=document.querySelectorAll('#areas button'), plan=document.getElementById('plan');
    for(const button of buttons)button.onclick=()=>{
        for(const b of buttons)b.setAttribute('aria-pressed',String(b===button));
        plan.setAttribute('viewBox',button.dataset.box);
        for (const c of plan.querySelectorAll('circle')) {
            const r=Math.max(9, plan.viewBox.baseVal.width/122);
            c.setAttribute('r',r);c.setAttribute('stroke-width',r/4);
        }
    };
    </script>"""


def streaming_times(log):
    """Report only observed changes. Silence is not a zero-second load."""
    phases, active = {}, None
    for line in log.splitlines():
        if not any(x in line for x in ("CASTLE_PIE_MOVE ", "Streaming performance changed:", "NORTH_SAMPLE ")):
            continue
        stamp = datetime.strptime(line[1:24], "%Y.%m.%d-%H.%M.%S:%f")
        if "CASTLE_PIE_MOVE " in line:
            active = line.split("CASTLE_PIE_MOVE ")[1].split()[0]
            phases[active] = {"states": []}
            start = stamp
        elif active:
            elapsed = round((stamp - start).total_seconds(), 3)
            if "NORTH_SAMPLE " in line:
                phases[active]["sample"] = elapsed
            elif " -> " in line:
                phases[active]["states"].append((elapsed, line.split(" -> ")[-1].strip()))
    return phases


def read(tag, extended):
    log = (SAVED / "Logs" / (tag + ".log")).read_text(errors="replace")
    assert "CASTLE_PIE_ERROR" not in log
    names = SAMPLES + (list(NEW) if extended else [])
    files = re.findall(r"Writing CSV to file.*?/(Profile[^\n]+?\.csv)", log)
    assert len(files) == 4 and re.findall(r"NORTH_SAMPLE \w+ (\w+)", log) == SAMPLES
    resolution = re.search(r"CASTLE_PIE_PLAYER \S+ (\([0-9, ]+\))", log).group(1)
    result = {"partition": streaming_times(log)}
    if extended:
        positions = re.findall(r"CASTLE_PIE_MOVE (\w+) \((-?\d+), (-?\d+)\)", log)
        assert [n for n, x, y in positions] == names
        result["cameras"] = {n: (int(x), int(y)) for n, x, y in positions if n in NEW}
    for typ, pattern, count in [
        ("floor", "CASTLE_PIE_FLOOR", 2),
        ("route", "CASTLE_PIE_PATH", 1),
        ("arrival", "INFILL_EARLY", 2 if extended else 0),
    ]:
        rows = re.findall(pattern + r" (\w+) (.*?)(True|False)", log)
        assert [x[0] for x in rows] == [x for x in names for _ in range(count)], typ
        result[typ] = dict(total=len(rows), failed=[x + " " + p for x, p, v in rows if v == "False"])
    assert "CASTLE_PIE_RESULT " + str(len(names) * 3) + " " in log
    result.update(
        resolution=resolution,
        timings={k: stats(SAVED / "Profiling/CSV" / f) for k, f in zip(SAMPLES, files)},
        vsm=len(
            re.findall(
                r"Non.Nanite Marking Job Queue overflow|\[VSM\] Переполнение очереди заданий для маркировки",
                log,
                re.I,
            )
        ),
        settings=dict(re.findall(r"Pushing Device Profile CVar: \[\[(sg\.\w+):.*?-> (.*?)\]\]", log)),
    )
    return result


def game_table(tag="InfillRoadFinal"):
    report = SAVED / ("Streaming/" + tag + ".csv")
    if tag == "InfillRoadFinal" and not report.exists():
        report = SAVED / "Streaming/InfillTrip.csv"
    if not report.exists():
        return ""
    labels = {"idle": "На месте", "walk": "Пешком", "drive": "Разгон", "spin": "Поворот камеры",
              "sectors": "Перемещение по секторам", "stream": "Возврат по маршруту"}
    with report.open(encoding="utf-8-sig") as src:
        data = {r["scene"]: r for r in csv.DictReader(src) if r["run"] == "all"}
    assert data.keys() == labels.keys()
    header = ("Режим", "FPS", "1% low", "Кадр", "p95", "Макс.", "GT", "RT", "GPU", "МиБ", "Пик ожидания")
    html = """<h2>Отдельная игра</h2>
    <p>Mac Development, 1280 × 720, 75%, профиль M4. По три повтора каждого режима.
    Время в миллисекундах, память процесса в МиБ. Ожидание учитывается от запроса видимости ячейки.
    Движение по секторам и обратный путь воспроизводятся без столкновений. Во время разгона работает физика машины.</p>
    <div style="overflow:auto"><table><tr>""" + "".join(f"<th>{h}</th>" for h in header) + "</tr>"
    for k, label in labels.items():
        row = data[k]
        values = [float(row[m]) for m in "fps low frame p95 max gt rt gpu mb waitmax".split()]
        html += f"<tr><td>{label}</td>" + "".join(f"<td>{x:.2f}</td>" for x in values) + "</tr>"
    return html + f'</table></div><p><a href="../Streaming/{report.name}">Все заезды и значения</a></p>'


HEADER = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>IronFelix · Улицы и дворы</title><style>
body{max-width:1460px;margin:auto;padding:3vw;background:#f2eee5;color:#282924;font:17px/1.5 system-ui}
h1,h2{font:normal clamp(34px,4.5vw,73px)/1.07 Georgia;letter-spacing:-.03em;margin:28px 0}
h2{font-size:clamp(28px,3vw,48px);margin-top:58px}nav{display:flex;flex-wrap:wrap;gap:26px;padding:13px 0;border-block:1px solid #ada693}
main{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}figure{margin:0 0 16px}
figcaption{padding-top:6px}img{display:block;width:100%;border-radius:3px}p{max-width:85ch}
button{font:inherit;border:1px solid #675d4a;background:none;padding:6px 10px;margin:0 6px 10px 0;cursor:pointer}
button[aria-pressed=true]{color:white;background:#742e22}#plan{display:block;background:#e1d6b8;max-height:76vh}
#plan path:hover{fill:#ba5342}#plan circle:hover{fill:#cf7b2c}figure:target{outline:2px solid #963;outline-offset:4px}
a,b{color:#8f3022}b{font-size:13px;letter-spacing:1px}table{border-collapse:collapse;font:15px system-ui;font-variant-numeric:tabular-nums;width:100%}
td,th{padding:9px 10px;text-align:right;white-space:nowrap}td:first-child,th:first-child{text-align:left}
tr:nth-child(even){background:#e5dfd1}th{border-bottom:1px solid #827d6a}@media(max-width:700px){main{grid-template-columns:1fr}}
</style><b>IRONFELIX　 /　 ПЕТРОГРАД　 /　 КОНЕЦ ДЕКАБРЯ 1917</b>
"""


def page():
    before, after = read("InfillBefore", False), read("InfillAfter", True)
    assert before["resolution"] == after["resolution"]
    assert before["settings"] and before["settings"] == after["settings"]
    out = {"before": before, "after": after}
    (OUT / "metrics.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))

    def picture(file, title, ident=""):
        path = OUT / file
        assert path.stat().st_size > 10000, path
        anchor = f' id="view-{ident}"' if ident else ""
        back = ' · <a href="#areas">К плану</a>' if ident else ""
        return f'<figure{anchor}><a href="{file}"><img loading="lazy" src="{file}" alt="{escape(title)}"></a><figcaption>{escape(title)}{back}</figcaption></figure>'

    html = HEADER + """<h1>Улицы и дворы Петрограда</h1>
<p>104 корпуса, 42 двора и 49 проездов. Рабочий архитектурный макет. Историческая точность разнится от участка к участку. Откройте снимок, чтобы увидеть его в полном размере.</p>
<nav><a href="#areas">План</a><a href="#town">В игре</a><a href="#model">Геометрия</a><a href="#compare">До и после</a><a href="#perf">Apple M4</a>
<a href="../../Docs/Historical/Infill_register.geojson">Реестр</a></nav>"""
    html += street_plan(after["cameras"])
    html += """
<h2 id="town">Уровень глаз в игре</h2><p>Основная карта Petrograd_Blockout, Unreal Editor PIE с Metal. Съёмка в фиксированных точках. Камера находилась в 1,8 м над нулевой отметкой.</p>"""

    # The first exposure at the Post Office caught the editor while PIE streamed the block.
    post = WORK / "infill_trees/Post_main.png"
    repeat_log = SAVED / "Logs/InfillTrees.log"
    repeat = (post.is_file() and post.stat().st_mtime > (WORK / "infill_after/Post_main.png").stat().st_mtime
              and repeat_log.is_file() and "CASTLE_PIE_PATH Post True" in repeat_log.read_text(errors="replace"))

    def shot(key):
        if key == "Post" and repeat:
            return picture("../Castle/infill_trees/Post_main.png", NEW[key] + " · повторная съёмка", key)
        return picture("../Castle/infill_after/" + key + "_main.png", NEW[key], key)

    html += shot("Guards") + "<main>" + "".join(shot(k) for k in NEW if k != "Guards") + "</main>"
    html += """<h2 id="model">Новый слой застройки</h2><p>Контрольные виды в Blender показывают только добавленную геометрию. Ранее принятые улицы, основания и соседние здания скрыты. Высоты, декоративное членение и использование дворов условны.</p><main>"""
    html += "".join(picture("Renders/" + k + ".png", v) for k, v in PANOS.items()) + "</main>"
    html += '<h2 id="compare">Контрольные ракурсы</h2><main>'
    rows = []
    for key in SAMPLES:
        for label, folder, data in [("До", "infill_before", before), ("После", "infill_after", after)]:
            html += picture("../Castle/" + folder + "/" + key + "_main.png", VIEWS[key] + " · " + label)
            v = data["timings"][key]
            part = data["partition"][key]
            states = part["states"]
            good = "—" if not states else (states[-1][0] if states[-1][1]=="Good" else "ожидание")
            row = [
                VIEWS[key],
                label,
                v["fps"],
                v["FrameTime"],
                v["p95"],
                v["GameThreadTime"],
                round(v["RenderThreadTime"], 2) if v["RenderThreadTime"] >= 0.01 else "н/д",
                v["GPUTime"],
                round(v["PhysicalUsedMB"]),
                v["n"],
                good,
            ]
            print("|", " | ".join(map(str, row)), "|")
            rows.append("<tr>" + "".join(f"<td>{x}</td>" for x in row) + "</tr>")
    html += '</main><h2 id="perf">Проверка на Apple M4</h2>'
    for key, title in [
        ("arrival", "До переноса персонажа"),
        ("floor", "После подгрузки"),
        ("route", "Отрезки NavMesh"),
    ]:
        v = after[key]
        html += (
            f'<p>{title} — {v["total"]-len(v["failed"])} из {v["total"]}. '
            + ", ".join(v["failed"])
            + "</p>"
        )
    html += f"""<p>Окно PIE {before['resolution']}, доля разрешения 75%, профиль M4 Development. По 10 с прогрева и около 6 с записи. Время в миллисекундах, память всего процесса в МиБ. н/д означает подозрительно низкое значение RT менее 0,01 мс. Это разовая серия с неподвижной камерой. Последняя колонка показывает время от переноса до возврата World Partition в состояние Good. Прочерк означает отсутствие зарегистрированной смены состояния. Значения больше 10 с указывают на возможное пересечение записи с загрузкой.</p>
    <div style="overflow:auto"><table><tr><th>Точка</th><th>Серия</th><th>FPS</th><th>Кадр</th><th>p95</th><th>GT</th><th>RT</th><th>GPU</th><th>МиБ</th><th>Кадры</th><th>Good, с</th></tr>
    {''.join(rows)}</table></div><p>Сообщения VSM за весь сеанс до и после — {before['vsm']} и {after['vsm']}. Длительность сессий различается. <a href="metrics.json">Журнал измерений</a>.</p>
    {game_table()}
    <p>Контуры © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · ODbL 1.0</p></html>"""
    (OUT / "Review.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    page()
