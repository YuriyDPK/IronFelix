"""Generate per-pose and paired tables only from matching native capture protocols."""

from pathlib import Path
import json, sys

root = Path(__file__).resolve().parents[3]
out = root / "Saved/FullCity"
load = lambda f: json.loads(f.read_text())


def fmt(v):
    return "—" if v is None else f"{v:.2f}".replace(".", ",")


def row(name, arr):
    return "| " + name + " | " + " | ".join(fmt(v) for v in arr) + " |"


titles = dict(
    Winter="Зимний дворец",
    Staff="Главный штаб",
    Admiralty="Адмиралтейство",
    Quay="Дворец с набережной",
    Bridge="Дворцовый мост",
    Spit="Стрелка",
    Senate="Сенатская площадь",
    Embankment="Дворцовая набережная",
    Isaac="Исаакиевский собор",
    Nevsky="Невский проспект",
)
if __name__ == "__main__":
    tags = sys.argv[1:3]
    a, b = [load(out / t / "timings.json") for t in tags]
    assert load(out / tags[0] / "protocol.json") == load(
        out / tags[1] / "protocol.json"
    )
    pair = load(out / "paired.json")
    eligible = [
        k
        for k in a["views"]
        if not (a["views"][k]["busy_samples"] or b["views"][k]["busy_samples"])
    ]
    assert eligible == pair["views"] and len(eligible) > 0
    old, new = pair["before"], pair["after"]
    lines = [
        "# Профиль Metal · Петроград",
        "",
        f"Сеансы {tags[0]} и {tags[1]} на Apple M4 с 16 ГБ общей памяти. Основная карта, отдельная игра через UnrealEditor -game, закадровый рендеринг Metal, 1280 × 720, внутренний масштаб 75 %, IronFelix_M4_Development. Одинаковые пределы выборок облаков 48 и 6. Команды, позиции, модуль игры и файл профилей сверены. Интерфейс скрыт в обоих замерах. Для функциональных проверок использован отдельный запуск.",
        "",
        f"На одну точку отведено 192 измеряемых кадра после 255 кадров ожидания. Всего {192 * len(eligible)} сопоставимых кадров в каждом сеансе. Звёздочкой обозначены точки, исключённые из сравнения из-за одновременной нагрузки Blender, другого Unreal или компиляции. Колонка «до» показывает предыдущую версию карты. Данные разных состояний кеша и системной подкачки не изолируют эффект конкретного изменения.",
        "",
        "| Сравнимые окна | До | После |",
        "|---|---:|---:|",
    ]
    for k, title in [
        ("fps", "FPS"),
        ("FrameTime", "Кадр, мс"),
        ("p95_ms", "p95, мс"),
        ("p99_ms", "p99, мс"),
        ("GameThreadTime", "Игровой поток, мс"),
        ("RenderThreadTime", "Поток рендера, мс"),
        ("RHIThreadTime", "Поток RHI, мс"),
        ("GPUTime", "GPU, мс"),
        ("over_budget_pct", "Доля кадров дольше 16,67 мс, %"),
        ("PhysicalUsedMB", "Физическая память по CSV, МиБ"),
        ("peak_MiB", "Пик по CSV, МиБ"),
        ("RenderTargetPool/PeakUsedMB", "Пул целей рендера, среднее PeakUsedMB"),
        ("GPUSceneInstanceCount", "Среднее число экземпляров GPU Scene"),
    ]:
        lines.append(row(title, [s[k] for s in (old, new)]))
    lines += [
        "",
        "| Метрики сеанса | До | После |",
        "|---|---:|---:|",
        row("Инициализация движка, с", [a["startup"], b["startup"]]),
        row("Загрузка карты, с", [a["level_s"], b["level_s"]]),
        "",
        "| Точка | До, FPS | После, FPS | Кадр, мс | p95, мс | p99, мс | GPU, мс | Подгрузка до, с | После, с |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k, title in titles.items():
        p, q = a["views"][k], b["views"][k]
        lines.append(
            row(
                title + (" ∗" if k not in eligible else ""),
                [
                    p["fps"],
                    q["fps"],
                    q["FrameTime"],
                    q["p95_ms"],
                    q["p99_ms"],
                    q["GPUTime"],
                ]
                + [
                    s["load_ms"] / 1000 if s["load_ms"] is not None else None
                    for s in (p, q)
                ],
            )
        )
    lines += [
        "",
        "«Подгрузка» — суммарное время кадров от команды смены позиции до последнего кадра с загрузкой или вводом уровня в видимость в окне 470 кадров. Включены ожидания редакторского DDC, остановки потока и снимок на 210-м кадре. Это оценка при резкой смене района. Она не характеризует задержку чтения SSD или скорость обычной ходьбы.",
        "",
        "Самые дорогие измеренные проходы GPU в финальной парной выборке. Времена потоков и вложенных проходов нельзя складывать.",
        "",
        "| Проход | мс |",
        "|---|---:|",
    ]
    for k, v in sorted(
        [
            (k, v)
            for k, v in new.items()
            if k.startswith("GPU/") and "Unaccounted" not in k
        ],
        key=lambda it: -it[1],
    )[:7]:
        lines.append(row(k[4:], [v]))
    lines += [
        "",
        "Счётчики RHI/DrawCalls и DrawCall/Basepass в CSV Metal не дали ненулевых значений. Число экземпляров GPU Scene нельзя считать количеством команд рисования. Данные о физической памяти не разделяют всю объединённую память на CPU и GPU.",
    ]
    (root / "Docs/Historical/FullCity/Performance.md").write_text(
        "\n".join(lines) + "\n"
    )
    print("CITY_PERFORMANCE", len(eligible), new["fps"], new["p95_ms"], new["p99_ms"])
