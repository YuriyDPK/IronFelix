"""Hipped folded-metal covers and top lighting, reconstructed profiles."""

from math import sin, cos, pi
from atelier import (
    kit,
    along,
    place,
    frame,
    skin,
    tube,
    slab,
    prof,
    panels,
    obstacle,
    sash,
    turn,
)
from orders import herm, row, mould, lip, console, EAVE, ATTIC


def cornice(w, a, b, z):
    prof(
        w,
        a,
        b,
        0,
        [
            (-0.07, z - 0.613),
            (0.172, z - 0.613),
            (0.195, z - 0.461),
            (0.258, z - 0.417),
            (0.271, z - 0.285),
            (0.357, z - 0.219),
            (0.391, z - 0.097),
            (0.46, z - 0.081),
            (0.46, z),
            (-0.07, z),
        ],
    )
    w.block(a, b, -0.15, 0.496, z - 0.033, z + 0.019, "Slate")
    for x in row(a, b, round((b - a) / 0.237)):
        w.block(x - 0.063, x + 0.063, 0.196, 0.296, z - 0.403, z - 0.285, "Lime")


def rails(w, a, b, z=EAVE, eagles=0):
    h = b - a
    n = max(1, round(h / 1.26))
    w.block(a, b, -0.185, 0.147, z - 0.039, z + 0.129, "Lime")
    for x in row(a, b, n):
        along("Balcony", w, x, 0.047, z + 0.098, 0, h / n, 0.927, 0.912)
    if eagles:
        for i in range(1, eagles):
            along(
                "Anthemion",
                w,
                a + i * (b - a) / eagles,
                0.123,
                z + 0.173,
                0,
                0.71,
                0.87,
                0.871,
            )
        for x in row(a, b, eagles):
            w.block(x - 0.415, x + 0.415, -0.251, 0.256, z + 0.061, z + 0.273, "Lime")
            along("Eagle", w, x, 0.041, z + 0.253, 0, 0.756, 0.867, 0.794)


def attic(w, a, b, n, glazing, decor=True, eagles=0):
    holes = []
    pitch = (b - a) / n
    for i, x in enumerate(row(a, b, n)):
        h = pitch * 0.306
        t = ATTIC - 1.153
        z = 20.381
        if i in glazing:
            holes.append((x, z, t, h * 2, "Glass"))
            sash(w, x, z, t, h * 2, 3)
            mould(w, x, z, t, h * 2, False)
        elif decor:
            w.panel(x - h, x + h, z, t, 0.012, "Carving")
            for s in (-1, 1):
                q = x + s * h
                w.block(q - 0.065, q + 0.065, -0.047, 0.096, z, t, "Lime")
            along("AtticPanel", w, x, 0.018, z, 0, h * 1.748, 1, (t - z) / 2.1)
    panels(w, a, b, EAVE, ATTIC, holes)
    for j in range(1, n):
        along("Pilaster", w, a + j * pitch, 0.001, 20.137, 0, 0.451, 0.604, 0.431)
    for z in (20.117, 23.224):
        w.block(a, b, -0.061, 0.193, z, z + 0.104, "Lime")
    cornice(w, a, b, ATTIC)
    if eagles:
        rails(w, a, b, ATTIC, eagles)


def pediment(w, x, h, z, sculpt=True):
    # Load-bearing back plate and stepped raking cornice.
    slab(w, [(x - h, z), (x + h, z), (x, z + 2.826)], -0.361, 0.097, "Ochre")
    for s in (-1, 1):
        for d, dz, m in [
            (0.211, 0, "Carving"),
            (0.32, 0.147, "Lime"),
            (0.49, 0.269, "Lime"),
            (0.537, 0.352, "Slate"),
        ]:
            a = x + s * (h + 0.278)
            slab(
                w,
                [
                    (a, z + dz),
                    (x, z + 2.802 + dz),
                    (x, z + 2.915 + dz),
                    (a, z + dz + 0.113),
                ],
                -0.309,
                d,
                m,
            )
    if sculpt:
        along("Patronage", w, x, 0.102, z + 0.031, 0, h / 7.311, 1, 1.043)
    else:
        for i in range(-2, 3):
            along(
                "AtticPanel",
                w,
                x + i * 1.85,
                0.103,
                z + 0.052,
                0,
                1.15,
                0.87,
                0.976 - 0.265 * abs(i),
            )
    for k in (-1, 0, 1):
        along(
            "Anthemion",
            w,
            x + k * h,
            0.228,
            z + (0.442 if k else 3.232),
            0,
            1.15,
            1,
            1.231,
        )


def raised(w, a, b, east=False, trail=False):
    x = (a + b) / 2
    holes = []
    for i in range(-2, 3):
        q = x + i * 4.74
        if not east and abs(i) == 1:
            q = x + i * 6.462
        if abs(i) == 2 or (not east and abs(i) == 1):
            if east or abs(i) == 1:
                holes.append((q, 19.874, 22.603, 1.652, "Glass"))
                sash(w, q, 19.874, 22.603, 1.652, 3)
                mould(w, q, 19.874, 22.603, 1.652)
                lip(w, q, 1.244, 22.846, True)
            elif not trail:
                console(w, q, 20.057, 17 if i < 0 else 18)
        else:
            for j in (-1, 0, 1):
                u = q + j * 1.406
                holes.append((u, 19.921, 22.892, 1.146, "Glass"))
                sash(w, u, 19.921, 22.892, 1.146, 3)
                if j < 1:
                    v = u + 0.703
                    if east:
                        herm(w, v, 19.915, 22.882, 0.829)
                        continue
                    w.block(v - 0.091, v + 0.091, -0.124, 0.069, 19.914, 22.982, "Lime")
                    w.block(v - 0.168, v + 0.168, -0.098, 0.124, 22.719, 22.925, "Lime")
            lip(w, q, 2.252, 22.917, False)
            for u in (-1.78, 0, 1.78):
                along("Anthemion", w, q + u, 0.293, 23.447, 0, 0.68, 0.77, 0.624)
        for s in (-1, 1):
            along("Pilaster", w, q + s * 2.176, 0.031, 19.607, 0, 0.545, 0.852, 0.522)
    panels(w, a, b, EAVE, 24.237, holes)
    cornice(w, a, b, 24.237)
    pediment(w, x, 7.44, 24.248, not trail)


def patch(w, v, mat="Slate", pitch=0.713):
    # Four-sided trapezoid, outslope at edge 0. Normal has positive Z.
    a, b, c, d = v
    w.plane(v, mat)
    from math import dist

    count = max(1, round(dist(a, b) / pitch))
    for i in range(count):

        def mix(a, b):
            return tuple(x + (y - x) * i / count for x, y in zip(a, b))

        p, q = mix(a, b), mix(d, c)
        # Standing seams, and structural bars where glazing replaces sheet zinc.
        dx, dy = (b[0] - a[0]), (b[1] - a[1])
        size = 0.014 if mat == "Slate" else 0.033
        t = size / dist(a, b)
        skin(
            w,
            [
                [
                    (x + dx * t * k, y + dy * t * k, z + size * h)
                    for k, h in [(-1, -1), (1, -1), (1, 2), (-1, 2)]
                ]
                for x, y, z in (p, q)
            ],
            "Copper" if mat == "Slate" else "Iron",
            caps=True,
        )
    if mat != "Slate":
        for j in range(1, 5):

            def mix(a, b):
                return tuple(x + (y - x) * j / 5 for x, y in zip(a, b))

            p, q = mix(a, d), mix(b, c)
            skin(
                w,
                [
                    [
                        (x + i * 0.031, y + k * 0.031, z + h * 0.033)
                        for i, k, h in [(0, -1, -1), (0, 1, -1), (0, 1, 1), (0, -1, 1)]
                    ]
                    for x, y, z in (p, q)
                ],
                "Iron",
                caps=True,
            )


def hip(w, a, b, c, d, z, h, margins=None):
    k, l = margins or (min((b - a) * 0.46, 7.21), min((d - c) * 0.46, 7.21))
    v = [(a, c, z), (b, c, z), (b, d, z), (a, d, z)]
    q = [
        (a + k, c + l, z + h),
        (b - k, c + l, z + h),
        (b - k, d - l, z + h),
        (a + k, d - l, z + h),
    ]
    for i in range(4):
        patch(w, [v[i - 1], v[i], q[i], q[i - 1]])
    w.block(a + k, b - k, c + l, d - l, z + h - 0.115, z + h + 0.044, "Slate")
    w.block(a, b, c, d, z - 0.17, z, "Slate", True)
    obstacle(w, a + k, b - k, c + l, d - l, z, z + h)


def lantern(w, x, y, half, r, z):
    w.block(x - half, x + half, y - r, y + r, z - 3.63, z, "Slate")
    for s in (-1, 1):
        for t in (0, -0.653):
            w.block(
                x - half - 0.123,
                x + half + 0.123,
                y + s * r - 0.109,
                y + s * r + 0.108,
                z + t - 0.139,
                z + t,
                "Copper",
            )
        lp, rp = sorted((x - half, x + half), reverse=s > 0)
        patch(
            w,
            [
                (lp, y + s * r, z),
                (rp, y + s * r, z),
                (rp, y, z + 1.797),
                (lp, y, z + 1.797),
            ],
            "Skyglass",
            1.08,
        )
        slab(
            frame(w, x + s * half, y, 90),
            [(-r, 0 + z), (r, z), (0, z + 1.797)],
            -0.104,
            0.104,
            "Copper",
        )
    w.block(
        x - half - 0.144,
        x + half + 0.144,
        y - 0.127,
        y + 0.127,
        z + 1.774,
        z + 1.901,
        "Copper",
    )


def build(w):
    f = kit("Stack")
    for z, t, h in [
        (0, 2.432, 0.397),
        (2.186, 2.257, 0.461),
        (2.422, 2.594, 0.473),
        (2.598, 2.653, 0.514),
    ]:
        f.block(-h, h, -h * 0.769, h * 0.769, z, t, "Lime" if t < 2.6 else "Slate")
    for x in (-0.194, 0.194):
        turn(
            f,
            x,
            0,
            [(2.626, 0.127), (2.9, 0.129), (2.922, 0.159), (3.001, 0.162)],
            "Copper",
            12,
        )
    # Two tall pavilion roofs with flat centres.
    for a, b, c, d in [
        (-54.888, -31.62, -18.36, 3.094),
        (31.62, 53.647, -23.23, 2.968),
    ]:
        hip(w, a, b, c, d, ATTIC, 4.594, (8.463, 8.805))
        for x in (a + 5.967, b - 5.967):
            place("Stack", x, (c + d) / 2, 26.563)
    hip(w, -31.62, 31.62, -16.29, 0, EAVE, 3.324)
    hip(w, -10.54, 10.4, -52.77, -15.71, EAVE, 4.238)
    hip(w, -53.31, -31.67, -52.92, -18.36, EAVE, 3.594)
    hip(w, 31.58, 53.603, -53.23, -23.23, EAVE, 3.594)
    hip(w, -53.156, -33.242, -119.771, -85.328, EAVE, 3.998)
    hip(w, 30.242, 53.403, -113.251, -83.279, EAVE, 3.786)
    hip(w, -55.04, -33.242, -85.334, -52.92, 24.237, 3.364)
    hip(w, 30.242, 53.52, -83.279, -53.23, 24.237, 3.364)
    # Raised transept and three picture galleries.
    hip(w, -33.26, 30.253, -85.75, -52.52, 24.237, 2.308, (7.01, 8.11))
    for a, b in [(-49.15, -17.56), (-16.15, 16.15), (17.56, 48.199)]:
        lantern(w, (a + b) / 2, -68.73, (b - a) * 0.414, 5.864, 27.626)
    for x in (-7.27, 0, 7.27):
        n = 8 if x else 4

        def ring(r, z):
            return [
                (
                    x + r * cos((j + 0.5) * 2 * pi / n),
                    -56.897 + r * sin((j + 0.5) * 2 * pi / n),
                    z,
                )
                for j in range(n)
            ]

        for a, b, m in [
            (ring(2.42, 24.11), ring(2.42, 26.412), "Slate"),
            (ring(2.51, 26.412), ring(0.324, 27.83), "Skyglass"),
        ]:
            skin(w, [a, b], m, caps=True)
            for p, q in zip(a, b):
                tube(w, [p, q], 0.046, "Copper")
        turn(
            w, x, -56.897, [(27.798, 0.38), (27.931, 0.34), (28.061, 0.11)], "Copper", n
        )
    for x in [-24, -13, 13, 24]:
        place("Stack", x, -8.25, 22.246)
    for x in (-42.19, 42.19):
        for y in (-40, -31, -97, -105):
            place("Stack", x, y, 22.337)
    for x in (-4.65, 4.65):
        place("Stack", x, -33.5, 22.386)
