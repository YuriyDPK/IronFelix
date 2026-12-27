"""Publish selected UE captures and measurements in a portable review sheet."""

from pathlib import Path
import json, sys, hashlib

src = Path(__file__).resolve().parent
repo = src.parents[2]
docs = repo / "Docs/Historical/SingerHouse"
cache = repo / "Saved/SingerHouse"


def read(f):
    return json.loads(f.read_text())


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


views = docs / "Views"
views.mkdir(exist_ok=True)
ground, details = [cache / k for k in sys.argv[1:3]]
record = dict(
    camera_frames={},
    capture="UnrealEditor -game Metal, offscreen, 1280 × 720, IronFelix_M4_Development",
    runs={},
)
for folder in [ground, details]:
    log = (folder / "session.log").read_text(errors="replace")
    assert "Apple M4" in log and "IronFelix_M4_Development" in log
    stats = read(folder / "stats.json")
    record["runs"][folder.name] = dict(
        **stats, raw_csv_sha256=sha(folder / "frames.csv")
    )
for file, name in [("probes.json", "Collisions.json")]:
    p = cache / file
    assert all(read(p)["checks"]["E28"].values())
    (docs / name).write_bytes(p.read_bytes())
titles = {
    "Nevsky": (
        "Противоположный тротуар",
        "Пять осей Невского. Над средней аркой видны фигуры на рострах.",
    ),
    "Canal": (
        "Екатерининский канал",
        "Восточное крыло. Проезд на десятой оси открывается в северный двор.",
    ),
    "Entrance": (
        "Главный вход",
        "Две створки, гранитный портал и бра. Набор букв мозаики реконструирован.",
    ),
    "Corner": ("Угловая дверь", "Отдельная створка в скруглённом угловом пролёте."),
    "Passage": ("Ворота", "Открытые створки, изразцы и проход во двор."),
    "Front": ("Фасад по Невскому", "Ритм витрин и высоких тройных окон."),
    "Profile": ("Угол двух фасадов", "Три высокие арки, фонарь и стеклянная сфера."),
    "Roof": ("План сверху", "Северный двор, поперечный корпус и фонарь над залом."),
    "Tower": (
        "Орлан и глобус",
        "Орлан по изображению 1906 года. Рисунок остекления реконструирован.",
    ),
    "Window": ("Витрина", "Швейные машинки и ткань. Расстановка товаров условна."),
    "Court": ("Северный двор", "Полихромная отделка и выступающие эркеры."),
}
selected = (
    sys.argv[3:]
    if len(sys.argv) > 3
    else [
        "Profile",
        "Nevsky",
        "Canal",
        "Entrance",
        "Corner",
        "Window",
        "Tower",
        "Roof",
        "Passage",
        "Court",
    ]
)
# Each screenshot remains exactly as captured by the engine.
items = []
for k in selected:
    title, note = titles[k]
    folder = ground if (ground / (k + ".png")).is_file() else details
    shot = folder / (k + ".png")
    dst = views / shot.name
    if dst.exists():
        assert sha(dst) == sha(shot)
    else:
        dst.write_bytes(shot.read_bytes())
    vals = record["runs"][folder.name]["views"][k]
    record["camera_frames"][k] = dict(run=folder.name, sha256=sha(dst))
    items.append(
        dict(
            key=k,
            label=title,
            note=note,
            ms=vals["FrameTime"],
            fps=vals["fps"],
            p95=vals["p95_ms"],
            pose=vals["camera"],
        )
    )
(docs / "Performance.json").write_text(
    json.dumps(record, indent=2, ensure_ascii=False) + "\n"
)
body = (
    (src / "review.html")
    .read_text()
    .replace("@IMAGES@", json.dumps(items, ensure_ascii=False))
)
(docs / "Review.html").write_text(body)
