"""Join the cold read, Recast queries and actual -game input checks by route, not total count."""

from pathlib import Path
import sys, json

root = Path(__file__).resolve().parents[3]
data = root / "Docs/Historical/FullCity"
out = root / "Saved/FullCity"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def number(n):
    return f"{n:.1f}".replace(".", ",")


def ok(test):
    return ("да" if test else "нет") if test is not None else "—"


streets = load(data / "Streets.json")["roads"]
titles = {k: v["name"] for k, v in streets.items()}
titles.update(
    MoikaTurnW="Мойка, западный поворот",
    MoikaTurnE="Мойка, восточный поворот",
    PalaceBridge="Дворцовый мост",
    QuayToIsland="Набережная — Стрелка",
    AcademyToPalace="Университетская — дворец",
    SenateToSquare="Сенатская — Дворцовая",
    Passage="Проезд Сената",
    Winter="Зимний дворец",
    Staff="Главный штаб",
    Museum="Эрмитаж",
    Arch="Арка Сената",
)
for k, lot in load(data / "SD17.json")["lots"].items():
    for i, r in enumerate(lot.get("passages", [])):
        titles[f"SD_{k}{i}"] = lot["address"] + f", проход {i + 1}"
for k in ("06", "06G", "32"):
    titles["PE_" + k] = "Дворцовая набережная, " + k
for i in range(8):
    titles["Bridge" + str(i)] = "Дворцовый мост, точка " + str(i + 1)
if __name__ == "__main__":
    tag, nav, travel, walk = sys.argv[1:]
    paths = load(out / tag / "routes.json")
    meta = load(out / tag / "island.json")
    assert "CITY_OK verify" in (out / tag / "ue.log").read_text(errors="replace")
    assert not meta["missed"] and "CITY_SPIT_DECK" in (out / tag / "ue.log").read_text(
        errors="replace"
    )
    deck = load(out / tag / "collision.json")
    assert not deck["failures"]
    navdata = load(out / nav / "nav.json")
    assert "CITY_NAV_QUERY_OK" in (out / nav / "ue.log").read_text(errors="replace")
    stops = load(out / walk / "walk.json")
    cross = load(out / walk / "crossing.json")
    cases = load(out / travel / "Travel/index.json")["tests"]
    lines = [
        "# Проверка маршрутов Петрограда",
        "",
        "Контрольные точки приведены по состоянию основной карты. Длина учитывает отдельные проходы и пересекающиеся участки. Прочерк означает, что измерение к строке не применялось.",
        "",
        "## Опора и навигация",
        "",
        "После повторного открытия уровня проверены три линии опоры вдоль каждого участка и проход капсулы по оси. Recast ищет полный путь между заданными концами. Он может выбрать соседнюю улицу.",
        "",
        "| Участок | Длина, м | Лучи | Пропуски | Преграды | Путь Recast |",
        "|---|---:|---:|---:|---:|:---:|",
    ]
    for k in dict.fromkeys([*paths, *navdata]):
        r = paths.get(k)
        if r:
            vals = [number(r["metres"]), r["probes"]] + [
                sum(a[0] == code for a in r["errors"]) for code in ("gap", "blocked")
            ]
        elif k == "PalaceBridge":
            vals = ["258,0", deck["support"], 0, 0]
        else:
            vals = ["—"] * 4
        lines.append(
            "| "
            + " | ".join(map(str, [titles[k], *vals, ok(navdata.get(k, {}).get("ok"))]))
            + " |"
        )
    lines += [
        "",
        "## Движение персонажа",
        "",
        "В игре между точками использовано перемещение BugItGo с возвратом в Walk. Далее подаётся W на 25 кадров. Проверяются движение по горизонтали от 35 см, режим ходьбы и высота. Для этой проверки шаг симуляции фиксирован. Замер FPS проводится отдельно.",
        "",
        "| Точка | Перемещение, см | Режим | Тест |",
        "|---|---:|---|:---:|",
    ]
    for k, r in stops.items():
        lines.append(
            f"| {titles[k]} | {number(r['cm'])} | {', '.join(r['modes'])} | {ok(r['ok'])} |"
        )
    z = cross["stations_m"]
    lines += [
        "",
        f"Дворцовый мост непрерывно пройден от одного берега до другого — {ok(cross['ok'])}. Проекция на ось от {number(z[0])} до {number(z[-1])} м. Зафиксировано {len(z)} отсчётов. Отсчёт расстояний от центра пролёта.",
        "",
        "## Автоматические сценарии игры",
        "",
        "| PetrogradTravel | Результат |",
        "|---|---|",
    ]
    for t in cases:
        lines.append(f"| {t['fullTestPath'].split('.')[-1]} | {t['state']} |")
    lines += [
        "",
        "Данные сеансов на этой машине хранятся в `Saved/FullCity`. Использованы "
        + ", ".join([tag, nav, travel, walk])
        + ".",
    ]
    (data / "Routes.md").write_text("\n".join(lines) + "\n")
    print("CITY_RESULTS", len(paths), len(navdata), len(stops), len(cases), cross["ok"])
