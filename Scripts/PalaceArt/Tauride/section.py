"""Plot a dimensioned plan of the delivered walkable layer from its actual collision hulls."""

from pathlib import Path
import bpy, sys

sys.path.insert(0, str(Path(__file__).parent))
from tp_common import *
from paths import routes

bpy.ops.wm.open_mainfile(filepath=str(DOC / "TP17.blend"))
for col in bpy.data.collections:
    col.hide_viewport = False
bpy.context.view_layer.update()
output = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1250" height="1240" viewBox="0 0 1250 1240">',
    '<rect width="100%" height="100%" fill="#faf7ef"/>',
]


def label(x, y, msg, size=17, ink="#263b46", strong=400):
    output.append(
        f'<text x="{x}" y="{y}" font-family="Helvetica,Arial,sans-serif" font-weight="{strong}" font-size="{size}" fill="{ink}">{msg}</text>'
    )


def line(x, y, a, b, color, width=1):
    output.append(f'<path d="M{x} {y}L{a} {b}" stroke="{color}" stroke-width="{width}" fill="none"/>')


label(37, 44, "ТАВРИЧЕСКИЙ ДВОРЕЦ", 28, strong=700)
label(37, 72, "Декабрь 1917  /  игровая реконструкция первого этажа", 18)
label(966, 49, "TP17   •   INTERIORS", 18, strong=700)
line(37, 93, 1212, 93, "#36464b", 2)
for i in range(-4, 5):
    line(460 + 100 * i, 131, 460 + 100 * i, 1119, "#ddd9cf")
    label(446 + 100 * i, 125, str(i * 10), 14)
for i in range(10):
    line(60, 1060 - i * 100, 860, 1060 - i * 100, "#ddd9cf")
    label(21, 1065 - i * 100, str(-i * 10), 14)


def project(x, y):
    return (460 + x * 10, 1060 + y * 10)


layers = []
for ob in bpy.context.scene.objects:
    if not ob.name.startswith("UCX_SM_TP17_I_"):
        continue
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    xy = [project(q.x, -q.y) for q in pts[: len(pts) // 2]]
    z = max(q.z for q in pts)
    z0 = min(q.z for q in pts)
    typ = ob.name.split("TP17_I_")[1].split("_")[0]
    if z0 > 4.5:
        continue
    if typ == "Deputy":
        c = "#986546"
    elif typ == "Presidium":
        c = "#8f4b39"
    elif typ in ("Ionic", "Balcony"):
        c = "#175d63"
    elif typ == "Staircases" or (typ == "Duma" and z < 4 and z0 > 0.55):
        c = "#b99156"
    elif z < 4.4 and z0 < 0.55:
        c = "#f1e7d4" if typ != "Duma" else "#e1ddc6"
    else:
        c = "#283f49"
    points = " ".join("%.2f,%.2f" % v for v in xy)
    layers.append(
        (
            0 if typ == "Duma" and z0 < 0.5 and z < 4 else z,
            f'<polygon points="{points}" fill="{c}" stroke="#45403b" stroke-width=".28"/>',
        )
    )
output.extend(s for _, s in sorted(layers))
for _, x, y, a, b in routes:
    if max(y, b) < 0 and min(y, b) > -95:
        line(*project(x, y), *project(a, b), "#ce4d35", 2.4)
for i, (x, y, title) in enumerate(
    [
        (0, -6, "Вестибюль"),
        (0, -25, "Купольный зал"),
        (16.8, -14, "Лестничный узел"),
        (-25, -22, "Боковые комнаты"),
        (15, -31, "Коридор"),
        (0, -48, "Екатерининский зал"),
        (0, -58, "Парная колоннада"),
        (0, -71, "Думский зал"),
        (0, -88, "Трибуна и президиум"),
    ]
):
    u, v = project(x, y)
    for xx, yy in [(u, v), (918, 233 + 48 * i)]:
        output.append(f'<circle cx="{xx}" cy="{yy}" r="13" fill="#204853" stroke="#fff" stroke-width="1"/>')
        label(xx - 5, yy + 5, str(i + 1), 15, "#fff", 700)
    label(941, 239 + 48 * i, title, 17)
label(899, 145, "К ТАВРИЧЕСКОМУ САДУ ↑", 16, strong=700)
label(899, 178, "Восток слева, запад справа", 16)
line(898, 680, 1212, 680, "#737873")
label(899, 718, "ПРОВЕРКА ПЛАНА", 17, strong=700)
for i, t in enumerate(
    [
        "Контуры получены из UCX.",
        "Красные линии показывают",
        "заданные игровые маршруты.",
        "Координаты указаны в метрах.",
        "",
        "Прототипы — планы 1906 и",
        "1911 годов, схема Пиотровского",
        "1912 года. Перегородки, двери",
        "и 788 кресел приближённые.",
        "",
        "Верхние этажи и служебные",
        "крылья за пределами слоя.",
    ]
):
    label(899, 757 + i * 24, t, 16)
label(337, 1142, "К ПАРАДНОМУ ДВОРУ ↓", 17, strong=700)
line(40, 1173, 1212, 1173, "#737873")
label(
    39,
    1210,
    "IronFelix   /   TP17     •     План игровой модели. Для исторической сверки см. Sources.md.",
    16,
)
line(1042, 1202, 1142, 1202, "#283f49", 3)
for i in [1042, 1092, 1142]:
    line(i, 1196, i, 1208, "#283f49", 2)
label(1150, 1207, "10 м", 16)
output.append("</svg>")
(DOC / "Plan.svg").write_text("\n".join(output) + "\n")
print(len(layers), "interior hulls")
