"""Summarise the first blocking object per centreline segment, in metres E/N."""

from pathlib import Path
import json, re, sys, collections

base = Path(__file__).resolve().parents[3]
report = base / "Saved/FullCity" / sys.argv[1]
ax, ay = json.loads((base / "Docs/Historical/FullCity/Streets.json").read_text())[
    "offset"
]
get = lambda k: json.loads((report / (k + ".json")).read_text())
components = get("components")
lookup = {k.split(":")[-1]: v for k, v in components.items()}


def point(p):
    return tuple(round(u, 2) for u in (float(p[1]) / 100 - ay, float(p[0]) / 100 - ax))


data = get("routes")
stats = collections.Counter()
for k, line in data.items():
    issues = line["errors"]
    if not issues:
        continue
    gaps = [point(e[1]) for e in issues if e[0] == "gap"]
    contact = []
    for fail in issues:
        stats[fail[0]] += 1
        if fail[0] == "blocked":
            hit = fail[-1]
            m = re.search(r"ImpactPoint=\(X=([^,]+),Y=([^,]+)", hit)
            key = next((v for a, v in lookup.items() if a in hit), "?")
            contact.append([key, point(m.groups()) if m else "unknown"])
    print(k, ("gap", len(gaps), gaps[0], gaps[-1]) if gaps else "", contact[:8])
print(len(data), sum(r["probes"] for r in data.values()), stats)
