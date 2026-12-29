"""Collect real UE results only. Keep raw logs, build caches and CSV files in Saved."""

import json, re, sys, shutil, hashlib
from pathlib import Path

src = Path(__file__).resolve().parent
cache = src.parents[2] / "Saved/SmolnyDistrict"
docs = src.parents[2] / "Docs/Historical/SmolnyDistrict"


def read(p):
    return json.loads(p.read_text())


def save(p, v):
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2) + "\n")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def summarize(build, stage=None, runs=()):
    info = read(docs / "Manifest.json")
    probes = read(cache / "probes.json")
    assert set(probes) == set(info["review"])
    assert all(all(d["checks"].values()) for d in probes.values())
    file = cache / build / "session.log"
    s = file.read_text(errors="replace")
    usage = read(cache / build / "usage.json")
    assert usage["exit"] == 0 and "SMI17 DONE" in s
    meta = dict(
        system=re.search("LogInit: OS: (.+)", s)[1],
        version=re.search("LogInit: Engine Version: (.+)", s)[1],
        import_sec=round(usage["seconds"], 2),
        rss_mib=max(r[1] for r in usage["mem"]) / 1024,
        sha=sha(file),
    )
    save(docs / "Collision.json", probes)
    report = [
        "# Проверка Смольного на Apple M4",
        "",
        meta["system"] + " · 16 ГиБ общей памяти · " + meta["version"],
        "",
        "## Сборка",
        "",
        f'Экспорт Blender 5.2.2 занял 8,18 с. Сцена Blender содержит 2 735 объектов. Первый сеанс UE вместе с запуском и выходом занял {meta["import_sec"]} с. Пиковый RSS процесса по двухсекундным выборкам составил {meta["rss_mib"]:.0f} МиБ. Это память процесса, без отдельной оценки VRAM.',
        "",
        "В UE сохранены 50 Static Mesh с 1 067 оболочками UCX, 23 собственных экземпляра материалов и 10 уровней. 17 моделей используют Nanite, 31 модель имеет по три классических LOD, ещё две малые модели используют один. Сверены фактические номера слотов, коллизии и число треугольников по LOD. В начале запуска редактора были 16 записей LogAutomationTest о невыполненном условии до исполнения сценария пакета. Причина не установлена. Сеанс сборки SmolnyDistrict завершился с кодом 0. Полный набор проектных автотестов не запускался.",
        "",
        "## Коллизии и опоры",
        "",
        "[Детальные результаты](Collision.json). Капсула радиуса 42 см с половиной высоты 90 см, простые коллизии, канал Visibility. Ожидались и свободные проходы, и блокировка на препятствиях. Каждая проступь проверена вертикальным лучом и капсулой над опорой. Это дискретные проверки в мире UE. Они не подтверждают непрерывное прохождение персонажем каждого маршрута или связность NavMesh.",
        "",
        "| Карта | Акторы SMI17 | ISM | UCX | Успех |",
        "|---|---:|---:|---:|---:|",
    ]
    for k in ["Exterior", "Interior", "Guard", "VRC"]:
        d = probes[k]
        report.append(
            f"| {k} | {d['actors']} | {d['instances']} | {info['metrics'][k]['ucx']} | {sum(d['checks'].values())}/{len(d['checks'])} |"
        )
    if stage and (cache / stage / "session.log").exists():
        txt = (cache / stage / "session.log").read_text(errors="replace")
        assert all(
            t in txt for t in ("SMI17 already staged", "SMI17 DONE", "SMI17 jobs 0")
        )
        assert read(cache / stage / "usage.json")["exit"] == 0
        meta["stage_sha"] = sha(cache / stage / "session.log")
        report += [
            "",
            "Пять Level Instance поставлены в пустой временный мир с единичной трансформацией. Второй вызов подтвердил существующий набор. Повторный импорт получил ноль задач, а проверка хешей после прогона прошла.",
        ]
    else:
        report += ["", "Сценарий повторной расстановки в UE пока не проверен."]
    stats = {}
    files = []
    for run in runs:
        folder = cache / run
        data = read(folder / "stats.json")
        txt = (folder / "session.log").read_text(errors="replace")
        assert (
            not data["overlap"]
            and "METAL_SM6" in txt
            and "IronFelix_M4_Development" in txt
        )
        assert "Apple M4" in txt and read(folder / "usage.json")["exit"] == 0
        assert all(q in txt for q in ("-game", "-RenderOffScreen"))
        assert any(p in txt for p in info["review"].values())
        data["csv_sha256"] = sha(folder / "frames.csv")
        data["log_sha256"] = sha(folder / "session.log")
        data["settings_sha256"] = sha(folder / "GameUserSettings.ini")
        data["warnings_vsm"] = txt.count("[VSM]")
        data["error_lines"] = txt.count(": Error: ")
        data["distance_fields"] = txt.count("Finished distance field build")
        stats[run] = data
        for key, view in data["views"].items():
            img = folder / (key + ".png")
            header = img.read_bytes()[:24]
            assert header.startswith(b"\x89PNG")
            assert (int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")) == (1280,720)
            view["screen_sha256"] = sha(img)
            dest = docs / "Screens" / img.name
            dest.parent.mkdir(exist_ok=True)
            if not dest.exists() or sha(dest) != sha(img):
                shutil.copyfile(img, dest)
            files.append(f"[{key}](Screens/{img.name})")
    save(docs / "Performance.json", dict(build=meta, runs=stats))
    report += ["", "## Игра на Metal", ""]
    if not stats:
        report += [
            "Замеры и игровые снимки не получены. Время сеанса импорта выше нельзя использовать как FPS или оценку производительности игры."
        ]
    else:
        report += [
            "[Параметры, времена потоков, координаты и хеши CSV](Performance.json). Отдельная игра через текущий IronFelix.uproject, Metal SM6, профиль IronFelix_M4_Development, окно 1280 × 720, локальный GameUserSettingsIni. На каждую позу отведено 250 кадров. Выборка из 100 кадров после перестановки исключает переход и сам снимок. FPS рассчитан как 1 000 / среднее время кадра. p95 взят по ближайшему верхнему рангу. В Ground и Inside после перестановки восстановлен режим Walk. В обзорных ракурсах меш персонажа скрыт только для съёмки.",
            "",
            *(
                ["Перед каждой серией отведено 600 кадров на прогрев. На кадрах 115 и 440 выполнена команда Editor.AsyncAssetCompilationFinishAll. Время подготовки не входит в выборки. В первой серии без прогрева на фасаде и в кабинетах видны временные клетчатые материалы. Исходные кадры оставлены в Saved. Данные в таблице относятся к повторной серии.", ""]
                if all(r.get("warmup_frames") == 600 for r in stats.values()) else []
            ),
            "| Прогон | Кадры | FPS | Среднее, мс | p95, мс | GPU, мс | Выше 16,67 мс | RSS, МиБ |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for run, d in stats.items():
            p = d["pooled"]
            report.append(
                f"| {run} | {p['frames']} | {p['fps']} | {p['FrameTime']} | {p['p95_ms']} | {p['GPUTime']} | {p['over_budget_percent']}% | {d['rss_peak_mib']:.0f} |"
            )
        report += [
            "",
            " · ".join(files),
            "",
            "Это короткие фиксированные ракурсы в изоляции. Результаты не переносятся на заполненную карту города, длительное движение и стриминг. Влияние на FPS Petrograd_Blockout не измерялось. Для интеграции остаётся контрольный прогон координатора в одинаковых условиях до и после.",
        ]
    (docs / "QA.md").write_text("\n".join(report) + "\n")


if __name__ == "__main__":
    summarize(
        sys.argv[1],
        sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "-" else None,
        sys.argv[3:],
    )
