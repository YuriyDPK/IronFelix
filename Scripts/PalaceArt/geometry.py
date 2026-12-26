"""Generate only additive pieces. Local axes and survey from the existing generator."""

import bpy, sys, json, random, hashlib
from pathlib import Path
from math import sin, cos, pi, radians, degrees, atan2, dist, hypot

src = Path(__file__).resolve().parent
root = src.parents[1]
sys.path[:0] = [str(src), str(root / "Scripts/Petrograd/Nevsky")]
from modules import Wall, Batch, BOX
from palace_forms import solid, rod
from palace_data import survey, load
from palette import houses, palette
from plan_geometry import inside, edges
from castle_terrain import point
from vasilyevsky_plan import BRIDGES
import palace_forms

bpy.ops.wm.read_factory_settings(use_empty=True)
out = root / "Saved/Art/Fbx"
out.mkdir(parents=True, exist_ok=True)
d = survey()
rng = random.Random(1917)
mats = {k: bpy.data.materials.new(k) for k in palette}
a = radians(13.3)


def xyz(x, y, z, a=a):
    return (-sin(a) * x - cos(a) * y, -cos(a) * x + sin(a) * y, z)


def ue(x, y, z):
    u, v, z = xyz(x - 200, y - 26, z)
    return [100 * u, -100 * v, 100 * z]


models = {}
layout = {}


def model(k):
    b = Batch()
    models[k] = b
    return Wall(b, (0, 0), (1, 0))


def place(k, p, yaw=0, scale=(1, 1, 1)):
    assert all(t > 0 for t in scale)
    layout.setdefault(k, []).append([*ue(*p), yaw + 103.3, *scale])


def along(k, w, x, y, z, scale=(1, 1, 1), ang=0):
    place(k, w.at(x, y, z), degrees(atan2(w.s, w.c)) + ang, scale)


def lathe(w, steps, mat="Iron", n=12, x=0, y=0):
    # Connected profile without hidden endcaps at every change of radius.
    pts = [
        w.at(x + r * cos(2 * pi * j / n), y + r * sin(2 * pi * j / n), z)
        for z, r in steps
        for j in range(n)
    ]
    faces = [
        (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
        for i in range(len(steps) - 1)
        for j in range(n)
    ]
    w.b.add(
        pts,
        faces + [tuple(reversed(range(n))), tuple(range(len(pts) - n, len(pts)))],
        mat,
    )


def curve(w, path, r, m="Iron", n=5):
    verts = []
    for i, (x, y, z) in enumerate(path):
        start, end = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        angle = atan2(end[2] - start[2], end[0] - start[0])
        for j in range(n):
            t = 2 * pi * j / n
            verts.append(
                w.at(
                    x - r * sin(angle) * cos(t),
                    y + r * sin(t),
                    z + r * cos(angle) * cos(t),
                )
            )
    w.b.add(
        verts,
        [
            (i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n)
            for i in range(len(path) - 1)
            for j in range(n)
        ],
        m,
    )


def scroll(w, x, y, z, r, sign, m="Iron"):
    path = []
    for i in range(18):
        t = i / 17
        a = 2.7 * pi * t
        path.append(
            (x + sign * cos(a) * r * (1 - 0.88 * t), y, z + sin(a) * r * (1 - 0.88 * t))
        )
    curve(w, path, 0.021, m)


def street():
    for k, multi in [("Lamp", False), ("Candelabrum", True)]:
        w = model(k)
        w.block(-0.23, 0.23, -0.23, 0.23, 0, 1.42, "Iron", True, False)
        lathe(
            w,
            [
                (0, 0.39),
                (0.19, 0.39),
                (0.25, 0.32),
                (0.28, 0.29),
                (0.34, 0.32),
                (0.45, 0.25),
                (0.97, 0.21),
                (1.05, 0.26),
                (1.13, 0.25),
                (1.21, 0.17),
                (1.32, 0.19),
                (1.48, 0.115),
                (3.98, 0.082),
                (4.05, 0.14),
                (4.13, 0.14),
                (4.18, 0.11),
                (4.36, 0.2),
                (4.4, 0.15),
            ],
            n=16,
        )
        for j in range(8):
            t = j * pi / 4
            w.ring(0.218 * cos(t), 0.218 * sin(t), 0.45, 0.96, 0.036, 0.027, "Iron", 6)
        for z, r in [(1.26, 0.19), (3.87, 0.108), (4.28, 0.182)]:
            w.ring(0, 0, z, z + 0.034, r, r, "Bronze", 16)

        def lantern(x, y, h):
            lathe(
                w,
                [(h, 0.10), (h + 0.12, 0.23), (h + 0.18, 0.22), (h + 0.21, 0.16)],
                "Iron",
                8,
                x,
                y,
            )
            lathe(w, [(h + 0.19, 0.165), (h + 0.82, 0.334)], "Marble", 8, x, y)
            for i in range(8):
                t = i * pi / 4
                rod(
                    w,
                    (x + 0.17 * cos(t), y + 0.17 * sin(t), h + 0.18),
                    (x + 0.34 * cos(t), y + 0.34 * sin(t), h + 0.83),
                    0.021,
                    "Iron",
                )
            lathe(
                w,
                [
                    (h + 0.8, 0.353),
                    (h + 0.86, 0.367),
                    (h + 0.91, 0.31),
                    (h + 1, 0.136),
                    (h + 1.14, 0.074),
                    (h + 1.19, 0.018),
                ],
                "Iron",
                8,
                x,
                y,
            )

        lantern(0, 0, 4.93 if multi else 4.38)
        if multi:
            w.ring(0, 0, 4.38, 4.95, 0.092, 0.057, "Iron")
            for j in range(4):
                t = j * pi / 2
                f = Wall(w.b, (0, 0), (cos(t), sin(t)))
                curve(
                    f,
                    [
                        (0.04, 0, 3.8),
                        (0.23, 0, 3.74),
                        (0.43, 0, 3.72),
                        (0.65, 0, 3.78),
                        (0.85, 0, 3.95),
                        (0.89, 0, 4.12),
                    ],
                    0.055,
                )
                scroll(f, 0.45, 0, 4.01, 0.26, -1)
                lantern(0.89 * cos(t), 0.89 * sin(t), 4.09)
    w = model("Bollard")
    lathe(
        w,
        [
            (0, 0.18),
            (0.12, 0.18),
            (0.16, 0.138),
            (0.63, 0.097),
            (0.67, 0.14),
            (0.71, 0.14),
            (0.78, 0.083),
            (0.8, 0.01),
        ],
    )
    w.block(-0.12, 0.12, -0.12, 0.12, 0, 0.76, "Iron", True, False)
    w = model("Bench")
    for s in (-0.81, 0.81):
        for j in (-1, 1):
            rod(w, (s, 0.28 * j, 0), (s, 0.14 * j, 0.49), 0.048, "Iron")
            w.block(
                s - 0.08, s + 0.08, 0.28 * j - 0.05, 0.28 * j + 0.05, 0, 0.04, "Iron"
            )
        rod(w, (s, -0.19, 0.31), (s, -0.35, 1.04), 0.048, "Iron")
        w.block(s - 0.05, s + 0.05, -0.27, 0.28, 0.39, 0.45, "Iron")
        scroll(w, s, 0, 0.22, 0.134, 1)
    for j in range(5):
        w.block(-1.04, 1.04, -0.24 + j * 0.104, -0.145 + j * 0.104, 0.45, 0.5, "Wood")
    for j in range(3):
        w.block(
            -1.04,
            1.04,
            -0.31 - j * 0.02,
            -0.25 - j * 0.02,
            0.64 + j * 0.13,
            0.75 + j * 0.13,
            "Wood",
        )
    w.block(-1, 1, -0.28, 0.24, 0, 0.57, "Iron", True, False)
    w = model("Fence")
    w.block(-1.5, 1.5, -0.22, 0.22, 0.19, 0.68, "Quay")
    w.block(-1.5, 1.5, -0.245, 0.245, 0.68, 0.78, "Granite")
    for z in (0.86, 2.24, 2.87):
        w.block(-1.5, 1.5, -0.069, 0.069, z, z + 0.064, "Iron")
    for i in range(12):
        x = -1.5 + i * 0.25
        w.ring(x, 0, 0.73, 3.11, 0.025, 0.023, "Iron", 6)
        lathe(w, [(3, 0.034), (3.11, 0.071), (3.27, 0.015)], "Iron", 6, x)
    for s in (-1, 1):
        for x, z, r in [
            (s * 0.54, 1.6, 0.48),
            (s * 1.04, 2.5, 0.28),
            (s * 0.29, 2.49, 0.21),
        ]:
            scroll(w, x, 0.082, z, r, s)
        curve(
            w,
            [
                (0, 0.08, 1.02),
                (0.66 * s, 0.08, 1.1),
                (1.05 * s, 0.08, 1.49),
                (1.18 * s, 0.08, 2.05),
                (1.41 * s, 0.08, 2.26),
            ],
            0.034,
        )
    w = model("GatePier")
    for z, t, r, m in [
        (0, 0.33, 0.53, "Granite"),
        (0.33, 2.73, 0.39, "Winter"),
        (2.73, 2.92, 0.47, "Granite"),
        (2.92, 3.12, 0.42, "Winter"),
        (3.12, 3.27, 0.52, "Granite"),
    ]:
        w.block(-r, r, -r, r, z, t, m)
    lathe(
        w, [(3.27, 0.28), (3.4, 0.17), (3.6, 0.29), (3.82, 0.16), (3.9, 0.26)], "Bronze"
    )
    w.block(-0.4, 0.4, -0.4, 0.4, 0, 3.2, "Granite", True, False)
    w = model("Grille")
    for s in (-1, 1):
        for i in range(3):
            scroll(w, s * (0.325 + i * 0.65), 0.03, 1.49, 0.31, s, "Bronze")
            scroll(w, s * (0.325 + i * 0.65), 0.03, 2.52, 0.31, -s, "Bronze")
        curve(
            w,
            [(s * 2 * i / 20, 0, 3.93 - 0.42 * (i / 20) ** 2) for i in range(21)],
            0.043,
            "Bronze",
        )
        curve(
            w,
            [
                (0, 0, 0.47),
                (0.96 * s, 0, 0.59),
                (1.65 * s, 0, 1.11),
                (1.87 * s, 0, 2.62),
            ],
            0.041,
            "Bronze",
        )
    w.block(-2, 2, -0.05, 0.05, 0.93, 1.04, "Iron")
    w = model("Chain")
    curve(
        w,
        [(i * 0.125, 0, 0.83 - 0.29 * sin(i * pi / 20)) for i in range(21)],
        0.027,
        "Bronze",
    )


street()


def facade_kits():
    # Layered profiles, with the original glass and collision planes left intact.
    w = model("Archivolt")
    for rad, depth, r in [(1.072, 0.095, 0.082), (1.151, 0.054, 0.041)]:
        curve(
            w,
            [
                (rad * cos(j * pi / 20), depth, rad * sin(j * pi / 20))
                for j in range(21)
            ],
            r,
            "WinterFrame",
            6,
        )
    w = model("Sill")
    for z, b, t in [
        (-0.03, 0.22, 1.22),
        (-0.1, 0.29, 1.28),
        (-0.185, 0.21, 1.19),
        (-0.25, 0.148, 1.14),
    ]:
        w.block(-t, t, 0, b, z - 0.064, z, "WinterFrame")
    for s in (-1, 1):
        w.block(
            s * 0.91 - 0.11, s * 0.91 + 0.11, 0.012, 0.188, -0.56, -0.11, "WinterFrame"
        )
        for j in range(3):
            x = s * (0.91 + j * 0.07)
            rod(
                w,
                (x, 0.186, -0.186),
                (x - 0.058 * s, 0.141, -0.61 + j * 0.07),
                0.054,
                "WinterFrame",
            )
    w = model("Crown")
    for s in [-1, 1]:
        curve(
            w,
            [
                (s * x, 0.22, z)
                for x, z in [
                    (1.48, -0.22),
                    (1.53, 0.1),
                    (1.41, 0.27),
                    (1.16, 0.33),
                    (0.86, 0.43),
                    (0.55, 0.64),
                    (0.18, 0.67),
                    (0.02, 0.53),
                ]
            ],
            0.082,
            "WinterFrame",
            7,
        )
        scroll(w, s * 1.234, 0.23, 0.077, 0.202, s, "WinterFrame")
        scroll(w, s * 0.47, 0.21, 0.312, 0.24, -s, "WinterFrame")
    solid(w, 0, 0.235, 0.43, 0.251, 0.122, 0.33, "WinterFrame", 12)
    w.panel(-0.204, 0.204, 0.234, 0.643, 0.36, "TerraRose")
    w = model("Capital")
    for t in range(7):
        a = t * pi / 6
        rod(
            w,
            (0.335 * cos(a), 0.335 * sin(a), -0.37),
            (0.537 * cos(a), 0.537 * sin(a), 0.05),
            0.102,
            "WinterFrame",
        )
    for s in [-1, 1]:
        scroll(w, s * 0.32, 0.4, 0.06, 0.142, s, "WinterFrame")
    lathe(
        w,
        [
            (-0.433, 0.34),
            (-0.38, 0.389),
            (-0.34, 0.34),
            (-0.11, 0.415),
            (0, 0.48),
            (0.087, 0.45),
        ],
        "WinterFrame",
        12,
    )
    w = model("Parapet")
    for s in [-1, 1]:
        x = s * 0.48
        w.block(x - 0.018, x + 0.018, -0.015, 0.082, 0.01, 0.45, "WinterFrame")
    for z in [0, 0.408]:
        w.block(-0.49, 0.49, 0.005, 0.081, z, z + 0.044, "WinterFrame")
    w = model("Drain")
    w.ring(0, 0, 0.4, 19.7, 0.092, 0.092, "Copper", 10)
    lathe(w, [(19.69, 0.105), (19.91, 0.222), (20, 0.23)], "Copper")
    rod(w, (0, 0, 0.42), (0, 0.31, 0.16), 0.093, "Copper")
    for i in range(7):
        z = 0.58 + i * 3.1
        w.ring(0, 0, z, z + 0.08, 0.111, 0.111, "Bronze")
        w.block(-0.036, 0.036, -0.205, 0, z, z + 0.05, "Iron")
    for key, finish in [("Cartouche", "TerraRose"), ("Rosette", "Rose")]:
        w = model(key)
        w.block(
            -0.255,
            0.255,
            -0.055,
            0.084,
            -0.255,
            0.255,
            "WinterFrame" if key == "Cartouche" else "Limestone",
        )
        w.panel(-0.23, 0.23, -0.23, 0.23, 0.087, finish)
        if key == "Cartouche":
            for s in (-1, 1):
                scroll(w, s * 0.38, 0, 0, 0.225, s, "WinterFrame")
                rod(w, (s * 0.32, 0, -0.11), (s * 0.61, 0, -0.37), 0.061, "WinterFrame")
    w = model("Transom")
    for t in (pi / 4, pi / 2, 3 * pi / 4):
        rod(w, (0, 0, 0), (cos(t) * 0.98, 0, sin(t) * 0.94), 0.034, "Painted")
    w.block(-1, 1, -0.03, 0.024, -0.042, 0.024, "Painted")
    w = model("Casement")
    for s in (-1, 1):
        w.block(s - 0.031, s + 0.031, -0.04, 0.04, 0, 1, "Painted")
    w.block(-0.037, 0.037, -0.04, 0.044, 0, 1, "Painted")
    for t in (0.04, 0.344, 0.69, 0.983):
        w.block(-1, 1, -0.037, 0.043, t - 0.009, t + 0.009, "Painted")
    w = model("Door")
    for s in (-1, 1):
        x = s * 0.48
        w.block(x - 0.48, x + 0.48, -0.104, 0, 0, 3.35, "Wood")
        for z, h in ((0.21, 0.66), (1, 1.97)):
            for sign in (-1, 1):
                u = x + sign * 0.347
                w.block(u - 0.034, u + 0.034, 0, 0.05, z, z + h, "Wood")
            for height in (z, z + h):
                w.block(x - 0.38, x + 0.38, 0, 0.05, height, height + 0.065, "Wood")
        w.block(
            s * 0.105 - 0.045, s * 0.105 + 0.045, 0.045, 0.089, 1.19, 1.51, "Bronze"
        )
        solid(w, s * 0.105, 0.126, 1.38, 0.059, 0.069, 0.061, "Bronze")
    w.block(-1, 1, 0, 0.126, 3.23, 3.4, "Wood")
    w.block(-1, 1, -0.055, 0.37, 0, 0.113, "Granite")
    w = model("Vase")
    lathe(
        w,
        [
            (0, 0.15),
            (0.07, 0.16),
            (0.13, 0.077),
            (0.31, 0.089),
            (0.48, 0.173),
            (0.57, 0.158),
            (0.65, 0.115),
            (0.71, 0.14),
            (0.76, 0.086),
            (0.91, 0.077),
            (1, 0.15),
        ],
        "WinterFrame",
        10,
    )
    w = model("Pennant")
    for s in (-1, 1):
        curve(
            w,
            [
                (0, 0, 0),
                (s * 0.24, 0.01, 0.17),
                (s * 0.5, 0, 0.31),
                (s * 0.67, 0, 0.32),
                (s * 0.8, 0, 0.4),
            ],
            0.05,
            "Bronze",
        )
        for j in range(4):
            x = s * (0.15 + 0.16 * j)
            solid(w, x, 0.03, 0.105 + 0.06 * j, 0.109, 0.068, 0.19, "Bronze", 7)
    w = model("PipeBand")
    w.block(-0.5, 0.5, -0.13, 0.14, -0.045, 0.045, "Limestone")
    for i in range(4):
        x = i * 0.25 - 0.44
        w.block(x, x + 0.124, -0.09, 0.12, -0.21, -0.04, "Limestone")
    for k, m in [("Walk", "Quay"), ("Row", "Sets"), ("Bed", "Earth"), ("Draw", "Deck")]:
        w = model(k)
        w.block(-0.5, 0.5, -0.5, 0.5, -0.065, 0, m)
    w = model("Curb")
    w.block(-0.495, 0.495, -0.1, 0.1, -0.11, -0.016, "Granite")
    w.block(-0.49, 0.49, -0.091, 0.091, -0.016, 0, "Granite")
    w = model("Board")
    w.block(-0.61, 0.61, -0.04, 0.04, -0.18, 0.18, "Painted")
    for z in (-0.166, 0.166):
        w.block(-0.605, 0.605, 0.04, 0.05, z - 0.009, z + 0.009, "Limestone")
    for x in (-0.592, 0.592):
        w.block(x - 0.01, x + 0.01, 0.04, 0.05, -0.16, 0.16, "Limestone")


facade_kits()


def strip(k, w, y, z, width, start=0, end=None):
    if end is None:
        end = w.length
    if end - start > 0.05:
        along(k, w, (end + start) / 2, y, z, (end - start, width, 1))


def curb(w, y, z):
    n = max(1, round(w.length / 1.53))
    for j in range(n):
        along("Curb", w, (j + 0.5) * w.length / n, y, z, (w.length / n, 1, 1))


def decorate(w, c, rich, gate=False):
    if not rich or w.length < 4.2:
        return
    style = c["style"]
    h = sum(c["storeys"])
    bar = style == "baroque"
    n = 15 if gate else max(1, round(w.length / c["spacing"]))
    step = w.length / n
    if gate:
        for i in (-1, 1):
            along("Grille", w, w.length / 2 + i * step, -0.77, 0)
    if w.length > 10 and not gate:
        for i in range(1, n, 5):
            along("Drain", w, i * step - 0.39, 0.18, 0, (1, 1, (h - 0.44) / 20))
    if w.length > 14 and not (
        style in ("atlas", "guard", "pavilion") and w.length > 50
    ):
        # Shallow facing on top of existing street collision, with gaps at carriage portals.
        for start, end in (
            [(0, 6 * step), (9 * step, w.length)] if gate else [(0, w.length)]
        ):
            strip("Walk", w, 1.63, 0.081 + (n % 7) * 0.001, 3.26, start, end)
            g = Wall(None, w.at(start, 0, 0)[:2], w.at(end, 0, 0)[:2])
            curb(g, 3.28, 0.098)
    for i in range(n):
        x = step * (i + 0.5)
        z = 0
        for j, rise in enumerate(c["storeys"]):
            hole = gate and j == 0 and 6 <= i <= 8
            width = min(2.71, step * (0.55 if j == 0 else 0.49))
            bottom = z + max(0.69, 0.17 * rise)
            t = z + 0.79 * rise
            arch = (
                bar
                and j != 2
                or style in ("atlas", "theatre", "pavilion", "rossi")
                and j == 0
            )
            ah = min(0.48 * width, (t - bottom) * 0.38) if arch else 0
            door = (
                j == 0
                and not bar
                and style in ("regular", "classical", "rossi", "theatre")
                and n >= 6
                and i == n // 2
            )
            if door:
                along("Door", w, x, 0.247, 0, (width * 0.52, 1, min(1, t / 3.4)))
            elif not hole:
                along(
                    "Casement", w, x, -0.116, bottom, (width * 0.5, 1, t - bottom - ah)
                )
                if bar:
                    along("Sill", w, x, 0.018, bottom, (width * 0.5, 1, 1))
                    if arch:
                        along("Archivolt", w, x, 0.029, t - ah, (width * 0.5, 1, ah))
                    if j == 1:
                        along("Crown", w, x, 0.24, t + 0.005, (width * 0.51, 1, 1))
                    if j == 2:
                        along(
                            "Parapet", w, x, 0.028, bottom - 0.77, (width * 0.94, 1, 1)
                        )
                if arch:
                    along("Transom", w, x, -0.116, t - ah, (width * 0.5, 1, ah))
                if j == 0 or j == 2 and bar:
                    along("Cartouche" if bar else "Rosette", w, x, 0.128, t + 0.122)
            z += rise
        if bar:
            along("Capital", w, step * i + 0.19, 0.3, 20.72)
            if i % 3 == 0 or gate and abs(i - 7) < 2:
                along("Capital", w, step * i + 1.03, 0.25, 20.72, (0.86, 0.86, 1))
            for j in range(1, 6, 2):
                along(
                    "Vase",
                    w,
                    step * (i + j / 6) + 0.053,
                    0.228,
                    h + 0.02,
                    (0.64, 0.64, 1.15),
                )
        if style == "rossi":
            along("PipeBand", w, x, 0.366, h - 0.3, (step, 1, 1))


# Ask the existing generator for exactly the same consolidated runs and gate flags.
old = palace_forms.facade
try:
    palace_forms.facade = decorate
    for k in houses:
        palace_forms.house(k, load("palace.json")[k], d[k], lambda *args: None)
finally:
    palace_forms.facade = old
r = d["PArch"][0]
arch = Wall(None, r[1], r[3])
for j in range(-9, 10):
    along("Rosette", arch, arch.length / 2 + j * 1.17, 0.82, 25.54, (1.35, 1, 1.35))
for j in range(23):
    theta = (j + 1) * pi / 24
    along(
        "Rosette",
        arch,
        arch.length / 2 + 9.04 * cos(theta),
        0.19,
        10.75 + 9.04 * sin(theta),
    )
r = d["PAlexander"][0]
base = Wall(None, *r[:2])
c = base.length / 2
center = base.at(c, -c, 0)
for i in range(4):
    p, q = [
        base.at(c + x, -c + y, 0)
        for x, y in [(-10, -10), (-10, 10), (10, 10), (10, -10), (-10, -10)][i : i + 2]
    ]
    f = Wall(None, p[:2], q[:2])
    for j in range(8):
        along("Chain", f, j * 2.5, 0.11, 0)
        along("Pennant", f, j * 2.5, 0.02, 1.18, (0.33, 0.33, 0.32))
    for j in range(-2, 3):
        along("Rosette", f, 10 + j * 0.91, -5.284, 5.55, (1.6, 1, 1.6))
    along("Candelabrum", f, -2.36, 2.36, 0.026, (1.24,) * 3)
    strip("Row", f, 1.24, 0.037 + i * 0.001, 2.32, -1, 21)
# Strips of setts from the triumphal arch towards the palace, stopping at the monument.
for a, b in [
    (arch.at(arch.length / 2, 1.2, 0), (center[0] + 13, center[1] + 11)),
    ((center[0] - 13, center[1] - 11), (78, -293)),
]:
    w = Wall(None, a[:2], b[:2])
    for s in (-1, 1):
        strip("Row", w, 3.45 * s, 0.039, 1.08)


def winter_tree(k, bush=False):
    w = model(k)
    if not bush:
        lathe(
            w,
            [
                (0, 0.33),
                (0.51, 0.25),
                (2.3, 0.192),
                (4.5, 0.153),
                (6.1, 0.09),
                (8.2, 0.032),
            ],
            "Bark",
            10,
        )
        w.block(-0.174, 0.174, -0.174, 0.174, 0, 3.8, "Bark", True, False)

    def split(o, t, length, r, level):
        x, y, z = o
        tilt = rng.uniform(0.36, 1.08)
        end = (
            x + length * cos(t) * cos(tilt),
            y + length * sin(t) * cos(tilt),
            z + length * sin(tilt),
        )
        mid = (
            (x + end[0]) * 0.5 + rng.uniform(-0.12, 0.12),
            (y + end[1]) * 0.5 + rng.uniform(-0.1, 0.1),
            (z + end[2]) * 0.5 + 0.057,
        )
        pts = []
        for p, radius in [(o, r), (mid, r * 0.82), (end, r * 0.55)]:
            for i in range(5):
                a = i * 2 * pi / 5
                pts.append((p[0] + radius * cos(a), p[1] + radius * sin(a), p[2]))
        w.b.add(
            pts,
            [
                (i * 5 + j, i * 5 + (j + 1) % 5, i * 5 + (j + 1) % 5 + 5, i * 5 + j + 5)
                for i in (0, 1)
                for j in range(5)
            ],
            "Bark",
        )
        if level:
            for s in (-1, 1):
                split(
                    end,
                    t + s * rng.uniform(0.34, 1.27),
                    length * rng.uniform(0.49, 0.81),
                    r * 0.62,
                    level - 1,
                )
            if level >= 2:
                split(mid, t + 1.66, length * 0.55, r * 0.49, level - 2)

    for i in range(13):
        split(
            (0, 0, 0.03 if bush else 2.45 + i * 0.445),
            i * 2.4,
            rng.uniform(0.32, 0.68)
            if bush
            else rng.uniform(1.59, 2.38) * (1 - 0.026 * i),
            0.029 if bush else 0.115 - i * 0.006,
            2 if bush else 3,
        )


for k in ("Elm", "Linden", "Shrub"):
    winter_tree(k, k == "Shrub")


def garden():
    ring = d["Fence"][0]
    for i, (p, q) in enumerate(edges(ring)):
        if i not in (0, 11, 69, 13):
            continue
        w = Wall(None, p, q)
        n = round(w.length / 3)
        for j in range(n):
            along(
                "Fence", w, (j + 0.5) * w.length / n, 0, 0.004, (w.length / n / 3, 1, 1)
            )
    w = Wall(None, ring[54], ring[55])
    for end in (0, w.length):
        side = 1 if not end else -1
        along("GatePier", w, end + side * 2, 0, 0.06)
        along("Fence", w, end + side * 4, 0.08, 0.05, (1.2, 1, 1.12), side * 65)
    pool = tuple(sum(a) / len(a) for a in zip(*d["Pool"][0]))
    w = Wall(None, pool, (pool[0] + 0.77, pool[1] + 0.64))

    def xy(x, y):
        return w.at(x, y, 0)[:2]

    garden_edges = [Wall(None, p, q) for p, q in edges(ring)]

    def clear(pt, r):
        return inside(pt, ring) and all(
            dist(
                g.at(
                    max(0, min(g.length, (pt[0] - g.x) * g.c + (pt[1] - g.y) * g.s)),
                    0,
                    0,
                )[:2],
                pt,
            )
            > r
            for g in garden_edges
        )

    # Continuous clipped axes and an annular path around the existing pool.
    for i in range(4):
        t = i * pi / 2
        spoke = Wall(None, pool, xy(cos(t), sin(t)))
        length = 10
        while length < 125 and clear(spoke.at(length, 0, 0)[:2], 2.2):
            length += 0.5
        strip("Bed", spoke, 0, 0.088, 3.45, 8.05, length)
        for j in range(18, int(length - 5), 21):
            side = 1 if j % 2 == 0 else -1
            if clear(spoke.at(j, 2.54 * side, 0)[:2], 1.6):
                along("Bench", spoke, j, 2.54 * side, 0.06, ang=180 if side == 1 else 0)
    for j in range(40):
        t = 2 * pi * j / 40
        along(
            "Bed",
            w,
            8.83 * cos(t),
            8.83 * sin(t),
            0.082 + (j % 2) * 0.002,
            (1.81, 3.7, 1),
            90 + degrees(t),
        )
    for j in range(-9, 9):
        for i in range(-4, 5):
            x = j * 9 + rng.uniform(-1, 1)
            y = i * 8 + rng.uniform(-0.9, 0.9)
            if min(abs(x), abs(y)) < 6 or hypot(x, y) < 14 or not clear(xy(x, y), 4.3):
                continue
            s = rng.uniform(0.74, 1.28)
            along(
                rng.choice(("Elm", "Linden")),
                w,
                x,
                y,
                0.058,
                (s, s, s),
                rng.uniform(0, 360),
            )
            if rng.random() < 0.54:
                for r in (-1, 1):
                    along(
                        "Shrub",
                        w,
                        x + 2.18 * r,
                        y + 1.1,
                        0.058,
                        (1.28, 1.12, 0.89),
                        rng.uniform(0, 360),
                    )


garden()


def shores():
    bank = d["Neva"]
    for i, (p, q) in enumerate(zip(bank, bank[1:])):
        if i < 61 or i >= 100 or 108.2 <= p[0] < 115.41:
            continue
        w = Wall(None, p, q)
        if w.length < 0.51:
            continue
        strip("Walk", w, -1.84, 0.077 + i * 0.0001, 3.3, -0.05, w.length + 0.05)
        curb(w, -3.49, 0.104)
        if w.length >= 17:
            for j in range(7, int(w.length) - 3, 29):
                along("Lamp", w, j, -0.92, 0.086)
            for j in range(4, int(w.length) - 4, 8):
                along("Bollard", w, j, -3.22, 0.082)
    # The 1914-16 landing lies on the Admiralty side of the crossing.
    w = Wall(None, bank[27], bank[31])
    stairs = model("Landing")
    for j in range(19):
        stairs.block(
            -9.85, 9.85, j * 0.356, j * 0.356 + 0.357, -3.97, -0.168 * j, "Quay", True
        )
    for s in (-1, 1):
        stairs.block(
            10.47 * s - 0.68, 10.47 * s + 0.68, 0, 6.8, -3.96, -0.26, "Granite", True
        )
        stairs.block(
            10.47 * s - 0.79, 10.47 * s + 0.79, 0.02, 6.88, -0.28, -0.04, "Granite"
        )
    stairs.block(-11.2, 11.2, 6.75, 9.32, -3.97, -3.17, "Quay", True)
    along("Landing", w, w.length / 2, 0.22, 0)
    _, p, q, width = BRIDGES["Palace"]
    w = Wall(None, point(*p), point(*q))
    for s in (-1, 1):
        x = w.length / 2
        strip(
            "Draw",
            w,
            0,
            0.074,
            width - 4,
            x + 0.05 if s > 0 else x - 29.3,
            x + 29.3 if s > 0 else x - 0.05,
        )
        for j in range(-2, 3):
            along(
                "Bollard",
                w,
                x + 14.5 * j,
                s * (width / 2 - 1.6),
                0.15,
                (0.64, 0.64, 0.65),
            )
    w2 = model("Splice")
    w2.block(-0.27, 0.27, -0.036, 0.036, -0.48, 0.48, "Painted")
    for x in (-0.175, 0.175):
        for z in range(-3, 4):
            solid(w2, x, 0.037, z * 0.125, 0.024, 0.021, 0.024, "Iron", 6)
    for side in (-1, 1):
        for i in range(-5, 6):
            along(
                "Splice",
                w,
                w.length / 2 + i * 5.45,
                side * (width / 2 - 0.022),
                -0.78,
                ang=180 if side < 0 else 0,
            )
    for p in [(47, -144, 0), (223, -154, 0.025), (201, -328, 0.025), (21, -202, 0.025)]:
        place("Candelabrum", p, 0, (1.42,) * 3)


shores()


def export(k, b):
    name = "SM_PA_" + k

    def new_mesh(label, verts, faces):
        data = bpy.data.meshes.new(label)
        data.from_pydata(
            [(x, -y, z) for x, y, z in verts], [], [f[::-1] for f in faces]
        )
        data.update()
        ob = bpy.data.objects.new(label, data)
        bpy.context.collection.objects.link(ob)
        ob.select_set(True)
        return ob

    bpy.ops.object.select_all(action="DESELECT")
    ob = new_mesh(name, b.verts, b.faces)
    bpy.context.view_layer.objects.active = ob
    slots = sorted(set(b.slots))
    mesh = ob.data
    for m in slots:
        mesh.materials.append(mats[m])
    mesh.polygons.foreach_set("material_index", [slots.index(m) for m in b.slots])
    uv = mesh.uv_layers.new(name="Local")
    values = []
    for f in mesh.polygons:
        n = f.normal
        axis = max(range(3), key=lambda j: abs(n[j]))
        pts = [
            (mesh.vertices[j].co[(axis + 1) % 3], mesh.vertices[j].co[(axis + 2) % 3])
            for j in f.vertices
        ]
        low = list(map(min, zip(*pts)))
        high = list(map(max, zip(*pts)))
        for j, p in enumerate(pts):
            values.extend(
                ((0, 0), (1, 0), (1, 1), (0, 1))[j]
                if slots[f.material_index] in ("Rose", "TerraRose")
                else [(p[a] - low[a]) / max(1e-7, high[a] - low[a]) for a in range(2)]
            )
    uv.uv.foreach_set("vector", values)
    mesh.validate()
    mesh.update()
    assert all(f.area > 1e-10 for f in mesh.polygons), k
    for i, hull in enumerate(b.hulls):
        new_mesh(f"UCX_{name}_{i:02d}", hull, BOX)
    digest = hashlib.sha256(
        repr((b.verts, b.faces, b.slots, b.hulls, values)).encode()
    ).hexdigest()[:14]
    file = out / (name + "_" + digest + ".fbx")
    if not file.exists():
        assert "FINISHED" in bpy.ops.export_scene.fbx(
            filepath=str(file),
            use_selection=True,
            axis_forward="-Y",
            axis_up="Z",
            mesh_smooth_type="FACE",
            bake_anim=False,
            use_triangles=True,
            use_tspace=True,
            path_mode="STRIP",
        )
    boxes = []
    for hull in b.hulls + ([b.verts] if k in ("Walk", "Draw") else []):
        lo = list(map(min, zip(*hull)))
        hi = list(map(max, zip(*hull)))
        boxes.append(
            [
                [50 * (u + v) for u, v in zip(lo, hi)],
                [100 * (v - u) for u, v in zip(lo, hi)],
            ]
        )
    return dict(
        name=name,
        file=file.name,
        hash=digest,
        slots=slots,
        boxes=boxes,
        collision=len(boxes),
        tri=sum(len(f) - 2 for f in b.faces),
        placements=layout.get(k, []),
    )


manifest = {k: export(k, b) for k, b in models.items()}
(out / "layout.json").write_text(json.dumps(manifest, indent=1))
print(
    "PILOT_LAYOUT", [(k, len(v["placements"]), v["tri"]) for k, v in manifest.items()]
)
