"""Generate a vector index directly from the shared georeference."""

from pathlib import Path
import math
from blocks import lots, ue

src = Path(__file__).resolve().parent
out = src.parents[2] / "Docs/Historical/PalaceEmbankment/Index.svg"
origin = ue(lots["36"]["rings"][0][24])
a = math.radians(59.3)


def xy(p):
    u, v, z = ue(p)
    x, y = (u - origin[0]) / 100, (v - origin[1]) / 100
    return 74 + 1.452 * (x * math.cos(a) + y * math.sin(a)), 245 + 1.452 * (
        -x * math.sin(a) + y * math.cos(a)
    )


lines = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1540" height="580" viewBox="0 0 1540 580">',
    '<rect width="1540" height="580" fill="#faf7ef"/>',
    '<g font-family="Helvetica, Arial, sans-serif" fill="#243436">',
]


def label(x, y, t, size=16, align="start", weight=400, color="#243436"):
    lines.append(
        f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{align}" font-size="{size}" fill="{color}" font-weight="{weight}">{t}</text>'
    )


def segment(a, b, stroke="#85908a", size=1):
    lines.append(
        f'<path d="M{a[0]:.1f} {a[1]:.1f} L{b[0]:.1f} {b[1]:.1f}" fill="none" stroke="{stroke}" stroke-width="{size}"/>'
    )


label(74, 54, "Дворцовая набережная", 34, weight=700)
label(74, 83, "Петроград  ·  декабрь 1917 года  /  план размещения PE17", 17)
label(1444, 56, "IRONFELIX   /   1 : 1", 17, "end", 700)
label(1444, 84, "К Суворовской площади  →", 15, "end")
label(740, 130, "С Т О Р О Н А    Н Е В Ы", 14, "middle", 400, "#5e797a")
for k, r in lots.items():
    p, q = [xy(r["rings"][0][t]) for t in r["front"]]
    c = (
        "#bcc6c2"
        if k in ["36", "34"]
        else "#b76543" if k in ["32", "26", "18", "06A"] else "#568084"
    )
    d = " ".join(
        "M" + " L".join("%.2f %.2f" % xy(t) for t in ring) + " Z" for ring in r["rings"]
    )
    lines.append(
        f'<path d="{d}" fill="{c}" fill-rule="evenodd" stroke="#faf7ef" stroke-width="1.25"/>'
    )
    segment(p, q, "#243436", 2)
    mid = (p[0] + q[0]) / 2
    if k == "12":
        label(p[0] + 15, 163, "12", 16, "middle", 700)
        segment((p[0] + 15, 171), (p[0] + 15, p[1] - 3))
        mid += 17
    label(mid, 163, {"12": "10", "06A": "6А"}.get(k, k.lstrip("0")), 16, "middle", 700)
    segment((mid, 171), (mid, (p[1] + q[1]) * 0.5 - 3))
    if r.get("passage"):
        segment(*map(xy, r["passage"]), "#f8da88", 4)
    if k == "06A":
        end = q
    if k == "06":
        segment(end, p, "#b76543", 4)
for x, col, t in [
    (74, "#b76543", "Дворцы, театр и ограда"),
    (400, "#568084", "Остальные корпуса"),
    (705, "#bcc6c2", "Существующие корпуса"),
    (1040, "#e1b044", "Оси проездов"),
]:
    segment((x, 491), (x + 31, 491), col, 10)
    label(x + 44, 496, t)
segment((1298.8, 491), (1444, 491), "#243436", 2)
for i in range(3):
    x = 1298.8 + i * 72.6
    segment((x, 484), (x, 497), "#243436", 2)
    label(x, 475, ["0", "50", "100 м"][i], 13, "middle")
label(
    74,
    551,
    "Линия и дворы по геоданным Nevsky  ·  © OpenStreetMap contributors, ODbL 1.0  ·  Контуры современной съёмки, историческая атрибуция приведена отдельно.",
    14,
)
out.write_text("\n".join(lines + ["</g></svg>"]) + "\n")
