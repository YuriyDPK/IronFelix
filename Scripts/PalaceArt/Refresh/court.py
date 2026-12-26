"""Blender. Palace Square finish pass, independent from the city FBX set."""

from pathlib import Path
import json, sys, math
from math import cos, sin, pi, dist, hypot
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

src = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(src), str(src / "WinterPalace")]
import palace_kit as g
from palace_kit import Wall, Batch, rod, solid, lathe, curve, scroll, model, along, d
from palace import planting
import ornaments as figure
import atelier

g.out = g.root / "Saved/Architecture/Refresh/Fbx"
g.out.mkdir(exist_ok=True, parents=True)
anchors = {}


def anchored(key, b, origin):
    # Old NEV pivots are in UE north/east, with zero yaw. Preserve the actor GUIDs.
    ox, oy, _ = g.ue(*origin, 0)

    def world(v):
        x, y, z = g.ue(*v)
        return ((x - ox) * 0.01, (y - oy) * 0.01, z * 0.01)

    b.verts = list(map(world, b.verts))
    b.hulls = [list(map(world, h)) for h in b.hulls]
    anchors[key] = [ox, oy, 0]
    g.models[key] = b


def slab(b, rings, lo, hi, m, collision):
    assert not collision and len(rings) == 1
    ring = rings[0]
    vs = [Vector((*p, hi)) for p in ring]
    area = 0
    for tri in tessellate_polygon([vs]):
        a, c, e = [vs[i] for i in tri]
        signed = (c - a).cross(e - a).z
        area += abs(signed) / 2
        b.face([tuple(a), tuple(c), tuple(e)] if signed > 0 else [tuple(a), tuple(e), tuple(c)], m)
    assert abs(area - abs(sum(x * v - y * u for (x, y), (u, v) in g.edges(ring)) * 0.5)) < 0.1
    for p, q in g.edges(ring):
        b.face([(*p, lo), (*q, lo), (*q, hi), (*p, hi)], m)


def conservatory():
    b, _, _ = planting(d, slab, separate_fence=True)
    b.slots = [("Earth", "Granite", "Glass", "Grass", "Sets", "River")[i] for i in b.slots]
    anchored("WinterGround", b, (-244, 75))
    # One continuous perimeter. Two gaps on the axial alleys and two street gates.
    w = model("WinterIron")
    w.block(-1.5, 1.5, -0.20, 0.20, -0.12, 0.47, "Granite")
    w.block(-1.5, 1.5, -0.23, 0.23, 0.47, 0.59, "Quay")
    w.block(-1.5, 1.5, -0.245, 0.245, 0.59, 0.63, "Granite")
    w.block(-1.5, 1.5, -0.20, 0.20, -0.03, 3.10, "Iron", True, False)
    for z in (0.72, 1.02, 2.38, 2.86, 2.98):
        w.block(-1.5, 1.5, -0.045, 0.045, z, z + 0.047, "Iron")
    for j in range(13):
        x = (j - 6) * 0.23
        height = 3.12 + 0.31 * (1 - abs(j - 6) / 6) ** 2
        lathe(
            w,
            [
                (0.62, 0.023),
                (0.75, 0.041),
                (0.87, 0.026),
                (height - 0.16, 0.022),
                (height - 0.13, 0.047),
                (height - 0.09, 0.029),
                (height, 0.022),
            ],
            "Iron",
            7,
            x,
        )
        lathe(w, [(height - 0.012, 0.019), (height + 0.07, 0.056), (height + 0.22, 0.006)], "Bronze", 6, x)
        for z in (0.87, 2.63):
            curve(
                w,
                [(x + 0.094 * cos(i * pi / 7), 0.062, z + 0.126 * sin(i * pi / 7)) for i in range(15)],
                0.015,
                "Iron",
                4,
            )
    for s in (-1, 1):
        for x, z, r in [(0.49, 1.5, 0.41), (0.97, 2.02, 0.36), (0.24, 2.16, 0.19)]:
            scroll(w, x * s, 0.081, z, r, s)
        curve(
            w, [(s * (0.12 + 1.24 * i / 22), 0.09, 1.09 + 1.22 * sin(pi * i / 44)) for i in range(23)], 0.029
        )
    lathe(
        w,
        [
            (-0.07, 0.129),
            (0.76, 0.11),
            (0.93, 0.097),
            (2.93, 0.085),
            (3.04, 0.14),
            (3.12, 0.103),
            (3.17, 0.064),
            (3.26, 0.105),
            (3.37, 0.007),
        ],
        "Iron",
        9,
        -1.5,
    )
    solid(w, 0, 0.088, 1.83, 0.26, 0.057, 0.345, "Bronze", 12)
    solid(w, 0, 0.117, 1.83, 0.201, 0.06, 0.287, "Copper", 12)
    for s in (-1, 1):
        for j in range(5):
            a = 0.57 * j + 0.27
            solid(w, s * 0.244 * sin(a), 0.148, 1.83 + 0.31 * cos(a), 0.049, 0.021, 0.051, "Bronze", 6)
    w = model("WinterPier")
    for z, h, r, m in [
        (0, 0.25, 0.54, "Granite"),
        (0.25, 0.55, 0.49, "Quay"),
        (0.55, 0.64, 0.51, "Granite"),
        (0.64, 2.94, 0.39, "Quay"),
        (2.94, 3.05, 0.44, "Granite"),
        (3.05, 3.21, 0.49, "Quay"),
        (3.21, 3.30, 0.54, "Granite"),
    ]:
        w.block(-r, r, -r, r, z - 0.02, h, m)
    w.block(-0.4, 0.4, -0.4, 0.4, 0, 3.25, "Granite", True, False)
    lathe(
        w,
        [
            (3.3, 0.28),
            (3.41, 0.2),
            (3.51, 0.12),
            (3.68, 0.29),
            (3.91, 0.24),
            (4.03, 0.32),
            (4.11, 0.16),
            (4.26, 0.012),
        ],
        "Bronze",
        16,
    )
    ring = d["Fence"][0]
    pool = tuple(sum(a) / len(a) for a in zip(*d["Pool"][0]))
    axis = Wall(None, pool, (pool[0] + 0.77, pool[1] + 0.64))
    # Use actual alley crossings, including the long riverside edge.
    spans = []
    gates = []
    length = 0.0
    for i, (p, q) in enumerate(g.edges(ring)):
        f = Wall(None, p, q)
        spans.append((length, f))
        v = Vector((f.c, f.s))
        for t, width in ((Vector((axis.c, axis.s)), 3.4), (Vector((-axis.s, axis.c)), 2.55)):
            if abs(v.cross(t)) < 0.1:
                continue
            mid = Vector((pool[0] - p[0], pool[1] - p[1])).cross(t) / v.cross(t)
            if 0 <= mid < f.length:
                gates.append((length + mid, width))
        length += f.length
    assert len(gates) == 4

    def locate(s):
        s %= length
        l, f = next((l, f) for l, f in spans if l <= s < l + f.length)
        return f.at(s - l, 0, 0)[:2]

    # Parameterise the closed ring by arclength: a gate can straddle the survey seam.
    for j, (start, half) in enumerate(gates):
        begin = start + half
        finish = gates[(j + 1) % 4][0] - gates[(j + 1) % 4][1]
        if finish < begin:
            finish += length
        values = [
            l + cycle for cycle in (0, length) for l, f in spans if begin + 0.72 < l + cycle < finish - 0.72
        ]
        points = [locate(begin)]
        for s in values:
            p = locate(s)
            if dist(p, points[-1]) > 0.72:
                points.append(p)
        points.append(locate(finish))
        for i, (p, q) in enumerate(zip(points, points[1:])):
            f = Wall(None, p, q)
            if i == 0:
                along("WinterPier", f, 0, 0, 0.04)
            if i == len(points) - 2:
                along("WinterPier", f, f.length, 0, 0.04)
            n = max(1, round(f.length / 3))
            step = f.length / n
            for k in range(n):
                along("WinterIron", f, step * (k + 0.5), 0, 0.053, (step / 3, 1, 1))
    # Rounded berry clusters and curled stalks, scattered only on already planted beds.
    w = model("Hawthorn")
    for j in range(18):
        theta = 2.4 * j
        p = (cos(theta) * 0.14, sin(theta) * 0.14, 0.02)
        q = (cos(theta) * 0.47, sin(theta) * 0.47, 0.38 + 0.1 * cos(2 * theta))
        end = (q[0] * 1.18, q[1] * 1.13, 0.77 + 0.18 * sin(3 * theta))
        rod(w, p, q, 0.022, "Bark")
        rod(w, q, end, 0.014, "Bark")
        for a in range(3):
            r = (end[0] + 0.08 * cos(2 * a), end[1] + 0.086 * sin(2 * a), end[2] + 0.057 * (a + 1))
            rod(w, end, r, 0.009, "Bark")
            solid(w, *r, 0.028, 0.028, 0.034, "Column", 5)
    for i, t in enumerate(
        json.loads((g.root / "Saved/Art/Fbx/layout.json").read_text())["Shrub"]["placements"]
    ):
        x, y, z, yaw, *_ = t
        g.layout.setdefault("Hawthorn", []).append(
            [x + 51 * cos(i), y + 46 * sin(i), z, yaw, 1.0, 1.0, 0.79 + 0.18 * cos(i)]
        )
    g.winter_tree("ParkElm")
    b = g.models["ParkElm"]
    # Extra upper crown. The previous Alexander Garden trees were opaque grey ellipsoids.
    for i in range(19):
        t = i * 2.4
        p = (0, 0, 4.2 + 0.19 * i)
        q = (2.18 * cos(t), 2.18 * sin(t), 6.4 + 0.22 * i)
        rod(Wall(b, (0, 0), (1, 0)), p, q, 0.077, "Bark")
        for j in range(4):
            u = t + j * 0.7 - 1
            r = (q[0] + 1.17 * cos(u), q[1] + 1.17 * sin(u), q[2] + 0.83 + 0.14 * j)
            rod(Wall(b, (0, 0), (1, 0)), q, r, 0.032, "Bark")
            for h in (-1, 1):
                rod(
                    Wall(b, (0, 0), (1, 0)),
                    r,
                    (r[0] + cos(u + h) * 0.64, r[1] + sin(u + h) * 0.64, r[2] + 0.78),
                    0.018,
                    "Bark",
                )


def statuary(w):
    # Robe carved from the same workshop library as the parapet. New arms and wings.
    atelier.model("Messenger")
    figure._legs(0)
    figure._drapery(0)
    figure._trunk(0)
    figure._head(0)
    for s in (-1, 1):
        elbow = (s * 0.43, 0.01, 2.52 if s == 1 else 1.94)
        wrist = (s * 0.48, 0.18, 2.94 if s == 1 else 2.24)
        figure._sweep(
            [
                (s * 0.19, 0, 2.31, 0.10, 0.118),
                (s * 0.325, -0.02, 2.30, 0.126, 0.112),
                (*elbow, 0.087, 0.089),
                (*wrist, 0.054, 0.047),
                (s * 0.49, 0.19, wrist[2] + 0.081, 0.059, 0.044),
            ],
            10,
        )
        for j in range(4):
            px = s * (0.451 + 0.024 * j)
            z = wrist[2] + 0.08
            figure._sweep(
                [
                    (px, 0.19, z, 0.015, 0.017),
                    (px, 0.209, z + 0.061, 0.014, 0.014),
                    (px, 0.221 if s == 1 else 0.27, z + (0.15 if j == 1 and s == 1 else 0.077), 0.011, 0.012),
                ],
                6,
            )
    body = atelier.b
    w.b.add([w.at(1.38 * x, 1.38 * y, 42.71 + z * 1.38) for x, y, z in body.verts], body.faces, "Bronze")
    # Cross and snake at the angel's feet.
    w.block(-0.747, -0.605, 0.20, 0.34, 42.58, 47.50, "Bronze")
    w.block(-1.51, 0.18, 0.195, 0.345, 46.32, 46.47, "Bronze")
    curve(
        w,
        [
            (0.79 * cos(a * 0.20), 0.47 + 0.23 * sin(a * 0.25), 42.74 + 0.13 * sin(0.57 * a))
            for a in range(30)
        ],
        0.062,
        "Bronze",
        9,
    )
    for s in (-1, 1):
        # Layered, concave primary and secondary feathers with raised shafts.
        rod(w, (0.17 * s, -0.17, 45.55), (0.78 * s, -0.4, 46.42), 0.19, "Bronze")
        for j in range(20):
            t = j / 19
            start = (s * (0.22 + 0.48 * t), -0.21 - 0.14 * t, 45.4 + 0.98 * t)
            end = (s * (0.64 + 1.01 * t**0.65), -0.59 - 0.42 * t, 43.91 + 3.18 * t**1.4)
            mid = (s * (0.53 + 0.67 * t), -0.52 - 0.25 * t, 0.44 * start[2] + 0.56 * end[2] + 0.26)
            curve(w, [start, mid, end], 0.024, "Bronze")
            rows = []
            for l in range(7):
                a = l / 6
                x, y, z = [
                    (1 - a) ** 2 * p + 2 * a * (1 - a) * q + a * a * r for p, q, r in zip(start, mid, end)
                ]
                rad = 0.018 + 0.152 * sin(pi * a) ** 0.65
                rows.extend(
                    w.at(
                        x + rad * cos(b * pi / 3),
                        y + rad * 0.37 * sin(b * pi / 3),
                        z - 0.31 * rad * cos(b * pi / 3),
                    )
                    for b in range(6)
                )
            faces = [
                (i * 6 + k, i * 6 + (k + 1) % 6, (i + 1) * 6 + (k + 1) % 6, (i + 1) * 6 + k)
                for i in range(6)
                for k in range(6)
            ]
            w.b.add(rows, faces, "Bronze")
            if j % 2 == 0:
                rod(w, start, mid, 0.084, "Bronze")


def plaque(f, i):
    # Four framed cast panels. Compress the drapery in the depth axis for bas-relief.
    f.block(-3.59, 3.59, 0.01, 0.15, 2.91, 8.02, "Bronze")
    f.block(-3.28, 3.28, 0.14, 0.192, 3.22, 7.71, "Copper")
    for s in (-1, 1):
        for x, z, w, h in [(s * 3.4, 5.46, 0.17, 4.92), (0, 5.46 + s * 2.365, 6.91, 0.19)]:
            f.block(x - w / 2, x + w / 2, 0.137, 0.242, z - h / 2, z + h / 2, "Bronze")
        for j in range(13):
            solid(f, s * 3.41, 0.242, 3.33 + j * 0.348, 0.058, 0.042, 0.058, "Bronze", 6)
        body = atelier.models["StatueA"]
        size = 1.02 if i % 2 == 0 else 0.96
        f.b.add(
            [f.at(2.06 * s + size * x, 0.236 + 0.27 * y, 3.62 + size * z) for x, y, z in body.verts],
            body.faces,
            "Bronze",
        )
        for j in range(3):
            x = s * (2.43 + j * 0.263)
            rod(f, (s * 1.5, 0.213, 3.67), (x, 0.217, 7.37 - 0.17 * j), 0.052, "Bronze")
        curve(
            f,
            [(s * (0.22 + 2.81 * j / 24), 0.296, 7.46 - 0.49 * sin(pi * j / 24)) for j in range(25)],
            0.065,
            "Bronze",
            6,
        )
        for j in range(15):
            a = 0.21 + j * 0.187
            solid(f, s * 1.19 * sin(a), 0.30, 5.37 + 1.39 * cos(a), 0.139, 0.097, 0.142, "Bronze", 7)
    if i == 0:
        f.block(-1.11, 1.11, 0.22, 0.314, 4.76, 6.11, "Bronze")
        # Actual raised dedicatory text, converted to triangles by Blender.
        for j, line in enumerate(["АЛЕКСАНДРУ I", "БЛАГОДАРНАЯ", "РОССІЯ"]):
            bpy = g.bpy
            font = bpy.data.curves.new("Dedication", "FONT")
            font.body = line
            font.align_x = "CENTER"
            font.align_y = "CENTER"
            font.size = 0.215
            font.extrude = 0.013
            font.resolution_u = 4
            ob = bpy.data.objects.new("Dedication", font)
            bpy.context.collection.objects.link(ob)
            bpy.context.view_layer.update()
            mesh = ob.to_mesh()
            mesh.calc_loop_triangles()
            assert len(mesh.loop_triangles)
            f.b.add(
                [f.at(v.co.x, 0.338 + v.co.z, 5.8 - j * 0.34 + v.co.y) for v in mesh.vertices],
                [tuple(reversed(t.vertices)) for t in mesh.loop_triangles],
                "Copper",
            )
            ob.to_mesh_clear()
            bpy.data.objects.remove(ob, do_unlink=True)
    else:
        for s in (-1, 1):
            rod(f, (-s * 0.81, 0.293, 4.32), (s * 0.81, 0.293, 6.38), 0.052, "Bronze")
        solid(f, 0, 0.305, 5.4, 0.74, 0.15, 0.87, "Bronze", 20)
        solid(f, 0, 0.409, 5.4, 0.52, 0.123, 0.68, "Copper", 16)
        for k in range(8):
            a = k * pi / 4 + i * 0.25
            rod(f, (0, 0.538, 5.4), (0.38 * sin(a), 0.47, 5.4 + 0.53 * cos(a)), 0.044, "Bronze")
        solid(f, 0, 0.535, 5.4, 0.13, 0.06, 0.13, "Bronze", 10)


def monument():
    b = Batch()
    r = d["PAlexander"][0]
    axis = Wall(b, *r[:2])
    c = axis.length / 2
    w = Wall(b, axis.at(c, -c, 0)[:2], axis.at(c - 1, -c, 0)[:2])
    for lo, hi, radius in [
        (0, 0.36, 7),
        (0.36, 0.69, 6.6),
        (0.69, 1.06, 6.15),
        (1.06, 1.95, 5.46),
        (1.95, 2.21, 5.07),
        (2.21, 2.4, 4.86),
        (2.40, 8.48, 4.52),
        (8.48, 8.65, 4.70),
        (8.65, 8.93, 4.81),
        (8.93, 9.12, 5.1),
        (9.12, 9.43, 5.03),
        (9.43, 10.18, 4.34),
    ]:
        w.block(-radius, radius, -radius, radius, lo, hi, "Column" if hi > 1 else "Granite", True)
    lathe(
        w,
        [
            (10.18, 3.2),
            (10.56, 3.2),
            (10.61, 3.11),
            (10.67, 2.88),
            (10.9, 2.68),
            (11.01, 2.66),
            (11.09, 2.38),
            (11.26, 2.31),
            (11.35, 2.18),
            (11.41, 1.94),
            (11.55, 1.83),
        ],
        "Bronze",
        80,
    )
    lathe(w, [(11.55 + i * 25 / 32, 1.83 - 0.255 * (i / 32) ** 1.39) for i in range(33)], "Column", 112)
    lathe(
        w,
        [
            (36.55, 1.575),
            (36.62, 1.61),
            (36.72, 1.74),
            (36.81, 1.69),
            (37.01, 1.69),
            (37.09, 1.79),
            (37.49, 2.08),
            (37.67, 2.24),
            (37.94, 2.34),
            (38.12, 2.36),
        ],
        "Bronze",
        88,
    )
    for j in range(52):
        a = j * 2 * pi / 52
        solid(w, 1.97 * cos(a), 1.97 * sin(a), 37.41, 0.158, 0.158, 0.242, "Bronze", 8)
        solid(w, 2.92 * cos(a), 2.92 * sin(a), 10.63, 0.151, 0.151, 0.121, "Bronze", 8)
    w.block(-2.53, 2.53, -2.53, 2.53, 38.12, 38.8, "Bronze")
    lathe(w, [(38.8, 1.65), (39.1, 1.7), (39.4, 1.39), (41.1, 1.39), (41.5, 1.58), (41.8, 1.3)], "Bronze", 64)
    solid(w, 0, 0, 41.78, 1.28, 1.28, 1.1, "Bronze", 48)
    statuary(w)
    figure._figure(0)
    for i in range(4):
        t = i * pi / 2
        f = Wall(
            b,
            w.at(-4.52 * sin(t), 4.52 * cos(t), 0)[:2],
            w.at(cos(t) - 4.52 * sin(t), sin(t) + 4.52 * cos(t), 0)[:2],
        )
        plaque(f, i)
        for j in range(8):
            x = -10 + j * 2.5
            lathe(
                f,
                [(0, 0.16), (0.27, 0.16), (0.39, 0.117), (0.99, 0.074), (1.13, 0.124), (1.19, 0.084)],
                "Bronze",
                10,
                x,
                5.48,
            )
            for k in range(1, 11):
                u = x + k * 2.5 / 11
                f.ring(u, 5.48, 0.13, 1.03, 0.024, 0.021, "Bronze", 6)
                f.ring(u, 5.48, 1.0, 1.129, 0.047, 0.005, "Bronze", 6)
        f.block(-10, 10, 5.415, 5.545, 0.94, 1.02, "Bronze")
        f.block(-10, 10, 5.34, 5.62, 0, 0.17, "Granite", True)
        f.block(-10, 10, 5.36, 5.6, 0.17, 1.11, "Granite", True, False)
    anchored("Victory", b, r[0])


def alleys():
    # Varied strips along the alleys, with recesses for the existing benches.
    pool = tuple(sum(a) / len(a) for a in zip(*d["Pool"][0]))
    axis = Wall(None, pool, (pool[0] + 0.77, pool[1] + 0.64))
    ring = d["Fence"][0]
    for k in range(2):
        w = model("Drift" + str(k))
        # Uneven bank tapers into the snow cover on both sides.
        n = 29
        profile = [
            (-0.57, -0.06),
            (-0.49, 0.045),
            (-0.32, 0.132),
            (-0.11, 0.175),
            (0.13, 0.141),
            (0.35, 0.113),
            (0.64, 0.043),
            (0.78, -0.046),
        ]
        pts = []
        for j in range(n):
            t = j / (n - 1)
            for i, (y, z) in enumerate(profile):
                pts.append(
                    (
                        4.04 * t - 2.02,
                        y + 0.057 * cos(t * 16 + i * 0.18),
                        z * (0.6 + 0.26 * sin(t * 9) + 0.21 * cos(t * 21 + k))
                        - 0.036 * sin(4 * t + i * 0.53),
                    )
                )
        w.b.add(pts, [(a, a + 8, a + 9, a + 1) for a in range((n - 1) * 8) if a % 8 < 7], "Grass")
        # Small bare branches and seed heads interrupt the bank's outline.
        for j in range(33):
            x = g.rng.uniform(-1.96, 1.96)
            y = g.rng.uniform(0.13, 0.67)
            h = g.rng.uniform(0.24, 0.62) * (0.94 + 0.21 * k + 0.23 * cos(2 * pi * x))
            q = (x + 0.09 * sin(j), y + 0.08 * cos(j), h * 0.66)
            rod(w, (x, y, 0), q, 0.017, "Bark")
            for s in (-1, 1):
                p = (x + s * g.rng.uniform(0.085, 0.245), q[1] + s * 0.077, h)
                rod(w, q, p, 0.011, "Bark")
                if j % 3 == 0:
                    solid(w, *p, 0.023, 0.024, 0.027, "Column", 5)
    lamp = "ParkLight"
    # Cast standard and octagonal glazed lantern reuse the existing street kit.
    for i in range(4):
        t = i * pi / 2
        f = Wall(None, pool, axis.at(cos(t), sin(t), 0)[:2])
        for side in (-1, 1):
            for j in range(13, 111, 4):
                if not g.inside(f.at(j + 3.4, side * 3.1, 0)[:2], ring):
                    break
                if any(abs(j - x) < 3 for x in (18, 39, 60, 81, 102)):
                    continue
                along(
                    "Drift" + str((j // 4 + i) % 2),
                    f,
                    j,
                    side * 2.19,
                    0.058,
                    (1, 1, 1),
                    ang=0 if side == 1 else 180,
                )
            for j in range(13, 105, 24):
                if not g.inside(f.at(j + 4.1, side * 3.28, 0)[:2], ring):
                    break
                along(lamp, f, j, side * 3.38, 0.061, (0.81,) * 3)
    # A border of winter shrubs around the pool, leaving the four axes unobstructed.
    for i in range(4):
        for j in range(5):
            a = pi * 0.5 * i + 0.42 + 0.177 * j
            along(
                "Hawthorn", axis, 11.3 * cos(a), 11.3 * sin(a), 0.058, (1.59, 1.49, 0.93), ang=math.degrees(a)
            )


conservatory()
monument()
alleys()
manifest = {}
for k, b in g.models.items():
    record = g.export(k, b)
    record["oriented"] = []
    for h in b.hulls:
        assert len(h) == 8
        edge = [h[1][i] - h[0][i] for i in range(2)]
        record["oriented"].append(
            [
                [sum(axis) * 12.5 for axis in zip(*h)],
                [100 * dist(h[0], h[i]) for i in (1, 3, 4)],
                math.degrees(math.atan2(edge[1], edge[0])),
            ]
        )
    record["pivot"] = anchors.get(k)
    manifest[k] = record
    print("COURT", k, record["tri"], record["collision"], len(record["placements"]))
light = json.loads((g.root / "Saved/Art/Fbx/layout.json").read_text())["Lamp"]
light["placements"] = g.layout["ParkLight"]
manifest["ParkLight"] = light
(g.out / "layout.json").write_text(json.dumps(manifest, indent=1))
