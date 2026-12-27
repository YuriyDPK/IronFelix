"""Readable metrics from the same UE run as the sealed photographs."""

from gallery import names
from tp_common import *


def n(x, digits=2):
    return f"{x:.{digits}f}".replace(".", ",")


def report(d):
    def link(k):
        return "[" + names[k][0] + "](Views/" + k + ".png)"

    level, perf, probes = d["game"], d["metrics"], d["collision"]
    lines = [
        "# Проверка TP17 в игре",
        "",
        f'Загружен `{level["level"]}`. Снимки в [галерее](Gallery.html) взяты из двух сеансов одного уровня. [Отсчёты и хеши](measurements.json) · [время кадров](frames.csv) · [PNG](images.json).',
        "",
        "## Столкновения и движение",
        "",
        f'После перезагрузки в Unreal Editor проверено {len(probes["tracks"])} маршрутов. Подтверждено {probes["support"]} опор, {probes["capsules"]} свободных положений и {len(probes["barriers"])} преград. Ошибок — {len(probes["failed"])}. Трассы используют простую коллизию Visibility. Для несущих компонентов отдельно проверяется ответ Block на канал Pawn.',
        "",
        f'В игре `{level["mode"]}` создал `{level["pawn"]}`. Радиус капсулы {level["capsule_cm"][0]} см, половина высоты {level["capsule_cm"][1]} см. После появления Z центра {n(level["settled_cm"][2])} см. В журнале MaxWalkSpeed равен {level["max_walk_speed_cm_sec"]:g} см/с. Тест использует действующую конфигурацию проекта и не задаёт скорость.',
        "",
        "Перед каждым проходом задаётся начальная позиция, затем режим Walk, нажатие и отпускание W. Между точками нет перестановок персонажа. В таблице приведена сумма расстояний по XY между соседними замерами. Z относится к центру капсулы. Фиксированный шаг симуляции 0,05 с используется только для воспроизводимости движения.",
        "",
        "| Проход | Путь, м | Z старт → финиш, см | MOVE_Walking |",
        "|---|---:|---:|---:|",
    ]
    total = walking = length = 0
    for key, path in d["movement"]["samples"].items():
        ok = sum(p[3] == "MOVE_Walking" for p in path)
        dist = sum(math.dist(x[:2], y[:2]) for x, y in zip(path, path[1:]))
        lines.append(f'| {link("Walk_" + key)} | {n(dist)} | {n(path[0][2])} → {n(path[-1][2])} | {ok}/{len(path)} |')
        total += len(path)
        walking += ok
        length += dist
    lines += [
        "",
        f'Суммарно {n(length)} м по {len(d["movement"]["samples"])} отдельным проходам. Режим ходьбы зарегистрирован в {walking} из {total} отсчётов. Проверка не доказывает непрерывность режима между отсчётами. Ошибок прохождения — {len(d["movement"]["failed"])}.',
        "",
        "## Кадры и память",
        "",
        f'Apple M4, 16 ГиБ, UE 5.9, Metal, `-game -RenderOffScreen`, {perf["size"]}, профиль `IronFelix_M4_Development`. Из CSV Profiler взято по 120 последовательных кадров после стабилизации каждой камеры и до команды снимка. p95 — 114-е значение в отсортированном окне. FPS вычислен по среднему времени кадра. Доля задержек относится к бюджету 1000/60 мс. Время CPU и GPU частично перекрывается.',
        "",
        "| Вид | FPS | Среднее, мс | p95, мс | Макс., мс | Выше бюджета | Игра, мс | Рендер, мс | GPU, мс | Пик PhysicalUsedMB |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, item in perf["samples"].items():
        row = [link(key), n(item["fps"], 1), *map(n, item["FrameTime"]), n(item["over_budget_pct"], 1) + " %"]
        row += [n(item[field][0]) for field in ("GameThreadTime", "RenderThreadTime", "GPUTime")]
        row.append(n(item["PhysicalUsedMB"][2], 0))
        lines.append("| " + " | ".join(row) + " |")
    lines += [
        "",
        "Память RSS снята отдельно по PID игры примерно раз в секунду. На M4 она не равна выделенной видеопамяти. PhysicalUsedMB указан по CSV Profiler. Длительности ниже включают загрузку.",
        "",
        "| Сеанс | Секунды | Пик RSS, МиБ | Одновременных UE, максимум |",
        "|---|---:|---:|---:|",
    ]
    for k, title in [("views","Обзор"), ("walk","Маршруты")]:
        r = d[k]
        lines.append(f'| {title} | {n(r["seconds"],1)} | {n(r["peakRSS_MiB"],1)} | {r["concurrentUE"]} |')
    lines += [
        "",
        "Число записей с предупреждением VSM в журналах двух запусков составило " + " и ".join(str(a) for a in d["vsm_warnings"].values()) + " соответственно. Результаты не переносятся на полную городскую карту без повторных измерений.",
    ]
    (DOC / "Validation.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    report(read(DOC / "measurements.json"))
