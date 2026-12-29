"""Identify the old PA17 Guard trim by replaying the project's wall runs.
The original array indices are diagnostic only. The live groups can already be filtered.
"""

from pathlib import Path
import math
import sys
import types
import json
import hashlib
from collections import defaultdict, Counter

src = Path(__file__).resolve().parent


def identify(project):
    sys.path.insert(0, str(src.parents[1] / "Petrograd/Nevsky"))
    import palace_forms
    from palace_data import survey, load

    path = project / "Saved/Art/Fbx/layout.json"
    kits = json.loads(path.read_text())
    lookup = defaultdict(list)
    groups = defaultdict(list)
    matches = defaultdict(list)

    def signature(k, p):
        return k, tuple(round(q, 5) for q in p)

    for k in ("Casement", "Rosette", "Drain"):
        assert not kits[k]["collision"]
        for p in kits[k]["placements"]:
            group = f"PA17_{k}_{int(p[0] // 19200)}_{int(p[1] // 19200)}"
            lookup[signature(k, p)].append((group, len(groups[group])))
            groups[group].append(p)

    def emit(k, w, x, y, z, scale=(1, 1, 1)):
        a = math.radians(13.3)
        u, v = w.at(x, y, z)[:2]
        u -= 200
        v -= 26
        pose = [
            100 * (-math.sin(a) * u - math.cos(a) * v),
            100 * (math.cos(a) * u - math.sin(a) * v),
            100 * z,
            math.degrees(math.atan2(w.s, w.c)) + 103.3,
            *scale,
        ]
        found = lookup[signature(k, pose)]
        assert len(found) == 1, (k, pose)
        group, i = found[0]
        assert i not in matches[group]
        matches[group].append(i)

    def trace(w, c, rich, gate=False):
        if not rich or w.length < 4.2:
            return
        assert c["style"] == "guard" and not gate
        n = max(1, round(w.length / c["spacing"]))
        step = w.length / n
        if w.length > 10:
            for i in range(1, n, 5):
                emit(
                    "Drain",
                    w,
                    i * step - 0.39,
                    0.18,
                    0,
                    (1, 1, (sum(c["storeys"]) - 0.44) / 20),
                )
        for i in range(n):
            x = (i + 0.5) * step
            z = 0
            for j, rise in enumerate(c["storeys"]):
                bottom = z + max(0.69, 0.17 * rise)
                top = z + 0.79 * rise
                width = min(2.71, step * (0.49 if j else 0.55))
                emit("Casement", w, x, -0.116, bottom, (width * 0.5, 1, top - bottom))
                if j == 0:
                    emit("Rosette", w, x, 0.128, top + 0.122)
                z += rise

    generate = types.FunctionType(
        palace_forms.house.__code__, dict(vars(palace_forms), facade=trace)
    )
    generate(
        "PGuard", load("palace.json")["PGuard"], survey()["PGuard"], lambda *a: None
    )
    result = {}
    counts = Counter()
    for label, indices in sorted(matches.items()):
        k = label.split("_")[1]
        counts[k] += len(indices)
        result[label] = dict(
            mesh=kits[k]["name"],
            initial_count=len(groups[label]),
            indices=sorted(indices),
            world_cm_yaw_scale=[groups[label][i] for i in sorted(indices)],
        )
    assert counts == dict(Casement=356, Rosette=89, Drain=20), counts
    return dict(
        owner="PGuard",
        source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        counts=dict(counts),
        groups=result,
    )


def subtract(rows, target):
    """Match UE world poses in cm. All unaffected instances keep their relative order."""
    centers = defaultdict(list)
    for i, p in enumerate(rows):
        centers[tuple(round(x) for x in p[:3])].append(i)
    remove = set()
    for q in target:
        # Locate by centre first. Use a neighbourhood to handle near half-centimetre values.
        x, y, z = map(round, q[:3])
        candidates = [
            i
            for a in range(x - 1, x + 2)
            for b in range(y - 1, y + 2)
            for c in range(z - 1, z + 2)
            for i in centers.get((a, b, c), ())
            if math.dist(rows[i][:3], q[:3]) < 0.1
        ]
        assert len(candidates) <= 1, ("Ambiguous instance", q)
        if candidates:
            i = candidates[0]
            assert i not in remove and math.dist(rows[i][4:], q[4:]) < 0.001
            assert abs((rows[i][3] - q[3] + 180) % 360 - 180) < 0.01
            remove.add(i)
    return [p for i, p in enumerate(rows) if i not in remove], len(remove)


def test(project):
    source = json.loads((project / "Saved/Art/Fbx/layout.json").read_text())
    d = identify(project)
    for label, r in d["groups"].items():
        k = label.split("_")[1]
        before = [
            p
            for p in source[k]["placements"]
            if f"PA17_{k}_{int(p[0] // 19200)}_{int(p[1] // 19200)}" == label
        ]
        target = r["world_cm_yaw_scale"]
        after, n = subtract(before, target)
        assert n == len(r["indices"]) and after == [
            p for i, p in enumerate(before) if i not in r["indices"]
        ]
        assert subtract(after, target) == (after, 0)
    return d


if __name__ == "__main__":
    import os

    result = test(Path(os.environ["NG17_PROJECT"]))
    print("NG17_OWNERSHIP", result["counts"], len(result["groups"]))
