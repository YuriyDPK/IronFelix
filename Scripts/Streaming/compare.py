"""Generate Markdown from cooked runs. Keep CPU, GPU and frame intervals separate."""

import sys
from report import read, metrics, scenarios


def compare(tag):
    rows = read(tag)
    measured = []
    for scene in scenarios:
        groups = [rows[scene, i] for i in range(1, 4)]
        assert all(len(s) > 15 for s in groups)
        data = sum(groups, [])
        measured.extend(data)
        a = metrics(data)
        if scene == "drive":
            assert all(max(v["kmh"] for v in group) > 60 for group in groups)
            assert a["minContacts"] > 0 and a["minZ"] > 0
        if scene == "walk":
            assert all(max(v["kmh"] for v in group) > 5 for group in groups)
            assert a["minZ"] > 0
        fields = "fps low frame p95 max gt rt gpu mb loaded actors city hlod waitmax over100".split()
        print("|", tag, "|", scene, "|", " | ".join(str(a[k]) for k in fields), "|")
    return measured


if __name__ == "__main__":
    print(
        "| Серия | Тест | FPS | 1% low | мс | p95 | max | GT | RT | GPU* | МиБ | Ячейки | Акторы | NEV | HLOD | Ждали, мс | >100 мс |"
    )
    print("|---|---|" + "---:|" * 15)
    batches = {t: compare(t) for t in sys.argv[1:]}
    print()
    for tag, data in batches.items():
        spikes = [s for s in data if s["frame"] > 100]
        quiet = sum(s["pending"] == s["wait"] == 0 for s in spikes)
        print(
            f'- {tag} — {len(spikes)} кадров дольше 100 мс. У {quiet} из них в этом кадре не отмечено ожидания или завершения активации. Пик процесса в измеренных интервалах {int(max(s["mb"] for s in data))} МиБ.'
        )
