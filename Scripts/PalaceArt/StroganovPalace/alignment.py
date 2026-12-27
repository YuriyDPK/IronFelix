"""Reproject fixed architectural landmarks. Pixel picks are from the cited plates.
Residuals describe this fit, not independent metric survey errors.
"""

import math
from pathlib import Path

out = Path(__file__).resolve().parents[3] / "Saved/StroganovPalace"


def project(eye, aim, hfov, size, v):
    width, height = size

    def unit(p):
        return [i / math.hypot(*p) for i in p]

    f = unit([b - a for a, b in zip(eye, aim)])
    right = unit((-f[1], f[0], 0))
    up = [-f[2] * right[1], f[2] * right[0], f[0] * right[1] - f[1] * right[0]]

    def dot(d):
        return sum(i * (b - a) for i, b, a in zip(d, v, eye))

    scale = width / 2 / math.tan(math.radians(hfov) / 2) / dot(f)
    return (width / 2 + scale * dot(right), height / 2 - scale * dot(up))


def measure(plan, views):
    q = plan["lots"]
    x = q["frontage_m"][0]
    c = x / 2
    west = q["survey"][1]
    near = q["axes_m"]["Nevsky"][-3]
    window = q["axes_m"]["Nevsky"][9]
    landmarks = {
        "Corner": (
            (1920, 1427),
            [
                ("junction_eave", (x, 0, 15.2), (951, 605)),
                ("junction_plinth", (x, 0, 0.12), (958, 1077)),
                ("east_eave", (0, 0, 15.2), (71, 701)),
                ("east_plinth", (0, 0, 0.12), (78, 978)),
                ("west_eave", (*west, 15.2), (1774, 661)),
                ("west_plinth", (*west, 0.12), (1776, 992)),
                ("crest", (c, 0.69, 18.43), (365, 589)),
                ("arrival", (near, 0, 0.165), (818, 1062)),
                ("gate", (c, 0, 0.12), (372, 1020)),
                ("pediment", (x + 1.6, west[1] / 2, 18.43), (1442, 563)),
            ],
        ),
        "Prospect": (
            (650, 576),
            [
                ("junction_eave", (x, 0, 15.20), (520, 44)),
                ("junction_plinth", (x, 0, 0.12), (527, 500)),
                ("east_eave", (0, 0, 15.2), (66, 312)),
                ("east_plinth", (0, 0, 0.12), (72, 449)),
                ("crest", (c, 0.69, 18.43), (167, 208)),
                ("arrival", (near, 0, 0.165), (386, 489)),
                ("arrival_balcony", (near, 1, 5), (389, 378)),
                ("gate", (c, 0, 0.12), (164, 465)),
            ],
        ),
        "Gate1912": (
            (650, 434),
            [
                ("boss_left", (c - 0.951, 0.20, 2.677), (420, 231)),
                ("boss_right", (c + 0.951, 0.20, 2.677), (518, 231)),
                ("threshold", (c, 0.12, 0.17), (469, 370)),
                ("keystone", (c, 0.16, 4.059), (484, 151)),
                ("bollard_left", (c - 1.715, 0.63, 1.05), (369, 321)),
                ("bollard_right", (c + 1.715, 0.63, 1.05), (614, 322)),
                ("spring", (window, 0, 3.297), (112, 207)),
                ("sill", (window, 0, 0.965), (112, 302)),
            ],
        ),
    }
    result = {}
    for name, (size, lst) in landmarks.items():
        eye, aim, hfov = views[name]
        rows = []
        for key, p, ref in lst:
            pixel = project(eye, aim, hfov, size, p)
            rows.append(
                dict(
                    label=key,
                    point_m=p,
                    ref=ref,
                    model=[round(k, 2) for k in pixel],
                    error_px=round(math.dist(pixel, ref), 2),
                )
            )
        result[name] = dict(
            source_px=size,
            markers=rows,
            mean_px=sum(r["error_px"] for r in rows) / len(rows),
        )
    return result
