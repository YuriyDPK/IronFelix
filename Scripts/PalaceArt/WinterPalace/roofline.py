"""Winter Palace roof in portico-local metres. Negative Y faces the Neva.

The edge graph follows six survey courtyards. Ridges and the spacing of flues
are interpretations of photographs, not a reconstruction of modern HVAC.
"""

from math import cos, sin, pi, hypot, atan2, degrees
from modules import Wall
import atelier as a

EAVE = 21.20
ROOF, GILT, ZINC, DARK = "Roof", "Gilt", "Zinc", "Soot"
RIDGES = [
    # south and north suites of rooms
    [
        (-96, -19),
        (-78, -16),
        (-50, -16),
        (-42, -16),
        (-27, -12),
        (0, -12),
        (26, -12),
        (44, -16),
        (70, -14),
        (89, -14),
        (101, -16),
    ],
    [
        (-96, -168),
        (-79, -168),
        (-62, -165),
        (-48, -162),
        (-14, -162),
        (-1, -161),
        (12, -162),
        (39, -162),
        (59, -163),
        (69, -169),
        (101, -169),
    ],
    # park, Hermitage and internal transverse ranges
    [
        (-96, -19),
        (-94, -31),
        (-70, -45),
        (-68, -54),
        (-68, -92),
        (-68, -125),
        (-57, -143),
        (-62, -165),
    ],
    [(-96, -168), (-98, -148), (-84, -144), (-74, -143), (-57, -143)],
    [(-50, -16), (-49, -35), (-55, -44), (-70, -45)],
    [(-1, -161), (-1, -145)],
    [(44, -16), (44, -46), (61, -53), (59, -78), (59, -100), (61, -130), (59, -163)],
    [(101, -16), (105, -31), (104, -49), (74, -50), (61, -53)],
    [(70, -14), (73, -31), (74, -50)],
    [(61, -130), (74, -132), (99, -132), (107, -141), (108, -159), (101, -169)],
    [(59, -78), (60, -90), (95, -91), (109, -91)],
]
# Outlines of shorter vestibules are not part of the high roof.
LOW = set(range(20, 25)) | set(range(36, 40)) | set(range(53, 57))


def loops(source):
    return [
        [p for i, p in enumerate(r) if j or i not in LOW] for j, r in enumerate(source)
    ]


def inside(p, rings):
    x, y = p
    return (
        sum(
            (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay)
            for r in rings
            for (ax, ay), (bx, by) in zip(r, r[1:] + r[:1])
        )
        % 2
    )


def ridge_height(p, edges):
    x, y = p

    def distance(u, v):
        ax, ay = u
        dx, dy = v[0] - ax, v[1] - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        return hypot(x - ax - t * dx, y - ay - t * dy)

    return EAVE + min(3.21, 0.202 * min(distance(*e) for e in edges))


def beam(p, q, r, mat, n=6):
    # Circular folded seam along a 3D segment, with a continuous normal frame.
    dx, dy, dz = [v - u for u, v in zip(p, q)]
    l = hypot(dx, dy, dz)
    if l < 0.0001:
        return
    dx, dy, dz = dx / l, dy / l, dz / l
    h = hypot(dx, dy)
    u = (-dy / h, dx / h, 0) if h else (1, 0, 0)
    v = (-dz * u[1], dz * u[0], dx * u[1] - dy * u[0])
    rows = [
        [
            tuple(
                o[j] + r * (u[j] * cos(i * 2 * pi / n) + v[j] * sin(i * 2 * pi / n))
                for j in range(3)
            )
            for i in range(n)
        ]
        for o in (p, q)
    ]
    a.surface(rows, mat, True, True)


def cap(profile, ribs, mat, radius):
    a.lathe(0, 0, 0, profile, mat, 64)
    for i in range(ribs):
        t = i * 2 * pi / ribs
        rows = []
        for z, r in profile:
            rows.append(
                [
                    (
                        (r + radius * cos(g)) * cos(t) - radius * sin(g) * sin(t),
                        (r + radius * cos(g)) * sin(t) + radius * sin(g) * cos(t),
                        z,
                    )
                    for g in [pi * j / 3 for j in range(6)]
                ]
            )
        a.surface(rows, mat, True, True)


def tower():
    # Octagonal drum, blind niches and a folded metal roof.
    a.model("Semaphore")
    tx, ty = -97.07, -150.75
    a.put("Semaphore", tx, ty, EAVE)
    a.lathe(
        0,
        0,
        0,
        [
            (0, 4.14),
            (3.25, 4.14),
            (3.51, 4.36),
            (3.64, 4.17),
            (7.07, 4.17),
            (7.22, 4.36),
            (7.29, 4.32),
            (7.52, 4.54),
            (7.63, 4.59),
        ],
        a.TR,
        8,
    )
    for i in range(8):
        t = pi * i / 4
        edge = [(4.17 * cos(theta), 4.17 * sin(theta)) for theta in (t + pi / 4, t)]
        w = Wall(a.b, *edge)
        l = w.length
        w.panel(0.18, l - 0.18, 3.66, 6.99, 0.013, a.PL)
        for x in (0.117, l - 0.117):
            w.block(x - 0.115, x + 0.115, 0, 0.098, 3.52, 7.19, a.TR)
        for offset in (0, 0.19):
            path = [w.at(0, 0.1, 5.63 + offset), w.at(0.44, 0.1, 5.63 + offset)]
            path += [
                w.at(x, 0.10, z)
                for x, z in a.arc(l / 2, 5.63 + offset, 1.04, 0.80, pi, 0, 16)
            ]
            path += [w.at(l - 0.44, 0.10, 5.63 + offset), w.at(l, 0.1, 5.63 + offset)]
            for p, q in zip(path, path[1:]):
                beam(p, q, 0.076, a.TR)
        x, y, z = w.at(l / 2, 0.11, 5.372)
        # Instances are in palace space, unlike the drum mesh.
        a.put("HeadA", tx + x, ty + y, EAVE + z, degrees(atan2(w.s, w.c)), 1.12)
        a.lathe(
            4.205 * cos(t), 4.205 * sin(t), 3.48, [(0, 0.089), (3.9, 0.089)], "Lead", 9
        )
    cap(
        [
            (7.6, 3.87),
            (7.77, 3.56),
            (7.87, 2.93),
            (8.22, 2.36),
            (8.67, 2.14),
            (9.04, 1.84),
            (9.39, 1.38),
            (9.62, 0.84),
            (9.81, 0.33),
            (10.17, 0.23),
            (10.35, 0.4),
        ],
        16,
        ROOF,
        0.032,
    )
    a.lathe(0, 0, 10.31, [(0, 0.16), (0.12, 0.25), (0.19, 0.178), (0.53, 0.151)], GILT)
    orb(10.855, 0.42)
    eagle(11.13)


def orb(z, r):
    a.lathe(
        0,
        0,
        z,
        [(r * sin(t * pi / 16), r * cos(t * pi / 16)) for t in range(-7, 8)],
        GILT,
        24,
    )


def eagle(z):
    # Three views around one gilded finial, mounted on the spindle.
    a.lathe(
        0,
        0,
        z,
        [
            (0, 0.12),
            (0.23, 0.184),
            (0.41, 0.366),
            (0.72, 0.344),
            (0.983, 0.2),
            (1.2, 0.073),
        ],
        GILT,
        18,
        6,
    )
    for i in range(3):
        t = i * 2 * pi / 3

        def p(x, y, h):
            return x * cos(t) - y * sin(t), x * sin(t) + y * cos(t), z + h

        for j in range(10):
            u = j / 9
            a.leaf(
                *p(0.15, 0.021, 0.22 + 0.45 * u),
                0.44 + 0.53 * u,
                0.23 + 0.91 * u,
                0.095,
                0.102,
                GILT,
                t,
                8,
            )
        for j in range(6):
            a.leaf(*p(0.152, 0, 0.15 + j * 0.10), 0.41, 0.295, 0.118, 0.123, GILT, t, 6)
        for origin, end, r in [
            ((0.088, 0, 0.7), (0.351, 0, 1.32), 0.117),
            ((0.35, 0, 1.32), (0.553, 0, 1.28), 0.101),
            ((0.553, 0, 1.28), (0.617, 0, 1.19), 0.056),
        ]:
            beam(p(*origin), p(*end), r, GILT, 10)
        a.lathe(
            *p(0.374, 0, 1.364),
            [(0, 0.089), (0.053, 0.133), (0.12, 0.118), (0.174, 0.04)],
            GILT,
            12,
            4,
        )
    a.lathe(
        0,
        0,
        z,
        [
            (1.12, 0.048),
            (1.416, 0.052),
            (1.442, 0.225),
            (1.604, 0.285),
            (1.72, 0.199),
            (1.812, 0.033),
            (2.01, 0.021),
        ],
        GILT,
        20,
        6,
    )
    beam((-0.079, 0, z + 1.932), (0.079, 0, z + 1.932), 0.022, GILT)


def church():
    a.model("Chapel")
    # East of the pair of small southern courtyards, over the church.
    a.put("Chapel", 89.8, -49.86, EAVE)
    a.lathe(
        0,
        0,
        0,
        [
            (0, 4.12),
            (2.4, 4.12),
            (2.61, 4.49),
            (2.851, 4.33),
            (3.08, 4.5),
            (3.27, 4.55),
        ],
        a.TR,
        16,
    )
    cap(
        [
            (3.2, 4.55),
            (3.47, 4.46),
            (3.716, 4.1),
            (4.18, 3.90),
            (4.84, 3.67),
            (5.49, 3.22),
            (6.09, 2.6),
            (6.48, 1.81),
            (6.92, 1.55),
            (7.04, 1.65),
        ],
        16,
        "CopperRoof",
        0.057,
    )
    a.lathe(
        0,
        0,
        7.02,
        [
            (0, 1.63),
            (0.153, 1.741),
            (0.29, 1.57),
            (0.42, 1.36),
            (1.97, 1.36),
            (2.12, 1.5),
            (2.26, 1.41),
            (2.43, 1.754),
        ],
        a.TR,
        16,
    )
    for i in range(8):
        t = pi / 4 * i
        w = Wall(
            a.b,
            (1.38 * cos(t + pi / 8), 1.38 * sin(t + pi / 8)),
            (1.38 * cos(t - pi / 8), 1.38 * sin(t - pi / 8)),
        )
        w.panel(0.197, w.length - 0.197, 7.58, 8.75, 0.088, a.G)
        w.block(0.072, 0.147, 0.05, 0.22, 7.41, 9.12, GILT)
        for j in [-1, 1]:
            a.leaf(
                *w.at(w.length * 0.5, 0.16, 8.87),
                j * 0.371,
                0.214,
                0.097,
                0.097,
                GILT,
                atan2(w.s, w.c),
                8,
            )
    cap(
        [
            (9.405, 1.75),
            (9.508, 1.88),
            (9.65, 1.598),
            (9.79, 1.717),
            (10.14, 1.932),
            (10.56, 2.01),
            (10.994, 1.946),
            (11.52, 1.442),
            (12.085, 0.754),
            (12.52, 0.343),
            (12.936, 0.18),
            (13.042, 0.297),
        ],
        16,
        GILT,
        0.049,
    )
    orb(13.27, 0.297)
    for t in [0, pi / 2]:
        if not t:
            beam((0, 0, 13.4), (0, 0, 15.55), 0.058, GILT)
        else:
            continue
        for z, l in [(14.3, 0.582), (15.07, 0.29)]:
            beam(
                (-l * cos(t), -l * sin(t), z), (l * cos(t), l * sin(t), z), 0.056, GILT
            )
        beam((-0.31, 0, 13.78), (0.31, 0, 13.57), 0.048, GILT)
        for s in (-1, 1):
            beam((s * 0.19, 0, 13.089), (s * 0.514, 0, 14.265), 0.012, GILT)


def surface(footprint):
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt

    a.model("Covers")
    a.put("Covers", 0, 0, 0)
    edges = [(p, q) for r in footprint for p, q in zip(r, r[1:] + r[:1])]
    raw = edges + [(p, q) for chain in RIDGES for p, q in zip(chain, chain[1:])]
    # Closely spaced intermediate points keep the hips planar on long, narrow wings.
    vertices = {}
    cuts = []

    def index(p):
        return vertices.setdefault(tuple(p), len(vertices))

    for p, q in raw:
        n = int(hypot(q[0] - p[0], q[1] - p[1]) / 4.75) + 1
        left = index(p)
        for i in range(1, n + 1):
            right = index(q if i == n else [s + (e - s) * i / n for s, e in zip(p, q)])
            cuts.append((left, right))
            left = right
    pts, _, tris, *_ = delaunay_2d_cdt(
        [Vector(p) for p in vertices], cuts, [], 0, 1e-4, False
    )
    zs = [ridge_height(v, edges) for v in pts]
    surface_area = 0
    planes = []
    for tri in tris:
        va, vb, vc = [pts[j] for j in tri]
        if not inside((va + vb + vc) / 3, footprint):
            continue
        corners = [(*pts[j], zs[j]) for j in tri]
        if (vb - va).cross(vc - va) < 0:
            corners.reverse()
        a.b.face(corners, ROOF)
        planes.append(corners)
        surface_area += abs((vb - va).cross(vc - va)) / 2
    expected = abs(sum(x * v - y * u for (x, y), (u, v) in edges)) / 2
    assert abs(surface_area - expected) < 0.5, (surface_area, expected)
    print("WP17_HIPS", round(surface_area, 1), len(planes))

    def z_at(x, y):
        for (u, v, z), (p, q, w), (r, s, t) in planes:
            det = (p - u) * (s - v) - (q - v) * (r - u)
            if abs(det) < 1e-7:
                continue
            h = ((x - u) * (s - v) - (y - v) * (r - u)) / det
            k = ((p - u) * (y - v) - (q - v) * (x - u)) / det
            if min(h, k, 1 - h - k) > -1e-5:
                return z + (w - z) * h + (t - z) * k
        raise ValueError(("outside", x, y))

    # Standing seams at ridges, cut at height changes.
    for chain in RIDGES:
        for p, q in zip(chain, chain[1:]):
            n = int(hypot(q[0] - p[0], q[1] - p[1]) / 4.75) + 1
            prev = None
            for j in range(n + 1):
                x, y = [u + (v - u) * j / n for u, v in zip(p, q)]
                mid = (x, y, z_at(x, y))
                if prev:
                    beam(prev, mid, 0.088, ROOF)
                prev = mid
    return z_at


def fittings(z_at):
    a.model("Flue")
    for x, y, z0, z1, m in [
        (1.17, 0.82, -1.02, 0.16, ROOF),
        (1.01, 0.64, 0.12, 1.56, ROOF),
        (1.13, 0.77, 1.55, 1.69, ZINC),
        (1.21, 0.82, 1.69, 1.76, ROOF),
        (0.93, 0.55, 1.74, 2.01, DARK),
    ]:
        a.block(0, 0, z0, x, y, z1 - z0, m)
    for s in (-1, 1):
        for x in (-0.43, 0, 0.43):
            a.block(x, 0.301 * s, 1.75, 0.089, 0.092, 0.315, ROOF)
    a.block(0, 0, 2.014, 1.18, 0.79, 0.087, "Lead")
    # Locations inferred from broad cadence in the photographic survey.
    for x0, y0, x1, y1, n in [
        (-85, -172, -24, -170, 7),
        (15, -171, 101, -174, 9),
        (-61, -154, 64, -155, 9),
        (-78, -137, -78, -52, 10),
        (-61, -122, -62, -63, 7),
        (65, -123, 65, -60, 7),
        (45, -9, 94, -12, 6),
        (-92, -12, -45, -11, 6),
        (-34, -7, 34, -8, 9),
        (-34, -20, 34, -21, 6),
        (-96, -36, -60, -34, 3),
        (105, -42, 104, -20, 3),
        (75, -95, 102, -95, 3),
        (44, -42, 44, -27, 3),
    ]:
        for j in range(n):
            t = (j + 0.5) / n
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            if (
                min(
                    hypot(x - 89.8, y + 49.86),
                    hypot(x + 97.07, y + 150.75),
                    hypot(x + 95, y + 25),
                )
                < 6
            ):
                continue
            if abs(x) < 4 and y > -12:
                continue
            try:
                z = z_at(x, y)
            except ValueError:
                continue
            a.put(
                "Flue",
                x,
                y,
                z,
                degrees(atan2(y1 - y0, x1 - x0)),
                0.86 if j % 3 else 1.04,
            )
    a.model("Lantern")
    a.lathe(
        0, 0, 0, [(-1.85, 4.14), (0.01, 4.14), (0.12, 4.42), (0.22, 4.42)], ROOF, 32
    )
    cap(
        [(0.22, 4.29), (0.51, 4.09), (0.99, 3.43), (1.42, 2.51), (1.9, 0.61)],
        20,
        a.G,
        0.062,
    )
    for h, r in [(0.51, 4.11), (0.99, 3.46), (1.42, 2.55), (1.91, 0.612)]:
        a.lathe(0, 0, h, [(-0.041, r), (0.035, r)], "Lead", 40)
    a.lathe(0, 0, 1.87, [(0, 0.612), (0.181, 0.47), (0.24, 0.082)], ROOF, 24)
    for x, y, s in [(-96, -24, 0.72), (-62, -139, 1.04)]:
        a.put("Lantern", x, y, z_at(x, y) + 0.48, 0, s)


def build(rings):
    z_at = surface(rings)
    fittings(z_at)
    tower()
    church()
