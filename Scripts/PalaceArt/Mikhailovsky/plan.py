"""Plot measured routes over the actual instance positions and stage C contours."""

from mp_common import *

r = read(DOC / "survey.json")["rings"]
routes = read(DOC / "paths.json")
models = read(DOC / "layout.json")["models"]
buf = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="1300" viewBox="-270 -336 590 650" font-family="Helvetica,Arial,sans-serif">'
]
add = buf.append
add('<rect x="-270" y="-336" width="590" height="650" fill="#f3f1e9"/>')


def label(x, y, t, size=6, ink="#1d3944", anchor="middle"):
    add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{ink}">{t}</text>')


def points(seq):
    return " ".join(f"{p[0]:.2f},{p[1]:.2f}" for p in seq)


def shape(k, fill):
    path = " ".join("M" + points(poly) + "Z" for poly in r[k])
    add(f'<path d="{path}" fill-rule="evenodd" fill="{fill}" stroke="#516770" stroke-width=".76"/>')


def path(seq, color, w):
    add(
        f'<polyline points="{points(seq)}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


label(-244, -304, "МИХАЙЛОВСКИЙ ДВОРЕЦ И САД", 13, anchor="start")
label(
    -243,
    -290,
    "МР17     /     Петроград     /     декабрь 1917     /     схема привязки и проверки",
    6,
    anchor="start",
)
for k in ["C03", "C04"]:
    shape(k, "#d1ddd2")
shape("CPond", "#88b1c9")
for a, b, w in routes["local_m"]:
    path([a, b], "#fbfaf4", w)
for k, row in models.items():
    if not k.startswith("LindenOak"):
        continue
    for a, b, *_ in row["places"]:
        x, y = local(a, b)
        add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.67" fill="#355b54" opacity=".58"/>')
path(r["C03"][0][19:53], "#865e92", 1.82)
add(
    '<rect x="-55" y="30" width="110" height="62" fill="#dccab2"/><ellipse cx="0" cy="60" rx="35" ry="16" fill="#d1ddd2"/>'
)
for s in [-1, 1]:
    path([(s * 4.5, 92), (s * 55, 92)], "#172e3b", 1.4)
path([(108, -79), (148, -79)], "#82543f", 4.2)
for k in ["C02", "CFr54363", "CFw235984453", "C05"]:
    shape(k, "#ba875b")
for x, y, t in [
    (0, 2, "1"),
    (-89, 20, "2"),
    (131, 36, "3"),
    (0, 70, "4"),
    (32, -248, "5"),
    (125, -94, "6"),
    (0, 187, "7"),
    (-25, -145, "8"),
]:
    add(f'<circle cx="{x}" cy="{y}" r="6.25" fill="#163340"/>')
    label(x, y + 2.55, t, 7, "#fff")
for i, t in enumerate(
    [
        "Дворец",
        "Фрейлинский флигель",
        "Этнографический отдел",
        "Курдонёр",
        "Павильон Росси",
        "Пруд",
        "Сквер",
        "Луг",
    ]
):
    label(215, 3 + i * 11, str(i + 1) + "   " + t, 6, anchor="start")
for x, y, name in [(-222, -146, "Калитка"), (-174, -96, "Ворота")]:
    label(x - 3, y + 1, name, 6, anchor="end")
if (DOC / "measurements.json").exists():
    proof = read(DOC / "measurements.json")
    assert not proof["movement"]["failed"]
    for pts in proof["movement"]["samples"].values():
        path(pts, "#fff", 2.73)
        path(pts, "#b54825", 1.71)
        for x, y, *_ in pts:
            add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.45" fill="#b54825"/>')
path([(-236, 230), (-186, 230)], "#163340", 1.36)
for x in [-236, -211, -186]:
    path([(x, 228), (x, 232)], "#163340", 1)
label(-211, 242, "50 м")
for i, (c, t) in enumerate(
    [
        ("#865e92", "Граница со Спасом на Крови  ·  SB17"),
        ("#b54825", "Замеры положения персонажа  ·  UE -game"),
        ("#ba875b", "Опорный контур сектора C"),
    ]
):
    path([(-235, 257 + i * 13), (-211, 257 + i * 13)], c, 2)
    label(-203, 259 + i * 13, t, 6, anchor="start")
label(297, 284, "+Y к площади    /    +X к восточному флигелю", 6, anchor="end")
add("</svg>")
(DOC / "plan.svg").write_text("\n".join(buf) + "\n")
