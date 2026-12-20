"""Generate the second courtyard review only from actual PIE views and cooked captures."""

import re
from html import escape
from infill_review import SAVED, OUT, HEADER, street_plan, game_table
from infill_plan import LOTS, tunnels, walls

TITLES = {
    "KazanSouth": "Казанская улица",
    "KazanCorner": "Казанская, 27",
    "KazanCourt": "Со двора Казанской, 23",
    "Gorokhovaya": "Гороховая улица",
    "MoykaSouth": "У дворов Мойки, 48–52",
    "Galernaya": "Галерная улица",
    "PostSouth": "Почтамтская улица",
    "PostGate": "Проезд у Почтамтской, 14",
    "SadovayaSouth": "Садовая улица",
    "SadovayaGate": "Проезд у Садовой, 18–20",
    "Karavannaya": "Караванная улица",
    "KaravanGate": "Проезд у Караванной, 9",
    "KaravanCourt": "Двор Караванной, 11",
    "SummerArrival": "Контрольная точка у Летнего дворца",
}


def page():
    log = (SAVED / "Logs/QuartersPIE.log").read_text(errors="replace")
    assert "CASTLE_PIE_ERROR" not in log and "CASTLE_PIE_RESULT" in log
    positions = re.findall(r"CASTLE_PIE_MOVE (\w+) \((-?\d+), (-?\d+)\)", log)
    cameras = {n: (int(x), int(y)) for n, x, y in positions if n in TITLES}
    assert cameras.keys() == TITLES.keys()
    paths = dict(re.findall(r"CASTLE_PIE_PATH (\w+) (True|False)", log))
    lots = [k for k in LOTS if k.startswith("FBlock")]
    html = HEADER + f"""
    <h1>Южные кварталы и дворы</h1>
    <p>{len(lots)} корпус, {sum(len(walls(k))-1 for k in lots)} дворовых контуров,
    {sum(len(tunnels(k)) for k in lots)} арочных проездов. Рабочий макет по современной съёмке.
    Этажность, фасады и доступность проходов в декабре 1917 года требуют уточнения.</p>
    <nav><a href="#areas">Кварталы</a><a href="#images">В игре</a><a href="#turns">Развороты</a><a href="#perf">Apple M4</a>
    <a href="../../Docs/Historical/Infill_register.geojson">Реестр</a></nav>
    """
    html += street_plan(cameras, TITLES, True)
    html += """<p>Проверяйте арки на Казанской и Караванной. На южной части Садовой остаются свободные участки. Их контуры требуют отдельного разбора. Сквер на Сенатской площади оставлен открытым.</p>"""
    html += '<h2 id="images">На уровне улицы</h2><p>Petrograd_Blockout · PIE с Metal · высота камеры 1,80 м. Под каждым снимком указан результат проверки маршрута Recast между двумя точками. Проверка нового профиля видимости приведена в серии разворотов.</p><main>'
    for key, name in TITLES.items():
        file = f"../Castle/quarters/{key}_main.png"
        assert (OUT / file).stat().st_size > 10000
        label = "путь построен" if paths[key] == "True" else "маршрут требует проверки"
        html += f'<figure id="view-{key}"><a href="{file}"><img loading="lazy" src="{file}" alt="{escape(name)}"></a><figcaption>{escape(name)} · {label} · <a href="#areas">К плану</a></figcaption></figure>'
    turn_log = (SAVED / "Logs/QuartersTurn.log").read_text(errors="replace")
    assert "CASTLE_PIE_ERROR" not in turn_log and "CASTLE_PIE_RESULT 9 True" in turn_log
    html += """</main><h2 id="turns">Казанская · повороты на 180°</h2>
    <p>Профиль M4 с двумя кадрами для запросов видимости. Сравните края домов в первом сохранённом
    ракурсе после разворота и после ожидания. Между снимками отдельные кадры не проверялись.</p><main>"""
    for angle, name in [("Reverse", "Первый поворот"), ("Return", "Обратный поворот")]:
        for suffix, moment in [("turn", "после разворота"), ("main", "после ожидания")]:
            file = f"../Castle/quarter_turn/{angle}_{suffix}.png"
            assert (OUT / file).stat().st_size > 10000
            caption = f"{name} · {moment}"
            html += f'<figure><a href="{file}"><img loading="lazy" src="{file}" alt="{caption}"></a><figcaption>{caption}</figcaption></figure>'
    html += '</main><h2 id="perf">Проверка на Apple M4</h2><p>Сравнивайте среднюю частоту, 1% low и самые длинные кадры. При разгоне в одной из трёх попыток с новым профилем был кадр 536,8 мс. Замер с трассировкой CPU имеет дополнительную нагрузку.</p>'
    for title, tag in [("Принятая версия", "QuartersBefore"), ("Новые кварталы до изменения видимости", "QuartersAfter"),
                       ("Профиль M4 для приёмки", "QuartersBuffered"),
                       ("Контроль с трассировкой CPU", "QuartersDriveCheck"),
                       ("Контроль без трассировки", "QuartersControl")]:
        table = game_table(tag)
        if table:
            html += table.replace("Отдельная игра", title)
    html += '<p>© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · ODbL 1.0</p></html>'
    (OUT / "Quarters.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    page()
