"""Architectural kit for Nevsky 39. In an edge frame the outside is Blender -Y."""

from stone import *
import stone
from layout import survey

SN = "Snow"


@contextmanager
def group(name, x, y, zone="Palace"):
    stone.active = zone
    begin(name)
    at(name, x, -y)
    stone.anchor = x, y
    try:
        with move(-x, y):
            yield
    finally:
        stone.anchor = 0, 0


def pos(x, y, z=0, a=0):
    return move(x, -y, z, a)


@contextmanager
def edge(p, q):
    with pos(*p, 0, atan2(p[1] - q[1], q[0] - p[0])):
        yield dist(p, q)


def gable(x, y, z, w, h, d=0.32, relief=False):
    for s in S:
        lo = verts([(x + s * w / 2, y - d, z), (x, y - d, z + h), (x, y, z)])
        face(lo if s > 0 else lo[::-1], B, [(0, 0), (0.5, 1), (0.5, 0)])
    # Reverse face, sloping cornice and fascia.
    face(
        verts([(x - w / 2, y, z), (x, y, z + h), (x + w / 2, y, z)]),
        M,
        [(0, 0), (0.5, 1), (1, 0)],
    )
    for s in S:
        a = (x + s * w / 2, y, z)
        b = (x, y, z + h)
        verts4 = [a, b, (x, y - d, z + h), (a[0], y - d, z)]
        face(verts(verts4 if s == 1 else verts4[::-1]), M)
        for k, r, t in [(0, 0.019, M), (0.052, 0.009, SN)]:
            rod(
                (x + s * 0.52 * w, y - d, z + k * h),
                (x, y - d, z + h * (1 + k)),
                min(0.19, w * r),
                t,
                8,
            )
    box(x, y - d * 0.5, z, w * 1.08, d * 1.46, min(0.29, w * 0.047), M)
    if relief:
        tooth(x, y - d, z - 0.18, w, int(w * 2.7), 0.16)
        with move(x, y - d - 0.08, z + h * 0.38):
            for i in range(-2, 3):
                rod(
                    (0, 0, 0),
                    (i * w * 0.088, -0.03, h * (0.3 - 0.1 * abs(i))),
                    0.11,
                    M,
                    7,
                    0.056,
                )
            spin(
                0,
                -0.043,
                [(-0.33, 0.16), (-0.21, 0.38), (0.26, 0.39), (0.35, 0.15)],
                M,
                10,
                ratio=0.4,
            )


def column(x, y, z, h, r, ionic=True):
    box(x, y, z + 0.14, 2.95 * r, 2.95 * r, 0.28, L)
    spin(
        x,
        y,
        [
            (z + t * h, r * k)
            for t, k in [
                (0.02, 1.33),
                (0.055, 1.33),
                (0.063, 1.08),
                (0.072, 1.2),
                (0.087, 1),
                (0.33, 0.99),
                (0.881, 0.835),
                (0.89, 0.99),
                (0.902, 0.99),
                (0.911, 0.86),
                (0.94, 1.12),
                (0.955, 1.15),
                (0.962, 1.26),
            ]
        ],
        M,
        16,
    )
    box(x, y, z + 0.98 * h, r * 2.9, r * 2.88, 0.044 * h, M, bevel=0.04)
    if ionic:
        for i in S:
            c = x + r * 0.97 * i
            rod(
                (c, y - r * 1.22, z + 0.942 * h),
                (c, y + r * 1.22, z + 0.942 * h),
                r * 0.366,
                M,
                12,
            )
            for s in S:
                rod(
                    (c, y + s * r * 1.16, z + 0.942 * h),
                    (c, y + s * r * 1.36, z + 0.942 * h),
                    r * 0.18,
                    L,
                    10,
                )
    if z < 1.6:
        hull(x, y, (z + h) / 2, 2.34 * r, 2.34 * r, z + h, 10)


def steps(x, w, n, rise, landing=1.1, tread=0.355):
    block(x, -landing * 0.5, 0, w, landing + 0.02, n * rise, L, True)
    for i in range(n):
        y = -landing - tread * (i + 0.5)
        block(x, y, 0, w, tread + 0.008, rise * (n - i), G)
        box(
            x,
            y - 0.025,
            rise * (n - i) - 0.016,
            w + 0.02,
            tread + 0.062,
            0.045,
            L,
            bevel=0.012,
        )
    hull(
        x,
        -landing - n * tread / 2,
        n * rise / 2 - 0.117,
        w,
        n * tread,
        0.26,
        4,
        n * rise,
    )
    for i in S:
        for k in range(n):
            block(
                x + i * (w / 2 + 0.18),
                -landing - tread * (k + 0.5),
                0,
                0.38,
                tread + 0.005,
                0.19 + (n - k) * rise,
                L,
                True,
            )


def doors(w, h):
    box(0, 0.068, h / 2, w, 0.15, h, U)
    for s in S:
        for z, r in [(0.24, 0.35), (0.71, 0.48)]:
            for a in S:
                box(s * w * 0.25 + a * w * 0.19, -0.026, h * z, 0.063, 0.078, h * r, L)
                box(
                    s * w * 0.25,
                    -0.026,
                    h * z + a * r * h / 2,
                    w * 0.4,
                    0.078,
                    0.067,
                    L,
                )
            box(
                s * w * 0.25,
                -0.03,
                h * z,
                w * 0.33,
                0.045,
                h * (r - 0.06),
                U,
                bevel=0.02,
            )
        rod((s * 0.115, -0.09, 0.93), (s * 0.115, -0.09, 1.26), 0.03, D)
    box(0, -0.04, h * 0.5, 0.052, 0.054, h, I)


# Width, height, arc rise. The surrounding wall has a through opening.
frame_sizes = {
    "Basement": (1.55, 0.91, 0),
    "GardenSash": (1.64, 2.411, 0),
    "Sash": (1.63, 2.93, 0),
    "Bel": (1.74, 3.54, 0),
    "Arch": (1.85, 3.72, 0.925),
    "Attic": (1.57, 2.26, 0),
    "CourtSash": (1.35, 2.06, 0),
    "Small": (1.23, 1.62, 0),
    "Cab": (1.72, 2.78, 0),
    "Piano": (1.67, 3.21, 0),
    "StableArch": (2.48, 3.51, 1.24),
    "Apsis": (2.31, 5.08, 1.155),
    "Glazed": (2.14, 3.63, 0),
    "High": (2.41, 4.81, 1.205),
    "Door": (2.08, 3.31, 0),
    "Lobby": (2.56, 3.99, 0.99),
}


def components():
    for key, (w, h, r) in frame_sizes.items():
        begin(key)
        hh = h - r
        wood = (
            U
            if key
            in [
                "StableArch",
                "Sash",
                "Bel",
                "Arch",
                "Attic",
                "GardenSash",
                "Glazed",
                "High",
            ]
            else M
        )
        if key in ("Door", "Lobby"):
            with move(y=0.19):
                doors(w, hh)
            gable(0, 0.01, h + 0.16, w + 0.62, 0.56, 0.27)
        else:
            box(0, 0.28, hh / 2, w + 0.024, 0.07, hh + 0.01, W)
            for i in (-1, 0, 1):
                box(i * w * 0.477, 0.206, hh / 2, 0.076, 0.114, hh, wood)
            for f in [0, 0.68, 1] + ([0.34] if h > 2.24 else []):
                box(
                    0,
                    0.202,
                    hh * f,
                    w + 0.01,
                    0.114,
                    0.064 if f == 0.68 else 0.044,
                    wood,
                )
        if r:
            pts = curve(w / 2, r)
            face(
                verts([(j, 0.256, hh + k) for j, k in pts[::-1]]),
                W,
                [(0.5 + j / w, k / r) for j, k in pts[::-1]],
            )
            arch(0, 0.196, hh, 0.5 * w, r, 0.06, 0.142, wood)
            arch(0, -0.046, hh, w / 2, r, 0.18, 0.22, M)
            for a in [0.25, 0.5, 0.75]:
                rod(
                    (0, 0.188, hh),
                    (w / 2 * cos(a * pi), 0.188, hh + r * sin(a * pi)),
                    0.034,
                    wood,
                    6,
                )
            box(0, -0.126, h + 0.049, 0.345, 0.33, 0.365, M)
            if key == "StableArch":
                for i in range(13):
                    a = pi * (i + 0.5) / 13
                    rod(
                        ((w * 0.5 + 0.019) * cos(a), -0.13, hh + (r + 0.019) * sin(a)),
                        ((w * 0.5 + 0.355) * cos(a), -0.13, hh + (r + 0.355) * sin(a)),
                        0.152,
                        L,
                        4,
                        0.188,
                    )
        else:
            box(0, -0.044, h + 0.08, w + 0.32, 0.225, 0.18, M)
        for i in S:
            box(i * (w / 2 + 0.077), -0.04, hh * 0.5, 0.167, 0.2, hh + 0.078, M)
        box(0, -0.066, -0.061, w + 0.46, 0.41, 0.122, L, bevel=0.018)
        if key in ["Bel", "Sash", "Arch", "Piano", "Cab", "Glazed"]:
            if key == "Cab":
                gable(0, 0.012, h + 0.286, w + 0.55, 0.48, 0.23)
            elif not r:
                box(0, -0.1, h + 0.38, w + 0.61, 0.48, 0.124, M, bevel=0.029)
                for s in S:
                    box(s * w * 0.49, -0.13, h + 0.22, 0.15, 0.23, 0.27, M)
            if key in ("Piano", "Bel"):
                for j in range(8):
                    spin(
                        w * ((j + 0.5) / 8 - 0.5),
                        -0.11,
                        [
                            (-0.76, 0.083),
                            (-0.61, 0.045),
                            (-0.43, 0.094),
                            (-0.34, 0.057),
                            (-0.14, 0.074),
                        ],
                        M,
                        6,
                    )
                box(0, -0.078, -0.79, w + 0.38, 0.34, 0.134, M)
        if key in ("Door", "Lobby"):
            hull(0, 0.25, h / 2, w, 0.27, h)
    begin("Ionic")
    column(0, 0, 0, 10.48, 0.665)
    begin("Drain")
    pipe(
        [(0, -0.57, 0.14), (0, -0.237, 0.51), (0, -0.24, 15), (0, -0.42, 15.58)],
        0.096,
        H,
        8,
    )
    for z in [1.4, 4.6, 8.2, 12.41]:
        post(0, -0.24, z, 0.095, 0.134, I, 8)


def wall(length, height, levels, count, t=B, style="", special=None, base=0.6):
    """Fill only the piers, spandrels and reveals. Sashes are instances."""
    dx = length / count
    special = special or {}
    for j in range(count):
        x = dx * (j + 0.5)
        opts = special.get(j, {})
        bottom = 0
        for line, (z, normal) in enumerate(levels):
            z, k = opts.get(line, (z, normal))
            if not k:
                continue
            w, h, r = frame_sizes[k]
            assert dx > w + 0.11, (dx, k)
            if z - bottom > 0.001:
                block(x, 0.337, bottom, dx + 0.001, 0.674, z - bottom, t)
            assert z >= bottom - 0.001, (x, style, z, k, bottom)
            for s in S:
                block(
                    x + s * (w + dx) / 4, 0.337, z, (dx - w) * 0.5 + 0.001, 0.674, h, t
                )
            if r:
                arch(x, 0.337, z + h - r, w / 2, r, 0, 0.674, t, cap=r + 0.06)
            at(k, x, 0, z)
            bottom = z + h + (0.06 if r else 0)
        if height > bottom:
            block(x, 0.337, bottom, dx + 0.001, 0.674, height - bottom, t)
        if opts.get(0, (levels[0][0], 0))[0] >= base:
            block(x, -0.047, 0, dx + 0.003, 0.11, base, G)
            box(x, -0.097, base, dx + 0.003, 0.22, 0.123, L)
    hull(length * 0.5, 0.329, height * 0.5, length, 0.69, height)
    if style in ("grand", "cabinet", "hall", "pavilion", "stable"):
        for j in range(count + 1):
            x = min(length - 0.36, max(0.36, dx * j))
            if style == "cabinet":
                at("Ionic", x, 0.015)
            elif style in ("grand", "pavilion"):
                if style == "grand" and count == 12 and 3 < j < 9:
                    continue
                lo = 0.6 if style == "pavilion" else base + 0.1
                if style == "grand" and count in (12, 15):
                    lo = 5.59 if count == 15 else 1.808
                    if count == 15 and 0 < j < 15 and not 6 <= j <= 9:
                        lo = 11.46
                block(x, -0.06, lo, 0.685, 0.24, height - lo - 0.76, M)
                for b in [lo + 0.18, height - 1.11, height - 0.83]:
                    box(x, -0.119, b, 0.841, 0.375, 0.235, M)
            elif style == "stable" and (j in [0, 1, count - 1, count]):
                block(x, -0.06, 0.73, 0.573, 0.23, height - 1.73, L)
        if style == "stable":
            for j in range(9):
                for i in range(count):
                    box((i + 0.5) * dx, -0.018, 0.91 + j * 0.43, dx, 0.057, 0.032, G)
    if style == "grand" and count == 12:
        for i in [3, 9]:
            box(length * i / count, -0.138, 8.19, 0.496, 0.41, 15.26, L)
        for i in [0, 1, 2, 10, 11, 12]:
            x = max(0.48, min(length - 0.48, length * i / count))
            block(x, 0, 16.78, 0.845, 0.92, 1.42, M)
            spin(
                x,
                0,
                [
                    (18.18, 0.213),
                    (18.39, 0.31),
                    (18.59, 0.334),
                    (18.84, 0.119),
                    (18.99, 0.062),
                ],
                M,
                10,
            )
    for z in [z - 0.904 for z, k in levels[1:] if z > 3]:
        box(length / 2, -0.06, z, length + 0.03, 0.318, 0.142, M)
    for v, d, h, tone in [
        (-0.86, 0.3, 0.22, L),
        (-0.58, 0.48, 0.32, M),
        (-0.284, 0.7, 0.21, M),
        (-0.102, 0.96, 0.175, M),
        (0.026, 0.98, 0.08, H),
    ]:
        box(length / 2, -d * 0.29, height + v, length + 0.18, d, h, tone)
    if style in ("grand", "cabinet", "pavilion", "hall"):
        strip(
            length / 2,
            -0.394,
            height - 0.574,
            length,
            0.302,
            F,
            min(39, round(length * 1.4)),
        )
        tooth(
            length / 2,
            -0.44,
            height - 0.402,
            length,
            max(1, round(length / 0.43)),
            0.122,
        )


def hip(foot, z, h, axis=0):
    """Four eaves in drawing coordinates. Axis = 0 for ridge from side 3 to 1."""
    pts = foot[axis:] + foot[:axis]
    if sum(p[0] * q[1] - p[1] * q[0] for p, q in zip(pts, pts[1:] + pts[:1])) > 0:
        pts = [pts[1], pts[0], pts[3], pts[2]]
    a, b, c, d = pts
    inset = min(0.37, 0.45 * dist(a, d) / dist(a, b))
    ends = [tuple((p[j] + q[j]) * 0.5 for j in range(2)) for p, q in [(a, d), (b, c)]]
    e, f = [
        tuple(p[j] * (1 - inset) + q[j] * inset for j in range(2))
        for p, q in [ends, ends[::-1]]
    ]
    xyz = [(x, -y, z) for x, y in pts] + [(x, -y, z + h) for x, y in (e, f)]
    vs = verts(xyz)
    for order in [[0, 1, 5, 4], [1, 2, 5], [2, 3, 4, 5], [3, 0, 4]]:
        face(
            [vs[j] for j in order],
            H,
            [(0, 0), (1, 0), (0.5, 1)] if len(order) == 3 else None,
        )
    for i, j in [(0, 4), (1, 5), (2, 5), (3, 4), (4, 5)]:
        rod(xyz[i], xyz[j], 0.091, L, 6)


def roof(x1, y1, x2, y2, z, h):
    hip([(x1, y2), (x2, y2), (x2, y1), (x1, y1)], z, h, int(y2 - y1 > x2 - x1))


def ceiling(points, z):
    # A recessed attic deck closes junctions between ridges with different directions.
    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    ring = [(x, -y, z - 0.11) for x, y in points]
    if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(ring, ring[1:] + ring[:1])) < 0:
        ring.reverse()
    while len(ring) > 2:
        for i, b in enumerate(ring):
            a, c = ring[i - 1], ring[(i + 1) % len(ring)]
            if turn(a, b, c) <= 0:
                continue
            if any(
                min(turn(a, b, p), turn(b, c, p), turn(c, a, p)) >= 0
                for p in ring
                if p not in [a, b, c]
            ):
                continue
            face(verts([a, b, c]), H, [(0, 0), (1, 0), (0, 1)])
            del ring[i]
            break
        else:
            raise ValueError(ring)
