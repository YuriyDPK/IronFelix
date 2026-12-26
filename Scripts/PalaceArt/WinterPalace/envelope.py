"""Winter Palace perimeter and courts in the project's survey frame, in metres.

The entry point has no bpy dependency. The caller owns the central portico,
the three vaults, all world transforms, the roof and the asset registry.
See Docs/Historical/WinterEnvelope.md for sources and levels of uncertainty.
"""

from math import cos, sin, pi, sqrt, hypot
from modules import Batch, Wall, PLASTER, GLASS, SLATE, STONE
from palace_data import survey

# Side counts include only the principal elevations, not their returns.
# Keys are first vertices in the PWinter survey (normally one edge per entry).
SOUTH = {32: 4, 34: 4, 35: 1, 40: 4, 42: 4, 44: 17, 49: 4, 51: 4, 52: 1, 57: 4, 59: 5}
NEVA = {3: 9, 5: 7, 7: 5, 9: 7, 11: 9}
GARDEN = {12: 7, 14: 3, 16: 4, 18: 5, 19: 1, 25: 5, 27: 4, 29: 3, 31: 7}
EAST = {62: 7, 67: 2, 69: 5, 71: 5, 75: 5, 77: 2, 79: 7}
# The two lanterns and the stair to the garden stand outside the wall.
JOIN = {19: 25, 35: 40, 44: 48, 52: 57, 62: 66, 71: 74, 79: 0}
# North return at the corner of the Small Hermitage belongs to the east wing.
ENDS = {
    0: 0,
    1: 1,
    2: 2,
    4: 1,
    6: 1,
    8: 1,
    10: 1,
    13: 5,
    15: 0,
    17: 0,
    26: 0,
    28: 0,
    30: 5,
    33: 1,
    41: 1,
    43: 2,
    48: 2,
    50: 1,
    58: 1,
    60: 1,
    61: 1,
    66: 1,
    68: 9,
    70: 10,
    74: 10,
    76: 9,
    78: 1,
}
OUTER = {**SOUTH, **NEVA, **GARDEN, **EAST, **ENDS}
GREAT = {
    0: 15,
    4: 6,
    5: 3,
    6: 17,
    7: 3,
    8: 3,
    9: 5,
    10: 3,
    12: 5,
    13: 3,
    15: 5,
    16: 3,
    17: 3,
    18: 3,
    19: 2,
    20: 11,
    21: 2,
    22: 3,
    23: 3,
    24: 6,
}
# Centre spans of pediments in bay intervals. Single or packed orders at uprights.
GATE = 8.8608
TOP = 21.25
STRINGS = [
    (1.52, 0.144, 0.177),
    (1.742, 0.078, 0.101),
    (GATE - 0.42, 0.15, 0.22),
    (GATE - 0.21, 0.19, 0.36),
    (GATE - 0.02, 0.11, 0.44),
    (19.87, 0.11, 0.195),
    (20.125, 0.13, 0.278),
    (20.632, 0.13, 0.355),
    (20.81, 0.238, 0.468),
    (21.064, 0.133, 0.583),
]
SASH = {
    # half-width, sill, height to spring, rise
    "Sock": (0.83, 0.094, 0, 0.69),
    "Street": (0.85, 2.77, 3.55, 0.88),
    "Rect": (0.87, 9.984, 3.99, 0),
    "Segmental": (0.87, 9.984, 3.99, 0),
    "Piano": (0.927, 9.984, 3.36, 0.91),
    "Attic": (0.855, 15.8496, 1.475, 0.72),
}


def sub(w, x0, x1, y=0):
    return Wall(w.b, w.at(x0, y, 0)[:2], w.at(x1, y, 0)[:2])


def band(w, path, depth, thick, width, mat=STONE):
    """Sweep the visible edge of a moulding. Its back is buried in the masonry."""
    for (x, z), (q, k) in zip(path, path[1:]):
        w.plane(
            [
                (x, depth, z),
                (x, depth, z + thick),
                (q, depth, k + thick),
                (q, depth, k),
            ],
            mat,
        )
        w.plane(
            [
                (x, depth - width, z),
                (x, depth, z),
                (q, depth, k),
                (q, depth - width, k),
            ],
            mat,
        )
        w.plane(
            [
                (x, depth, z + thick),
                (x, depth - width, z + thick),
                (q, depth - width, k + thick),
                (q, depth, k + thick),
            ],
            mat,
        )


def spring(x, z, r, rise, n=14):
    if not rise:
        return [(x - r, z), (x + r, z)]
    return [(x - r * cos(i * pi / n), z + rise * sin(i * pi / n)) for i in range(n + 1)]


def light(w, x, left, r, bottom, top, rad, z, h, rise, kind=GLASS, depth=-0.27):
    """One solid spandrel with a recessed intrados. None leaves the tunnel open."""
    a, c = x - rad, x + rad
    assert a >= left - 1e-5 and c <= r + 1e-5 and z >= bottom and z + h + rise < top, (
        left,
        r,
        x,
        z,
        h,
    )
    w.panel(left, a, bottom, top)
    w.panel(c, r, bottom, top)
    w.panel(a, c, bottom, z)
    arch = spring(x, z + h, rad, rise, 22 if kind is None else 12)
    for (p, u), (q, v) in zip(arch, arch[1:]):
        w.plane([(p, 0, u), (p, 0, top), (q, 0, top), (q, 0, v)])
        if depth:
            w.plane([(p, 0, u), (q, 0, v), (q, depth, v), (p, depth, u)], STONE)
        if kind is not None:
            pts = [(p, depth, z)]
            if u > z + 1e-5:
                pts.append((p, depth, u))
            if v > z + 1e-5:
                pts.append((q, depth, v))
            pts.append((q, depth, z))
            w.plane(pts, kind)
    if h and depth:
        for xx, s in ((a, 1), (c, -1)):
            w.plane(
                [(xx, 0, z), (xx, 0, z + h), (xx, depth, z + h), (xx, depth, z)][::s],
                STONE,
            )
    if kind is not None:
        w.block(a, c, depth, 0.075, z - 0.062, z + 0.002)
    w.b.apertures += 1


def sash(put, w, left, r, key, bottom, top):
    rad, z, h, rise = SASH[key]
    x = (left + r) / 2
    sx = min(1, (r - left - 0.09) / 2.93)
    light(w, x, left, r, bottom, top, rad * sx, z, h, rise)
    put(key, w, x, 0, z, scale=(sx, 1, 1))


def leaf_door(w, left, r):
    x = (left + r) / 2
    a = min(1.48, (r - left) * 0.33)
    light(w, x, left, r, -0.15, GATE, a, -0.08, 4.647, 1.22, SLATE, -0.354)
    for s in (-1, 1):
        p = x + s * a
        w.block(p - 0.118, p + 0.118, -0.036, 0.218, 0, 4.68)
        for t in (0, 1.13, 4.394):
            w.block(p - 0.17, p + 0.17, -0.047, 0.298, t, t + 0.154)
    w.block(x - a, x + a, -0.31, -0.23, 4.236, 4.48, STONE)
    w.block(x - 0.042, x + 0.042, -0.314, -0.21, 0.06, 4.43)
    for k in (-1.5, -0.5, 0.5, 1.5):
        cx = x + k * a / 2
        for z, h in ((0.35, 0.97), (1.63, 2.34)):
            for s in (-1, 1):
                u = cx + s * 0.186 * a
                w.block(u - 0.034, u + 0.034, -0.354, -0.27, z, z + h)
            for u in (z, z + h):
                w.block(cx - a * 0.22, cx + a * 0.22, -0.354, -0.27, u, u + 0.055)
    band(w, spring(x, 4.568, a, 1.22), 0.241, 0.22, 0.266)


def canopy(base, put, depth, lantern=False):
    """Cochere with four footings and a groined vault. The south pair carry glazed rooms."""
    span = base.length
    faces = [
        sub(base, 0, span, depth),
        Wall(base.b, base.at(0, 0, 0)[:2], base.at(0, depth, 0)[:2]),
        Wall(base.b, base.at(span, depth, 0)[:2], base.at(span, 0, 0)[:2]),
    ]
    for x in (0.608, span - 0.608):
        for y in (0.60, depth - 0.60):
            base.block(
                x - 0.59, x + 0.59, y - 0.59, y + 0.59, -0.18, 5.75, PLASTER, True
            )
            for z, h, size in (
                (0, 0.248, 0.747),
                (0.26, 0.17, 0.671),
                (4.89, 0.12, 0.645),
                (5.16, 0.22, 0.755),
            ):
                base.block(x - size, x + size, y - size, y + size, z, z + h)
    for w in faces:
        L = w.length
        x = L * 0.5
        arch = spring(x, 5.36, x - 1.19, 1.97, 22)
        for (u, z), (p, t) in zip(arch, arch[1:]):
            w.plane([(u, 0, z), (u, 0, GATE), (p, 0, GATE), (p, 0, t)])
            w.plane([(u, 0, z), (p, 0, t), (p, -1.19, t), (u, -1.19, z)], STONE)
            w.plane([(u, -1.19, z), (p, -1.19, t), (p, -1.19, GATE), (u, -1.19, GATE)])
        for a, b in [(0, 1.19), (L - 1.19, L)]:
            w.panel(a, b, 5.36, GATE)
            w.plane(
                [(a, -1.19, 5.36), (b, -1.19, 5.36), (b, -1.19, GATE), (a, -1.19, GATE)]
            )
        for y, t, off in ((0.115, 0.21, -0.06), (0.234, 0.119, 0.146)):
            band(w, [(a, b + off) for a, b in arch], y, t, y + 0.04)
        for z, t, d in STRINGS[2:5]:
            w.block(-0.125, L + 0.125, -0.16, d, z, z + t)
        put("HeadB", w, x, 0.193, 7.372, scale=0.862)
        if lantern:
            # Three exposed sides of the pre-1927 glazed cabinet.
            w.block(0, L, -0.29, 0.032, GATE, 9.628)
            for i in range(3):
                left, r = L * i / 3, L * (i + 1) / 3
                p = (left + r) / 2
                a = (r - left) * 0.411
                light(w, p, left, r, 9.628, 14.46, a, 9.75, 3.66, 0.47)
                w.block(p - 0.039, p + 0.039, -0.264, -0.173, 9.75, 13.858)
                for z in (10.91, 12.12, 13.378):
                    w.block(p - a, p + a, -0.257, -0.16, z, z + 0.05)
                band(w, spring(p, 13.41, a, 0.47, 10), 0.099, 0.089, 0.133)
            for xx in (0, L / 3, 2 * L / 3, L):
                w.block(xx - 0.086, xx + 0.086, -0.072, 0.2, GATE, 14.475)
            for z, h, d in (
                (9.58, 0.116, 0.14),
                (14.16, 0.103, 0.155),
                (14.37, 0.169, 0.273),
            ):
                w.block(-0.167, L + 0.167, -0.27, d, z, z + h)
        else:
            count = round(L / 0.923)
            for j in range(count):
                put(
                    "Railing",
                    w,
                    (j + 0.5) * L / count,
                    0.042,
                    GATE + 0.09,
                    scale=(L / count / 0.923, 1, 1),
                )

    # Intersection of the two elliptic cylinders. A diagonal per quadrant keeps the groins sharp.
    def vault(i, j):
        a, b = i / 7, j / 7
        return (
            span / 2 + (span / 2 - 1.19) * a,
            depth / 2 + (depth / 2 - 1.19) * b,
            5.36 + 1.97 * sqrt(max(0, 1 - min(a * a, b * b))),
        )

    for i in range(-7, 7):
        for j in range(-7, 7):
            q = [vault(i, j), vault(i, j + 1), vault(i + 1, j + 1), vault(i + 1, j)]
            if (i + 0.5) * (j + 0.5) < 0:
                q = q[1:] + q[:1]
            base.plane(q[:3], STONE)
            base.plane([q[2], q[3], q[0]], STONE)
    base.block(0, span, 0, depth, 8.48, GATE + 0.09, STONE, True)
    if lantern:
        base.block(-0.12, span + 0.12, -0.05, depth + 0.154, 14.44, 14.59, SLATE)
        for w in faces:
            L = w.length
            w.plane(
                [
                    (-0.156, 0.156, 14.585),
                    (1.28, -1.28, 15.18),
                    (L - 1.28, -1.28, 15.18),
                    (L + 0.156, 0.156, 14.585),
                ],
                SLATE,
            )
        base.block(1.15, span - 1.15, 0, depth - 1.256, 15.133, 15.195, SLATE)


def order(put, w, p, throat=1):
    """Two composite orders, lower then giant. Capital returns project through the wall."""
    for key, z, y in (("Lower", 0.076, 0.48), ("Giant", 9.38, 0.375)):
        put(key, w, p, y, z, scale=(throat, 1, 1))
        put(
            "Composite",
            w,
            p,
            y,
            z + (7.54 if key == "Lower" else 9.87),
            scale=(throat, 1, 1),
        )
    w.block(p - 0.595 * throat, p + 0.595 * throat, -0.151, 1.016, -0.075, 0.165)
    w.block(
        p - 0.53 * throat,
        p + 0.53 * throat,
        -0.093,
        0.924,
        -0.078,
        8.52,
        STONE,
        True,
        False,
    )
    w.block(p - 0.568, p + 0.568, -0.129, 0.945, 8.314, 9.419, PLASTER)
    for z, b, t in (
        (8.45, 1.135, 0.121),
        (8.693, 1.198, 0.25),
        (9.238, 1.047, 0.138),
        (20.185, 1.072, 0.549),
        (20.661, 1.17, 0.109),
        (20.805, 1.272, 0.312),
    ):
        w.block(p - 0.53 * b, p + 0.53 * b, -0.108, b, z, z + t)


def crest(w, put, left, r, typ):
    mid = (left + r) / 2
    half = (r - left) / 2
    z = 21.136
    rise = min(2.07, max(1.364, half * 0.468))
    path = (
        [(left, z), (mid, z + rise), (r, z)]
        if typ == "triangle"
        else [
            (left + 2 * half * j / 20, z + rise * (1 - (j / 10 - 1) ** 2))
            for j in range(21)
        ]
    )
    for (x, a), (y, b) in zip(path, path[1:]):
        w.plane([(x, 0.695, 20.981), (x, 0.695, a), (y, 0.695, b), (y, 0.695, 20.981)])
        w.plane([(x, -0.55, 20.981), (y, -0.55, 20.981), (y, -0.55, b), (x, -0.55, a)])
    band(w, path, 1.058, 0.175, 1.64)
    band(w, [(a, b - 0.215) for a, b in path], 0.813, 0.095, 0.206)
    band(w, [(a, b + 0.171) for a, b in path], 1.107, 0.099, 1.694)
    put(
        "HeadC" if typ == "triangle" else "HeadA",
        w,
        mid,
        0.711,
        z + 0.063,
        scale=min(1.474, rise * 0.659),
    )


# Distances in bay widths from the first corner. The two pairs of vases and
# the flanking trophies at the gate follow the courtyard view from the Neva.
# The remaining sequence is an interpretation, not a numbered 1917 inventory.
COURT_CROWNS = {
    0: ((0.35, 2, 4, 5.4, 9.6, 11, 13, 14.65), "AVVTTVVB"),
    4: ((1, 3, 5.5), "VVC"),
    6: ((0.4, 2, 4, 6, 8, 9, 11, 13, 15, 16.6), "AVBVTCVAVB"),
    8: ((0.35, 2.65), "CV"),
    9: ((0.5, 2.5, 4.5), "VAV"),
    10: ((1.5,), "V"),
    12: ((0.5, 4.5), "CB"),
    13: ((1.5,), "V"),
    15: ((0.5, 2.5, 4.5), "VBV"),
    16: ((0.35, 2.65), "VA"),
    17: ((1.5,), "V"),
    18: ((0.5, 2.5), "CV"),
    19: ((1,), "V"),
    20: ((0.4, 2, 3.65, 7.35, 9, 10.6), "AVTTVC"),
    21: ((1,), "V"),
    22: ((0.5, 2.5), "VB"),
    23: ((1.5,), "V"),
    24: ((0.5, 3, 5), "AVV"),
}
RETURNS = {
    13: ((0.5, 1.5, 2.5, 3.5, 4.5), "AVBCV"),
    30: ((0.5, 1.5, 2.5, 3.5, 4.5), "VCBVA"),
    43: ((0.5, 1.5), "AV"),
    48: ((0.5, 1.5), "VB"),
}
FINIALS = dict(A="StatueA", B="StatueB", C="StatueC", V="CrestVase", T="Armature")


def crown(w, put, n, centrepiece, pedestal, quieter=False, custom=None):
    """Parapet in the gaps, sculpted silhouettes on masonry pedestals, clear of gables."""
    step = w.length / n
    # Carry projecting corner details across seams without stacking two end posts.
    centers = [(j + 0.5) * step for j in range(n)]
    if not centrepiece:
        roof_segments = [(0, w.length)]
    else:
        left, r, typ = centrepiece
        crest(w, put, left, r, typ)
        roof_segments = [(0, left), (r, w.length)]
    for left, r in roof_segments:
        if r - left < 0.15:
            continue
        count = max(1, round((r - left) / 3.12))
        for j in range(count):
            put(
                "Rail",
                w,
                left + (j + 0.5) * (r - left) / count,
                0.128,
                21.127,
                scale=((r - left) / (count * 3), 1, 1),
            )
    if custom:
        anchors, pattern = custom
        assert len(anchors) == len(pattern) and 0 < min(anchors) <= max(anchors) < n
        centers = [p * step for p in anchors]
    elif quieter:
        return
    for j, p in enumerate(centers):
        if centrepiece and centrepiece[0] - 0.67 < p < centrepiece[1] + 0.67:
            continue
        w.block(p - 0.488, p + 0.488, -0.28, 0.565, 21.118, 22.422)
        w.block(p - 0.587, p + 0.587, -0.394, 0.672, 22.34, 22.527)
        if custom:
            put(FINIALS[pattern[j]], w, p, 0.121, 22.527)
        elif pedestal:
            if j % 3 == 0:
                name = ("StatueA", "StatueB", "StatueC")[(j // 3 + pedestal) % 3]
            elif n >= 7 and j == n - 2:
                name = "Armature"
            else:
                name = "CrestVase"
            put(name, w, p, 0.121, 22.527)


def balcony(w, put, x, left, z):
    """Corner balcony curving around the north-west wing. Local side points away from corner."""
    radius = 2.24
    length = 4.88
    # Normal along the return wall points toward negative X at the left endpoint.
    side = -1 if left else 1

    def point(t):
        return (x + side * radius * sin(t), radius * cos(t))

    points = (
        [(x - side * length, radius)]
        + [point(i * pi / 20) for i in range(11)]
        + [(x + side * radius, -length)]
    )
    for (a, b), (c, d) in zip(points, points[1:]):
        panel = Wall(w.b, w.at(a, b, 0)[:2], w.at(c, d, 0)[:2])
        if side < 0:
            panel = sub(panel, panel.length, 0)
        count = max(1, round(panel.length / 0.92))
        for j in range(count):
            put(
                "Railing",
                panel,
                (j + 0.5) * panel.length / count,
                0,
                z,
                scale=(panel.length / (count * 0.923), 1, 1),
            )
        panel.block(-0.018, panel.length + 0.018, -0.109, 0.168, z - 0.154, z, SLATE)
        # Roof of the balcony, with a continuous scalloped lower edge.
        top = z + (2.32 if z > 14 else 3.852)
        for k in range(count):
            u, v = k * panel.length / count, (k + 1) * panel.length / count
            panel.block(u - 0.027, u + 0.027, -0.03, 0.026, z, top, SLATE)
            for i in range(6):
                a0 = u + (v - u) * i / 6
                a1 = u + (v - u) * (i + 1) / 6
                panel.plane(
                    [
                        (a0, 0.054, top - 0.119 - 0.2 * sin(i * pi / 6)),
                        (a0, 0.054, top),
                        (a1, 0.054, top),
                        (a1, 0.054, top - 0.119 - 0.2 * sin((i + 1) * pi / 6)),
                    ],
                    SLATE,
                )
        for roof, zz in ((False, z - 0.012), (True, top - 0.008)):
            # Use two triangles where the underside is seen. No material is two-sided.
            face = [(x, 0, zz + (0.377 if roof else 0)), (a, b, zz), (c, d, zz)]
            w.plane(face, SLATE)
            w.plane([(u, v, z0 - 0.048) for u, v, z0 in reversed(face)], SLATE)
    # Complete the rectangular tails that fan triangulation alone leaves unfilled.
    for a, b, c, d in (
        (x, x - side * length, radius, 0),
        (x, x + side * radius, 0, -length),
    ):
        for t, e in ((z - 0.012, 0), (top - 0.008, 0.377)):
            # Rear halves meet the two end walls and share the fan centre.
            face = (
                [(a, c, t + e), (b, d, t), (a, d, t)]
                if d != 0
                else [(a, d, t + e), (b, c, t), (b, d, t)]
            )
            w.plane(face, SLATE)
            w.plane([(u, v, k - 0.048) for u, v, k in reversed(face)], SLATE)


def passage(b, r, small, a, c, i, j):
    """One raised gallery between coincident opening axes. No posts in the alley."""
    # The four OSM endpoints are not exactly parallel. Each wall is placed on its own chord.
    A, B, C, D = r[a], r[c], small[j], small[i]
    if hypot(B[0] - D[0], B[1] - D[1]) < hypot(B[0] - C[0], B[1] - C[1]):
        C, D = D, C
    for p, q in ((C, B), (A, D)):
        wall = Wall(b, p, q)
        n = 3 if wall.length >= 6 else 2
        t = wall.length / n
        for k in range(n):
            x = (k + 0.5) * t
            wall.panel(k * t, x - t * 0.344, 8.46, 14.48)
            wall.panel(x + t * 0.344, (k + 1) * t, 8.46, 14.48)
            wall.panel(x - t * 0.344, x + t * 0.344, 8.46, 9.612)
            wall.opening(x, t * 0.688, 9.612, 13.61, 14.48, 0.57, divs=3)
        for z, h, d in (
            (8.426, 0.292, 0.222),
            (9.245, 0.121, 0.156),
            (14.024, 0.133, 0.16),
            (14.323, 0.21, 0.327),
        ):
            wall.block(0, wall.length, -0.31, d, z, z + h)
    # Correct orienting for near and far edge from signed XY area.
    pts = [A, B, C, D]
    if sum(x * v - u * y for (x, y), (u, v) in zip(pts, pts[1:] + pts[:1])) < 0:
        pts.reverse()
    b.face([(*p, 14.482) for p in pts], SLATE)
    b.face([(*p, 8.464) for p in reversed(pts)], STONE)
    b.hulls.append([(*p, z) for z in (8.46, 14.484) for p in pts])


def facade(
    w,
    put,
    count,
    *,
    door=(),
    axes=(),
    form=None,
    roof=0,
    flank=False,
    court=False,
    tunnel=False,
    gallery=None,
    phase=0,
):
    """Build the architectural run, a strip per axis, without back planes in the vaults."""
    n = count
    L = w.length
    if n == 0:
        w.panel(0, L, -0.18, TOP)
    else:
        step = L / n
        assert step > 2.42, (phase, L, n)
        string_start = 0
        for i in range(n):
            left, r = step * i, step * (i + 1)
            x = (left + r) / 2
            arch = tunnel and i in (6, 7, 8)
            if arch or i in door:
                for z, h, d in STRINGS[:2]:
                    w.block(string_start, left, -0.071, d, z, z + h)
                string_start = r
            if arch:
                # The exact cross section at the last ring of atelier.tunnel.
                light(
                    w,
                    x,
                    left,
                    r,
                    -0.12,
                    GATE,
                    0.415 * step,
                    -0.066,
                    2.956,
                    0.48 * 0.83 * step,
                    None,
                    0,
                )
                path = spring(x, 2.89, 0.415 * step, 0.48 * 0.83 * step, 22)
                band(w, path, 0.174, 0.194, 0.204)
                band(w, [(a, z + 0.184) for a, z in path], 0.111, 0.098, 0.138)
                # Return the trim behind the wall to bridge the slight difference
                # in bearing between the projected tunnel and court survey.
                for (u, z), (p, t) in zip(path, path[1:]):
                    w.plane(
                        [
                            (u, -0.064, z - 0.007),
                            (p, -0.064, t - 0.007),
                            (p, 0.014, t - 0.007),
                            (u, 0.014, z - 0.007),
                        ][::-1],
                        STONE,
                    )
                for s in (-1, 1):
                    q = x + s * 0.415 * step
                    w.block(q - 0.112, q + 0.112, -0.11, 0.178, -0.097, 2.99)
                    w.block(q - 0.196, q + 0.196, -0.083, 0.243, 2.796, 2.98)
                put(("HeadA", "HeadB", "HeadC")[i - 6], w, x, 0.127, 5.006)
            elif i in door:
                leaf_door(w, left, r)
            else:
                sash(put, w, left, r, "Sock", -0.15, 1.66)
                sash(put, w, left, r, "Street", 1.66, GATE)

            if gallery and gallery[0] - 0.271 < x < gallery[1] + 0.271:
                w.panel(left, r, GATE, 15.46)
            else:
                style = (
                    "Piano"
                    if i in door or arch or (form and abs(i + 0.5 - n * 0.5) < 1.76)
                    else ("Rect" if (phase + i) % 2 else "Segmental")
                )
                sash(put, w, left, r, style, GATE, 15.46)
            sash(put, w, left, r, "Attic", 15.46, TOP)
        for z, h, d in STRINGS[:2]:
            w.block(string_start, L, -0.071, d, z, z + h)
    # Continuous wall collision except the court. Apertures share the same collision as their walls.
    if tunnel:
        for left, r in [
            (0, step * 6.085),
            (step * 6.915, step * 7.085),
            (step * 7.915, step * 8.085),
            (step * 8.915, L),
        ]:
            w.block(left, r, -0.333, 0.111, -0.22, GATE, STONE, True, False)
        w.block(0, L, -0.321, 0.111, 4.84, TOP, STONE, True, False)
    else:
        w.block(0, L, -0.334, 0.111, -0.22, TOP, STONE, True, False)
    for z, h, d in STRINGS[2:]:
        w.block(-0.019, L + 0.019, -0.108, d, z, z + h)
    # Prevent any new order or post straddling a passage. Facades carry pairs of
    # engaged columns and slotted pilasters between them on the wider wall strips.
    positions = []
    if count:
        for index in axes:
            j = abs(index)
            p = max(0.653, min(L - 0.653, j * step))
            if index < 0:
                positions.extend((p - 0.51, p + 0.51))
            else:
                positions.append(p)
        for p in positions:
            assert 0.48 <= p <= L - 0.48, (phase, p, L)
            throat = 0.647 if tunnel and 6 * step <= p <= 9 * step else 1.0
            assert not (
                tunnel
                and any(
                    abs(p - t * step) < step * 0.415 + 0.595 * throat
                    for t in (6.5, 7.5, 8.5)
                )
            )
            order(put, w, p, throat)
        if L / n > 3.36:
            for j in range(1, n):
                p = j * step
                if any(abs(q - p) < 1.29 for q in positions):
                    continue
                if tunnel and 6 <= j <= 9:
                    continue
                for z, h in ((0.09, 8.256), (9.038, 10.655)):
                    w.block(p - 0.328, p + 0.328, -0.11, 0.138, z, z + h)
                    w.block(p - 0.429, p + 0.429, -0.093, 0.218, z, z + 0.312)
                    w.block(
                        p - 0.394,
                        p + 0.394,
                        -0.084,
                        0.173,
                        z + h - 0.386,
                        z + h - 0.158,
                    )
                    w.block(
                        p - 0.481,
                        p + 0.481,
                        -0.117,
                        0.264,
                        z + h - 0.154,
                        z + h + 0.023,
                    )
    custom = COURT_CROWNS.get(phase) if court else RETURNS.get(phase)
    if court and not form and not custom:
        w.block(0, L, -0.17, 0.237, 21.21, 21.59, SLATE)
        return
    gable = None
    if form:
        kind, place, width = form
        half = min(width * 0.5, L * 0.5 - 0.19)
        mid = max(half + 0.074, min(L - half - 0.074, place * L))
        gable = (mid - half, mid + half, kind)
    crown(w, put, max(1, count), gable, roof, quieter=court or flank, custom=custom)


def service(w):
    # The five service wells receive shadowed returns, lintels and masonry,
    # but no sculptural order or unattested public access.
    L = w.length
    n = max(1, round(L / 3.715))
    pitch = L / n
    w.block(0, L, -0.274, 0.082, -0.25, TOP, PLASTER, True, False)
    for i in range(n):
        x = (i + 0.5) * pitch
        for a, b, z, t, arch in [
            (-0.174, GATE, 2.27, 6.821, 0.71),
            (GATE, 15.46, 9.956, 13.89, 0),
            (15.46, TOP, 16.029, 18.431, 0.321),
        ]:
            size = min(1.71, pitch * 0.462)
            w.panel(i * pitch, x - size / 2, a, b)
            w.panel(x + size / 2, (i + 1) * pitch, a, b)
            w.panel(x - size / 2, x + size / 2, a, z)
            w.opening(x, size, z, t, b, arch)
    for z, h, d in (STRINGS[0], STRINGS[3], STRINGS[-1]):
        w.block(0, L, -0.089, d, z, z + h)


def ornament_plan(i, n):
    """Signed negative pier indices are paired. The two end uprights are inset."""
    if i in (3, 11):
        return [0, 1, 2, 3, -4, -5, 6, 7, 8, 9], ("triangle", 0.5, 10.91)
    if i in (5, 9):
        return [1, 2, 5, 6], None
    if i == 7:
        return [1, 2, 3, 4], ("triangle", 0.5, 12.41)
    if i in (12, 31):
        return [0, 2, 3, 4, 5, 7], ("arc", 0.5, 8.42)
    if i in (16, 27):
        return [0, 1, 3, 4], ("arc", 0.5, 7.91)
    if i in (62, 79):
        return [0, -3, -4, 7], ("arc", 0.5, 9.834)
    if i in (34, 51):
        return [0, 3, 4], None
    if i in (40, 57):
        return [0, 1, 4], None
    if i == 19:
        return [], ("triangle", 0.5, 8.17)
    if i in (35, 52):
        return [], ("arc", 0.5, 6.44)
    if i in (32, 59):
        return [0, n], None
    if i in (69, 75):
        return [1, n - 1], None
    if i in (13, 30):
        return [0, n], None
    return [], None


def build(rings, extent, put, transition):
    assert [len(ring) for ring in rings] == [81, 4, 4, 4, 4, 4, 25]
    assert tuple(sum(m.values()) for m in (SOUTH, NEVA, GARDEN)) == (52, 37, 39)
    b = Batch()
    r = rings[0]
    small = survey()["PSmall"][0]
    outer = Wall(b, r[44], r[48])
    court = Wall(b, rings[6][0], rings[6][4])
    for i, n in OUTER.items():
        w = Wall(b, r[i], r[JOIN.get(i, i + 1)])
        if i == 44:
            # Frame the pilot opening with its four remaining axes on either side.
            x = outer.length / 2
            assert 17 < extent < 18.4
            w.block(x - extent, x + extent, -0.27, 0.05, 8.75, 22, PLASTER, True, False)
            for sign in (-1, 1):
                left, h = sorted([x + sign * extent, x + sign * x])
                face = sub(w, left, h)
                stack = [0, 1, 2, 3] if sign == -1 else [1, 2, 3, 4]
                facade(
                    face,
                    put,
                    4,
                    axes=stack,
                    roof=3,
                    form=("arc", 0.36 if sign == -1 else 0.64, 8.587),
                    phase=int(sign > 0),
                )
            continue
        entrance = {19: (0,), 35: (0,), 52: (0,), 7: (2,), 11: (1, 6)}.get(i, ())
        axes, form = ornament_plan(i, n)
        gallery = None
        if i in (62, 71, 79):
            a, c, p, q = {62: (64, 65, 10, 9), 71: (72, 73, 8, 7), 79: (80, 0, 4, 3)}[i]
            gallery = tuple(hypot(r[v][0] - w.x, r[v][1] - w.y) for v in (a, c))
            passage(b, r, small, a, c, p, q)
        inside = i in (68, 69, 70, 74, 75, 76)
        if inside:
            # Recessed east courtyards are visible from the service road.
            facade(w, put, n, axes=axes, court=True, phase=i)
        else:
            facade(
                w,
                put,
                n,
                door=entrance,
                axes=axes,
                form=form,
                roof=1 + i % 3,
                flank=i in ENDS or i in (67, 71, 77),
                gallery=gallery,
                phase=i,
            )
        if i in (19, 35, 52):
            canopy(w, put, {19: 6.62, 35: 6.701, 52: 6.547}[i], i != 19)
        if i == 7:
            canopy(sub(w, w.length * 0.5 - 4.056, w.length * 0.5 + 4.056), put, 4.429)
        if i == 12:
            balcony(w, put, 0, True, 15.744)
            balcony(w, put, w.length, False, 9.633)
    for ring in rings[1:6]:
        for i, p in enumerate(ring):
            service(Wall(b, p, ring[(i + 1) % len(ring)]))
    garden = rings[-1]
    for i, n in GREAT.items():
        j = {0: 4, 10: 12, 13: 15, 24: 0}.get(i, i + 1)
        w = Wall(b, garden[i], garden[j])
        axes = {
            0: [4, 5, 6, 7, 8, 9, 10, 11],
            12: [1, 2, 3, 4],
            20: [2, 3, 4, 5, 6, 7, 8, 9],
        }.get(i, [0, n] if i in (4, 6, 8, 16, 18, 22, 24) else [])
        form = {
            0: ("triangle", 0.5, 15.6),
            12: ("triangle", 0.5, 10.06),
            20: ("arc", 0.5, 10.42),
        }.get(i)
        facade(
            w,
            put,
            n,
            door=(2,) if i == 12 else (),
            axes=axes,
            form=form,
            court=True,
            tunnel=i == 0,
            phase=i,
        )
    transition(b, outer, court)
    return b
