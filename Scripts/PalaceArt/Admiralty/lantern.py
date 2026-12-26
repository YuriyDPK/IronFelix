"""Admiralty, above the attic. All dimensions in metres. See AdmiraltyLantern.md.

Local +Y faces the garden. The four clock faces, lantern windows, column bays
and Ionic shafts are instanced. The seating of the 28 allegories is shared with
the sculptural kit through statue_poses().
"""

from math import cos, sin, tau, pi, sqrt
from modules import Batch, Wall

BASE = 20.08
DECK = 23.09
ARCHITRAVE = 29.47
PLINTH = 32.17
TIP = 72.00
VANE_HEIGHT = 1.58
VANE_WIDTH = 1.92
PITCH = 1.80
AXIS = 3.5 * PITCH
SQRT2 = sqrt(2)
TAN22 = SQRT2 - 1
QUARTER = ((1, 0), (0, 1), (-1, 0), (0, -1))


def around(n, x=0, y=0, z=0):
    for i in range(n):
        c, s = QUARTER[i] if n == 4 else (cos(tau * i / n), sin(tau * i / n))
        yield x * c - y * s, x * s + y * c, z, i * 360 / n


def statue_poses():
    """Traversal in perimeter order. Position i+14 is opposite position i."""
    pts = []
    for side, (c, s) in enumerate(QUARTER):
        for j in range(7):
            x = AXIS - j * PITCH
            pts.append(
                (
                    x * c - AXIS * s,
                    x * s + AXIS * c,
                    PLINTH,
                    90 * side - (45 if j == 0 else 0),
                )
            )
    return pts


def local(b):
    return Wall(b, (0, 0), (1, 0))


def loft(b, rings, mat, caps=True, wrap=True):
    """Connect successive cross sections ordered CCW when looking down."""
    n = len(rings[0])
    faces = []
    for k in range(len(rings) - 1):
        for i in range(n if wrap else n - 1):
            a = k * n + i
            d = k * n + (i + 1) % n
            faces.append((a, d, d + n, a + n))
    if caps:
        faces.extend(
            [
                tuple(reversed(range(n))),
                tuple(range((len(rings) - 1) * n, len(rings) * n)),
            ]
        )
    b.add([p for ring in rings for p in ring], faces, mat)


def lathe(b, profile, mat, n=20, x=0, y=0):
    unit = [(cos(tau * i / n), sin(tau * i / n)) for i in range(n)]
    loft(b, [[(x + r * c, y + r * s, z) for c, s in unit] for z, r in profile], mat)


def square(b, profile, mat):
    loft(b, [[(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)] for z, r in profile], mat)


def corners(r, d, z):
    return [
        (x, y, z)
        for x, y in (
            (-d, -r),
            (d, -r),
            (r, -d),
            (r, d),
            (d, r),
            (-d, r),
            (-r, d),
            (-r, -d),
        )
    ]


def octagon(b, profile, mat, chamfer=TAN22):
    loft(b, [corners(r, r * chamfer, z) for z, r in profile], mat)


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def normalized(v):
    r = sqrt(sum(t * t for t in v))
    return tuple(t / r for t in v)


def tube(b, path, r, mat, n=5):
    rings = []
    v = None
    for i, p in enumerate(path):
        a, b2 = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        t = normalized(tuple(j - k for j, k in zip(b2, a)))
        if not v:
            v = (0, 1, 0) if abs(t[1]) < 0.9 else (0, 0, 1)
        u = normalized(cross(v, t))
        v = cross(t, u)
        rings.append(
            [
                tuple(
                    x + r * (y * cos(tau * j / n) + z * sin(tau * j / n))
                    for x, y, z in zip(p, u, v)
                )
                for j in range(n)
            ]
        )
    loft(b, rings, mat)


def plate(b, outline, y, width, mat):
    """Closed sheet in elevation. X,Z points may have either winding."""
    if (
        sum(u * z - v * x for (u, v), (x, z) in zip(outline, outline[1:] + outline[:1]))
        > 0
    ):
        outline = outline[::-1]
    loft(
        b,
        [[(x, d, z) for x, z in outline] for d in (y - width / 2, y + width / 2)],
        mat,
    )


def surround(b, x, z, ri, ro, d0, d1, mat, n=24, full=False):
    """Round or half-round profiled trim facing out (+Y)."""
    length = tau if full else pi
    rings = []
    for i in range(n + (not full)):
        c, s = cos(length * i / n), sin(length * i / n)
        rings.append(
            [
                (x + r * c, d, z + r * s)
                for r, d in ((ri, d0), (ro, d0), (ro, d1), (ri, d1))
            ]
        )
    if full:
        # contiguous periodic sections, no duplicate cap along the seam
        faces = [
            (
                4 * i + j,
                4 * i + (j + 1) % 4,
                4 * ((i + 1) % n) + (j + 1) % 4,
                4 * ((i + 1) % n) + j,
            )
            for i in range(n)
            for j in range(4)
        ]
        b.add([p for ring in rings for p in ring], faces, mat)
    else:
        loft(b, rings, mat)


def arch_panel(
    b, half, spring, rise, bottom, top, y, depth, width, mat, frame, trim=0.065
):
    """Segmental head, curved soffit and splayed reveals, glazing behind."""
    w = local(b)
    r = half
    arc = [(-r * cos(i * pi / 20), spring + rise * sin(i * pi / 20)) for i in range(21)]
    for s in (-1, 1):
        a, c = sorted((s * half, s * width))
        w.panel(a, c, bottom, top, y, mat)
        w.plane(
            [
                (s * r, d, h)
                for d, h in (
                    (y, bottom),
                    (y, spring),
                    (y - depth, spring),
                    (y - depth, bottom),
                )
            ][::-s],
            mat,
        )
        a, c = sorted((s * half, s * (half + trim)))
        w.block(a, c, y - 0.005, y + 0.055, bottom, spring, frame)
    for (x0, z0), (x1, z1) in zip(arc, arc[1:]):
        w.plane([(x0, y, z0), (x0, y, top), (x1, y, top), (x1, y, z1)], mat)
        w.plane(
            [(x0, y, z0), (x1, y, z1), (x1, y - depth, z1), (x0, y - depth, z0)], mat
        )
    if abs(rise - r) < 0.0001:
        surround(b, 0, spring, half, half + trim, y - 0.005, y + 0.055, frame, 20)
    else:
        tube(b, [(x, y + 0.01, z) for x, z in arc], trim, frame, 6)
    w.block(-r, r, y - depth - 0.07, y - depth, bottom, top - 0.02, "Glass")
    w.block(-0.032, 0.032, y - depth, y - depth + 0.055, bottom, spring + rise, frame)
    w.block(
        -r, r, y - depth + 0.002, y - depth + 0.044, spring - 0.03, spring + 0.03, frame
    )
    for i in range(1, 4):
        h = bottom + i * (spring - bottom) / 4
        w.block(
            -r, r, y - depth + 0.005, y - depth + 0.029, h - 0.014, h + 0.014, frame
        )


def column():
    b = Batch()
    w = local(b)
    square(b, [(0, 0.462), (0.076, 0.462), (0.092, 0.444)], "Lime")
    lathe(
        b,
        [
            (0.091, 0.405),
            (0.107, 0.442),
            (0.133, 0.452),
            (0.165, 0.443),
            (0.184, 0.4),
            (0.192, 0.385),
            (0.21, 0.386),
            (0.227, 0.396),
            (0.25, 0.39),
            (0.26, 0.368),
            (0.292, 0.36),
            (1.55, 0.356),
            (2.77, 0.346),
            (4.1, 0.329),
            (5.6, 0.303),
            (5.72, 0.303),
            (5.74, 0.317),
            (5.755, 0.332),
            (5.78, 0.332),
            (5.8, 0.312),
            (5.836, 0.312),
            (5.86, 0.34),
            (5.905, 0.381),
            (5.94, 0.39),
            (6.04, 0.39),
        ],
        "Lime",
        28,
    )
    # Continuous bolster, raised fillets and paired spirals with recessed eyes.
    w.block(-0.389, 0.389, -0.346, 0.346, 6.005, 6.109, "Lime")
    for s in (-1, 1):
        x = s * 0.375
        path = [(x, y, 5.977) for y in (-0.368, 0.368)]
        tube(b, path, 0.146, "Lime", 16)
        for side in (-1, 1):
            y = side * 0.37
            curve = []
            for j in range(36):
                t = j / 35
                a = t * 3.90 * pi
                r = 0.139 * (1 - 0.88 * t)
                curve.append((x + s * r * sin(a), y, 5.977 + r * cos(a)))
            tube(b, curve, 0.017, "Carving", 5)
            tube(
                b,
                [(x, side * 0.364, 5.977), (x, side * 0.394, 5.977)],
                0.025,
                "Carving",
                8,
            )
        # Neck molding visible behind the gap between the scrolls.
        for j in range(-3, 4):
            t = j * 0.222
            lathe(
                b,
                [(5.90, 0.011), (5.928, 0.03), (5.971, 0.034), (6.008, 0.02)],
                "Carving",
                6,
                0.37 * sin(t),
                s * 0.372 * cos(t),
            )
        w.block(
            -0.368, 0.368, s * 0.358 - 0.015, s * 0.358 + 0.015, 6.096, 6.121, "Carving"
        )
    square(b, [(6.105, 0.408), (6.144, 0.423), (6.173, 0.46), (6.2, 0.46)], "Lime")
    b.verts = [(x, y, z * (ARCHITRAVE - DECK) / 6.20) for x, y, z in b.verts]
    return b


def balustrade():
    b = Batch()
    w = local(b)
    w.block(-0.56, 0.56, -0.114, 0.114, 0, 0.184, "Lime")
    w.block(-0.56, 0.56, -0.112, 0.112, 0.874, 0.94, "Lime")
    w.block(-0.56, 0.56, -0.136, 0.136, 0.94, 0.986, "Carving")
    for j in range(-2, 3):
        lathe(
            b,
            [
                (0.18, 0.065),
                (0.225, 0.065),
                (0.254, 0.044),
                (0.29, 0.048),
                (0.34, 0.088),
                (0.396, 0.094),
                (0.45, 0.079),
                (0.625, 0.04),
                (0.735, 0.038),
                (0.784, 0.06),
                (0.825, 0.063),
                (0.848, 0.052),
                (0.875, 0.061),
            ],
            "Lime",
            7,
            x=j * 0.207,
        )
    return b


def podium():
    b = Batch()
    square(b, [(BASE, 6.87), (20.53, 6.87), (20.58, 6.75), (22.96, 6.75)], "Ochre")
    square(b, [(20.504, 6.9), (20.534, 6.923), (20.57, 6.91)], "Bronze")
    square(b, [(22.96, 6.75), (22.985, 6.77), (23.035, 6.81), (23.062, 6.81)], "Lime")
    square(b, [(23.059, 6.835), (23.08, 6.835), (DECK, 6.79)], "Bronze")
    for c, s in QUARTER:
        w = Wall(b, (0, 0), (c, s))
        w.block(-3.74, 3.74, 6.74, 6.929, 20.478, 20.901, "Ochre")
        w.block(-3.78, 3.78, 6.74, 6.96, 20.901, 20.945, "Bronze")
    square(
        b,
        [
            (ARCHITRAVE, 6.65),
            (29.54, 6.65),
            (29.56, 6.712),
            (29.68, 6.712),
            (29.70, 6.744),
            (29.75, 6.782),
            (29.81, 6.782),
            (29.84, 6.65),
        ],
        "Lime",
    )
    square(b, [(29.84, 6.65), (30.44, 6.65)], "Ochre")
    square(
        b,
        [
            (30.44, 6.65),
            (30.471, 6.724),
            (30.53, 6.756),
            (30.634, 6.756),
            (30.645, 7.035),
            (30.71, 7.035),
            (30.734, 7.071),
            (30.803, 7.071),
            (30.84, 7.158),
            (30.88, 7.184),
        ],
        "Lime",
    )
    square(b, [(30.88, 7.22), (30.907, 7.22), (30.92, 6.624)], "Bronze")
    square(b, [(30.92, 6.57), (31.255, 6.57), (31.33, 6.48)], "Lime")
    square(b, [(31.33, 6.458), (32.08, 6.458)], "Ochre")
    square(b, [(32.08, 6.641), (32.153, 6.641), (PLINTH, 6.57)], "Bronze")
    for c, s in QUARTER:
        w = Wall(b, (0, 0), (c, s))
        for j in range(-18, 19):
            x = j * 0.379
            w.block(x - 0.063, x + 0.063, 6.741, 6.984, 30.52, 30.677, "Lime")
        for j in range(7):
            x = AXIS - PITCH * j
            w.block(
                x - 0.325,
                x + 0.325,
                5.975 if j == 0 else 6.431,
                6.625,
                31.32,
                32.08,
                "Lime",
            )
    return b


# Widths of the drum across opposing faces and its clipped corners,
# Sinyaver, table 1 and plate XXVII. r = apothem on a long face.
DRUM = 9.30 / 2
CLIP = 1.62 / SQRT2
LAMP = 4.10 / 2
RAIL = 2.838
DIAL = 36.995


def drum_side():
    b = Batch()
    w = local(b)
    # The small segmental door beneath the peristyle and its deep curved reveal.
    arch_panel(
        b,
        0.75,
        24.997,
        0.188,
        DECK,
        ARCHITRAVE,
        4.03,
        0.22,
        4.03,
        "Ochre",
        "Lime",
        0.086,
    )
    w.block(-0.98, 0.98, 3.98, 4.095, 25.32, 25.405, "Lime")
    # A true half round opening with a second smaller recessed window.
    y0, y1 = DRUM - 0.67, DRUM
    spring = 31.86
    r = 2.33
    half = DRUM - CLIP
    for s in (-1, 1):
        a, c = sorted([s * r, s * half])
        w.panel(a, c, 31.33, 35.17, y1, "Ochre")
    a = Wall(b, (-half, y1), (-y1, half))
    a.panel(0, a.length, 31.33, 35.17, 0, "Ochre")
    curve = [(-r * cos(i * pi / 24), spring + r * sin(i * pi / 24)) for i in range(25)]
    for (x, z), (q, v) in zip(curve, curve[1:]):
        w.plane([(x, y1, z), (x, y1, 35.17), (q, y1, 35.17), (q, y1, v)], "Ochre")
        w.plane([(x, y1, z), (q, y1, v), (q, y0, v), (x, y0, z)], "Ochre")
    for s in (-1, 1):
        w.plane(
            [
                (s * r, c, h)
                for c, h in ((y1, 31.33), (y1, spring), (y0, spring), (y0, 31.33))
            ][::-s],
            "Ochre",
        )
    arch_panel(
        b, 0.74, 33.665, 0.134, 31.326, 35.17, y0, 0.175, r, "Ochre", "Bronze", 0.04
    )
    return b


def vault_section(t):
    # From clipped square eaves to the octagonal support at balcony level.
    h = sin(t * pi / 2)
    d = 1 - cos(t * pi / 2)
    return 4.69 - 2.084 * d, 3.37 - 1.785 * d, 36.08 + 3.46 * h


def gilded_vault():
    b = Batch()

    # Parallel offset at the corner mitres.
    def ledge(profile, mat):
        loft(
            b,
            [corners(r, DRUM - CLIP + (r - DRUM) * TAN22, z) for z, r in profile],
            mat,
        )

    ledge(
        [
            (35.17, DRUM),
            (35.232, 4.707),
            (35.276, 4.707),
            (35.31, 4.866),
            (35.352, 4.904),
            (35.389, 4.992),
            (35.469, 4.992),
            (35.5, 5.055),
        ],
        "Lime",
    )
    ledge([(35.50, 4.66), (35.89, 4.719), (35.967, 4.852)], "Ochre")
    ledge([(35.948, 4.841), (35.919, 5.04), (36.08, 4.724)], "Gilt")
    rings = [corners(*vault_section(i / 18)) for i in range(19)]
    loft(b, rings, "Gilt")
    # Azimuthal and circumferential joints follow the double curvature.
    for i in range(8):
        tube(b, [ring[i] for ring in rings], 0.026, "Gilt")
    for j in (3, 6, 9, 12):
        t = j / 18
        r, d, z = vault_section(t)
        loft(
            b,
            [
                corners(*vault_section(t - 0.0038)),
                corners(r + 0.012, d + 0.008, z + 0.007),
                corners(*vault_section(t + 0.0019)),
            ],
            "Gilt",
            False,
        )
    # Corbelled, eight-sided landing and its dark metal drip.
    ledges = [
        (39.336, 2.582, 1.568),
        (39.43, 2.62, 1.664),
        (39.495, 2.689, 1.682),
        (39.757, 2.689, 1.682),
        (39.802, 2.979, 1.834),
        (39.861, 3.05, 1.9),
    ]
    loft(b, [corners(r, d, z) for z, r, d in ledges], "Ochre")
    loft(
        b,
        [
            corners(3.057, 1.903, 39.86),
            corners(3.067, 1.908, 39.910),
            corners(2.952, 1.83, 39.935),
        ],
        "Bronze",
    )
    rail_top = 39.935 + 1.03
    # Rail heads use open circular sections so there is no disk over the windows.
    for h in (39.97, rail_top):
        top = [
            ((RAIL + r) * cos(j * tau / 72), (RAIL + r) * sin(j * tau / 72), h + z)
            for r, z in [
                (-0.019, -0.017),
                (0.019, -0.017),
                (0.019, 0.017),
                (-0.019, 0.017),
            ]
            for j in range(72)
        ]
        b.add(
            top,
            [
                (
                    i * 72 + j,
                    i * 72 + (j + 1) % 72,
                    ((i + 1) % 4) * 72 + (j + 1) % 72,
                    ((i + 1) % 4) * 72 + j,
                )
                for i in range(4)
                for j in range(72)
            ],
            "Iron",
        )
    for x, y, z, _ in around(133, 0, RAIL, 39.97):
        lathe(b, [(z, 0.012), (rail_top, 0.012)], "Iron", 5, x, y)
    for (x, y, _), (u, v, _) in zip(
        corners(2.688, 1.677, 0),
        corners(2.688, 1.677, 0)[1:] + corners(2.688, 1.677, 0)[:1],
    ):
        d = sqrt((u - x) ** 2 + (v - y) ** 2)
        wall = Wall(b, (x, y), (u, v))
        count = round(d / 0.37)
        for j in range(count):
            x0 = d * (j + 0.5) / count
            # Project outwards with a curved underside.
            loft(
                b,
                [
                    [
                        wall.at(x0 + dx, dy, z)
                        for dx, dy in (
                            (-0.061, outer),
                            (0.061, outer),
                            (0.061, 0.02),
                            (-0.061, 0.02),
                        )
                    ]
                    for z, outer in (
                        (39.47, -0.06),
                        (39.56, -0.075),
                        (39.625, -0.12),
                        (39.665, -0.185),
                        (39.688, -0.262),
                        (39.81, -0.262),
                    )
                ],
                "Lime",
            )
    return b


def clock():
    """Clock pivot is the dial centre. Black Roman chapter ring and pierced hands."""
    b = Batch()
    r = 0.833
    tube(b, [(0, -0.565, 0), (0, 0, 0)], r, "Lime", 56)
    surround(b, 0, 0, 0.756, 0.865, -0.603, 0.027, "Bronze", 56, True)
    surround(b, 0, 0, 0.814, 0.884, 0.01, 0.05, "Gilt", 56, True)
    surround(b, 0, 0, 0.749, 0.765, 0.015, 0.04, "Iron", 56, True)

    def project(angle, tangent, radial):
        return (
            -cos(angle) * tangent - sin(angle) * radial,
            cos(angle) * radial - sin(angle) * tangent,
        )

    def ink(angle, outline):
        points = [project(angle, x, z) for x, z in outline]
        if (
            sum(
                u * z - v * x for (u, v), (x, z) in zip(points, points[1:] + points[:1])
            )
            > 0
        ):
            points.reverse()
        b.face([(x, 0.005, z) for x, z in points], "Iron")

    for radius in (0.642, 0.69):
        surround(
            b, 0, 0, radius - 0.004, radius + 0.004, 0.001, 0.004, "Iron", 64, True
        )
    for i in range(60):
        a = i * tau / 60
        w = 0.013 if i % 5 == 0 else 0.006
        ink(a, [(-w, 0.639), (w, 0.639), (w, 0.693), (-w, 0.693)])
    for i, label in enumerate(
        ("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")
    ):
        a = tau * i / 12
        widths = [0.038 if c == "I" else 0.083 for c in label]
        start = -sum(widths) / 2
        for width, c in zip(widths, label):
            m = start + width / 2
            start += width

            def bar(x0, x1, w):
                ink(
                    a,
                    [
                        (m + x0 - w, 0.416),
                        (m + x0 + w, 0.416),
                        (m + x1 + w, 0.625),
                        (m + x1 - w, 0.625),
                    ],
                )

            if c == "I":
                bar(0, 0, 0.012)
                for h in (0.415, 0.619):
                    ink(
                        a,
                        [
                            (m - 0.018, h),
                            (m + 0.018, h),
                            (m + 0.018, h + 0.009),
                            (m - 0.018, h + 0.009),
                        ],
                    )
            elif c == "V":
                bar(0, -0.03, 0.012)
                bar(0, 0.033, 0.007)
            else:
                bar(0.028, -0.028, 0.013)
                bar(-0.028, 0.028, 0.007)
    for t, h, y in ((10 + 10 / 60, 0.519, 0.048), (2, 0.681, 0.086)):
        a = t * tau / 12
        shape = [
            (-0.008, -0.107),
            (-0.032, -0.012),
            (-0.017, 0.122),
            (-0.012, h - 0.188),
            (-0.035, h - 0.133),
            (-0.024, h - 0.079),
            (0, h),
            (0.024, h - 0.079),
            (0.035, h - 0.133),
            (0.012, h - 0.188),
            (0.017, 0.122),
            (0.032, -0.012),
            (0.008, -0.107),
        ]
        plate(b, [project(a, x, z) for x, z in shape], y, 0.02, "Iron")
        for s in (-1, 1):
            for d, rad in ((0.127, 0.038), (0.186, 0.026)):
                x, z = project(a, s * rad, h - d)
                surround(
                    b, x, z, rad * 0.66, rad, y - 0.009, y + 0.009, "Iron", 10, True
                )
    tube(b, [(0, -0.016, 0), (0, 0.111, 0)], 0.05, "Iron", 12)
    # Batch +Y is mapped to Blender -Y by the shared exporter. Compensate
    # here so the lettering and both hands read clockwise in the final game.
    b.verts = [(-x, y, z) for x, y, z in b.verts]
    b.faces = [f[::-1] for f in b.faces]
    return b


def window():
    b = Batch()
    w = local(b)
    arch_panel(
        b,
        0.515,
        42.748,
        0.515,
        39.928,
        43.84,
        LAMP,
        0.095,
        LAMP * TAN22,
        "Slate",
        "Lime",
        0.038,
    )
    w.block(-0.515, 0.515, LAMP - 0.073, LAMP - 0.045, 39.933, 40.31, "Lime")
    for s in (-1, 1):
        a, c = sorted([s * 0.516, s * LAMP * TAN22])
        w.block(a, c, LAMP - 0.01, LAMP + 0.062, 42.708, 42.774, "Lime")
        for j in range(4):
            x = s * (0.588 + j * 0.073)
            w.block(
                x - 0.009, x + 0.009, LAMP - 0.01, LAMP + 0.013, 39.932, 43.835, "Slate"
            )
    for j in range(-6, 7):
        x = j * 0.081
        z = 42.748 + sqrt(0.56**2 - x * x)
        w.block(x - 0.009, x + 0.009, LAMP - 0.01, LAMP + 0.013, z, 43.835, "Slate")
    return b


def spire():
    b = Batch()
    lathe(
        b,
        [
            (43.82, 2.184),
            (43.865, 2.21),
            (43.915, 2.245),
            (43.925, 2.278),
            (44.015, 2.278),
            (44.035, 2.332),
        ],
        "Lime",
        48,
    )
    lathe(b, [(44.03, 2.352), (44.08, 2.352)], "Bronze", 48)
    # Shoulder of the needle. The double bead on plate XXVII is at 46.28 m.
    profile = [
        (44.08, 1.963),
        (44.216, 1.963),
        (44.291, 1.871),
        (44.36, 1.783),
        (44.49, 1.696),
        (44.622, 1.635),
        (44.776, 1.586),
        (45.06, 1.544),
        (45.43, 1.5),
        (45.693, 1.445),
        (45.837, 1.388),
        (45.936, 1.311),
        (45.967, 1.363),
        (46.014, 1.393),
        (46.072, 1.394),
        (46.128, 1.356),
        (46.152, 1.294),
        (46.197, 1.318),
        (46.254, 1.29),
        (46.28, 1.257),
    ]
    octagon(b, profile, "Gilt")
    shaft = [(46.28, 1.245), (66.5, 0.20)]
    octagon(b, shaft, "Gilt")
    # Folded seams along the eight arrises, tapering to the terminal collar.
    for i in range(8):
        tube(b, [corners(r, r * TAN22, z)[i] for z, r in profile[2:12]], 0.017, "Gilt")
        tube(b, [corners(r, r * TAN22, z)[i] for z, r in shaft], 0.013, "Gilt")
    for j in range(1, 21):
        t = j / 21
        r = (1 - t) * shaft[0][1] + t * shaft[1][1]
        z = (1 - t) * shaft[0][0] + t * shaft[1][0]
        loft(
            b,
            [
                corners(a, TAN22 * a, h)
                for h, a in ((z - 0.008, r), (z, r + 0.009), (z + 0.012, r))
            ],
            "Gilt",
            False,
        )
    lathe(
        b,
        [
            (66.484, 0.229),
            (66.544, 0.249),
            (66.602, 0.219),
            (66.623, 0.149),
            (67.884, 0.091),
            (68.104, 0.092),
            (70.368, 0.074),
            (70.475, 0.081),
        ],
        "Gilt",
        24,
    )
    # Apple, D 550 mm, and raised equatorial hoop.
    zc = 68.26
    lathe(
        b,
        [
            (zc + 0.275 * sin(j * pi / 16), 0.275 * cos(j * pi / 16))
            for j in range(-7, 8)
        ],
        "Gilt",
        24,
    )
    lathe(
        b,
        [
            (zc - 0.033, 0.271),
            (zc - 0.024, 0.296),
            (zc + 0.024, 0.296),
            (zc + 0.033, 0.271),
        ],
        "Gilt",
        24,
    )
    # Pierced crown with eight sheet-metal gores on a hollow band, H 550 mm.
    z0 = 69.055
    ring = [
        (z0, 0.241),
        (z0, 0.284),
        (z0 + 0.023, 0.284),
        (z0 + 0.025, 0.258),
        (z0 + 0.115, 0.258),
        (z0 + 0.116, 0.284),
        (z0 + 0.139, 0.284),
        (z0 + 0.139, 0.23),
        (z0, 0.241),
    ]
    loft(
        b,
        [
            [(r * cos(j * tau / 28), r * sin(j * tau / 28), z) for j in range(28)]
            for z, r in ring
        ],
        "Gilt",
        False,
    )
    for x, y, z, _ in around(4, 0, 0.243, z0 + 0.04):
        tube(b, [(0, 0, z), (x, y, z)], 0.018, "Gilt", 5)
    for j in range(8):
        a = tau * j / 8
        petals = []
        for h, r in [
            (0.133, 0.24),
            (0.183, 0.301),
            (0.239, 0.335),
            (0.30, 0.34),
            (0.36, 0.316),
            (0.426, 0.244),
            (0.484, 0.14),
            (0.55, 0.055),
        ]:
            # Thin flat band; keep a gap to its neighbours when viewed from below.
            petals.append(
                [
                    (rad * cos(a + t), rad * sin(a + t), z0 + h)
                    for rad, t in [
                        (r, -0.219),
                        (r, 0.219),
                        (r - 0.018, 0.219),
                        (r - 0.018, -0.219),
                    ]
                ]
            )
        loft(b, petals, "Gilt")
    return b


def ship():
    """Sheet metal weather vane with open rigging, cut-out ports and an arbor.

    Coordinates on the broadside below are a sketch in fabrication units. +u
    is forward. The extents are normalised once to the documented dimensions.
    """
    b = Batch()

    def sheet(poly, y=0, t=0.018):
        plate(b, [(-x / 250, z / 200) for x, z in poly], y, t, "Gilt")

    def spar(path, r=0.011, y=0):
        tube(b, [(-x / 250, y, z / 200) for x, z in path], r, "Gilt", 5)

    # From the transom to the stem. The two rows of ports are real openings.
    sheet([(-122, 0), (121, 0), (138, 3), (153, 9), (167, 21), (-122, 21)])
    sheet([(-122, 21), (167, 21), (171, 27), (-122, 27)])
    for i, bot in enumerate((27, 47)):
        left = -123 - i * 4
        for j in range(8):
            start = -91 + j * 30 - (10 if i else 0)
            sheet([(left, bot), (start, bot), (start, bot + 8), (left, bot + 8)])
            left = start + 8
        sheet([(left, bot), (162, bot), (162, bot + 8), (left, bot + 8)])
        sheet(
            [
                (-126 - i * 2, bot + 8),
                (162, bot + 8),
                (162, bot + 20),
                (-127 - i * 2, bot + 20),
            ]
        )
    sheet(
        [
            (-125, 22),
            (-127, 33),
            (-136, 42),
            (-149, 43),
            (-162, 99),
            (-157, 98),
            (-151, 71),
            (-110, 71),
            (-110, 62),
            (-121, 62),
        ],
        t=0.024,
    )
    sheet(
        [
            (159, 20),
            (183, 32),
            (198, 42),
            (207, 55),
            (209, 74),
            (199, 78),
            (191, 64),
            (198, 61),
            (195, 54),
            (183, 45),
            (169, 42),
            (161, 45),
        ],
        t=0.025,
    )
    sheet([(156, 46), (170, 46), (193, 73), (182, 73), (155, 62)], t=0.022)
    for s in (-1, 1):
        for z, start, end in (
            (20, -123, 163),
            (66, -154, 181),
            (144, -89, 182),
            (213, -82, 186),
        ):
            spar([(start, z), (end, z)], 0.012, s * 0.017)
    # Masts and yards. The central mast sits just ahead of the visible bearing.
    for x, z, h in ((-100, 62, 229), (17, 63, 308), (144, 65, 259), (234, 118, 166)):
        spar([(x, z), (x, h)], 0.019)
        tube(
            b,
            [(-x / 250, -0.014, h / 200), (-x / 250, 0.014, h / 200)],
            0.028,
            "Gilt",
            10,
        )
    for points in [
        [
            (-151, 72),
            (-143, 163),
            (-100, 203),
            (-25, 217),
            (17, 308),
            (94, 216),
            (144, 259),
        ],
        [(-145, 161), (-62, 162), (-97, 203), (17, 308)],
        [
            (-100, 66),
            (-55, 117),
            (-83, 163),
            (-23, 219),
            (17, 274),
            (101, 185),
            (198, 188),
            (144, 222),
        ],
        [(60, 143), (96, 185), (142, 223), (192, 188), (133, 144)],
        [(20, 146), (138, 76), (192, 143), (233, 116), (166, 148)],
        [(109, 67), (197, 139), (185, 144), (232, 166)],
        [(169, 68), (203, 84), (234, 118)],
        [(-73, 69), (-31, 147)],
        [(19, 65), (66, 141)],
        [(50, 64), (95, 147)],
    ]:
        spar(points, 0.009)
    # Fretwork at the shrouds on either side of the main and fore masts.
    for x in (-30, 107):
        for i in range(5):
            spar([(x - 11 + i * 7, 66), (x + 18 + i * 2, 142)], 0.0065)
        for j in range(1, 6):
            spar(
                [(x - 11 + j * 5.2, 66 + j * 13), (x + 18 + j * 1.65, 66 + j * 13)],
                0.0055,
            )
    # Curved luffs and bellies, profiled as cut-out plates rather than full sails.
    sheet(
        [
            (-142, 160),
            (-125, 149),
            (-118, 136),
            (-120, 125),
            (-128, 119),
            (-81, 126),
            (-63, 136),
            (-60, 150),
            (-67, 163),
            (-92, 154),
            (-113, 152),
        ],
        t=0.015,
    )
    sheet(
        [
            (-143, 125),
            (-130, 112),
            (-128, 95),
            (-139, 82),
            (-116, 89),
            (-96, 94),
            (-74, 95),
            (-40, 91),
            (-52, 104),
            (-79, 114),
        ]
    )
    sheet(
        [
            (12, 147),
            (60, 149),
            (72, 162),
            (76, 177),
            (74, 192),
            (66, 204),
            (56, 214),
            (18, 213),
        ]
    )
    sheet(
        [
            (91, 185),
            (108, 170),
            (116, 154),
            (109, 141),
            (93, 132),
            (101, 128),
            (121, 130),
            (153, 124),
            (177, 134),
            (194, 146),
            (204, 158),
            (205, 172),
            (197, 184),
            (186, 190),
            (169, 182),
            (133, 177),
        ]
    )
    # Four swallow-tailed pennants and the small stern flag.
    for x, z, length, h in [
        (-99, 217, 44, 21),
        (18, 297, 56, 30),
        (145, 251, 48, 27),
        (234, 159, 47, 26),
        (-160, 94, 34, 21),
    ]:
        sheet(
            [
                (x, z),
                (x + length, z),
                (x + length - 6, z - h * 0.48),
                (x + length, z - h),
                (x + length * 0.36, z - h + 2),
                (x, z - h - 1),
            ],
            t=0.026,
        )
        for side in (-1, 1):
            for i in (-1, 1):
                a = z - h * 0.48
                tube(
                    b,
                    [
                        (-(x + 6) / 250, 0.016 * side, (a - 6 * i) / 200),
                        (-(x + 18) / 250, 0.016 * side, (a + 6 * i) / 200),
                    ],
                    0.004,
                    "Bronze",
                    4,
                )
    lathe(
        b,
        [
            (0, 0.068),
            (0.08, 0.071),
            (0.107, 0.044),
            (1.19, 0.04),
            (1.219, 0.045),
            (1.26, 0.034),
        ],
        "Gilt",
        12,
    )
    for z in (0.093, 0.33, 0.72, 1.065, 1.194):
        lathe(b, [(z - 0.009, 0.048), (z + 0.009, 0.048)], "Gilt", 12)
    xmin, _, zmin = map(min, zip(*b.verts))
    xmax, _, zmax = map(max, zip(*b.verts))
    b.verts = [
        (x * VANE_WIDTH / (xmax - xmin), y, (z - zmin) * VANE_HEIGHT / (zmax - zmin))
        for x, y, z in b.verts
    ]
    return b


def rear_relief():
    """Courtyard attic panel, loose reading of the surviving photographic view."""
    b = Batch()
    w = local(b)
    m = "Carving"
    w.block(-11.09, 11.09, -0.028, 0.018, -1.115, 1.115, "Ochre")
    for s in (-1, 1):
        for trim, y in ((1.142, 0.092), (1.208, 0.133)):
            w.block(
                -11.16, 11.16, -0.008, y, s * trim - 0.033, s * trim + 0.033, "Lime"
            )
        w.block(
            11.13 * s - 0.043, 11.13 * s + 0.043, -0.021, 0.096, -1.174, 1.174, "Lime"
        )

    # Pointed blades with a pronounced midrib, spreading from a curved stem.
    def leaf(x, z, a, length, r, depth):
        rows = []
        for t, h in [(0, 0.132), (0.18, 0.664), (0.5, 1), (0.81, 0.645), (1, 0.042)]:
            dx = length * t
            dz = 0.22 * r * sin(1.7 * pi * t)
            rows.append(
                [
                    (
                        x + dx * cos(a) - (dz + u * r * h) * sin(a),
                        depth + f * r * h,
                        z + dx * sin(a) + (dz + u * r * h) * cos(a),
                    )
                    for u, f in (
                        (-1, -0.28),
                        (-0.49, 0.34),
                        (0, 0.66),
                        (0.39, 0.2),
                        (1, -0.27),
                        (0, -0.55),
                    )
                ]
            )
        loft(b, rows, m)

    # Central medallion and the highlighted forked strokes inside it.
    tube(b, [(0, 0.062, 0.007), (0, 0.174, 0.007)], 0.781, m, 30)
    for r in (0.702, 0.817):
        surround(b, 0, 0, r, r + 0.044, 0.062, 0.201, m, 36, True)
    for s in (-1, 1):
        for j in range(13):
            a = pi * 0.07 + j * 0.226
            x, z = s * 0.907 * sin(a), -0.92 * cos(a)
            leaf(x, z, a if s == 1 else pi - a, 0.268, 0.086, 0.129)
        d = 0.237 + s * 0.023
        tube(b, [(s * 0.325, d, -0.432), (-s * 0.325, d, 0.42)], 0.046, m, 7)
        surround(b, s * 0.35, -0.428, 0.077, 0.124, d - 0.038, d + 0.037, m, 16, True)
        tube(b, [(s * 0.196, d, -0.478), (s * 0.51, d, -0.22)], 0.031, m)
        tube(
            b,
            [
                (-s * 0.6, d, 0.149),
                (-s * 0.533, d, 0.284),
                (-s * 0.367, d, 0.423),
                (-s * 0.16, d, 0.467),
                (-s * 0.041, d, 0.436),
            ],
            0.042,
            m,
            7,
        )

    # One half of the spreading trophy fan; varying depth prevents intersecting
    # flags and ropes from becoming coincident planes when the light grazes them.
    side = Batch()

    def band(path, r, d):
        tube(side, [(x, d, z) for x, z in path], r, m, 6)

    def drape(left, right, bottom, top, d, phase):
        rows = []
        for j in range(5):
            v = j / 4
            row = []
            for i in range(30):
                u = i / 29
                x = left + (right - left) * u + 0.215 * (v - 0.5) * cos(phase + u * 5)
                z = bottom + (top - bottom) * v + 0.166 * sin(u * 2 * pi + phase)
                t = 5 * pi * u + 0.34 * v + phase
                row.append(
                    (x, d + 0.071 * sin(t) + 0.034 * sin(2 * t), z - 0.17 * sin(u * pi))
                )
            rows.append(row)
        loft(side, rows[::-1], m, False, False)
        for j in (0, -1):
            tube(side, rows[j], 0.029, m)

    for i, (left, r, d) in enumerate(
        ((0.77, 3.83, 0.127), (3.81, 6.39, 0.146), (6.33, 8.56, 0.134))
    ):
        drape(left, r, -0.18, 0.935, d, i + 0.1)
        for j in range(3):
            p = (left - 0.23, -0.807 + 0.113 * j)
            q = (r - 0.22 * j, 0.473 + 0.236 * j)
            band([p, q], 0.046 - j * 0.007, 0.174 + 0.012 * j)
            plate(
                side,
                [
                    (q[0] - 0.173, q[1] + 0.025),
                    (q[0] + 0.15, q[1] + 0.103),
                    (q[0] - 0.052, q[1] - 0.12),
                ],
                0.193 + 0.013 * j,
                0.061,
                m,
            )
        # Gathered loops along the flagstaffs and trailing ends.
        for j in range(2):
            band(
                [
                    (
                        left + (r - left) * u / 18,
                        0.69
                        - 0.16 * j
                        - 0.37 * sin(pi * u / 18)
                        + 0.069 * sin(0.57 * u + i),
                    )
                    for u in range(19)
                ],
                0.024,
                0.263 + j * 0.041,
            )
        for j in range(5):
            x = left + 0.275 + j * 0.097
            band(
                [(x, 0.713), (x + 0.092, 0.52), (x + 0.073, 0.281), (x - 0.087, 0.094)],
                0.028,
                0.226 + 0.012 * j,
            )
    # Turned cannon barrels with bands, mouth and cascabel, laid on the diagonal.
    for j, (x, z, a, L) in enumerate(
        (
            (1.46, -0.543, 0.422, 2.4),
            (4.1, -0.84, 0.388, 2.45),
            (6.64, -0.42, -0.124, 2.9),
        )
    ):
        unit = Batch()
        lathe(
            unit,
            [
                (0, 0.069),
                (0.101, 0.123),
                (0.148, 0.105),
                (0.171, 0.158),
                (0.213, 0.193),
                (0.278, 0.193),
                (0.302, 0.163),
                (0.579, 0.155),
                (0.594, 0.185),
                (0.65, 0.185),
                (0.677, 0.156),
                (L - 0.36, 0.112),
                (L - 0.309, 0.139),
                (L - 0.204, 0.133),
                (L - 0.174, 0.116),
                (L - 0.085, 0.156),
                (L, 0.153),
                (L, 0.081),
                (L - 0.135, 0.084),
            ],
            m,
            12,
        )
        side.add(
            [
                (x - y * sin(a) + t * cos(a), 0.218 + u, z + y * cos(a) + t * sin(a))
                for u, y, t in unit.verts
            ],
            unit.faces,
            m,
        )
        for k in range(6):
            r = 0.108 - k * 0.002
            cx = x - 0.54 + 0.228 * (k % 3) + 0.117 * (k // 3)
            zc = -0.914 + 0.189 * (k // 3)
            lathe(
                side,
                [(zc + r * sin(i * pi / 8), r * cos(i * pi / 8)) for i in range(-3, 4)],
                m,
                8,
                cx,
                0.164,
            )
    # Draped ends, carved scrolls and sprays of laurel.
    for cx, cz, a in ((3.53, -0.216, 0.1), (5.834, 0.068, -0.2), (9.927, 0.239, 0.65)):
        pts = [
            (
                cx + 0.488 * (1 - 0.82 * t / 30) * cos(t * 0.304 + a),
                cz + 0.549 * (1 - 0.82 * t / 30) * sin(t * 0.304 + a),
            )
            for t in range(31)
        ]
        band(pts, 0.06, 0.285)
    for i in range(4):
        band(
            [
                (
                    8.05 + 0.128 * k,
                    0.783 - 0.298 * i - 0.031 * k + 0.23 * sin(k * 0.414 + i * 0.265),
                )
                for k in range(20)
            ],
            0.045,
            0.149 + 0.037 * i,
        )
    for s in (-1, 1):
        b.add(
            [(s * x, y, z) for x, y, z in side.verts], [f[::s] for f in side.faces], m
        )
        for number in range(4):
            x0 = (0.874, 3.06, 5.79, 8.99)[number]
            L = (1.72, 1.99, 2.49, 1.85)[number]
            stem = []
            for j in range(12):
                u = j / 11
                x, z = (
                    x0 + L * u,
                    -0.67 + 0.267 * sin(u * pi * 1.12 + number) + 0.349 * u,
                )
                stem.append((s * x, 0.204, z))
                angle = 0.13 + 0.87 * cos(u * pi * 1.12 + number) + (-1) ** j * 0.625
                leaf(
                    s * x,
                    z,
                    angle if s == 1 else pi - angle,
                    0.367,
                    0.117,
                    0.215 + 0.014 * (j % 3),
                )
            tube(b, stem, 0.047, m)
        for j in range(9):
            a = -0.375 + j * 0.288
            leaf(
                s * (9.955 + 0.32 * cos(a)),
                0.067 + 0.42 * sin(a),
                a if s == 1 else pi - a,
                0.545,
                0.114,
                0.214,
            )
    return b


def build():
    """Return local mesh batches and instances. The exterior has no roof access."""
    models = {}
    poses = {}

    def add(key, mesh, placements=((0, 0, 0, 0),)):
        models["Lantern" + key] = mesh
        poses["Lantern" + key] = list(placements)

    add("Podium", podium())
    add(
        "Ionic",
        column(),
        [(x, y, DECK, i // 7 * 90) for i, (x, y, _, _) in enumerate(statue_poses())],
    )
    add(
        "Rail",
        balustrade(),
        [p for j in range(7) for p in around(4, (3 - j) * PITCH, AXIS, DECK)],
    )
    add("Drum", drum_side(), around(4))
    add("Vault", gilded_vault())
    add("Clock", clock(), around(4, 0, 4.755, DIAL))
    add("Window", window(), around(8))
    add("Spire", spire())
    add("Ship", ship(), [(0, 0, TIP - VANE_HEIGHT, 0)])
    add("RearRelief", rear_relief(), [(0, -11.89, 18.16, 180)])
    return models, poses
