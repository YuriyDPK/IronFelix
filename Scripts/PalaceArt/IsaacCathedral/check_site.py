"""Check I01 survey registration and the clearance to adjacent survey polygons."""

import math
import json
from pathlib import Path
import sys
import time

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "Scripts/Petrograd/Nevsky"))
from isaac_data import survey
from plan_geometry import inside, cross, edges
from modules import Wall
import sculpture


def distance(p, q, t):
    x, y = t[0] - q[0], t[1] - q[1]
    a, b = p[0] - q[0], p[1] - q[1]
    h = max(0, min(1, (a * x + b * y) / max(x * x + y * y, 1e-10)))
    return math.hypot(a - h * x, b - h * y)


def validate():
    start = time.monotonic()
    out = root / "Saved/IsaacCathedral"
    d = survey()
    layout = json.loads((out / "layout.json").read_text())
    w = Wall(None, d["I01"][0][7], d["I01"][0][10])
    w.x, w.y = -251, 426.85
    assert abs(layout["yaw"] - 103.3 - math.degrees(math.atan2(w.s, w.c))) < 1e-6
    for (x, y), p in zip(
        [(-44.95, 26.65), (44.95, -26.65), (0, 26.65)],
        layout["registration"]["control_ue_cm"],
    ):
        a, b, _ = w.at(x, y, 0)
        t = math.radians(103.3)
        assert (
            math.dist(
                (
                    100 * ((a - 200) * math.cos(t) - (b - 26) * math.sin(t)),
                    100 * ((b - 26) * math.cos(t) + (a - 200) * math.sin(t)),
                ),
                p[:2],
            )
            < 0.01
        )
    # Conservative outline including the four-level returns of the stair platforms.
    outline = [
        (-55.6, 24.08),
        (-45.4, 24.08),
        (-45.4, 27.05),
        (-28.5, 27.05),
        (-28.5, 33.4),
        (-24.08, 33.4),
        (-24.08, 48.8),
    ]
    outline += [(-x, y) for x, y in reversed(outline)]
    outline += [(x, -y) for x, y in reversed(outline)]
    a = [w.at(x, y, 0)[:2] for x, y in outline]
    dist = {}
    for key, f in d.items():
        if key in ["I01", "west", "east", "I03"]:
            continue
        r = f[0]
        assert not any(
            cross(p, q, m) * cross(p, q, n) < -1e-6
            and cross(m, n, p) * cross(m, n, q) < -1e-6
            for p, q in edges(a)
            for m, n in edges(r)
        ), key
        assert not inside(a[0], r) and not inside(r[0], a), key
        dist[key] = min(
            min(distance(p, q, t) for p in x for q, t in edges(y))
            for x, y in ((a, r), (r, a))
        )
        assert dist[key] > 0.01, key
    print(len(dist), sorted(dist.items(), key=lambda i: i[1])[:6])
    m, p = sculpture.build()
    t = {k: sum(len(f) - 2 for f in b.faces) for k, b in m.items()}
    print(
        len(m),
        sum(map(len, p.values())),
        sum(t.values()),
        sum(v * len(p[k]) for k, v in t.items()),
        max(t.values()),
    )
    for k in ("Magi", "Theodosius", "Resurrection", "Valens"):
        crest = max(z + abs(x) * 0.38 for x, y, z in m[k].verts)
        assert crest <= 6.45, (k, crest)
    (out / "site.json").write_text(
        json.dumps(
            dict(clearances_m=dist, outline_plan_m=a, seconds=time.monotonic() - start),
            indent=2,
        )
    )


if __name__ == "__main__":
    validate()
