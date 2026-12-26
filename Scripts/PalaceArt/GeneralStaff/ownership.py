"""Identify the exact PA17 transforms emitted for the three ranges and arch."""

from collections import defaultdict
from pathlib import Path
from math import sin, cos, radians, atan2, degrees, pi
import hashlib, json, sys, types

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Petrograd/Nevsky"))
from modules import Wall
from palace_data import survey, load
import palace_forms


def label(key, p):
    return f"PA17_{key}_{int(p[0]//19200)}_{int(p[1]//19200)}"


def collect(project):
    path = project / "Saved/Art/Fbx/layout.json"
    kits = json.loads(path.read_text())
    d = survey()
    table = defaultdict(list)
    result = defaultdict(list)
    index = defaultdict(list)

    def signature(key, p):
        return key, tuple(round(x, 5) for x in p)

    for k, item in kits.items():
        for p in item["placements"]:
            group = label(k, p)
            index[signature(k, p)].append((group, len(table[group])))
            table[group].append(p)

    def emit(key, w, x, y, z, scale=(1, 1, 1)):
        a = radians(13.3)
        u, v, _ = w.at(x, y, z)
        u -= 200
        v -= 26
        p = [
            (-sin(a) * u - cos(a) * v) * 100,
            (cos(a) * u - sin(a) * v) * 100,
            z * 100,
            degrees(atan2(w.s, w.c)) + 103.3,
            *scale,
        ]
        found = index[signature(key, p)]
        assert len(found) == 1 and not kits[key]["collision"], (key, p, found)
        group, i = found[0]
        assert i not in result[group]
        result[group].append(i)

    def trace(w, c, rich, gate=False):
        if not rich or w.length < 4.2:
            return
        assert c["style"] == "rossi" and not gate
        n = max(1, round(w.length / c["spacing"]))
        step = w.length / n
        h = sum(c["storeys"])
        if w.length > 10:
            for i in range(1, n, 5):
                emit("Drain", w, i * step - 0.39, 0.18, 0, (1, 1, (h - 0.44) / 20))
        for i in range(n):
            x = step * (i + 0.5)
            z = 0
            for j, rise in enumerate(c["storeys"]):
                width = min(2.71, step * (0.55 if j == 0 else 0.49))
                b = z + max(0.69, 0.17 * rise)
                t = z + 0.79 * rise
                ah = min(0.48 * width, (t - b) * 0.38) if j == 0 else 0
                if j == 0 and n >= 6 and i == n // 2:
                    emit("Door", w, x, 0.247, 0, (width * 0.52, 1, min(1, t / 3.4)))
                else:
                    emit("Casement", w, x, -0.116, b, (width * 0.5, 1, t - b - ah))
                    if j == 0:
                        emit("Transom", w, x, -0.116, t - ah, (width * 0.5, 1, ah))
                        emit("Rosette", w, x, 0.128, t + 0.122)
                z += rise
            emit("PipeBand", w, x, 0.366, h - 0.3, (step, 1, 1))

    generate = types.FunctionType(
        palace_forms.house.__code__, dict(vars(palace_forms), facade=trace)
    )
    for k in ("PStaffEast", "PStaffWest", "PStaffReturn"):
        generate(k, load("palace.json")[k], d[k], lambda *a: None)
    r = d["PArch"][0]
    w = Wall(None, r[1], r[3])
    for j in range(-9, 10):
        emit("Rosette", w, w.length / 2 + j * 1.17, 0.82, 25.54, (1.35, 1, 1.35))
    for j in range(23):
        theta = (j + 1) * pi / 24
        emit(
            "Rosette",
            w,
            w.length / 2 + 9.04 * cos(theta),
            0.19,
            10.75 + 9.04 * sin(theta),
        )
    return dict(
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        indices={k: sorted(v) for k, v in sorted(result.items())},
    )


if __name__ == "__main__":
    data = collect(Path(sys.argv[1]))
    print(len(data["indices"]), sum(map(len, data["indices"].values())), data["sha256"])
