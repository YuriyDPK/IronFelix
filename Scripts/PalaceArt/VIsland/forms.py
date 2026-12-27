"""VI17. Build in the native XY axes around each legacy actor pivot, in metres."""

from math import sin, cos, pi, atan2, degrees, dist, radians
import random
from modules import Wall, Batch, BOX
from palace_forms import rod, solid, figure
from site_data import v, cm, keys
from plan_geometry import inside
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

models = {}
placements = {}
owners = {}
anchors = {}


def model(name):
    assert name not in models
    models[name] = Batch()
    placements[name] = []
    owners[name] = []
    return Wall(models[name], (0, 0), (1, 0))


def wall(w, x=0, y=0, a=0):
    return Wall(w.b, w.at(x, y, 0)[:2], w.at(x + cos(a), y + sin(a), 0)[:2])


def instance(owner, name, w, x, y, z, angle=0, scale=(1, 1, 1)):
    p = w.at(x, y, z)
    placements[name].append(
        [
            *[q + 100 * t for q, t in zip(anchors[owner], p)],
            degrees(atan2(w.s, w.c)) + angle,
            *scale,
        ]
    )
    owners[name].append(owner)


def relative(k, p):
    return tuple((a - b) / 100 for a, b in zip(cm(p), anchors[k]))[:2]


def turned(w, levels, mat, n=24, x=0, y=0):
    pts = [
        w.at(x + r * cos(2 * pi * j / n), y + r * sin(2 * pi * j / n), z)
        for z, r in levels
        for j in range(n)
    ]
    faces = [
        (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
        for i in range(len(levels) - 1)
        for j in range(n)
    ]
    w.b.add(
        pts,
        faces + [tuple(reversed(range(n))), tuple(range(len(pts) - n, len(pts)))],
        mat,
    )


def hip(w, x, y, a, b, z, h, ridge):
    lo = [(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z)]
    hi = [(x - ridge, y, z + h), (x + ridge, y, z + h)]
    for face in [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]:
        w.plane([(lo + hi)[j] for j in face], "Sheet")


def roof(w, r, z, h):
    # Constrained roof edge, fall to the nearest surveyed eave.
    edges = list(zip(r, r[1:] + r[:1]))
    pts = list(map(Vector, r))
    for a, b in edges:
        if dist(a, b) > 6:
            u = Wall(None, a, b)
            for i in range(round(u.length / 5)):
                p = u.at((i + 0.5) * u.length / round(u.length / 5), -7, 0)[:2]
                if inside(p, r):
                    pts.append(Vector(p))
    vs, _, faces, *_ = delaunay_2d_cdt(
        pts, [(i, (i + 1) % len(r)) for i in range(len(r))], [], 1, 0.0001, False
    )
    lines = [(Vector(a), Vector(b) - Vector(a)) for a, b in edges]

    def height(p):
        d = min(
            (p - a - e * min(1, max(0, (p - a).dot(e) / e.length_squared))).length
            for a, e in lines
        )
        return z + h * min(d / 7, 1)

    pts = [(*p, height(p)) for p in vs]
    for f in faces:
        if inside(tuple(sum((vs[i] for i in f), Vector((0, 0))) / 3), r):
            w.plane([pts[i] for i in f], "Sheet")


def gable(w, x, y, z, a, h, m="Lime"):
    w.plane([(x - a, y, z), (x, y, z + h), (x + a, y, z)], m)
    for s in (-1, 1):
        for dz, thick, d in [(0, 0.25, 0.27), (0.25, 0.13, 0.43), (0.38, 0.09, 0.55)]:
            p = [
                w.at(x + i, y + j, z + k + dz + off)
                for off in (0, thick)
                for i, j, k in [
                    (-a * s, -0.6, 0),
                    (0, -0.6, h),
                    (0, d, h),
                    (-a * s, d, 0),
                ]
            ]
            w.b.add(p, BOX if s == 1 else [f[::-1] for f in BOX], "Lime")
    w.block(x - a - 0.25, x + a + 0.25, y - 0.5, y + 0.5, z - 0.23, z + 0.02, "Lime")


def opening(w, x, b, t, width, arch=False, door=False, divs=2):
    # modules.Wall cuts the reveal and soffit. Translate its slots per finish.
    begin = len(w.b.slots)
    rise = min(width * 0.5, (t - b) * 0.45) if arch else 0
    w.opening(x, width, b, t, t + 0.37, arch=rise, door=door, divs=divs)
    w.b.slots[begin:] = [
        ("Lime", "Lime", "Oak" if door else "Glass", "Iron")[i]
        for i in w.b.slots[begin:]
    ]
    d = -0.34 if door else -0.22
    a = width / 2
    for j in range(1, 5 if arch else 4):
        z = b + (t - rise - b) * j / (5 if arch else 4)
        w.block(x - a, x + a, d + 0.005, d + 0.066, z - 0.022, z + 0.022, "Sash")
    for s in (-1, 1):
        u = x + s * (a + 0.06)
        w.block(u - 0.045, u + 0.045, 0.09, 0.15, b - 0.05, t - rise + 0.08, "Lime")
        if door:
            for j in range(3):
                z = b + 0.22 + j * (t - b) * 0.21
                w.block(
                    x + s * a * 0.5 - a * 0.38,
                    x + s * a * 0.5 + a * 0.38,
                    d + 0.02,
                    d + 0.10,
                    z,
                    z + (t - b) * 0.16,
                    "Oak",
                )
    if arch:
        for i in range(1, 8):
            f = pi * i / 8
            rod(
                w,
                (x, d + 0.07, t - rise),
                (x + a * cos(f), d + 0.07, t - rise + rise * sin(f)),
                0.035,
                "Sash",
            )
        w.block(x - 0.14, x + 0.14, 0, 0.24, t - 0.1, t + 0.32, "Lime")


def bay(name, kind, mat, levels, width):
    w = model(name)
    h = sum(levels)
    a = width / 2
    z = 0
    for i, r in enumerate(levels):
        large = kind == "warehouse"
        arch = (not i and kind in ("warehouse", "college", "custom", "court")) or (
            i == 1 and kind == "kunst"
        )
        span = width * (0.72 if large or kind == "court" else 0.62 if arch else 0.43)
        b = z + (0.7 if not i else 0.89)
        t = z + r - (0.77 if not i or large else 1.03)
        w.panel(-a, a, z, b, 0, mat)
        for l, u in [(-a, -span / 2), (span / 2, a)]:
            w.panel(l, u, b, t + 0.37, 0, mat)
        opening(w, 0, b, t, span, arch, divs=4 if large else 2)
        w.panel(-a, a, t + 0.37, z + r, 0, mat)
        if i and kind in ("kunst", "college", "palace"):
            w.block(-span * 0.64, span * 0.64, -0.03, 0.22, t + 0.2, t + 0.34, "Lime")
            if i == 1:
                gable(w, 0, 0.15, t + 0.34, span * 0.68, 0.39, mat)
        if not i:
            for j in range(1, int(r / 0.48)):
                for l, u in [(-a, -span * 0.5 - 0.135), (span * 0.5 + 0.135, a)]:
                    w.block(l, u, 0, 0.044, j * 0.48 - 0.022, j * 0.48 + 0.022, "Stone")
        z += r
    if kind in ("college", "kunst", "palace"):
        h0 = levels[0] if kind == "college" else 0.53
        for z, r, d, b in [
            (h0, 0.32, 0.4, 0.32),
            (h0 + 0.32, h - h0 - 1.11, 0.22, 0.21),
            (h - 0.79, 0.18, 0.29, 0.26),
            (h - 0.61, 0.24, 0.35, 0.36),
        ]:
            w.block(-a, -a + 2 * b, 0, d, z, z + r, "Lime")
    if kind == "warehouse":
        for u in (-1, 1):
            x = u * (a - 0.18)
            w.block(x - 0.135, x + 0.135, 0.02, 0.22, 0.35, h - 0.45, mat)
        w.block(-a, a, 0, 0.28, levels[0] - 0.21, levels[0] + 0.03, "Lime")


def order(name, height, r, ionic=False):
    w = model(name)
    steps = [
        (0, 1.08),
        (0.024, 1.08),
        (0.032, 1.0),
        (0.23, 0.99),
        (0.57, 0.936),
        (0.87, 0.833),
        (0.897, 0.828),
        (0.904, 0.90),
        (0.912, 0.90),
        (0.915, 0.85),
        (0.922, 0.97),
        (0.93, 1.05),
        (0.95, 1.21),
        (0.96, 1.23),
    ]
    turned(w, [(z * height, k * r) for z, k in steps], "Lime", 40)
    w.block(-r * 1.27, r * 1.27, -r * 1.27, r * 1.27, 0.96 * height, height, "Lime")
    if ionic:
        turned(
            w,
            [
                (0, 1.34 * r),
                (0.26, 1.34 * r),
                (0.33, 1.17 * r),
                (0.44, 1.22 * r),
                (0.55, r),
            ],
            "Lime",
        )
        for s in [-1, 1]:
            for y in [-r, r]:
                solid(
                    w,
                    s * r,
                    y,
                    0.946 * height,
                    r * 0.42,
                    r * 0.27,
                    r * 0.42,
                    "Lime",
                    16,
                )
                solid(
                    w,
                    s * r,
                    1.24 * y,
                    0.946 * height,
                    r * 0.21,
                    r * 0.08,
                    r * 0.21,
                    "Stone",
                )
    w.block(-r * 0.93, r * 0.93, -r * 0.93, r * 0.93, 0, height, "Lime", True, False)


def portico(k, w, width, base, h, custom):
    x = w.length / 2
    d = 3.45 if custom else 4.25
    a = width / 2
    w.block(x - a, x + a, -0.1, d + 0.9, -0.15, base, "Grey", True)
    for j in range(1, 10):
        w.block(
            x - a,
            x + a,
            d + 0.89,
            d + 1.01,
            base * j / 10,
            base * j / 10 + 0.035,
            "Pink",
        )
    for i in range(8):
        instance(
            k,
            "Ionic",
            w,
            x + (i - 3.5) * (width - 3) / 7,
            d,
            base,
            scale=(1, 1, (h - base - 1.42) / 10),
        )
    w.block(x - a, x + a, -0.05, d + 0.89, h - 1.42, h, "Lime")
    for j in range(56):
        u = x - a + (j + 0.5) * width / 56
        w.block(u - 0.13, u + 0.13, d + 0.8, d + 1.13, h - 0.49, h - 0.2, "Stone")
    gable(w, x, d + 0.88, h, a + 0.17, 3.54, "Academy")
    for j in (-1, 1):
        w.plane(
            [
                (x - u * j, y, z)
                for u, y, z in [
                    (0, -0.17, h + 3.89),
                    (0, d + 0.88, h + 3.89),
                    (a, d + 0.88, h + 0.4),
                    (a, -0.17, h + 0.4),
                ]
            ][::j],
            "Sheet",
        )
        if not custom:
            # Lateral stairs parallel to the embankment.
            s = wall(w, x + j * a, d / 2, -j * pi / 2)
            for i in range(22):
                s.block(
                    -1.85,
                    1.85,
                    i * 0.31,
                    (i + 1) * 0.31,
                    -0.1,
                    base * (22 - i) / 23,
                    "Grey",
                    True,
                )
    if custom:
        for i in [-1, 0, 1]:
            figure(
                w,
                x + i * (a - 0.45),
                d + 0.8,
                h + (0.61 if i else 3.94),
                2.65,
                "raised",
                "Copper",
            )


def tower(w, custom):
    # Low pre-restoration silhouette of the museum. No upper observatory or sphere.
    radius = 6.3 if custom else 8.6
    m = "Ochre" if custom else "Museum"
    tiers = (
        [(15.05, 22.26, radius)]
        if custom
        else [(14.65, 21.5, 9.23), (21.5, 27.28, radius)]
    )
    for z, h, r in tiers:
        n = 16
        turned(
            w,
            [(z, r - 0.36), (h - 0.26, r - 0.36), (h - 0.25, r + 0.36), (h, r + 0.36)],
            m,
            n * 2,
        )
        for i in range(n):
            t = 2 * pi * i / n
            a = wall(w, r * cos(t), r * sin(t), t - pi / 2)
            a.block(-0.96, 0.96, -0.55, 0, z + 0.63, h - 0.84, "Glass")
            for j in [-1, 1]:
                a.block(
                    j * 0.93 - 0.1,
                    j * 0.93 + 0.1,
                    -0.38,
                    0.19,
                    z + 0.44,
                    h - 0.51,
                    "Lime",
                )
            a.block(-0.04, 0.04, 0, 0.1, z + 0.61, h - 0.76, "Sash")
            for q in [0.36, 0.65]:
                a.block(
                    -0.92,
                    0.92,
                    0,
                    0.1,
                    z + q * (h - z),
                    z + q * (h - z) + 0.066,
                    "Sash",
                )
            a.block(-1.26, 1.26, -0.47, 0.24, h - 0.75, h - 0.52, "Lime")
            a.block(-1.23, 1.23, -0.47, 0.23, z + 0.41, z + 0.61, "Lime")
            a.block(-1.32, -1.06, -0.6, 0.03, z + 0.2, h - 0.24, "Lime")
        turned(
            w,
            [(h - 0.4, r + 0.34), (h - 0.17, r + 0.54), (h + 0.06, r + 0.56)],
            "Lime",
            48,
        )
    if custom:
        turned(
            w,
            [
                (h, 6.85),
                (h + 0.8, 6.66),
                (h + 2.25, 5.7),
                (h + 3.64, 3.8),
                (h + 4.17, 1.82),
                (h + 4.29, 0.35),
            ],
            "Sheet",
            40,
        )
        w.ring(0, 0, h + 4.2, 31, 0.118, 0.074, "Iron")
    else:
        turned(w, [(h, 9.29), (27.68, 8.52), (28.92, 1.7), (29.15, 0.42)], "Sheet", 48)


styles = {
    "WarehouseNorth": ("warehouse", "Ochre", [5.35, 4.76], 4.7),
    "WarehouseSouth": ("warehouse", "Ochre", [5.35, 4.76], 4.7),
    "Academy": ("academic", "Academy", [3.86, 6.43, 5.23], 4.3),
    "Kunstkamera": ("kunst", "Museum", [5.23, 5.35, 5.22], 4.15),
    "Customs": ("custom", "Ochre", [4.64, 5.36, 5.37], 4.2),
    "Collegia": ("college", "Brick", [4.87, 4.66, 4.44], 3.24),
    "Menshikov": ("palace", "Ochre", [4.74, 4.48, 3.8], 3.68),
    "w28566717": ("court", "Stone", [4.62], 4.38),
}


def attic(w, z, a):
    # Curved baroque attic in front of each independent roof of the colleges.
    for j in range(32):
        u, v = [a * (i / 16 - 1) for i in (j, j + 1)]

        def profile(x):
            return z + 0.7 + 2.46 * cos(x * pi / (2 * a)) ** 3

        w.plane([(u, 0, z), (u, 0, profile(u)), (v, 0, profile(v)), (v, 0, z)], "Brick")
        rod(w, (u, 0.04, profile(u)), (v, 0.04, profile(v)), 0.17, "Lime")
    for x in (-a, 0, a):
        w.ring(
            x,
            0,
            z + 0.65 if x else z + 3,
            z + 1.47 if x else z + 3.73,
            0.23,
            0.17,
            "Lime",
        )
        solid(w, x, 0, z + 1.52 if x else z + 3.81, 0.27, 0.27, 0.3, "Lime")
    solid(w, 0, 0.05, z + 1.42, 0.83, 0.16, 0.81, "Lime", 20)
    solid(w, 0, 0.16, z + 1.42, 0.6, 0.11, 0.58, "Glass", 20)


def shell(k, root):
    kind, m, levels, width = styles[k]
    h = sum(levels)
    bayname = kind.title() + "Bay"
    if bayname not in models:
        bay(bayname, kind, m, levels, width)
    ring = [relative(k, p) for p in v.rings("FExtV" + k)[0]]
    edges = [Wall(root.b, p, q) for p, q in zip(ring, ring[1:] + ring[:1])]
    for i, w in enumerate(edges):
        L = w.length
        front = (k, i) in [("WarehouseSouth", 49), ("WarehouseNorth", 3)]
        n = round(L / width)
        if front:
            n = 11 if k == "WarehouseSouth" else 19
        if k == "Collegia" and 11 < L < 13.4:
            n = 3
        if L < width * 0.76:
            w.panel(0, L, -0.1, h, 0, m)
        else:
            for j in range(n):
                instance(
                    k, bayname, w, L * (j + 0.5) / n, 0, 0, scale=(L / n / width, 1, 1)
                )
        w.block(-0.02, L + 0.02, -0.38, 0.05, -0.18, 0.5, "Grey")
        w.block(0, L, -0.96, 0, -0.17, h, m, True, False)
        for z, r, d, finish in [
            (0.46, 0.13, 0.19, "Grey"),
            (levels[0] - 0.21, 0.22, 0.21, "Lime"),
            (h - 0.55, 0.16, 0.21, "Lime"),
            (h - 0.28, 0.26, 0.45, "Lime"),
            (h - 0.02, 0.13, 0.55, "Sheet"),
        ]:
            w.block(-0.025, L + 0.025, -0.36, d, z, z + r, finish)
        if front:
            for j in range(12):
                x = L / 2 + (j - 5.5) * L / n
                # Engaged columns stand against the masonry, with the back half buried.
                w.ring(x, 0.07, 0.51, h - 0.97, 0.58, 0.47, "Lime", 24)
                w.ring(x, 0.07, h - 0.97, h - 0.72, 0.52, 0.71, "Lime", 24)
                w.block(x - 0.71, x + 0.71, -0.34, 0.83, h - 0.72, h - 0.44, "Lime")
                w.block(x - 0.65, x + 0.65, -0.08, 0.64, 0, 1.5, "Lime", True, False)
            a = 5.5 * L / n + 0.83
            w.block(L / 2 - a, L / 2 + a, -0.1, 1.02, h - 0.45, h + 0.29, "Lime")
            w.block(
                L / 2 - a - 0.18,
                L / 2 + a + 0.18,
                -0.25,
                1.21,
                h + 0.29,
                h + 0.47,
                "Sheet",
            )
        if k == "Kunstkamera" and i in (15, 22):
            x = 9.4 if i == 15 else L - 9.4
            w.block(x - 9.4, x + 9.4, -15.08, 0.025, h, h + 2.83, "Museum")
            w.block(x - 9.69, x + 9.69, -15.36, 0.42, h + 2.7, h + 3.05, "Lime")
            hip(w, x, -7.51, 9.8, 7.99, h + 3.05, 4.65, 3.16)
            for j in range(-2, 3):
                w.block(
                    x + 3.7 * j - 0.9,
                    x + 3.7 * j + 0.9,
                    0.02,
                    0.08,
                    h + 0.83,
                    h + 2.02,
                    "Glass",
                )
                w.block(
                    x + 3.7 * j - 0.06,
                    x + 3.7 * j + 0.06,
                    0.07,
                    0.2,
                    h + 0.81,
                    h + 2.06,
                    "Lime",
                )
            for j in (-1, 1):
                w.block(
                    x + j * 9.18 - 0.26,
                    x + j * 9.18 + 0.26,
                    0.02,
                    0.48,
                    0.56,
                    h + 2.69,
                    "Lime",
                )
        if k == "Academy" and i == 4:
            portico(k, w, 26.8, 3.86, h, False)
        if k == "Customs" and i == 13:
            portico(k, w, 25.9, 4.64, h, True)
        if L > 28 and kind not in ("college", "kunst", "court") and not front:
            for j in range(round(L / 23)):
                instance(k, "Chimney", w, (j + 0.5) * L / round(L / 23), -4.1, h + 0.7)
    if k == "Collegia":
        w = edges[28]
        # Use the actual twelve risalit centres, including the non-uniform end bays.
        risalits = [
            a for a in edges if 11 < a.length < 13.4 and a.s * w.s + a.c * w.c < -0.99
        ]
        assert len(risalits) == 12, len(risalits)
        for j, a in enumerate(risalits):
            attic(wall(a, a.length / 2, 0.27), h, a.length / 2)
            x = w.length * (j + 0.5) / 12
            hip(w, x, -11.75, w.length / 24, 12.25, h, 6.21, 11.3)
        w.block(0, w.length, -23.5, 0, h - 0.05, h + 0.05, "Sheet")
        # A short return at the southern end of the survey.
        hip(w, w.length + 4, -14.5, 4.21, 9.1, h, 4.22, 2.1)
    else:
        roof(root, ring, h, v.LOTS["FExtV" + k]["rise"])
    if k in ("Kunstkamera", "Customs"):
        a = edges[15 if k == "Kunstkamera" else 13]
        tower(
            wall(
                a,
                a.length + 7.61 if k == "Kunstkamera" else a.length / 2,
                -7.95 if k == "Kunstkamera" else -15,
            ),
            k == "Customs",
        )
    if k == "Menshikov":
        for i in [3, 9]:
            w = edges[i]
            w.block(0, w.length, -12, 0.14, h, h + 1.6, "Ochre")
            hip(
                w,
                w.length / 2,
                -6,
                w.length / 2 + 0.24,
                6.2,
                h + 1.6,
                2.5,
                w.length * 0.25,
            )


def laurels(w, x, y, z, s, m):
    solid(w, x, y, z, 0.49 * s, 0.48 * s, 0.63 * s, m, 16)
    solid(w, x, y + 0.438 * s, z - 0.02 * s, 0.107 * s, 0.16 * s, 0.176 * s, m)
    for i in range(13):
        t = i * 2 * pi / 13
        solid(
            w,
            x + 0.414 * s * cos(t),
            y + 0.38 * s * sin(t),
            z + s * (0.34 - 0.18 * cos(3 * t)),
            0.16 * s,
            0.17 * s,
            0.22 * s,
            m,
        )


def seated(w, s):
    # Drapery, articulated bent legs and supporting arm. Units relative to the plinth.
    m = "Stone"
    solid(w, 0, 0.2, 1.96, 2.52, 0.98, 0.79, m, 18)
    solid(w, -0.48 * s, 0.39, 3.04, 0.98, 0.81, 1.42, m, 16)
    solid(w, -0.69 * s, 0.32, 3.64, 1.14, 0.77, 0.71, m, 16)
    laurels(w, -0.79 * s, 0.44, 4.76, 0.99, m)
    for j in [-1, 1]:
        knee = (s * (1.55 + j * 0.37), 1.08, 2.22 + j * 0.48)
        foot = (s * (2.88 + j * 0.41), 1.18, 1.38)
        rod(w, (0, 0.56, 2.29), knee, 0.61, m)
        rod(w, knee, foot, 0.47, m)
        solid(w, *knee, 0.45, 0.44, 0.47, m)
        solid(w, *foot, 0.55, 0.42, 0.25, m)
        elbow = (s * (1.45 * j - 0.61), 0.85, 3.04 - 0.5 * j)
        wrist = (s * (1.91 * j - 0.27), 1.18, 2.42 + 0.47 * j)
        rod(w, (s * (j * 0.86 - 0.55), 0.55, 3.71), elbow, 0.37, m)
        solid(w, *elbow, 0.295, 0.33, 0.31, m)
        rod(w, elbow, wrist, 0.3, m)
        solid(w, *wrist, 0.26, 0.23, 0.33, m)
    for j in range(10):
        rod(
            w,
            (-1.36 * s + 0.22 * s * j, 1.03, 2.37 + 0.13 * sin(j)),
            (-1.72 * s + 0.28 * s * j, 1.13, 1.23),
            0.115,
            m,
        )
    turned(
        w,
        [
            (1.11, 0.68),
            (1.24, 0.78),
            (1.76, 0.52),
            (2.15, 0.84),
            (2.52, 0.73),
            (2.65, 0.43),
            (2.87, 0.42),
        ],
        m,
        16,
        -2.61 * s,
        0.25,
    )


def sculpture(w, front):
    # Above the eastern entablature, four marine horses and trident.
    w.block(-11.28, 11.28, -1.47, 1.61, 17.92, 18.48, "Stone")
    for s in (-1, 1):
        a = wall(w, s * 7.8, 0.29)
        start = len(w.b.verts)
        seated(a, s)
        w.b.verts[start:] = [(x, y, z + 18.08) for x, y, z in w.b.verts[start:]]
        a.block(-3.66, 3.66, -1.04, 1.47, 18.28, 19.22, "Stone")
        # Translate just this group up from its own sculptural base.
        if front:
            for j in (1, 2):
                x = s * (1.63 * j + 0.69)
                solid(w, x, 0.4, 19.73, 0.85, 1.17, 1.46, "Stone", 16)
                rod(w, (x, 0.41, 20.13), (x + s * 0.43, 1.29, 21.92), 0.69, "Stone")
                solid(w, x + 0.39 * s, 1.46, 21.97, 0.59, 0.63, 0.79, "Stone", 16)
                rod(
                    w,
                    (x + 0.44 * s, 1.56, 22.09),
                    (x + 0.77 * s, 2.13, 21.59),
                    0.39,
                    "Stone",
                )
                for t in [-1, 1]:
                    rod(
                        w,
                        (x + t * 0.3, 1.27, 22.35),
                        (x + t * 0.38, 1.09, 22.94),
                        0.16,
                        "Stone",
                    )
                    rod(
                        w,
                        (x + t * 0.47, 1.14, 20.34),
                        (x + t * 0.69, 2.02, 19.42),
                        0.27,
                        "Stone",
                    )
                    rod(
                        w,
                        (x + t * 0.69, 2.02, 19.42),
                        (x + t * 0.73, 1.97, 18.66),
                        0.22,
                        "Stone",
                    )
        else:
            figure(w, 3.17 * s, 0.6, 18.44, 4.67, "raised", "Stone")
    figure(w, 0, 0.17, 18.47, 6.21, "raised", "Stone")
    if front:
        rod(w, (-1.48, 0.61, 18.53), (-1.48, 0.61, 25.9), 0.088, "Bronze")
        for j in [-1, 1]:
            rod(
                w,
                (-1.48, 0.61, 24.59),
                (-1.48 + j * 0.47, 0.61, 25.01),
                0.078,
                "Bronze",
            )
            rod(
                w,
                (-1.48 + j * 0.47, 0.61, 25.01),
                (-1.48 + j * 0.47, 0.61, 25.91),
                0.082,
                "Bronze",
            )


def exchange(k, root):
    r = v.rings("FExtVExchange")[0]
    axis = Wall(root.b, relative(k, r[4]), relative(k, r[5]))
    center = relative(k, v.centre(k))
    w = Wall(root.b, center, (center[0] + axis.c, center[1] + axis.s))
    order("Doric", 11, 1.12)
    for z, b, t in [(-0.17, 0, 1.82), (1.82, 0, 3.64), (3.64, 0.15, 3.92)]:
        w.block(
            -47.78 - b,
            47.78 + b,
            -35.52 - b,
            35.52 + b,
            z,
            t,
            "Pink" if z < 0 else "Grey",
        )
    w.block(-47.9, 47.9, -35.65, 35.65, -0.17, 3.92, "Grey", True, False)
    for i in range(4):
        side = i % 2 == 0
        a = wall(w, 0, 0, i * pi / 2)
        half, d, n, outer = (
            (44.92, 32.61, 14, 35.63) if side else (32.61, 44.92, 10, 47.9)
        )
        for j in range(n):
            if side or j not in (0, n - 1):
                instance(k, "Doric", a, half * (2 * j / (n - 1) - 1), d, 3.92)
        # 18 cm rise, full-width UCX treads. No enclosing box across the stairs.
        span = 20 if not side else 19.6
        for j in range(22):
            y = outer + 0.306 * j
            a.block(
                -span,
                span,
                y,
                y + 0.306,
                -0.12,
                3.92 * (22 - j) / 22,
                "Grey" if j < 12 else "Pink",
                True,
            )
        for s in [-1, 1]:
            u = s * (span + 0.62)
            a.block(u - 0.62, u + 0.62, outer, outer + 6.72, -0.09, 1.48, "Pink", True)
            a.block(u - 0.62, u + 0.62, outer, outer + 4.03, 1.48, 2.73, "Grey", True)
            a.block(u - 0.62, u + 0.62, outer, outer + 1.93, 2.73, 3.97, "Grey", True)
        for z, h, b, m in [
            (14.92, 0.74, 1.58, "Lime"),
            (15.66, 0.19, 1.78, "Stone"),
            (15.85, 1.38, 1.52, "Lime"),
            (17.23, 0.29, 1.94, "Stone"),
            (17.52, 0.47, 2.29, "Lime"),
        ]:
            a.block(-half - b, half + b, d - 6.63, d + b, z, z + h, m)
        for j in range((n - 1) * 3 + 1):
            x = half * (2 * j / ((n - 1) * 3) - 1)
            for u in (-0.33, 0, 0.33):
                a.block(
                    x + u - 0.109,
                    x + u + 0.109,
                    d + 1.51,
                    d + 1.73,
                    15.87,
                    17.2,
                    "Stone",
                )
            a.block(x - 0.52, x + 0.52, d + 1.51, d + 1.84, 15.63, 15.83, "Lime")
        inner, dep, count = (38, 25.7, 11) if side else (25.7, 38, 7)
        b = wall(a, 0, dep)
        b.block(-inner, inner, -1, 0, 3.9, 17.93, "Lime", True, False)
        b.panel(-inner, inner, 13.07, 17.99, 0, "Lime")
        for j in range(count):
            width = inner * 2 / count
            x = -inner + width * (j + 0.5)
            b.panel(x - width / 2, x - 1.6, 3.92, 13.07, 0, "Lime")
            b.panel(x + 1.6, x + width / 2, 3.92, 13.07, 0, "Lime")
            opening(
                b, x, 3.92, 12.7, 3.2, door=not side and abs(j - count // 2) < 2, divs=3
            )
            for q in range(1, 16):
                for l, u in [(x - width / 2, x - 1.76), (x + 1.76, x + width / 2)]:
                    b.block(l, u, 0, 0.031, 3.92 + 0.57 * q, 3.96 + 0.57 * q, "Stone")
            gable(b, x, 0.21, 13.35, 2.28, 0.8)
        if not side:
            sculpture(wall(a, 0, d + 1.42), i == 3)
            # Raised hall with thermal window behind the groups, not a temple roof.
            c = wall(a, 0, 31.8)
            c.panel(-14, 14, 17.9, 20.25, 0, "Lime")
            c.panel(-14, -7.3, 20.25, 27.92, 0, "Lime")
            c.panel(7.3, 14, 20.25, 27.92, 0, "Lime")
            opening(c, 0, 20.25, 27.55, 14.6, True, divs=7)
            gable(c, 0, 0.09, 27.93, 14.3, 2.98)
    w.block(-47.13, 47.13, -34.74, 34.74, 17.94, 18.14, "Sheet")
    for s in [-1, 1]:
        w.block(-31.8, 31.8, s * 13.9 - 0.18, s * 13.9 + 0.18, 17.97, 27.94, "Lime")
        w.block(-32.2, 32.2, s * 14 - 0.42, s * 14 + 0.42, 27.69, 28.17, "Stone")
        for j in range(13):
            x = -30 + 5 * j
            w.block(
                x - 0.36, x + 0.36, s * 14 - 0.26, s * 14 + 0.26, 18.08, 27.61, "Lime"
            )
    hip(w, 0, 0, 32.31, 14.57, 28.26, 3.15, 32.28)


def prow(key, war):
    w = model(key)
    # A raked bow, tapering from the wale to the keel. Shields and strakes have their own contour.
    stations = [
        (1.33, 1.21, 0.2),
        (3.36, 1.17, 0),
        (4.36, 0.96, 0.08),
        (5.09, 0.61, 0.43),
        (5.61, 0.12, 1.08),
    ]
    pts = []
    for y, a, z in stations:
        for x, h in [
            (-a, 1.88 + z * 0.55),
            (-a * 0.89, 1.11 + z * 0.68),
            (-0.39 * a, 0.38 + z * 0.81),
            (0, z),
            (0.39 * a, 0.38 + z * 0.81),
            (0.89 * a, 1.11 + z * 0.68),
            (a, 1.88 + z * 0.55),
        ]:
            pts.append((x, y, h))
    f = [
        (7 * i + j, 7 * i + (j + 1) % 7, 7 * i + 7 + (j + 1) % 7, 7 * i + 7 + j)
        for i in range(4)
        for j in range(7)
    ]
    w.b.add(pts, f + [tuple(range(6, -1, -1)), tuple(range(28, 35))], "Copper")
    for s in (-1, 1):
        for j in range(4):
            for h in [1.01, 1.83]:
                rod(
                    w,
                    *[(s * a, y, h + z * 0.58) for y, a, z in stations[j : j + 2]],
                    0.084,
                    "Bronze"
                )
            rod(
                w,
                (0.78 * s, 2.1 + j * 0.53, 1.66),
                (1.85 * s, 2.53 + j * 0.55, 2.72),
                0.073,
                "Copper",
            )
        for y in (2.76, 3.98):
            solid(w, s * 1.14, y, 1.18, 0.19, 0.56, 0.58, "Bronze", 16)
            solid(w, s * 1.29, y, 1.18, 0.14, 0.41, 0.42, "Copper", 16)
        if war:
            rod(w, (s * 0.42, 3.51, 0.45), (s * 0.14, 6.1, 0.42), 0.2, "Bronze")
    rod(w, (0, 5.51, 1.65), (0, 5.95, 2.98), 0.22, "Copper")
    solid(w, 0, 5.96, 2.94, 0.26, 0.4, 0.37, "Bronze")
    if not war:
        rod(w, (0, 5.88, 2.93), (0, 5.59, 3.42), 0.135, "Copper")


def spit(k, root):
    prow("Galley", True)
    prow("Merchant", False)
    for index, name in enumerate(("RostralSouth", "RostralNorth")):
        w = wall(root, *relative(k, v.centre(name)), radians(59.22))
        for j in range(5):
            r = 6.9 - 0.48 * j
            w.block(
                -r, r, -r, r, -0.09 if not j else j * 0.22, (j + 1) * 0.22, "Grey", True
            )
        for z, h, r, m in [
            (1.1, 0.29, 4.52, "Pink"),
            (1.39, 3.85, 3.74, "Grey"),
            (5.24, 0.24, 4.12, "Pink"),
            (5.48, 0.41, 4.26, "Grey"),
        ]:
            w.block(-r, r, -r, r, z, z + h, m, True)
        turned(
            w,
            [
                (5.89, 3.42),
                (6.28, 3.42),
                (6.45, 3.19),
                (6.67, 2.8),
                (6.93, 2.58),
                (7.22, 2.55),
            ],
            "Grey",
            48,
        )
        turned(
            w,
            [
                (7.22, 2.51),
                (7.49, 2.48),
                (24.4, 1.87),
                (26.87, 1.74),
                (27.1, 1.91),
                (27.41, 2.07),
            ],
            "Red",
            64,
        )
        turned(
            w,
            [
                (26.95, 1.85),
                (27.17, 2.07),
                (27.41, 2.08),
                (27.56, 2.5),
                (27.72, 2.7),
                (27.94, 2.76),
                (28.13, 3.07),
                (28.46, 3.07),
            ],
            "Copper",
            48,
        )
        for i in range(4):
            a = wall(w, 0, 0, i * pi / 2)
            for j in range(4):
                if i % 2 == j % 2:
                    instance(
                        k,
                        "Galley" if j % 2 == index else "Merchant",
                        a,
                        0,
                        0,
                        8.15 + 4.74 * j,
                    )
            for j in range(4):
                u = -6.66 + j * 3.33
                a.ring(u, 6.66, 0.22, 1.21, 0.13, 0.135, "Grey", 10)
                a.ring(u, 6.66, 1.18, 1.32, 0.19, 0.14, "Grey", 10)
                for q in range(8):
                    rod(
                        a,
                        *[
                            (u + 3.33 * t / 8, 6.66, 1.11 - 0.35 * sin(pi * t / 8))
                            for t in (q, q + 1)
                        ],
                        0.036,
                        "Iron"
                    )
        for j in (0, 1):
            a = wall(w, 0, 0, pi * j)
            seated(wall(a, 0, 3.65), 1 if j == index else -1)
            a.block(-3.43, 3.43, 3.6, 5.44, 1.05, 2.41, "Stone", True, False)
        for j in range(32):
            a = wall(w, 0, 0, 2 * pi * j / 32)
            a.ring(0, 2.83, 28.46, 29.52, 0.045, 0.045, "Iron", 8)
            for z in [28.85, 29.51]:
                rod(
                    a,
                    (0, 2.83, z),
                    (2.83 * sin(pi / 16), 2.83 * cos(pi / 16), z),
                    0.056,
                    "Iron",
                )
        for j in range(3):
            a = wall(w, 0, 0, 2 * pi * j / 3)
            rod(a, (0, 1.21, 28.4), (0, 0.66, 30.77), 0.17, "Copper")
        turned(
            w,
            [
                (30.43, 0.68),
                (30.61, 0.78),
                (31.3, 1.53),
                (31.59, 1.67),
                (31.8, 1.71),
                (31.95, 1.68),
                (32, 1.84),
            ],
            "Copper",
            48,
        )
    tree = model("Pollard")
    tree.ring(0, 0, -0.17, 2.57, 0.168, 0.117, "Bark", 12)
    tree.block(-0.15, 0.15, -0.15, 0.15, -0.17, 2.62, "Bark", True, False)
    rng = random.Random(1917)

    def twig(p, t, l, r, depth):
        q = (
            p[0] + l * cos(t) * 0.67,
            p[1] + l * sin(t) * 0.67,
            min(4.99, p[2] + l * rng.uniform(0.51, 0.91)),
        )
        rod(tree, p, q, r, "Bark")
        if depth:
            for j in (-1, 1):
                twig(q, t + j * rng.uniform(0.43, 1.6), l * 0.68, r * 0.61, depth - 1)

    for j in range(9):
        twig((0, 0, 2.04 + 0.06 * j), j * 2.39, 1.15, 0.074, 3)
    # Interpreted clipped perimeter with a clear axis. Modern lawn paths are excluded.
    for j in range(21):
        a, b = [radians(x) for x in (30.78, -83 + 166 * j / 20)]
        if abs(b) < 0.23:
            continue
        p = (-349 + 65 * cos(a + b), 737 + 65 * sin(a + b))
        if inside(p, v.GREEN[0]):
            scale = rng.uniform(0.87, 1.09)
            instance(
                k,
                "Pollard",
                root,
                *relative(k, p),
                0,
                rng.uniform(0, 360),
                (scale,) * 3
            )


def construct(legacy):
    order("Ionic", 10, 0.57, True)
    w = model("Chimney")
    w.block(-0.56, 0.56, -0.39, 0.39, -0.71, 2.98, "Stone")
    w.block(-0.69, 0.69, -0.49, 0.49, 2.85, 3.12, "Grey")
    for x in [-0.29, 0.29]:
        w.ring(x, 0, 3.12, 3.58, 0.176, 0.173, "Iron")
    for k in keys:
        anchors[k] = legacy["FExtV" + k]["location"]
        w = model(k)
        instance(k, k, w, 0, 0, 0)
        {"Exchange": exchange, "Spit": spit}.get(k, shell)(k, w)
    historical_detail()
    assert len(placements["Doric"]) == 44 and len(placements["Ionic"]) == 16
    assert len(placements["Merchant"]) == len(placements["Galley"]) == 8
    for name in models:
        assert placements[name] and len(placements[name]) == len(
            set(map(tuple, placements[name]))
        ), name


def historical_detail():
    # Projecting keystones and deep mullions from the Bulla view, c.1901–03.
    a = model("Thermal")
    for j in range(31):
        t0, t1 = (pi * (j + d) / 31 for d in (0.024, 0.976))
        extra = 0.18 if j == 15 else 0
        points = [
            (r * cos(t), depth, 0.449 * r * sin(t))
            for depth in (0.015, 0.29 + extra)
            for t, r in [(t0, 7.44), (t1, 7.44), (t1, 8.48 + extra), (t0, 8.48 + extra)]
        ]
        a.b.add(points, BOX, "Lime" if j % 2 else "Stone")
    for x in [-2.08, 2.08]:
        a.block(x - 0.22, x + 0.22, -0.23, 0.28, -4.78, 3.16, "Lime")
        a.block(x - 0.31, x + 0.31, -0.23, 0.4, 2.89, 3.22, "Stone")
    # Rectangular channel blocks, not a second wall in front of the glazing.
    for s in (-1, 1):
        for j in range(5):
            x = s * (8.1 + 1.29 * j)
            a.block(x - 0.63, x + 0.63, 0, 0.13, -4.77, 0, "Lime")
    k = "Exchange"
    r = v.rings("FExtVExchange")[0]
    axis = Wall(None, relative(k, r[4]), relative(k, r[5]))
    p = relative(k, v.centre(k))
    w = Wall(None, p, (p[0] + axis.c, p[1] + axis.s))
    for j in (1, 3):
        instance(k, "Thermal", wall(w, 0, 0, j * pi / 2), 0, 31.8, 24.265)

    # Dry winter parterre. The 1917 Suvorin map shows a circular hub with spokes.
    k = "Spit"
    p = relative(k, (-349, 737))
    w = Wall(None, p, (p[0] + axis.c, p[1] + axis.s))
    a = model("Railing")
    a.block(0, 3, -0.13, 0.13, -0.08, 0.14, "Grey")
    a.block(0, 3, -0.06, 0.06, -0.05, 1.14, "Iron", True, False)
    for z in (0.2, 0.71, 1.07):
        a.block(0, 3, -0.043, 0.043, z, z + 0.047, "Iron")
    for i in range(16):
        x = i * 3 / 16
        a.block(x - 0.016, x + 0.016, -0.016, 0.016, 0.13, 1.2, "Iron")
        a.ring(x, 0, 1.19, 1.29, 0.041, 0.005, "Iron", 6)
    a.ring(0, 0, 0.12, 1.35, 0.067, 0.067, "Iron", 8)
    solid(a, 0, 0, 1.38, 0.092, 0.092, 0.105, "Iron")
    # Gap along the portico axis and at both ends of the chord.
    for i in range(19):
        for x in (-61 + 3 * i, 4 + 3 * i):
            instance(k, "Railing", w, 1, x, 0, 90)
    for j in range(68):
        if j in (0, 1, 32, 33, 34, 35, 66, 67):
            continue
        t = -pi / 2 + pi * j / 68
        a, b = [(1 + 67.6 * cos(q), 67.6 * sin(q)) for q in (t, t + pi / 68)]
        instance(
            k,
            "Railing",
            w,
            *a,
            0,
            degrees(atan2(b[1] - a[1], b[0] - a[0])),
            (dist(a, b) / 3, 1, 1)
        )
    path = model("GardenWalk")
    for radius, x, start, end, count in [
        (59, 1, -1.47, 1.47, 64),
        (9, 17, 0, 2 * pi, 32),
    ]:
        for i in range(count):
            u, end_angle = [start + (end - start) * j / count for j in (i, i + 1)]
            path.plane(
                [
                    (x + r * cos(q), r * sin(q), 0.011)
                    for q, r in [
                        (u, radius - 1.42),
                        (u, radius + 1.42),
                        (end_angle, radius + 1.42),
                        (end_angle, radius - 1.42),
                    ]
                ],
                "Gravel",
            )
    for sign in (-1, 1):
        path.block(5.22, 8.49, *sorted((sign * 4, sign * 60)), -0.04, 0.006, "Gravel")
        q = wall(path, 17, 0, sign * 1.07)
        q.block(8.7, 48, -1.63, 1.63, -0.04, 0.022, "Gravel")
    for x, b in ((0, 8.44), (25, 69)):
        path.block(x, b, -2, 2, -0.04, 0.023, "Gravel")
    instance(k, "GardenWalk", w, 0, 0, 0)
