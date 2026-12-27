"""Sample the projected upper envelope, straight edges and perspective, no GPU or UE."""

from blocks import *
from math import *
from html import escape
import json
from pathlib import Path

src = Path(__file__).resolve().parent
docs = src.parents[2] / "Docs/Historical/PeterPaulFortress"
views = [
    ("Дворцовая набережная", 282, 631, 1.76, 210, 1410, 2.4),
    ("Стрелка Васильевского острова", -279, 732, 1.76, 208, 1420, 2.6),
    ("Нева", 383, 1056, 0.22, 214, 1430, 5),
]
width = 1280
f = width * 0.5 / tan(radians(32.5))


def profile(rows, models, view, far):
    _, e, n, z, tx, ty, tilt = view
    p, q, _ = ue(e, n, z)
    u = atan2(tx - e, ty - n)
    c, s = cos(u), sin(u)
    d, t = cos(radians(tilt)), sin(radians(tilt))
    top = [None] * width

    def draw(g, X, Y, Z, a=0, sx=1, sy=1, sz=1):
        a = radians(a)
        ca, sa = cos(a), sin(a)
        ps = []
        for x, y, h in g.v:
            x, y = X + ca * sx * x - sa * sy * y, Y + sa * sx * x + ca * sy * y
            h = h * sz + Z
            b = c * x + s * y
            dep = b * d + h * t
            assert dep > 0.1
            ps.append(
                (
                    width * 0.5 + f * (c * y - s * x) / dep,
                    360 - f * (h * d - b * t) / dep,
                )
            )
        # Both end points of a projected span are sampled at half-pixel intervals.
        # Subpixel visibility of an antenna is not guaranteed by the sampling grid.
        for face in g.f:
            x, y = ps[face[-1]]
            for idx in face:
                l, h = ps[idx]
                if x != l:
                    left = max(0, ceil(min(x, l) - 0.5))
                    right = min(width - 1, floor(max(x, l) - 0.5))
                    if left <= right:
                        m = (h - y) / (l - x)
                        for j in range(left, right + 1):
                            r = y + (j + 0.5 - x) * m
                            if top[j] is None or r < top[j]:
                                top[j] = r
                x, y = l, h

    for k, r in rows.items():
        if r["far"] != far or r["section"] == "Trees":
            continue
        x, y, h = r["pivot_cm"]
        x = (x - p) / 100
        y = (y - q) / 100
        draw(models[k], x, y, h / 100 - z)
        for key, parts in r["groups"].items():
            for a, b, v, *tr in parts:
                draw(models[key], x + a, y + b, v - z, *tr)
    return top


def run():
    rows, models = generate()
    records = {}
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1030" viewBox="0 0 1440 1030" font-family="Arial,sans-serif"><rect width="100%" height="100%" fill="#f3f0e8"/>'
    ]

    def label(x, y, t, size=18, color="#1f3842", family="Arial"):
        svg.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-family="{family}" font-size="{size}">{escape(t)}</text>'
        )

    label(66, 48, "IRONFELIX    /    PF17     •     ПРОВЕРКА ГЕОМЕТРИИ", 16, "#916347")
    label(66, 108, "Силуэт через Неву", 56, "#173540", "Georgia")
    label(843, 89, "●  Подробная версия", 20)
    label(1092, 89, "—  Дальняя версия", 20, "#be5d2f")
    for j, view in enumerate(views):
        name, e, n, h, x, y, pitch = view
        near = profile(rows, models, view, False)
        far = profile(rows, models, view, True)
        diff = sorted(
            abs(i - k) for i, k in zip(near, far) if i is not None and k is not None
        )
        stats = dict(
            mean_px=round(sum(diff) / len(diff), 2),
            p95_px=round(diff[ceil(len(diff) * 0.95) - 1], 2),
            peak_px=round(max(diff), 2),
            compared_columns=len(diff),
            unmatched=sum((a is None) != (b is None) for a, b in zip(near, far)),
            eye_ENZ_m=[e, n, h],
            target_EN_m=[x, y],
            pitch=pitch,
        )
        records[name] = stats
        z = 157 + 261 * j
        label(68, z, name, 24)
        label(
            866,
            z,
            "Среднее %.2f px     /     P95 %.2f px     /     max %.2f px"
            % (stats["mean_px"], stats["p95_px"], stats["peak_px"]),
            17,
            "#526866",
        )
        svg.append(
            f'<rect x="68" y="{z+14}" width="1304" height="204" fill="#dbe5e4"/>'
        )
        shift = z + 24 - min(q for r in (near, far) for q in r if q != None)
        scale = min(
            1,
            182
            / (
                max(q for r in (near, far) for q in r if q != None)
                - min(q for r in (near, far) for q in r if q != None)
            ),
        )
        if scale < 1:
            shift = z + 24 - scale * min(q for r in (near, far) for q in r if q != None)
        for idx, ar in enumerate([near, far]):
            pts = [
                (x + 80, shift + val * scale)
                for x, val in enumerate(ar)
                if val is not None
            ]
            if idx == 0:
                pts.extend([(pts[-1][0], z + 218), (pts[0][0], z + 218)])
            svg.append(
                '<polyline points="'
                + " ".join("%d,%.2f" % v for v in pts)
                + '" '
                + (
                    'fill="#1f3842"'
                    if not idx
                    else 'fill="none" stroke="#dc7c46" stroke-width="1.45"'
                )
                + "/>"
            )
    label(
        68,
        963,
        "Проекция 1280 × 720, горизонтальный угол 65°. Ошибка измерена по общим столбцам до масштабирования графика.",
        17,
    )
    label(
        68,
        995,
        "Без деревьев, атмосферы и отсечения по дальности. Проверка контуров исходных моделей до экранного выбора LOD.",
        17,
    )
    (docs / "Silhouettes.svg").write_text("".join(svg) + "</svg>")
    (docs / "Silhouettes.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n"
    )
    print(records)


if __name__ == "__main__":
    run()
