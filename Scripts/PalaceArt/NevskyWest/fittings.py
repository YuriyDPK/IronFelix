"""Interchangeable street fittings. Metres, +Y faces the pavement."""

from math import sin, cos, pi
from kit import module, place, solid, arc, tube, oval, turned, I, Z, S
from details import sash


def register():
    for key, a, h, style, stone in [
        ("Window", 0.7, 2.1, "flat", S),
        ("Crown", 0.7, 2.1, "crown", S),
        ("Round", 0.7, 2.1, "arch", S),
        ("Door", 0.855, 3.54, "bankdoor", "Band"),
        ("Portal", 0.855, 3.54, "door", "Polish"),
        ("Service", 0.61, 1.752, "flat", "Render"),
        ("GraniteLight", 0.75, 2.1, "flat", "Rapakiwi"),
        ("ArchedGranite", 0.5, 2, "arch", "Polish"),
    ]:
        sash(key, a, h, style, stone)
    for k in ("Case", "CurvedCase", "Double", "Tall"):
        window(k)
    w = module("Pipe")
    tube(
        w,
        [
            (0, 0.392, 0.282),
            (0, 0.215, 0.531),
            (0, 0.215, 16.33),
            (0, 0.446, 16.648),
            (0, 0.474, 16.99),
        ],
        [0.137, 0.095, 0.095, 0.143, 0.174],
        Z,
        12,
    )
    for j in range(7):
        z = 0.708 + 2.35 * j
        w.block(-0.043, 0.043, 0, 0.196, z, z + 0.104, I)
        turned(w, 0, 0.215, [(z, 0.111), (z + 0.083, 0.111)], Z, 12)
    w = module("FanWindow")
    oval(w, 0, 0, 0.478, 0.478, 0.124, -0.18, 0.182, S, 24)
    oval(w, 0, 0, 0.556, 0.556, 0.043, 0.157, 0.211, "Band", 24)
    solid(
        w,
        [(0.481 * cos(i * pi / 16), 0.481 * sin(i * pi / 16)) for i in range(32)],
        -0.131,
        0.021,
        "Glazing",
    )
    w.block(-0.03, 0.03, 0.021, 0.063, -0.48, 0.48, "Frame")
    w.block(-0.48, 0.48, 0.019, 0.066, -0.03, 0.03, "Frame")
    w = module("Hood")
    for s in (-1, 1):
        for d in (0, 0.23, 0.46, 0.69):
            x = s * (0.772 - d * 0.99)
            w.block(
                x - 0.105,
                x + 0.105,
                0.257,
                0.794,
                0,
                0.206,
                "Spruce" if d in (0.23, 0.69) else "Band",
            )
    tube(w, [(-1, 0.51, 0.21), (1, 0.51, 0.21)], 0.081, I)
    for s in (-1, 1):
        tube(w, [(s * 0.886, 0.036, -0.32), (s * 0.886, 0.568, 0.017)], 0.025, I, 6)
    w = module("Bay")
    from modules import Wall

    outline = [(-1.029, -0.015), (-0.713, 0.827), (0.713, 0.827), (1.029, -0.015)]
    for p, q in zip(outline, outline[1:]):
        f = Wall(w.b, p, q)
        f.block(0, f.length, -0.086, 0.017, 0.19, 3.573, "Glazing")
        for z, h, d in (
            (0, 0.259, 0.095),
            (0.265, 0.257, 0.043),
            (0.53, 0.073, 0.053),
            (2.623, 0.075, 0.046),
            (3.36, 0.134, 0.037),
            (3.493, 0.158, 0.092),
            (3.654, 0.108, 0.154),
        ):
            f.block(
                -0.075,
                f.length + 0.075,
                -0.108,
                d,
                z,
                z + h,
                "OakTrim" if z < 3.6 else Z,
            )
        for t in (0, 0.5, 1):
            x = f.length * t
            f.block(x - 0.04, x + 0.04, -0.083, 0.062, 0.36, 3.51, "Frame")
        f.plane(
            [
                (0, 0.145, 3.76),
                (0, -0.8, 3.99),
                (f.length, -0.8, 3.99),
                (f.length, 0.145, 3.76),
            ],
            Z,
        )
    for x in (-0.738, 0.738):
        solid(
            w,
            [
                (x - 0.09, -0.532),
                (x + 0.09, -0.532),
                (x + 0.152, 0.005),
                (x - 0.152, 0.005),
            ],
            0,
            0.478,
            S,
        )
        w.block(x - 0.092, x + 0.092, 0, 0.77, -0.155, 0.036, S)
    w = module("Lamp")
    tube(
        w,
        [(0, 0, 0.184), (0, 0.592, 0.295), (0, 0.738, 0.24), (0, 0.738, 0.129)],
        0.026,
        I,
        7,
    )
    turned(w, 0, 0.738, [(-0.31, 0.038), (-0.28, 0.112), (0.036, 0.16)], "Inlay", 6)
    turned(w, 0, 0.738, [(0.027, 0.192), (0.071, 0.189), (0.176, 0.064)], I, 6)
    for j in range(6):
        t = j * pi / 3
        tube(
            w,
            [
                (0.114 * cos(t), 0.738 + 0.114 * sin(t), -0.291),
                (0.162 * cos(t), 0.738 + 0.162 * sin(t), 0.047),
            ],
            0.014,
            I,
            5,
        )


def window(key):
    # The display backing, glass, muntins and outer brass edging are separate planes.
    w = module(key)
    double = key == "Double"
    cap = 0.619 if key in ("CurvedCase", "Double") else 0
    top = 3.506 - cap
    m = "Frame" if key == "Tall" else "OakTrim"
    w.block(-1, 1, -0.614, -0.527, 0, top, "Shadow")
    parts = 2 if double else 3
    for j in range(parts):
        a, b = [-1 + 2 * t / parts for t in (j, j + 1)]
        w.block(a, b, -0.387, -0.344, 0.154, top, "Glazing" if j % 2 == 0 else "Shadow")
        w.block(a, b, -0.344, -0.323, top * 0.71, top, "Transom")
    if cap:
        solid(
            w,
            [(cos(pi * i / 20), top + cap * sin(pi * i / 20)) for i in range(21)],
            -0.404,
            -0.302,
            "Transom",
        )
        for r, q, d, mat in [
            (0, 0.072, -0.157, m),
            (0.071, 0.078, 0.079, "Band"),
            (0.147, 0.044, 0.138, "Band"),
        ]:
            arc(w, 0, top, 1 + r, cap + r, q, -0.38, d, mat, n=18)
        for j in range(1, 6):
            t = pi * j / 6
            tube(
                w, [(0, -0.25, top), (cos(t), -0.25, top + 0.619 * sin(t))], 0.02, m, 6
            )
    for z, h, mat in (
        (0.01, 0.176, m),
        (top * 0.71, 0.067, m),
        (top - 0.079, 0.078, m),
        (0.197, 0.037, "Bronze"),
        (top * 0.704 - 0.037, 0.034, "Bronze"),
    ):
        w.block(-1.001, 1.001, -0.417, -0.196, z, z + h, mat)
    for j in range(parts + 1):
        x = -1 + 2 * j / parts
        a = 0.037 if 0 < j < parts else 0.073
        w.block(x - a, x + a, -0.401, -0.19, 0, top, m)
        w.block(x - 0.013, x + 0.013, -0.19, -0.165, 0, top, "Bronze")
    for s in (-1, 1):
        w.block(
            s * 1.044 - 0.06,
            s * 1.044 + 0.06,
            -0.322,
            0.082,
            0,
            top,
            "Polish" if key == "Tall" else "Oak",
        )
    if not cap:
        w.block(-1.102, 1.102, -0.338, 0.065, top, top + 0.112, m)
    w.block(-1.09, 1.09, -0.433, 0.118, -0.124, 0.043, "Plinth")


def balcony(w, x, a, z):
    n = max(1, round(a * 2))
    t = 2 * a / n
    w.block(x - a - 0.06, x + a + 0.06, -0.023, 1.075, z - 0.133, z, S)
    w.block(x - a - 0.084, x + a + 0.084, 0.934, 1.117, z - 0.111, z - 0.023, "Band")
    for j in range(n):
        place("ScrollRail", w, x - a + t * (j + 0.5), 1.02, z, scale=(t / 0.932, 1, 1))
    for sign in (-1, 1):
        p = x + a * sign
        place("ScrollRail", w, p, 0.512, z, scale=(1.097, 1, 1), rot=90)
        for j in range(3):
            u = p - sign * 0.227
            w.block(
                u - 0.13,
                u + 0.13,
                -0.07,
                0.977 - 0.247 * j,
                z - 0.279 - 0.13 * j,
                z - 0.127 - 0.13 * j,
                S,
            )


def pediment(w, x, a, z, h, stone):
    solid(w, [(x - a, z), (x, z + h), (x + a, z)], -0.151, 0.177, stone)
    for d, dh, r in [(0, 0.117, 0.275), (0.154, 0.102, 0.41), (0.31, 0.065, 0.51)]:
        for sign in (-1, 1):
            solid(
                w,
                [
                    (x, z + h + d),
                    (x + a * sign, z + d),
                    (x + a * sign, z + d + dh),
                    (x, z + h + d + dh),
                ],
                -0.118,
                r,
                stone,
            )
    w.block(x - a - 0.137, x + a + 0.137, -0.251, 0.537, z - 0.098, z + 0.057, stone)
    if a > 3.2:
        oval(w, x, z + h * 0.38, 0.466, 0.466, 0.086, 0.165, 0.29, "Band", n=18)
        for sign in (-1, 1):
            place("Festoons", w, x + sign * 1.36, 0.163, z + 0.411)


# Text is removable and kept out of the street shell. Only examples with a local source.
SIGNS = {
    "03": [(0.266, 0.341, "МЕХА", "Claret")],
    "05": [(0.222, 0.326, "ЦВѢТЫ", "Spruce")],
    "06": [
        (0.226, 0.389, "А. БУРХАРДЪ", "Ink"),
        (0.763, 0.389, "ГРАММОФОНЫ", "Claret"),
    ],
    "08": [(0.52, 0.886, "КНИЖНЫЙ МАГАЗИНЪ", "Spruce")],
    "10": [(0.391, 0.643, "ФОТОГРАФІЯ", "Claret")],
    "13": [(0.471, 0.314, "М. О. ВОЛЬФЪ", "Spruce")],
    "18": [(0.368, 0.22, "CONSTANTIN SHAPIRO", "Ink")],
}


def lettering(w, k, lots, z):
    import bpy
    from pathlib import Path

    font = Path("/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf")
    for j, (center, length, caption, color) in enumerate(SIGNS.get(k, [])):
        name = "Board" + k + str(j)
        f = module(name)
        width = length * w.length
        f.block(-width / 2, width / 2, 0, 0.116, -0.33, 0.33, color)
        for sign in (-1, 1):
            p = sign * width / 2
            f.block(p - 0.034, p + 0.034, 0.092, 0.158, -0.327, 0.327, "Bronze")
            p = sign * 0.317
            f.block(-width / 2, width / 2, 0.112, 0.166, p - 0.018, p + 0.018, "Inlay")
        # Freeze the visible words to geometry. No font file or alphabet asset is exported.
        fontdata = bpy.data.fonts.load(str(font), check_existing=True)
        curve = bpy.data.curves.new("legend", "FONT")
        curve.font = fontdata
        curve.body = caption
        curve.resolution_u = 3
        curve.extrude = 0.013
        curve.space_character = 1.153
        ob = bpy.data.objects.new("legend", curve)
        bpy.context.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = ob.to_mesh()
        assert len(me.vertices) > 45, (caption, len(me.vertices))
        xs, ys, zs = zip(*(v.co[:] for v in me.vertices))
        scale = 0.435 / (max(ys) - min(ys))
        sx = min((width - 0.25) / (max(xs) - min(xs)), 1.57 * scale)
        mx, my = (max(xs) + min(xs)) * 0.5, (max(ys) + min(ys)) * 0.5
        pts = [
            ((x - mx) * sx, 0.152 + e, (y - my) * scale) for x, y, e in zip(xs, ys, zs)
        ]
        f.b.add(pts, [list(reversed(p.vertices[:])) for p in me.polygons], "Inlay")
        ob.to_mesh_clear()
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.curves.remove(curve)
        bpy.data.fonts.remove(fontdata)
        place(name, w, center * w.length, 0.165, z)
        lots["signs"].append(
            dict(mesh=name, caption=caption, address=k, confidence="C", optional=True)
        )
