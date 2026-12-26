"""Resolve PA17 ownership by the original emission order, then check every wall.

Only the first baroque building is Winter. A shared type can span multiple squares
and buildings. Do not select instances by label or bounding rectangle alone.
"""

from pathlib import Path
import math, sys, json, types
from collections import Counter

project = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(project / "Scripts/Petrograd/Nevsky"))
from palace_data import survey, load
import palace_forms


def cut():
    bykey = json.loads((project / "Saved/Art/Fbx/layout.json").read_text())
    counts = Counter()

    def trace(w, c, rich, gate=False):
        if not rich or w.length < 4.2:
            return
        n = 15 if gate else max(1, round(w.length / c["spacing"]))
        total = 3 * n - 3 * int(gate)
        arches = 2 * n - 3 * int(gate)
        pairs = len({i for i in range(n) if i % 3 == 0 or (gate and abs(i - 7) < 2)})
        table = dict(
            Grille=2 * int(gate),
            Drain=len(range(1, n, 5)) if w.length > 10 and not gate else 0,
            Casement=total,
            Sill=total,
            Archivolt=arches,
            Transom=arches,
            Cartouche=arches,
            Crown=n,
            Parapet=n,
            Capital=n + pairs,
            Vase=n * 3,
        )
        for key, count in table.items():
            pos = counts[key]
            section = bykey[key]["placements"][pos : pos + count]
            assert len(section) == count and not bykey[key]["collision"]
            for x, y, z, yaw, *_ in section:
                a = math.radians(13.3)
                dx, dy = (
                    200 + (-math.sin(a) * x + math.cos(a) * y) / 100 - w.x,
                    26 + (-math.cos(a) * x - math.sin(a) * y) / 100 - w.y,
                )
                along = dx * w.c + dy * w.s
                depth = dy * w.c - dx * w.s
                assert -0.1 < along < w.length + 0.1 and -0.81 < depth < 0.36, (
                    key,
                    pos,
                    depth,
                    along,
                    w.length,
                )
                assert (
                    abs(
                        (yaw - 103.3 - math.degrees(math.atan2(w.s, w.c)) + 180) % 360
                        - 180
                    )
                    < 0.001
                )
            counts[key] += count

    generator = types.FunctionType(
        palace_forms.house.__code__,
        dict(vars(palace_forms), facade=trace, winter_tunnel=lambda *a: None),
    )
    generator(
        "PWinter", load("palace.json")["PWinter"], survey()["PWinter"], lambda *a: None
    )
    return dict(counts)


if __name__ == "__main__":
    v = cut()
    print(v, sum(v.values()))
