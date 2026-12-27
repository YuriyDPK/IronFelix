"""Modelling details in a tangent frame, with the facade on the negative Y side."""

from math import *
from fabric import Body

P = "Verdigris"
H = "Ormolu"
B = "Statuary"
D = "Steel"


def oval(w, x, y, z, a, b, c, m=B, n=10, k=8):
    w.lathe(
        x,
        y,
        [
            (z - c * cos(pi * i / k), max(0.002, a * sin(pi * i / k)))
            for i in range(k + 1)
        ],
        m,
        n,
        b / a,
    )


def unit(p):
    d = hypot(*p)
    return tuple(i / d for i in p)


def cross(u, v):
    a, b, c = u
    x, y, z = v
    return (b * z - c * y, c * x - a * z, a * y - b * x)


def pipe(w, pts, r, m=B, n=6):
    ring = []
    fs = []
    axis = None
    for i, p in enumerate(pts):
        tangent = unit(
            tuple(
                b - a for a, b in zip(pts[max(0, i - 1)], pts[min(i + 1, len(pts) - 1)])
            )
        )
        if not axis:
            axis = (0, 1, 0) if abs(tangent[1]) < 0.9 else (0, 0, 1)
        u = unit(cross(tangent, axis))
        axis = cross(u, tangent)
        radius = r if isinstance(r, (int, float)) else r[i]
        for j in range(n):
            angle = 2 * pi * j / n
            ring.append(
                w.p(
                    *(
                        a + radius * (b * cos(angle) + c * sin(angle))
                        for a, b, c in zip(p, u, axis)
                    )
                )
            )
            if i:
                a = n * i + j
                b = n * i + (j + 1) % n
                fs.append((a - n, b - n, b, a))
    w.g.add(
        ring, [list(reversed(range(n))), *fs, list(range(len(ring) - n, len(ring)))], m
    )


def coil(w, x, y, z, rx, rz, r, m=B, phase=0, sweep=2.45 * pi, n=19):
    pipe(
        w,
        [
            (
                x + rx * (1 - 0.88 * i / n) * cos(phase + sweep * i / n),
                y,
                z + rz * (1 - 0.88 * i / n) * sin(phase + sweep * i / n),
            )
            for i in range(n + 1)
        ],
        r,
        m,
    )


def leaf(w, a, b, size, m=B):
    x, y, z = a
    u, v, h = b
    dx, dz = unit((z - h, u - x))
    pts = []
    for j in range(7):
        f = j / 6
        s = size * (0.035 + sin(f * pi) ** 0.72)
        for t in (0, 1, 2, 3):
            ang = pi * t / 2
            pts.append(
                w.p(
                    x + (u - x) * f + dx * s * cos(ang),
                    y + (v - y) * f - s * 0.32 * sin(ang),
                    z + (h - z) * f + dz * s * cos(ang),
                )
            )
    # Cross section tangent to the front, then toward camera.
    w.g.add(
        pts,
        [
            (j + i, j + (i + 1) % 4, j + (i + 1) % 4 + 4, j + i + 4)
            for j in range(0, 24, 4)
            for i in range(4)
        ]
        + [(3, 2, 1, 0), (24, 25, 26, 27)],
        m,
    )


def blossom(w, x, y, z, r, m=B):
    for i in range(6):
        a = i * pi / 3
        leaf(w, (x, y, z), (x + r * cos(a), y - 0.02, z + r * sin(a)), r * 0.27, m)
    oval(w, x, y - 0.02, z, r * 0.27, r * 0.23, r * 0.27, H, 8, 5)


def face(w, x, y, z, s, helm=False):
    def part(a, b, c, rx, ry, rz, m=B):
        oval(w, x + s * a, y + s * b, z + s * c, s * rx, s * ry, s * rz, m, 12)

    part(0, 0, 0, 0.135, 0.134, 0.18)
    part(0, -0.055, -0.065, 0.104, 0.095, 0.114)
    part(0, -0.087, -0.138, 0.061, 0.061, 0.052)
    part(0, -0.151, -0.025, 0.022, 0.035, 0.054)
    part(0, -0.15, -0.098, 0.041, 0.013, 0.013, H)
    for j in (-1, 1):
        part(j * 0.058, -0.134, 0.003, 0.036, 0.012, 0.014, D)
        part(j * 0.058, -0.132, 0.025, 0.048, 0.016, 0.014)
        for i in range(5):
            part(
                j * (0.122 + 0.019 * cos(i * 2)),
                0.006 + 0.04 * sin(i),
                0.084 - i * 0.06,
                0.047,
                0.093,
                0.069,
                P,
            )
    if helm:
        part(0, 0.01, 0.111, 0.169, 0.164, 0.125, P)
        part(0, -0.05, 0.091, 0.178, 0.192, 0.022, H)
        part(0, 0.018, 0.22, 0.038, 0.129, 0.072)
    else:
        for i in range(9):
            part(
                0.13 * cos(i * pi / 8),
                -0.091,
                0.05 + 0.096 * sin(i * pi / 8),
                0.044,
                0.067,
                0.053,
                P,
            )


def mask(w):
    face(w, 0, -0.09, 0, 1.44)
    for j in (-1, 1):
        for i in range(5):
            leaf(
                w,
                (j * 0.15, -0.107, -0.11),
                (j * (0.31 + 0.087 * i), -0.04, 0.40 - 0.09 * i),
                0.069,
            )
        coil(w, j * 0.32, -0.13, -0.11, j * 0.16, 0.23, 0.023, P)
        pipe(
            w,
            [
                (0, -0.12, -0.17),
                (j * 0.24, -0.12, -0.24),
                (j * 0.61, -0.03, -0.20),
                (j * 0.9, 0, 0.016),
            ],
            0.036,
        )
    blossom(w, 0, -0.15, 0.237, 0.097, H)


def figure(w, j, atlas=False):
    # Drapery, torso, bent limbs, coiled ship's bow and winged allegories after plate 31.
    for i in range(12):
        a = 2 * pi * i / 12
        pipe(
            w,
            [
                (j * (d + rx * cos(a + 0.55 * z)), y + rx * 0.77 * sin(a + 0.55 * z), z)
                for z, d, y, rx in [
                    (0, 0.18, 0.03, 0.24),
                    (0.22, 0.12, -0.04, 0.245),
                    (0.48, -0.01, -0.16, 0.22),
                    (0.73, 0, -0.08, 0.245),
                    (0.86, 0, 0, 0.182),
                ]
            ],
            [0.032, 0.053, 0.04, 0.063, 0.029],
            B,
        )
    oval(w, 0, -0.06, 0.65, 0.25, 0.18, 0.32)
    w.lathe(
        0,
        0,
        [
            (0.72, 0.229),
            (0.92, 0.159),
            (1.05, 0.191),
            (1.19, 0.25),
            (1.28, 0.222),
            (1.33, 0.102),
            (1.4, 0.079),
        ],
        B,
        16,
        0.76,
    )
    for side in (-1, 1):
        oval(w, side * 0.091, -0.099, 1.16, 0.113, 0.103, 0.106)
        oval(w, side * 0.224, 0, 1.238, 0.087, 0.093, 0.09)
    face(w, 0, -0.057, 1.515, 1, not atlas)
    for side in (-1, 1):
        up = side == j or atlas
        end = (side * 0.32, -0.13, 1.88) if up else (-j * 0.18, -0.265, 0.79)
        elbow = (side * 0.44, -0.06, 1.47) if up else (-j * 0.355, -0.077, 0.94)
        pipe(w, [(side * 0.235, 0, 1.235), elbow, end], [0.089, 0.066, 0.048], B, 10)
        oval(w, *end, 0.056, 0.063, 0.091)
    if atlas:
        return
    for k in range(10):
        leaf(
            w,
            (j * 0.09, 0.109, 0.47 + k * 0.074),
            (j * (0.58 + 0.18 * sin(k * 0.38)), 0.074, 1.03 + k * 0.142),
            0.127,
            P,
        )
    pipe(
        w,
        [
            (j * 0.54, 0.05, 2.38),
            (j * 0.31, -0.02, 1.62),
            (j * 0.17, 0.08, 1.23),
            (0, 0.1, 0.76),
        ],
        [0.018, 0.092, 0.084, 0.033],
        P,
    )
    # Prow with trident and emblem.
    w.prism(
        [
            (j * x, z)
            for x, z in [
                (-0.28, 0.42),
                (-0.397, 0.23),
                (-0.33, 0.012),
                (0.021, -0.45),
                (0.287, -0.87),
                (0.415, -0.82),
                (0.36, 0.162),
                (0.042, 0.25),
            ]
        ],
        -0.2,
        0.24,
        B,
    )
    for k in range(3):
        pipe(
            w,
            [
                (j * x, -0.218, z - 0.085 * k)
                for x, z in [
                    (-0.31, 0.284),
                    (-0.24, 0.148),
                    (0.01, 0.05),
                    (0.321, -0.36),
                ]
            ],
            0.018,
            H,
        )
        pipe(
            w,
            [
                (-j * 0.08, -0.03, -0.42 + 0.053 * k),
                (-j * (0.5 + 0.17 * (k == 1)), -0.04, -0.48 + 0.052 * k),
            ],
            [0.068, 0.005],
            P,
        )
    coil(w, -j * 0.224, -0.23, 0.26, 0.154 * j, 0.186, 0.035)
    blossom(w, 0.12 * j, -0.243, -0.22, 0.098, P)
    oval(w, j * 0.265, -0.04, -0.839, 0.101, 0.142, 0.159, P)
    if j > 0:
        pipe(w, [(0.079, -0.26, 0.529), (0.347, -0.132, 2.162)], 0.022, H)
        leaf(w, (0.347, -0.13, 2.153), (0.387, -0.10, 2.367), 0.052, H)
    else:
        w.arc(0.17, 0.95, 0.132, 0.132, 0.019, -0.249, -0.198, H, 16, 0, 2 * pi)
        w.box(0.15, 0.193, -0.243, -0.176, 0.409, 0.924, H)
        w.arc(0.17, 0.641, 0.243, 0.223, 0.026, -0.249, -0.18, H, 12, pi, 2 * pi)


def eagle(w):
    oval(w, 0, 0, 0.667, 0.43, 0.365, 0.64)
    for side in (-1, 1):
        j = side
        pipe(
            w,
            [(j * 0.25, 0, 0.63), (j * 0.6, 0.09, 1.49), (j * 1.83, 0.41, 2.48)],
            [0.23, 0.264, 0.04],
            B,
        )
        for i in range(14):
            z = 0.4 + i * 0.087
            leaf(
                w,
                (j * (0.23 + 0.027 * i), 0.05, z),
                (j * (0.64 + 0.111 * i), 0.123 + 0.023 * i, z + 0.058 + 0.077 * i),
                0.132,
                B,
            )
        for i in range(8):
            leaf(
                w,
                (j * 0.32, -0.172, 0.699 + 0.095 * i),
                (j * (0.54 + 0.104 * i), -0.112, 0.794 + i * 0.171),
                0.087,
                P,
            )
        pipe(
            w,
            [
                (j * 0.14, -0.132, 0.462),
                (j * 0.22, -0.29, 0.109),
                (j * 0.24, -0.43, 0.04),
            ],
            [0.126, 0.065, 0.078],
            H,
        )
    oval(w, 0, -0.123, 1.184, 0.211, 0.211, 0.31)
    oval(w, 0.102, -0.225, 1.406, 0.24, 0.21, 0.201)
    pipe(
        w,
        [(0.249, -0.296, 1.421), (0.46, -0.359, 1.401), (0.48, -0.4, 1.302)],
        [0.088, 0.065, 0.017],
        H,
    )
    oval(w, 0.217, -0.402, 1.46, 0.036, 0.027, 0.037, D)
    w.prism(
        [(-0.286, 0.944), (0.286, 0.944), (0.258, 0.55), (0, 0.34), (-0.259, 0.55)],
        -0.487,
        -0.344,
        P,
    )
    for i in range(-3, 4):
        w.box(
            i * 0.069 - 0.014,
            i * 0.069 + 0.014,
            -0.51,
            -0.47,
            0.414 + 0.051 * abs(i),
            0.816,
            H,
        )
    for i in range(-4, 5):
        leaf(
            w,
            (i * 0.128, -0.29, 0.036),
            (i * 0.072 + 0.22, -0.061, -0.53 + 0.12 * sin(i)),
            0.12,
        )
    pipe(w, [(-1, -0.38, 0.242), (1.05, -0.38, -0.132)], 0.038)
    for j in range(8):
        leaf(
            w,
            (0.352 + j * 0.082, -0.27, j * 0.047),
            (0.66 + j * 0.085, -0.16, 0.148 + j * 0.065),
            0.059,
            P,
        )


def lettering(w, string, width, height, y, z, m):
    """Blender vector outlines, face towards exterior in the UE reflected frame."""
    import bpy

    fontpath = "/System/Library/Fonts/Supplemental/Times New Roman.ttf"
    font = bpy.data.fonts.load(fontpath, check_existing=True)
    data = bpy.data.curves.new("inscription", "FONT")
    data.body = string
    data.font = font
    data.resolution_u = 4
    data.extrude = 0.01
    obj = bpy.data.objects.new("mosaic", data)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.update()
    mesh = obj.to_mesh()
    xmin, ymin, zmin = map(min, zip(*(v.co[:] for v in mesh.vertices)))
    xmax, ymax, zmax = map(max, zip(*(v.co[:] for v in mesh.vertices)))
    v = [
        w.p(
            -width * ((x - xmin) / (xmax - xmin) - 0.5),
            y - 0.014 * (a - zmin) / (zmax - zmin),
            z + height * ((b - ymin) / (ymax - ymin) - 0.5),
        )
        for x, b, a in (p.co[:] for p in mesh.vertices)
    ]
    w.g.add(v, [list(reversed(p.vertices[:])) for p in mesh.polygons], m)
    obj.to_mesh_clear()
    bpy.data.objects.remove(obj, do_unlink=True)
