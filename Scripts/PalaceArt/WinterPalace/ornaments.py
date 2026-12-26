"""Winter Palace exterior. Architectural metres, outward +Y, local foot at Z=0.

Motifs are modelled from the south panorama, not assignments to historical axes.
See Docs/Historical/WinterOrnaments.md for the source images and confidence.
"""

from math import cos, sin, pi, hypot, exp, sqrt
import atelier as art

METAL = art.PAT
CARVING = art.FOIL
TAU = 2 * pi


def _ring(z, x, y, width, depth, n, pleat=0, phase=0):
    """Sweep a contour counterclockwise, beginning on the front."""
    pts = []
    for j in range(n):
        a = TAU * j / n
        q = 6 * a + phase
        r = 1 + pleat * (sin(q) + 0.4 * sin(2 * q + 1) + 0.26 * cos(4 * a - 2 * phase))
        pts.append((x - width * r * sin(a), y + depth * r * cos(a), z))
    return pts


def _loft(outlines, n=14, material=METAL):
    art.surface(
        [_ring(z, x, y, w, d, n, *kw) for z, x, y, w, d, *kw in outlines],
        material,
        True,
        True,
    )


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _unit(v):
    size = hypot(*v)
    return tuple(a / size for a in v)


def _sweep(points, n=8, material=METAL):
    """Vary the section along a spatial centreline using a transported frame."""
    sections = []
    tangent = _unit(tuple(b - a for a, b in zip(points[0][:3], points[1][:3])))
    v = (0, 1, 0) if abs(tangent[1]) < 0.8 else (0, 0, 1)
    for i, p in enumerate(points):
        tangent = _unit(
            tuple(
                b - a
                for a, b in zip(
                    points[max(0, i - 1)][:3], points[min(len(points) - 1, i + 1)][:3]
                )
            )
        )
        u = _unit(_cross(v, tangent))
        v = _cross(tangent, u)
        sections.append(
            [
                tuple(
                    x + p[3] * cos(TAU * j / n) * dx + p[-1] * sin(TAU * j / n) * dy
                    for x, dx, dy in zip(p[:3], u, v)
                )
                for j in range(n)
            ]
        )
    art.surface(sections, material, True, True)


def _bump(x, z, w, h):
    return exp(-((x / w) ** 2) - (z / h) ** 2)


def _visage(x, y, z, r, kind, mat, *, yaw=0, relief=True, n=24):
    """Continuous cheek, nose, eyelid and lip surfaces. Hollow mouth on open masks."""
    male = kind != 0
    open_mouth = kind == 2
    rows = []
    for h in (
        -0.99,
        -0.895,
        -0.81,
        -0.67,
        -0.55,
        -0.481,
        -0.40,
        -0.32,
        -0.235,
        -0.18,
        -0.114,
        0.01,
        0.095,
        0.15,
        0.23,
        0.30,
        0.43,
        0.63,
        0.81,
        0.94,
        0.99,
    ):
        row = []
        reach = (0.94 if kind == 2 else 0.81) if male else 0.701
        for j in range(n + 1 if relief else n):
            a = pi * (j / n - 0.5) if relief else j * TAU / n
            u = -sin(a)
            b = abs(u)
            # Eyebrow arches, recessed orbits and lids.
            f = 0.16 * _bump(b - 0.48, h - 0.303 + 0.46 * (b - 0.48) ** 2, 0.32, 0.115)
            f -= 0.152 * _bump(b - 0.436, h - 0.124, 0.281, 0.119)
            f += 0.119 * _bump(b - 0.435, h - 0.107, 0.154, 0.047)
            f += 0.142 * _bump(b - 0.614, h + 0.071, 0.195, 0.21)
            f += 0.185 * _bump(b, h - 0.034, 0.16, 0.366) + 0.31 * _bump(
                b, h + 0.161, 0.139, 0.118
            )
            f += 0.13 * _bump(b - 0.18, h + 0.2, 0.087, 0.07) - 0.083 * _bump(
                b - 0.139, h + 0.25, 0.085, 0.051
            )
            lips = h + 0.463 + (0.052 if male else -0.04) * b
            f += 0.142 * _bump(b - 0.105, lips - 0.081, 0.21, 0.057) + 0.12 * _bump(
                b, lips + 0.092, 0.246, 0.053
            )
            f -= (0.32 if open_mouth else 0.094) * _bump(
                b, lips, 0.275, 0.073 if open_mouth else 0.033
            )
            f += 0.14 * _bump(b, h + 0.747, 0.369, 0.13)
            spread = sqrt(1 - 0.94 * h * h)
            dx = u * spread * (reach + 0.116 * h)
            if kind == 2:
                f += 0.047 * _bump(b - 0.206, h + 0.267, 0.176, 0.153) + 0.086 * _bump(
                    b - 0.402, h + 0.37, 0.095, 0.183
                )
            dy = (0.47 if relief else 0.82) * cos(a) * spread + max(cos(a), 0) * f * (
                0.89 if relief else 0.64
            )
            row.append(
                (
                    x + r * (dx * cos(yaw) - dy * sin(yaw)),
                    y + r * (dy * cos(yaw) + dx * sin(yaw)),
                    z + r * h,
                )
            )
        rows.append(row)
    art.surface(rows, mat, not relief, not relief)


def _mask(kind):
    art.model("Head" + "ABC"[kind])
    # A scalloped solid cartouche bridges the wall and relief.
    _loft(
        [
            (0, 0, 0.03, 0.046, 0.048),
            (0.088, 0, 0.03, 0.198, 0.064),
            (0.292, 0, 0.04, 0.435, 0.086),
            (0.434, 0, 0.044, 0.519, 0.086),
            (0.589, 0, 0.033, 0.356, 0.072),
            (0.782, 0, 0.03, 0.131, 0.042),
        ],
        16,
        CARVING,
    )
    _visage(0, 0.097, 0.424, 0.289, kind, CARVING, n=18)
    for s in (-1, 1):
        for j in range(3):
            t = j / 2
            # Recurved wing, lock and foliate beard.
            if kind == 1:
                art.leaf(
                    0.07 * s,
                    0.138,
                    0.239,
                    (0.087 + 0.12 * t) * s,
                    -0.22 + 0.099 * t,
                    0.074,
                    0.115,
                    CARVING,
                    0,
                    8,
                )
            else:
                art.leaf(
                    0.12 * s,
                    0.125,
                    0.204,
                    s * (0.168 + 0.153 * t),
                    -0.157 + 0.15 * t,
                    0.063,
                    0.133,
                    CARVING,
                    0,
                    8,
                )
            pts = art.bez(
                [
                    (0.052 * s, 0.657),
                    (0.358 * s, 0.87 - 0.202 * t),
                    ((0.288 + kind * 0.047) * s, 0.584 - (0.193 + 0.036 * kind) * t),
                    (0.512 * s, 0.492 - 0.179 * t),
                ],
                6,
            )
            _sweep(
                [
                    (
                        a,
                        0.14 + 0.059 * sin(i * 0.63 + t * 0.26),
                        b,
                        0.034 + 0.029 * sin(pi * i / 6),
                        0.065,
                    )
                    for i, (a, b) in enumerate(pts)
                ],
                5,
                CARVING,
            )
        art.volute(
            s * 0.494,
            0.145,
            0.472,
            s,
            0.164,
            CARVING,
            1.33 if kind == 2 else 0.26,
            1.2,
            15,
        )
        art.leaf(s * 0.522, 0.099, 0.409, s * 0.094, -0.27, 0.101, 0.136, CARVING, 0, 8)
        art.leaf(0.114 * s, 0.123, 0.658, s * 0.22, 0.146, 0.114, 0.143, CARVING, 0, 8)
        # Rolled return from the cheek into the two framing scrolls.
        _sweep(
            [
                (0.183 * s, 0.106, 0.337, 0.074),
                (0.237 * s, 0.141, 0.231, 0.062),
                (0.407 * s, 0.095, 0.199, 0.063),
                (0.546 * s, 0.128, 0.313, 0.03),
            ],
            5,
            CARVING,
        )
    if kind == 0:
        # Ribbed shell canopy.
        rows = []
        for j in range(5):
            f = 0.065 + 0.935 * j / 4
            rows.append(
                [
                    (
                        0.31 * f * sin(a * pi / 24),
                        0.158
                        + 0.137 * f
                        + 0.05 * sin(f * pi)
                        + 0.031 * f * cos(a * pi),
                        0.612 + 0.263 * f * cos(a * pi / 24),
                    )
                    for a in range(11, -12, -1)
                ]
            )
        art.surface(rows, CARVING)
    else:
        for i in range(-1, 2):
            art.leaf(
                0.047 * i,
                0.126,
                0.666,
                (0.084 if kind == 1 else 0.21) * i,
                0.2175 - (0.035 if kind == 1 else 0.137) * abs(i),
                0.064,
                0.129,
                CARVING,
                0,
                7,
            )


def _rail():
    art.model("Rail")
    m = art.TR
    # Solid back of the blind balustrade. The spindles are flattened in depth.
    art.block(0, -0.076, 0.206, 3, 0.243, 0.943, m)
    for z, sign in [(0, 1), (1.35, -1)]:
        path = [
            (0, 0.322),
            (0.049, 0.322),
            (0.071, 0.274),
            (0.129, 0.255),
            (0.183, 0.271),
            (0.207, 0.211),
            (0.215, 0.204),
        ]
        section = [(z + sign * h, d) for h, d in path] + [
            (z + sign * h, -d) for h, d in reversed(path)
        ]
        art.molding([(-1.5, 0), (1.5, 0)], 0, section[::sign], m)
    # The central pair of fine astragals and the flared top meet the rails.
    profile = [
        (0.202, 0.142),
        (0.268, 0.134),
        (0.293, 0.102),
        (0.335, 0.091),
        (0.397, 0.08),
        (0.505, 0.089),
        (0.69, 0.143),
        (0.797, 0.171),
        (0.936, 0.15),
        (1.007, 0.085),
        (1.035, 0.119),
        (1.059, 0.121),
        (1.096, 0.094),
        (1.152, 0.136),
    ]
    for j in range(8):
        x = -1.3125 + j * 0.375
        # All back halves are embedded in the masonry. Return into the backing by
        # 15 mm so the silhouettes remain closed even when seen from below.
        art.surface(
            [
                [
                    (x + r * cos(a * pi / 5), 0.03 + 0.74 * r * sin(a * pi / 5), z)
                    for a in range(6)
                ]
                for z, r in profile
            ],
            m,
        )


def _urn():
    art.model("CrestVase")
    # Concave foot, fluted bowl, faced bell, paired ear scrolls, upturned acanthus.
    _loft(
        [
            (z, 0, 0, r, r, k)
            for z, r, k in [
                (0, 0.198, 0),
                (0.098, 0.191, 0),
                (0.127, 0.154, 0),
                (0.218, 0.107, 0),
                (0.378, 0.119, 0),
                (0.409, 0.174, 0),
                (0.461, 0.125, 0.10),
                (0.697, 0.303, 0.12),
                (0.806, 0.349, 0.07),
                (0.859, 0.301, 0.02),
                (1.076, 0.389, 0),
                (1.25, 0.331, 0),
                (1.335, 0.254, 0),
                (1.405, 0.166, 0),
                (1.47, 0.238, 0.03),
                (1.515, 0.206, 0),
                (1.67, 0.153, 0.04),
                (1.753, 0.173, 0.05),
                (1.84, 0.147, 0.04),
                (1.932, 0.062, 0.025),
            ]
        ],
        24,
    )
    for s in (-1, 1):
        art.volute(s * 0.406, 0.044, 1.129, s, 0.141, METAL, -pi * 0.595, 1.25, 18)
        art.line(
            art.bez(
                [
                    (0.25 * s, 0.739),
                    (0.523 * s, 0.796),
                    (0.684 * s, 1.179),
                    (0.48 * s, 1.22),
                ],
                9,
            ),
            0.012,
            0.052,
            METAL,
            7,
        )
        art.leaf(s * 0.135, 0.297, 0.915, s * 0.313, 0.265, 0.116, 0.099, METAL, 0, 7)
    _visage(0, 0.34, 1.119, 0.201, 0, METAL, n=12)
    for i in range(8):
        a = i * pi / 4
        art.leaf(
            -0.116 * sin(a),
            0.116 * cos(a),
            1.447,
            0,
            0.424 + 0.139 * cos(pi * i),
            0.118,
            0.123,
            METAL,
            a,
            7,
        )


# Three figures cropped from the left wing of the south panorama. For the folds,
# x is the hem position, y the relief toward the viewer, z a point on the body.
# A: belted gown. B: helmet and cuirass. C: slung garland and short himation.
def _legs(kind):
    for s in (-1, 1):
        lead = s == (-1 if kind == 1 else 1)
        ox = s * (0.168 if lead else 0.137)
        oy = 0.064 if lead else -0.083
        knee = s * (0.177 if lead else 0.083)
        ky = 0.173 if lead else 0.013
        # Sandalled foot with staggered digits; spare the heel hidden in folds.
        _sweep(
            [
                (ox, oy - 0.132, 0.183, 0.076, 0.061),
                (ox, oy - 0.042, 0.211, 0.106, 0.085),
                (ox + 0.014 * s, oy + 0.063, 0.203, 0.099, 0.085),
                (ox + 0.044 * s, oy + 0.179, 0.157, 0.102, 0.056),
                (ox + 0.057 * s, oy + 0.255, 0.154, 0.096, 0.043),
            ],
            9,
        )
        for t in range(5):
            x = ox + s * (0.039 * t - 0.017)
            _sweep(
                [
                    (x, oy + 0.209, 0.158, 0.024),
                    (x + s * 0.018, oy + 0.291 - 0.014 * t, 0.144, 0.024),
                    (x + s * 0.024, oy + 0.303 - 0.014 * t, 0.135, 0.014),
                ],
                5,
            )
        if kind == 0:
            continue
        _loft(
            [
                (0.182, ox, oy, 0.068, 0.084),
                (0.24, ox, oy, 0.063, 0.078),
                (0.285, ox, oy, 0.074, 0.073),
                (0.334, ox, oy, 0.061, 0.067),
                (
                    0.513,
                    0.67 * ox + 0.33 * knee,
                    0.71 * oy + 0.29 * ky - 0.035,
                    0.095,
                    0.113,
                ),
                (
                    0.632,
                    0.52 * ox + 0.48 * knee,
                    0.41 * oy + 0.59 * ky - 0.032,
                    0.113,
                    0.126,
                ),
                (
                    0.705,
                    0.2 * ox + 0.8 * knee,
                    0.28 * oy + 0.72 * ky - 0.028,
                    0.109,
                    0.131,
                ),
                (0.766, knee, ky, 0.091, 0.11),
                (0.818, knee, ky + 0.006, 0.106, 0.127),
                (0.878, knee, ky, 0.117, 0.127),
                (0.932, knee, ky - 0.018, 0.105, 0.115),
                (1.161, s * 0.153, ky * 0.5, 0.147, 0.165),
                (1.392, s * 0.139, 0.023, 0.174, 0.19),
                (1.538, s * 0.139, -0.04, 0.131, 0.163),
            ],
            12,
        )


def _drapery(kind):
    # The robe is raised at the hand. Change both the length and direction of
    # the pull, so that the creases remain tangent to the lifted pocket.
    side = -1 if kind == 2 else 1
    rows = []
    for j in range(19):
        t = j / 18
        row = []
        for i in range(34):
            a = TAU * i / 34
            u = -sin(a)
            v = cos(a)
            p = TAU * (1.788 * t + 0.34 * side * u + 0.52 * u * u)
            fan = sin(9 * a + 2.1 * t) * 0.049 + sin(5 * a + 2.8 * t) * 0.051
            belly = sin(pi * t)
            if kind == 0:
                low = 0.124 + 0.084 * u * u + 0.035 * v + 0.019 * sin(8 * a)
                high = 1.792 + 0.051 * u
                width = (
                    0.29
                    + 0.031 * (1 - t) ** 3
                    + 0.047 * sin(t * pi)
                    + 0.031 * sin(4 * pi * t)
                )
                depth = 0.242 + 0.05 * cos(t * pi) + 0.024 * sin(pi * t)
                vx = 0.024 * (1 - t) + 0.031 * sin(2 * pi * t)
                vy = 0.021 * (1 - t)
                radial = (
                    fan * (0.98 - 0.37 * t) + 0.087 * sin(12 * a + 2 * t) * (1 - t) ** 2
                )
            else:
                low = (
                    (1.03 if kind == 1 else 1.214)
                    + side * 0.121 * u
                    + 0.124 * v
                    - 0.077 * sin(a * 3 + 1)
                )
                high = 1.699 + 0.066 * side * u
                width = 0.292 + 0.015 * belly + 0.043 * (1 - t)
                depth = 0.201 + 0.022 * belly + 0.039 * (1 - t)
                vx = 0.02 * sin(TAU * t)
                vy = 0.038 * (1 - t)
                radial = fan + 0.068 * (sin(p) + 0.31 * sin(2 * p + 0.75)) * (
                    1 - side * u * 0.45
                )
            z = low * (1 - t) + high * t
            x = vx + width * u * (1 + radial)
            y = vy + depth * v * (1 + radial)
            row.append((x, y, z))
        rows.append(row)
    art.surface(rows, METAL, True, True)
    # Back return to the pedestal. Leave the space below each outstretched forearm clear.
    if kind:
        _loft(
            [
                (0.113, 0, -0.17, 0.301, 0.115, 0.122, 0),
                (0.166, 0.014, -0.154, 0.302, 0.163, 0.139, 0),
                (0.395, 0.034, -0.144, 0.243, 0.101, 0.136, 0.4),
                (0.651, 0.008, -0.15, 0.237, 0.153, 0.135, 0.644),
                (0.864, 0.025, -0.18, 0.222, 0.114, 0.117, 0.87),
                (1.113, 0, -0.187, 0.284, 0.121, 0.133, 1.42),
                (1.408, 0.022, -0.131, 0.307, 0.14, 0.12, 2.1),
                (1.575, 0, -0.117, 0.274, 0.14, 0.095, 2.377),
            ],
            24,
        )
    # Surface gathered in five folds, in front of the full robe or short drape.
    rows = []
    for j in range(17):
        t = j / 16
        row = []
        for i in range(21):
            a = (i / 20 - 0.5) * pi
            u = side * sin(a)
            pull = (sin(a) + 1) * 0.5
            v = cos(a)
            z0 = 1.067 + 0.574 * pull - 0.28 * v
            z1 = 1.872 - 0.049 * u - 0.107 * v
            if kind == 2:
                z0 += 0.174 * v
            phase = 3.63 * pi * t + 3.03 * pull + 1.228 * v
            lift = sin(phase) + 0.44 * sin(2 * phase + 0.931)
            r = 0.343 + 0.035 * lift - 0.041 * t + 0.029 * v
            x = r * u + side * 0.03 * v
            y = 0.045 + 0.317 * v + 0.046 * v * lift - 0.081 * v * t
            row.append((x, y, z0 * (1 - t) + z1 * t + 0.106 * sin(t * pi) * pull))
        rows.append(row[::-side])
    art.surface(rows, METAL)
    # Double-sided return at the free edge.
    edge = rows[0]
    art.surface([[(x * 0.85, y * 0.67, z + 0.052) for x, y, z in edge], edge], METAL)
    # Fold all free edges back into the parent cloth to avoid paper-thin edges.
    top = rows[-1]
    art.surface([top, [(x * 0.71, y * 0.53, z - 0.016) for x, y, z in top]], METAL)
    for i, inc in [(0, 1), (-1, -1)]:
        art.surface(
            [[row[i], (row[i][0] * 0.78, -0.095, row[i][2])][::inc] for row in rows],
            METAL,
        )
    if kind == 0:
        _loft(
            [
                (0.822, 0.336, 0.021, 0.029, 0.028, 0.096, 0),
                (0.97, 0.332, 0.031, 0.087, 0.09, 0.137, 0),
                (1.17, 0.343, 0.066, 0.094, 0.084, 0.144, 0.34),
                (1.452, 0.353, 0.128, 0.077, 0.069, 0.154, 0.47),
                (1.655, 0.337, 0.147, 0.091, 0.082, 0.107, 0.82),
                (1.832, 0.331, 0.17, 0.047, 0.061, 0.079, 0.97),
            ],
            18,
        )


def _trunk(kind):
    # Tapered waist, breast, shoulders, trapezius, collar and neck. The folds
    # under the arm change with the orientation of the diagonal strap.
    off = (-0.056, 0.014, -0.066)[kind]
    outline = [
        (1.472, 0.293, 0.177),
        (1.616, 0.29, 0.195),
        (1.75, 0.243, 0.166),
        (1.843, 0.209, 0.154),
        (1.932, 0.215, 0.179),
        (2.024, 0.255, 0.191),
        (2.161, 0.305, 0.213),
        (2.219, 0.32, 0.207),
        (2.286, 0.339, 0.187),
        (2.357, 0.332, 0.15),
        (2.399, 0.269, 0.116),
        (2.441, 0.122, 0.094),
        (2.493, 0.093, 0.092),
        (2.61, 0.091, 0.094),
    ]
    rows = []
    for z, rx, ry in outline:
        row = []
        for j in range(22):
            a = TAU * j / 22
            u, v = -sin(a), cos(a)
            x = off * (z - 1.6) + u * rx
            center = max(0, v)
            y = ry * v
            y += center * (
                0.048 * _bump(abs(u) - 0.481, z - 2.161, 0.321, 0.094)
                - 0.018 * _bump(u, z - 2.05, 0.081, 0.27)
            )
            if kind == 0:
                y += center * (
                    0.022 * sin(u * 13 + z * 13) + 0.043 * sin(u * 7 - z * 6)
                )
            row.append((x, y, z))
        rows.append(row)
    art.surface(rows, METAL, True, True)
    if kind == 1:
        _loft(
            [
                (1.768, 0, 0, 0.273, 0.197),
                (1.82, 0, 0, 0.269, 0.188),
                (1.842, 0, 0, 0.228, 0.181),
            ],
            16,
        )
        for j in range(14):
            a = j * TAU / 14
            art.leaf(
                -0.246 * sin(a),
                0.19 * cos(a),
                1.822,
                0,
                -0.207,
                0.065,
                0.096,
                METAL,
                a,
                5,
            )
    else:
        s = -1 if kind == 2 else 1
        _sweep(
            [
                (s * 0.27, -0.015, 2.333, 0.046, 0.069),
                (s * 0.21, 0.119, 2.366, 0.069, 0.052),
                (s * 0.152, 0.185, 2.265, 0.079, 0.042),
                (s * 0.031, 0.223, 2.104, 0.087, 0.045),
                (-s * 0.082, 0.182, 1.977, 0.062, 0.047),
                (-s * 0.158, 0.135, 1.827, 0.051, 0.041),
                (-s * 0.231, 0.082, 1.713, 0.044, 0.032),
            ],
            9,
        )


def _arm(kind, s):
    # Upper arm and forearm with an abrupt change of tangent at the elbow.
    outstretched = s == -1 if kind == 2 else s == 1
    if outstretched:
        wrist = (s * 0.355, 0.276, 1.854 + 0.16 * (kind == 2))
        elbow = (s * 0.469, -0.022, 1.947)
        bend = (s * 0.45, 0.129, 1.889 + 0.064 * (kind == 2))
        knuckle = (s * 0.289, 0.315, wrist[2] - 0.037)
    else:
        wrist = (s * 0.38, 0.126, 1.532)
        elbow = (s * 0.421, -0.02, 1.936)
        bend = (s * 0.422, 0.034, 1.727)
        knuckle = (s * 0.349, 0.184, 1.434)
    offset = (-0.043, 0.011, -0.038)[kind]
    _sweep(
        [
            (s * 0.214 + offset, -0.023, 2.345, 0.063, 0.105),
            (s * 0.29 + offset, 0.008, 2.294, 0.112, 0.129),
            (s * 0.339 + offset, 0.004, 2.182, 0.105, 0.13),
            (s * 0.386 + offset, -0.008, 2.086, 0.092, 0.102),
            (*elbow, 0.079, 0.084),
            (*bend, 0.073, 0.086),
            (*wrist, 0.051, 0.058),
            (*knuckle, 0.061, 0.051),
        ],
        11,
    )
    if kind == 1:
        for i in range(3):
            _sweep(
                [
                    (s * 0.24 + offset, -0.147 + i * 0.137, 2.342, 0.073, 0.095),
                    (s * 0.336 + offset, -0.127 + i * 0.123, 2.311, 0.092, 0.087),
                    (
                        s * (0.381 + i * 0.021) + offset,
                        -0.133 + i * 0.135,
                        2.119 + 0.047 * i,
                        0.035,
                        0.064,
                    ),
                ],
                7,
            )
    for i in range(4):
        x, y, z = knuckle
        x += s * (i - 1.5) * 0.021
        length = 0.109 - 0.007 * (i - 1) ** 2
        _sweep(
            [
                (x, y, z + 0.016, 0.017),
                (x - 0.016 * s, y + 0.013, z - 0.046, 0.015),
                (x - 0.028 * s, y - 0.023, z - length, 0.009),
            ],
            5,
        )
    x, y, z = knuckle
    _sweep(
        [
            (x - 0.04 * s, y, z + 0.064, 0.024),
            (x - 0.074 * s, y + 0.022, z + 0.027, 0.023),
            (x - 0.077 * s, y + 0.025, z - 0.029, 0.009),
        ],
        6,
    )
    if kind == 2 and outstretched:
        # A spray over the hand, held above a long corner of the mantle.
        _loft(
            [
                (1.086, -0.401, 0.092, 0.036, 0.034, 0.121),
                (1.203, -0.416, 0.116, 0.085, 0.046, 0.101),
                (1.675, -0.376, 0.123, 0.064, 0.089, 0.129),
                (1.899, -0.332, 0.188, 0.064, 0.053, 0.138),
            ],
            12,
        )
        for i in range(12):
            a = TAU * i / 12
            art.leaf(
                -0.305,
                0.294,
                2,
                0.143 * sin(a),
                0.143 * cos(a),
                0.068,
                0.096,
                METAL,
                0,
                5,
            )


def _head(kind):
    helmet = kind == 1
    offset = (-0.049, 0.011, -0.058)[kind]
    h = 2.691 if helmet else 2.758
    yaw = (0.434, -0.341, -0.18)[kind]
    _visage(
        offset,
        0.017,
        h,
        0.211 if helmet else 0.226,
        kind == 1,
        METAL,
        yaw=yaw,
        relief=False,
        n=22,
    )
    if helmet:
        _loft(
            [
                (2.746, offset, 0.017, 0.199, 0.224),
                (2.791, offset, 0.017, 0.203, 0.229),
                (2.849, offset, 0, 0.172, 0.192),
                (2.904, offset, 0.016, 0.105, 0.102),
                (2.911, offset, 0.024, 0.062, 0.06),
            ],
            16,
        )
        _sweep(
            [
                (offset, 0.184, 2.813, 0.019, 0.017),
                (offset, 0.094, 2.953, 0.044, 0.042),
                (offset, 0.017, 2.962, 0.039, 0.037),
                (offset, -0.163, 2.901, 0.042, 0.063),
                (offset, -0.244, 2.712, 0.016, 0.046),
            ],
            9,
        )
        for s in (-1, 1):
            _sweep(
                [
                    (offset + s * 0.143, 0.119, 2.791, 0.051, 0.051),
                    (offset + s * 0.157, 0.077, 2.667, 0.046, 0.058),
                    (offset + s * 0.121, 0.069, 2.563, 0.016, 0.042),
                ]
            )
        # Diminutive animal mask on the warrior's support at the right foot.
        _loft(
            [
                (0.117, 0.237, -0.013, 0.133, 0.134),
                (0.238, 0.303, 0.009, 0.149, 0.153),
                (0.392, 0.325, 0.059, 0.166, 0.143),
                (0.603, 0.334, 0.021, 0.083, 0.086),
            ],
            14,
        )
        _visage(0.322, 0.151, 0.366, 0.142, 2, METAL, n=12)
        _loft(
            [
                (0.222, 0.322, 0.169, 0.04, 0.031),
                (0.27, 0.322, 0.197, 0.09, 0.078),
                (0.30, 0.322, 0.23, 0.112, 0.081),
                (0.354, 0.322, 0.219, 0.069, 0.084),
                (0.372, 0.322, 0.207, 0.05, 0.058),
            ],
            10,
        )
        for side in (-1, 1):
            _sweep(
                [
                    (0.322 + 0.091 * side, 0.096, 0.43, 0.042),
                    (0.322 + 0.125 * side, 0.12, 0.476, 0.046),
                    (0.322 + 0.149 * side, 0.14, 0.536, 0.014),
                ],
                6,
            )
        for i in range(7):
            a = pi * (i - 3) / 6
            art.leaf(
                0.325 + 0.11 * sin(a),
                0.097,
                0.389 + 0.09 * cos(a),
                0.097 * sin(a),
                0.139 * cos(a),
                0.064,
                0.128,
                METAL,
                0,
                5,
            )
    else:
        # Hair swept to a bun behind or wreath of curls over the brow.
        for j in range(13):
            a = TAU * j / 13
            ridge = 0.017 * sin(j * 4.381)
            base = 2.731 + 0.112 * cos(a) + ridge
            wave = -0.29 if kind == 0 else 0.30
            _sweep(
                [
                    (
                        offset - 0.041 * sin(a - wave),
                        0.036 * cos(a - wave),
                        2.946 + ridge * 0.32,
                        0.043,
                    ),
                    (
                        offset - 0.105 * sin(a - wave),
                        0.132 * cos(a - wave),
                        2.927 + ridge,
                        0.049,
                        0.057,
                    ),
                    (
                        offset - 0.15 * sin(a),
                        0.171 * cos(a),
                        2.891 + ridge,
                        0.046,
                        0.054,
                    ),
                    (
                        offset - 0.181 * sin(a + wave),
                        0.178 * cos(a + wave),
                        base + 0.036,
                        0.053,
                        0.044,
                    ),
                    (
                        offset - 0.177 * sin(a + wave * 0.51),
                        0.174 * cos(a + wave * 0.51),
                        base,
                        0.034,
                        0.028,
                    ),
                    (
                        offset - 0.157 * sin(a),
                        0.162 * cos(a),
                        base + 0.023,
                        0.013,
                        0.024,
                    ),
                ],
                8,
            )
        if kind == 0:
            _loft(
                [
                    (2.582, offset, -0.125, 0.059, 0.065),
                    (2.688, offset, -0.171, 0.113, 0.098),
                    (2.821, offset, -0.133, 0.118, 0.128),
                    (2.874, offset, -0.113, 0.092, 0.101),
                ],
                13,
            )


def _figure(kind):
    art.model("Statue" + "ABC"[kind])
    art.block(0, 0.015, 0, 0.758, 0.624, 0.09, METAL)
    art.block(0, 0.015, 0.086, 0.713, 0.611, 0.035, METAL)
    _legs(kind)
    _drapery(kind)
    _trunk(kind)
    _arm(kind, 1)
    _arm(kind, -1)
    _head(kind)
    # The upper and lower folds of the female robe cross the clavicle.
    if kind == 0:
        for i in range(4):
            art.line(
                art.bez(
                    [
                        (-0.286 + 0.046 * i, 2.284 + 0.032 * i),
                        (-0.232, 2.113),
                        (0.125, 1.959),
                        (0.239, 2.005 - 0.039 * i),
                    ],
                    9,
                ),
                0.164,
                0.029,
                METAL,
                5,
            )


def kits():
    """Register reusable meshes only. Placement belongs to the envelope pass."""
    for kind in range(3):
        _figure(kind)
        _mask(kind)
    _rail()
    _urn()
