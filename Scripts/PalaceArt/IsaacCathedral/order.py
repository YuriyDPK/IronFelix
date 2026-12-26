"""Isaac Cathedral Corinthian order. Z=0 at the plinth, dimensions in metres."""

from math import cos, sin, tau, hypot, sqrt
from modules import Batch, Wall

SHAFT = 17.0
BASE = 0.58
NECK = SHAFT + BASE
TOP = 19.0


def _loft(batch, loops, material, fan=False):
    """Closed loft. Cross sections run counterclockwise seen from the tip."""
    n = len(loops[0])
    verts = [p for row in loops for p in row]
    faces = []
    for i in range(len(loops) - 1):
        for j in range(n):
            a = i * n + j
            b = i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    for offset, step in ((0, -1), (len(verts) - n, 1)):
        loop = tuple(offset + (j * step) % n for j in range(n))
        if fan:
            # The abacus has re-entrant sides. Triangles radiate from its axis.
            center = len(verts)
            verts.append((0, 0, verts[offset][2]))
            faces.extend((center, a, b) for a, b in zip(loop, loop[1:] + loop[:1]))
        else:
            faces.append(loop)
    batch.add(verts, faces, material)


def _lathe(batch, profile, n, material="Bronze"):
    _loft(
        batch,
        [
            [(r * cos(tau * i / n), r * sin(tau * i / n), z) for i in range(n)]
            for z, r in profile
        ],
        material,
    )


def _place(a, u, r, h):
    # Right-handed leaf frame. u tangential, r outward, h above the necking.
    return (cos(a) * r + sin(a) * u, sin(a) * r - cos(a) * u, NECK + h)


def _plinth(batch, detailed):
    # Chamfered plinth, torus, paired fillets, scotia and upper roll.
    def corners(w, z):
        return [
            (x * cos(a) - y * sin(a), x * sin(a) + y * cos(a), z)
            for i in range(4)
            for a in [i * tau / 4]
            for x, y in [(w, -w + 0.035), (w, w - 0.035)]
        ]

    _loft(
        batch,
        [
            corners(w, z)
            for z, w in [(0.0, 1.24), (0.012, 1.255), (0.142, 1.255), (0.16, 1.232)]
        ],
        "Bronze",
    )
    profile = [
        (0.159, 1.154),
        (0.178, 1.154),
        (0.185, 1.127),
        (0.196, 1.171),
        (0.222, 1.208),
        (0.262, 1.22),
        (0.302, 1.209),
        (0.333, 1.175),
        (0.346, 1.126),
        (0.349, 1.111),
        (0.374, 1.111),
        (0.374, 1.081),
        (0.385, 1.037),
        (0.405, 1.017),
        (0.424, 1.014),
        (0.438, 1.028),
        (0.443, 1.071),
        (0.462, 1.071),
        (0.462, 1.04),
        (0.475, 1.08),
        (0.503, 1.097),
        (0.534, 1.09),
        (0.554, 1.063),
        (0.558, 1.022),
        (0.58, 1.022),
    ]
    if not detailed:
        profile = [profile[i] for i in (0, 3, 5, 7, 10, 14, 17, 20, 23, 24)]
    _lathe(batch, profile, 64 if detailed else 28)


def _shaft(batch, detailed):
    # Gradual entasis and curved apophyges, without circumferential masonry joints.
    profile = [(BASE, 0.986), (BASE + 0.042, 0.986), (BASE + 0.072, 0.953)]
    for i in range(8 if detailed else 5):
        t = i / (7 if detailed else 4)
        profile.append((BASE + 0.155 + t * (SHAFT - 0.32), 0.925 - 0.101 * t * t))
    profile.extend([(NECK - 0.081, 0.838), (NECK - 0.052, 0.874), (NECK, 0.874)])
    _lathe(batch, profile, 64 if detailed else 32, "Column")


def _leaf(batch, a, upper, detailed):
    # Successive cuts into a curled blade. The offset crown exposes the second
    # row of leaves between the first. Each blade has a raised midrib and lobes.
    slices = [
        # radius, height, half-width, angle of the turn, surface thickness
        (0.803, 0.122, 0.085, 0, 0.048),
        (0.855, 0.191, 0.149, 0, 0.070),
        (0.866, 0.255, 0.271, 0, 0.076),
        (0.885, 0.268, 0.175, 0, 0.070),
        (0.897, 0.326, 0.291, 0, 0.079),
        (0.914, 0.343, 0.186, 0, 0.072),
        (0.925, 0.393, 0.276, 0.07, 0.063),
        (0.958, 0.427, 0.166, 0.36, 0.045),
        (0.996, 0.476, 0.222, 0.63, 0.042),
        (1.037, 0.512, 0.130, 1.12, 0.035),
        (1.091, 0.518, 0.136, 1.67, 0.034),
        (1.143, 0.489, 0.112, 2.43, 0.033),
        (1.157, 0.431, 0.079, 2.99, 0.028),
        (1.145, 0.392, 0.020, 3.45, 0.014),
    ]
    section = [
        (1, 0),
        (0.84, 0.44),
        (0.59, 0.18),
        (0.37, 0.69),
        (0.16, 0.34),
        (0, 1.08),
        (-0.16, 0.34),
        (-0.37, 0.69),
        (-0.59, 0.18),
        (-0.84, 0.44),
        (-1, 0),
        (-0.46, -0.75),
        (0, -1.02),
        (0.46, -0.75),
    ]
    if not detailed:
        slices = [slices[i] for i in (0, 2, 3, 6, 7, 9, 11, 13)]
        section = [(1, 0), (0.45, 0.33), (0, 1.1), (-0.45, 0.33), (-1, 0), (0, -1)]
    rows = []
    for r, h, width, tilt, thickness in slices:
        if upper:
            h, r = 1.38 * h + 0.118, r - 0.016 + 0.15 * (r - 0.803)
        rows.append(
            [
                _place(
                    a,
                    x * width,
                    r + y * thickness * cos(tilt) - 0.30 * (x * width) ** 2,
                    h - y * thickness * sin(tilt),
                )
                for x, y in section
            ]
        )
    _loft(batch, rows, "Bronze")


def _scroll(batch, a, sign, corner, detailed):
    # A branched cauliculus leading into the large corner volute or inner helix.
    if corner:
        path = [
            (0.35, 0.705, 0.41, 0.089),
            (0.443, 0.817, 0.73, 0.087),
            (0.54, 0.917, 0.843, 0.063),
            (0.68, 0.984, 0.926, 0.057),
        ]
        cx, cr, cz, width = 0.977, 1.085, 1.034, 0.17
        direction = 1
    else:
        path = [
            (0.377, 0.761, 0.467, 0.062),
            (0.395, 0.90, 0.782, 0.058),
            (0.378, 0.963, 0.879, 0.042),
        ]
        cx, cr, cz, width = 0.157, 0.993, 0.956, 0.117
        direction = -1
    count = 21 if detailed else 12
    for i in range(count):
        t = i / (count - 1)
        theta = 2.73 - t * tau * 1.36
        r = width * (1.0 - 0.91 * t)
        path.append(
            (
                cx + direction * r * cos(theta),
                cr,
                cz + r * sin(theta),
                width * (0.337 - 0.211 * t),
            )
        )
    n = 7 if detailed else 4
    rows = []
    for i, (x, y, z, width) in enumerate(path):
        start, end = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        dx, dz = sign * (end[0] - start[0]), end[2] - start[2]
        length = hypot(dx, dz)
        rows.append(
            [
                _place(
                    a,
                    sign * x + width * cos(t) * dz / length,
                    y + width * sin(t),
                    z - width * cos(t) * dx / length,
                )
                for j in range(n)
                for t in (tau * j / n,)
            ]
        )
    _loft(batch, rows, "Bronze")


def _abacus(batch, detailed):
    # Concave sides with splayed horns above the paired corner volutes.
    steps = 10 if detailed else 5
    rim = [
        (u * 1.117, 0.989 + 0.235 * u * u)
        for j in range(steps + 1)
        for u in (1 - 2 * j / steps,)
    ]
    rows = []
    for z, k in [
        (1.205, 0.927),
        (1.236, 0.967),
        (1.27, 0.968),
        (1.283, 0.953),
        (1.354, 0.972),
        (1.376, 1.0),
        (TOP - NECK, 1.0),
    ]:
        rows.append(
            [
                _place(a, k * x, k * y, z)
                for i in range(4)
                for a in (i * tau / 4,)
                for x, y in rim
            ]
        )
    _loft(batch, rows, "Bronze", fan=True)


def _floret(batch, a, detailed):
    # Rosette on each abacus face. Alternate perimeter peaks form eight petals.
    rows = []
    n = 32 if detailed else 16
    for radius, y, scallop in [
        (0.081, 0.922, 0.0),
        (0.157, 1.013, 0.26),
        (0.099, 1.077, 0.25),
        (0.061, 1.068, 0.04),
        (0.043, 1.119, 0),
    ]:
        rows.append(
            [
                _place(a, r * cos(t), y, 1.209 - r * sin(t))
                for j in range(n)
                for t in (tau * j / n,)
                for r in (radius * (1 + scallop * cos(8 * t)),)
            ]
        )
    _loft(batch, rows, "Bronze")


def _capital(batch, detailed):
    _lathe(
        batch,
        [
            (NECK + z, r)
            for z, r in [
                (0, 0.872),
                (0.016, 0.903),
                (0.046, 0.921),
                (0.085, 0.904),
                (0.106, 0.86),
                (0.132, 0.86),
                (0.149, 0.811),
                (0.537, 0.823),
                (0.799, 0.858),
                (1.012, 0.923),
                (1.092, 0.953),
                (1.134, 0.98),
                (1.184, 0.976),
                (1.199, 0.938),
                (1.229, 0.933),
            ]
        ],
        48 if detailed else 24,
    )
    for i in range(8):
        _leaf(batch, i * tau / 8, False, detailed)
        _leaf(batch, (i + 0.5) * tau / 8, True, detailed)
    for i in range(4):
        a = i * tau / 4
        for sign in (-1, 1):
            _scroll(batch, a, sign, False, detailed)
            _scroll(batch, a, sign, True, detailed)
        _floret(batch, a, detailed)
    _abacus(batch, detailed)


def _collide(batch):
    wall = Wall(batch, (0, 0), (1, 0))
    wall.block(-1.25, 1.25, -1.25, 1.25, 0, 0.16, collision=True, visible=False)
    # Three convex pieces per octagon, in BOX winding. Keep the annular
    # outline tight at walking height and omit the overhang of the leaves.
    k = sqrt(2) - 1
    for b, t, rb, rt in [(0.16, BASE, 1.236, 1.083), (BASE, TOP, 0.958, 0.88)]:
        for loop in [
            [(-1, -k), (1, -k), (1, k), (-1, k)],
            [(-1, k), (1, k), (k, 1), (-k, 1)],
            [(-k, -1), (k, -1), (1, -k), (-1, -k)],
        ]:
            batch.hulls.append(
                [(r * u, r * v, z) for z, r in ((b, rb), (t, rt)) for u, v in loop]
            )


def _order(detailed):
    b = Batch()
    _plinth(b, detailed)
    _shaft(b, detailed)
    _capital(b, detailed)
    if detailed:
        _collide(b)
    return b


def column():
    """Portico, plinth to abacus, including seven convex UCX cells."""
    return _order(True)


def upper_column():
    """Reduced order for elevated instances. Scale at placement."""
    return _order(False)
