"""Parse cooked Development stdout. Full samples stay under Saved."""

from pathlib import Path
from statistics import mean, median
import csv, math, sys, collections

root = Path(__file__).resolve().parents[2] / "Saved/Streaming"
scenarios = ("idle", "walk", "drive", "sectors", "spin", "stream")
columns = (
    "frame gt rt gpu mb loaded visible actors city hlod pending wait x y z kmh contacts sources".split()
)


def read(tag):
    rows = collections.defaultdict(list)
    text = (root / (tag + ".out")).read_text(errors="replace")
    assert all(
        v in text
        for v in [
            "CITY_FINISH",
            "CITY_START 1280x720",
            'gpu="Apple M4"',
            'deviceprofile="IronFelix_M4_Development"',
            'config="Development"',
            "CITY_GRIDNAME MainPartition",
        ]
    ), tag
    if any(v in text for v in ["CITY_ENTRY_FAILED", "Fatal error", "LogMetal: Error:"]):
        raise ValueError(
            f"{tag} failed or encountered a Metal error. Inspect the log before using measurements."
        )
    for line in text.splitlines():
        if "CITY_ROW " not in line:
            continue
        scenario, index, *values = line.split("CITY_ROW ", 1)[1].split(",")
        assert len(values) == len(columns)
        rows[scenario, int(index)].append(dict(zip(columns, map(float, values))))
    return rows


def metrics(samples):
    vals = lambda k: [r[k] for r in samples]
    ft = sorted(vals("frame"))
    lows = ft[-math.ceil(len(ft) * 0.01) :]
    waits = [w for w in vals("wait") if w > 0]
    result = dict(
        n=len(ft),
        fps=1000 / mean(ft),
        low=1000 / mean(lows),
        p95=ft[math.ceil(0.95 * len(ft)) - 1],
        max=ft[-1],
        over33=100 * sum(v > 1000 / 30 for v in ft) / len(ft),
        over100=sum(v > 100 for v in ft),
    )
    for k in columns[:10]:
        result[k] = mean(vals(k))
    result.update(
        waitmax=max(waits, default=0),
        pendingmax=max(vals("pending")),
        minZ=min(vals("z")),
        maxKmh=max(vals("kmh")),
        minContacts=min(vals("contacts")),
        sources=max(vals("sources")),
    )
    return {k: round(v, 2) for k, v in result.items()}


def summarize(tag):
    rows = read(tag)
    lines = []
    if ("idle", 1) in rows:
        for name in scenarios:
            group = [rows[name, i] for i in range(1, 4)]
            assert all(len(s) > 15 for s in group)
            for i, s in enumerate(group, 1):
                lines.append(dict(scene=name, run=i, **metrics(s)))
            lines.append(dict(scene=name, run="all", **metrics(sum(group, []))))
    else:
        for (name, i), samples in rows.items():
            if name not in ("warm", "settle", "range"):
                lines.append(dict(scene=name, run=i, **metrics(samples)))
    with open(root / (tag + ".csv"), "w") as f:
        writer = csv.DictWriter(f, fieldnames=lines[0].keys())
        writer.writeheader()
        writer.writerows(lines)
    print(tag)
    for r in lines:
        if ("idle", 1) in rows and r["run"] != "all":
            continue
        print(
            *(
                r[k]
                for k in "scene run fps low frame gt rt gpu mb loaded visible actors city hlod waitmax over100 minZ maxKmh minContacts sources".split()
            )
        )


if __name__ == "__main__":
    for tag in sys.argv[1:]:
        summarize(tag)
