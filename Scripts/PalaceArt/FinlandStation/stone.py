"""Modular construction in metres. Blender's -Y faces the street. See layout.py for survey."""

from math import *
from contextlib import contextmanager

B, M, G, R, T, I, D, W, H, L, F, A, U = (
    "Lime Ivory Granite Sand Verdigris Iron Gilt Glass Zinc Limestone Acanthus Bark Oak".split()
)
S = (-1, 1)
models = {}
placements = []
frame = (0, 0, 0, 0)


def begin(key):
    global m
    assert key not in models
    m = models[key] = dict(v=[], f=[], uv=[], smooth=[], ucx=[], finish=[], slots=[])


def project(x, y, z):
    a, b, c, t = frame
    return (a + x * cos(t) - y * sin(t), b + y * cos(t) + x * sin(t), c + z)


@contextmanager
def move(x=0, y=0, z=0, a=0):
    global frame
    old = frame
    frame = (*project(x, y, z), a + frame[3])
    try:
        yield
    finally:
        frame = old


active = "Terminal"
anchor = (0, 0)


def at(key, x=0, y=0, z=0, a=0, zone=None, sx=1):
    u, v, w = project(x, y, z)
    placements.append(
        [zone or active, key, u + anchor[0], v - anchor[1], w, frame[3] + a, sx]
    )


def verts(v):
    start = len(m["v"])
    m["v"].extend(project(*p) for p in v)
    return list(range(start, len(m["v"])))


def face(idx, t, uv=None, smooth=False):
    if uv is None:
        assert len(idx) == 4
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    if t not in m["slots"]:
        m["slots"].append(t)
    m["finish"].append(m["slots"].index(t))
    m["f"].append(idx)
    m["uv"].append(uv)
    m["smooth"].append(smooth)


def hull(x, y, z, w, d, h, n=4, rise=0):
    m["ucx"].append([*project(x, y, z), w, d, h, n, frame[3], rise])


def block(x, y, z, w, d, h, t, collision=False):
    box(x, y, z + h / 2, w, d, h, t)
    if collision:
        hull(x, y, z + h / 2, w, d, h)


def box(x, y, z, w, d, h, t=I, angle=0, bevel=0, front=None):
    """Prism. For long boards bevel the four longitudinal edges."""
    a, b, c = w / 2, d / 2, h / 2
    r = min(bevel, b * 0.8, c * 0.8)
    cross = (
        [(-b, -c), (b, -c), (b, c), (-b, c)]
        if not r
        else [
            (-b + r, -c),
            (b - r, -c),
            (b, -c + r),
            (b, c - r),
            (b - r, c),
            (-b + r, c),
            (-b, c - r),
            (-b, -c + r),
        ]
    )
    l, u = [
        verts(
            [
                (
                    x + i * cos(angle) - j * sin(angle),
                    y + i * sin(angle) + j * cos(angle),
                    z + k,
                )
                for j, k in cross
            ]
        )
        for i in (-a, a)
    ]
    end = [(0.5 + j / d, 0.5 + k / h) for j, k in cross]
    face(l[::-1], t, end[::-1])
    face(u, t, end)
    for i in range(len(cross)):
        j = (i + 1) % len(cross)
        if front is not None and j == 0:
            face([l[i], l[j], u[j], u[i]], front, [(0, 1), (0, 0), (1, 0), (1, 1)])
        else:
            face([l[i], l[j], u[j], u[i]], t)


def rod(p, q, r, t=I, n=8, r2=None, caps=True):
    dx, dy, dz = [(j - i) / dist(p, q) for i, j in zip(p, q)]
    a = atan2(dy, dx)
    sa, ca = sin(a), cos(a)
    circle = [(cos(tau * i / n), sin(tau * i / n)) for i in range(n)]

    def ring(o, s):
        return verts(
            [
                (
                    o[0] - s * (c * sa + v * dz * ca),
                    o[1] + s * (c * ca - v * dz * sa),
                    o[2] + s * v * hypot(dx, dy),
                )
                for c, v in circle
            ]
        )

    lo, hi = ring(p, r), ring(q, r2 or r)
    for i in range(n):
        j = (i + 1) % n
        face([lo[i], lo[j], hi[j], hi[i]], t, smooth=n >= 8)
    if caps:
        uv = [(0.5 + 0.48 * c, 0.5 + 0.48 * s) for c, s in circle]
        face(lo[::-1], t, uv[::-1])
        face(hi, t, uv)


def spin(x, y, profile, t=I, n=16, closed=True, phase=0, ratio=1):
    a = [phase + tau * j / n for j in range(n)]
    rings = [
        verts([(x + r * cos(k), y + r * sin(k) * ratio, z) for k in a])
        for z, r in profile
    ]
    for lo, hi in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            face([lo[i], lo[j], hi[j], hi[i]], t, smooth=n >= 12)
    if closed:
        uv = [(0.5 + 0.48 * cos(k), 0.5 + 0.48 * sin(k)) for k in a]
        face(rings[0][::-1], t, uv[::-1])
        face(rings[-1], t, uv)


def post(x, y, z, h, r, t=I, n=12, r2=None):
    spin(x, y, [(z, r), (z + h, r2 or r)], t, n)


def pipe(points, r, t=I, n=6):
    # Transport a normal along the centreline. Weld adjacent rings at bends.
    def unit(v):
        d = hypot(*v)
        return tuple(x / d for x in v)

    def cross(a, b):
        return (
            a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0],
        )

    loop = dist(points[0], points[-1]) < 1e-6
    tangent = [unit([b - a for a, b in zip(p, q)]) for p, q in zip(points, points[1:])]
    axis = min(range(3), key=lambda j: max(abs(v[j]) for v in tangent))
    normal = tuple(float(i == axis) for i in range(3))
    rings = []
    for i, p in enumerate(points[:-1] if loop else points):
        prev = tangent[i - 1] if i or loop else tangent[0]
        along = unit([x + y for x, y in zip(prev, tangent[min(i, len(tangent) - 1)])])
        side = unit(cross(along, normal))
        normal = cross(side, along)
        rings.append(
            verts(
                [
                    tuple(
                        o + r * (u * cos(tau * j / n) + v * sin(tau * j / n))
                        for o, u, v in zip(p, normal, side)
                    )
                    for j in range(n)
                ]
            )
        )
    for lo, hi in zip(rings, rings[1:] + ([rings[0]] if loop else [])):
        for j in range(n):
            k = (j + 1) % n
            face([lo[j], lo[k], hi[k], hi[j]], t, smooth=True)
    if not loop:
        uv = [
            (0.5 + 0.48 * cos(tau * j / n), 0.5 + 0.48 * sin(tau * j / n))
            for j in range(n)
        ]
        face(rings[0][::-1], t, uv[::-1])
        face(rings[-1], t, uv)


def strip(x, y, z, w, h, t=F, n=1):
    face(
        verts(
            [
                (x + i * w / 2, y, z + j * h / 2)
                for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]
        ),
        t,
        [(0, 0), (n, 0), (n, 1), (0, 1)],
    )


def curve(r, h, n=12, point=0):
    return [
        (u * r, h * ((1 - point) * sin(i * pi / n) + point * (1 - abs(u))))
        for i in range(n + 1)
        for u in [-cos(i * pi / n)]
    ]


def arch(x, y, z, r, h, w, d, t, point=0, n=12, cap=None):
    # Outer curve or straight spandrel. Quads give actual depth and soffit.
    inner = curve(r, h, n, point)
    outer = (
        curve(r + w, h + w, n, point) if cap is None else [(u, cap) for u, v in inner]
    )
    loops = [
        verts(
            [
                (x + u, y + j * d / 2, z + v)
                for u, v, j in [(a, b, -1), (a, b, 1), (c, e, 1), (c, e, -1)]
            ]
        )
        for (a, b), (c, e) in zip(inner, outer)
    ]
    for p, q in zip(loops, loops[1:]):
        for i in range(4):
            face([p[i - 3], q[i - 3], q[i], p[i]], t)
    face(loops[0][::-1], t)
    face(loops[-1], t)


def globe(x, y, z, r, t, n=10):
    spin(
        x,
        y,
        [(z + r * sin(j * pi / 8), r * cos(j * pi / 8)) for j in range(-3, 4)],
        t,
        n,
    )


def tooth(x, y, z, w, n, h=0.28):
    for i in range(n):
        box(x + w * ((i + 0.5) / n - 0.5), y, z, w * 0.54 / n, 0.26, h, M)


P, Q, C, V, K, J = "Painted Wine Carriage Velvet Steel China".split()
titles = [
    "БИЛЕТЫ",
    "БАГАЖЪ",
    "ЗАЛЪ III КЛ.",
    "ЗАЛЪ I И II КЛ.",
    "ТЕЛЕГРАФЪ",
    "ВЫХОДЪ",
    "ПЕТРОГРАДЪ",
    "ГАЗЕТЫ",
    "БУФЕТЪ",
    "II",
    "III",
    "293",
    "КАССА",
    "ТАМОЖНЯ",
    "КОНТОРА",
    "ПОЧТА",
]


def sign(i, x, y, z, w=2, h=0.38, a=0):
    with move(x, y, z, a):
        box(0, 0, 0, w + 0.045, 0.069, h + 0.045, U, bevel=0.012)
        top = 1 - (i + 0.012) / 16
        bot = 1 - (i + 0.988) / 16
        face(
            verts(
                [
                    (j * w / 2, -0.036, k * h / 2)
                    for j, k in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                ]
            ),
            "Signs",
            [(0.004, bot), (0.996, bot), (0.996, top), (0.004, top)],
        )


def slope(x, y, z, w, d, rise, t=T, thick=0.09):
    p = verts(
        [
            (x + i * w / 2, y + j * d / 2, z + j * rise / 2 + k * thick / 2)
            for k in S
            for j in S
            for i in S
        ]
    )
    for f in [
        (0, 2, 3, 1),
        (4, 5, 7, 6),
        (0, 1, 5, 4),
        (2, 6, 7, 3),
        (0, 4, 6, 2),
        (1, 3, 7, 5),
    ]:
        face([p[i] for i in f], t)


def roof(x, y, z, w, d, r, t=T):
    for j in S:
        slope(x, y + j * d / 4, z + r / 2, w, d / 2, -j * r, t, 0.17)
        rod((x - w / 2, y + j * d / 2, z), (x + w / 2, y + j * d / 2, z), 0.11, H)
    rod((x - w / 2, y, z + r), (x + w / 2, y, z + r), 0.13, t)


def lantern(x, y, z):
    spin(
        x,
        y,
        [(z - 0.31, 0.045), (z - 0.23, 0.16), (z + 0.13, 0.245), (z + 0.18, 0.245)],
        J,
        8,
    )
    spin(
        x,
        y,
        [(z + 0.14, 0.29), (z + 0.18, 0.29), (z + 0.26, 0.12), (z + 0.36, 0.055)],
        I,
        8,
    )
    for i in range(4):
        a = i * pi / 2
        rod(
            (x + 0.16 * cos(a), y + 0.16 * sin(a), z - 0.23),
            (x + 0.25 * cos(a), y + 0.25 * sin(a), z + 0.14),
            0.018,
            I,
            5,
        )


def clock(x, y, z, r):
    def disk(v, size, t):
        rod((x, y + v, z), (x, y + v - 0.054, z), r * size, t, 36)

    disk(0, 1.14, I)
    disk(-0.05, 1.07, D)
    disk(-0.10, 0.96, M)
    for i in range(60):
        a = i * pi / 30

        def tip(l):
            return (x + l * r * sin(a), y - 0.163, z + l * r * cos(a))

        rod(
            tip(0.68 if i % 5 == 0 else 0.84),
            tip(0.9),
            r * (0.028 if i % 5 == 0 else 0.009),
            I,
            5,
        )
        if i in (49, 8):
            rod(tip(-0.13), tip(0.6 if i == 49 else 0.78), 0.028, I)
    globe(x, y - 0.18, z, 0.05, D)


def leg(x, y, z, h, r, t):
    spin(
        x,
        y,
        [
            (z, r),
            (z + 0.09 * h, r),
            (z + 0.14 * h, 0.66 * r),
            (z + 0.75 * h, 0.5 * r),
            (z + 0.84 * h, 0.7 * r),
            (z + 0.9 * h, 0.68 * r),
            (z + h, r),
        ],
        t,
        10,
    )
