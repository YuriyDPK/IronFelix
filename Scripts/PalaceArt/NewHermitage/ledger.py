"""Identify the pilot's exact PNew emissions, even inside mixed ISM batches."""

import types
from collections import defaultdict
from math import sin, cos, radians, atan2, degrees
from palace_data import survey, load
import palace_forms


def cut():
    bykey = defaultdict(list)

    def trace(w, c, rich, gate=False):
        if not rich or w.length < 4.2:
            return
        assert not gate and c["style"] == "atlas"

        def emit(key, x, y, z, sx=1, sy=1, sz=1):
            u, v, _ = w.at(x, y, z)
            u -= 200
            v -= 26
            a = radians(13.3)
            bykey[key].append(
                [
                    100 * (-sin(a) * u - cos(a) * v),
                    100 * (cos(a) * u - sin(a) * v),
                    100 * z,
                    degrees(atan2(w.s, w.c)) + 103.3,
                    sx,
                    sy,
                    sz,
                ]
            )

        n = max(1, round(w.length / c["spacing"]))
        step = w.length / n
        if w.length > 10:
            for i in range(1, n, 5):
                emit(
                    "Drain",
                    i * step - 0.39,
                    0.18,
                    0,
                    1,
                    1,
                    (sum(c["storeys"]) - 0.44) / 20,
                )
        if 14 < w.length <= 50:
            emit("Walk", w.length / 2, 1.63, 0.081 + (n % 7) * 0.001, w.length, 3.26)
            count = max(1, round(w.length / 1.53))
            for j in range(count):
                emit(
                    "Curb", (j + 0.5) * w.length / count, 3.28, 0.098, w.length / count
                )
        for i in range(n):
            x = (i + 0.5) * step
            z = 0
            for j, rise in enumerate(c["storeys"]):
                width = min(2.71, step * (0.55 if j == 0 else 0.49))
                b = z + max(0.69, 0.17 * rise)
                t = z + 0.79 * rise
                h = min(0.48 * width, (t - b) * 0.38) if j == 0 else 0
                emit("Casement", x, -0.116, b, width * 0.5, 1, t - b - h)
                if h:
                    emit("Transom", x, -0.116, t - h, width * 0.5, 1, h)
                    emit("Rosette", x, 0.128, t + 0.122)
                z += rise

    run = types.FunctionType(
        palace_forms.house.__code__, dict(vars(palace_forms), facade=trace)
    )
    run("PNew", load("palace.json")["PNew"], survey()["PNew"], lambda *args: None)
    return dict(bykey)
