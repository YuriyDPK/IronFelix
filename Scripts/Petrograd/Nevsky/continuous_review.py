"""Generate an offline site plan from the delivered minimap and real PIE captures."""

from html import escape
import json
import re
import sys
from infill_review import game_table
from north_review import stats, SAVED
from continuous_plan import HERE, ADDITIONS, TITLES, rings, roads, gates, gallery, arcade, source

sys.path.insert(0, str(HERE.parents[1] / "Interface"))
from atlas import en_point, pixel, size, origin, span
from expansion.coverage_grid import DX, DY

OUT = SAVED / "Continuous"
VIEWS = {
    "TradingRows": "Ряды вдоль Садовой",
    "Vault": "У арочного проезда",
    "Bank": "Главный фасад Государственного банка",
    "Pages": "Ограда Пажеского корпуса",
    "Synod": "Арка над Галерной",
    "Chernyshev": "Чернышёв переулок",
    "AnichkovLane": "Аничков переулок",
    "Shopping": "Внутри пассажа",
}
ARCHIVE = {
    "Synod": (
        "https://pastvu.com/p/131857",
        "Сенат и Синод, 1914",
        "Вид с площади. Сопоставьте пролёт и надстройку. Группа на аттике передана силуэтом, высота проезда в замке свода принята 12 м.",
    ),
    "Pages": (
        "https://www.saintcapybaras.com/Home/GetStateExamination/8886?page=81#page=71",
        "Пажеский корпус, илл. 62–63",
        "Снимки начала 1900-х и 1918 года. Проверьте отступ главного объёма от ограды. Решётка и шаг столбов условны.",
    ),
    "Chernyshev": (
        "https://commons.wikimedia.org/wiki/File%3A%D0%90%D0%BF%D1%80%D0%B0%D0%BA%D1%81%D0%B8%D0%BD_%D0%B4%D0%B2%D0%BE%D1%80%2C_%D0%B2%D0%BD%D1%83%D1%82%D1%80%D0%B5%D0%BD%D0%BD%D1%8F%D1%8F_%D1%82%D0%B5%D1%80%D1%80%D0%B8%D1%82%D0%BE%D1%80%D0%B8%D1%8F_%281900-1910-%D0%B5_%D0%B3%D0%BE%D0%B4%D1%8B%29.jpg",
        "Ряды Апраксина двора, 1900–1910-е",
        "Сравнение типа застройки. Ритм торговых ячеек и глубина проезда читаются в перспективе. Точное положение архивной камеры неизвестно.",
    ),
    "Shopping": (
        "https://saintcapybaras.com/Home/GetStateExamination/8360?page=74#page=126",
        "План торговых рядов",
        "Проверяйте положение ряда по плану. Светопрозрачное покрытие обозначено тёмным материалом макета.",
    ),
}
PANOS = {
    "Market": "Торговые ряды сверху",
    "Bank": "Банк со двора",
    "Arch": "Арка над Галерной",
    "Rows": "Фрагмент торговых фасадов",
}


def position(v):
    return pixel(en_point(*v))


def path(ring):
    return "M" + " ".join("%d,%d" % tuple(position(p)) for p in ring)


def review():
    log = (SAVED / "Logs/CityAPIE.log").read_text(errors="replace")
    assert "CASTLE_PIE_RESULT 40 True" in log
    moves = re.findall(r"CASTLE_PIE_MOVE (\w+) \(([-.\d]+), ([-.\d]+)\)", log)
    assert list(VIEWS) == [key for key, *_ in moves]
    files = re.findall(r"Capture Ended.*?CSV/(Profile\(\d+_\d+\)\.csv)", log)
    assert len(files) == 4
    samples = {key: stats(SAVED / "Profiling/CSV" / name) for key, name in zip(VIEWS, files)}
    (OUT / "PIE.json").write_text(json.dumps(samples, indent=2) + "\n")
    shapes = []
    dataset = {}
    for key, cfg in ADDITIONS.items():
        name = TITLES.get(key, source()[cfg["ref"]]["properties"]["address"] or key)
        dataset[key] = [
            name,
            cfg["ref"],
            len(cfg["levels"]),
            len(rings(key)) - 1,
            len(gates(key)),
            cfg["source"],
        ]
        geom = "".join(path(r) + "Z" for r in rings(key))
        shapes.append(
            f'<path class="lot" data-key="{key}" d="{geom}"><title>{escape(name)}</title></path>'
        )
    for title, line, _ in roads("A"):
        shapes.append(f'<path class="road" d="{path(line)}"><title>{escape(title)}</title></path>')
    for line in [gallery(), *[g for k in ADDITIONS for g in gates(k)]]:
        shapes.append(f'<path class="gate" d="{path(line)}"/>')
    shapes.append(f'<path class="arc" d="{path(arcade())}"/>')
    for i, (name, x, y) in enumerate(moves, 1):
        a, b = position((float(x), float(y)))
        shapes.append(
            f'<a href="#{name}"><title>{VIEWS[name]}</title><circle cx="{a}" cy="{b}" r="11"/><text x="{a}" y="{b+4}">{i}</text></a>'
        )
    cards = []
    for i, (key, title) in enumerate(VIEWS.items(), 1):
        url = f"../Castle/cityA/{key}_main.png"
        assert (OUT / url).is_file()
        archive = ""
        if key in ARCHIVE:
            ref, label, caption = ARCHIVE[key]
            archive = (
                f'<p><a target="_blank" rel="noreferrer" href="{ref}">{label} ↗</a><br>{caption}</p>'
            )
        cards.append(
            f'<article id="{key}"><a href="{url}"><img loading="lazy" src="{url}" alt="{title}"></a><h3>{i:02} · {title}</h3>{archive}</article>'
        )
    previews = []
    for key, title in PANOS.items():
        url = f"A/Renders/{key}.png"
        assert (OUT / url).is_file()
        previews.append(
            f'<article><a href="{url}"><img loading="lazy" src="{url}" alt="{title}"></a><h3>{title}</h3></article>'
        )
    tables = []
    for tag in ("CityABefore", "CityACompare", "CityAControl", "CityATrace", "CityATraceRoute"):
        data = game_table(tag)
        if data:
            tables.append(data.replace("Отдельная игра", tag))
    tmpl = (HERE / "continuous_review.html").read_text()
    for key, val in dict(
        transform=json.dumps(dict(origin=origin, span=span, dx=DX, dy=DY)),
        size=str(size),
        shapes="".join(shapes),
        lots=json.dumps(dataset, ensure_ascii=False).replace("<", "\\u003c"),
        cards="".join(cards),
        previews="".join(previews),
        tables="".join(tables),
    ).items():
        tmpl = tmpl.replace("@@" + key + "@@", val)
    assert "@@" not in tmpl
    (OUT / "Review.html").write_text(tmpl)
    print("REVIEW", len(dataset), len(cards), len(previews), len(tables))
    print({k: v["fps"] for k, v in samples.items()})


if __name__ == "__main__":
    review()
