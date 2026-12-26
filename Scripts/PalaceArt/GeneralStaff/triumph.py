"""Chariot of Glory, local metres. +Y looks onto Palace Square.

Reconstructed from the front and lateral silhouettes. The KGIOP dimensions
include the sceptre. No scanned geometries or third-party models are used.
"""

from math import sin, cos, pi, tau, exp
from mathutils import Vector, Matrix
from modules import Batch

PAT, EDGE, DARK = "Patina", "Bronze", "Ironwork"
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def spin(batch, start, offset, angle=0, tilt=0, nod=0):
    frame = (
        Matrix.Rotation(angle, 3, "Z")
        @ Matrix.Rotation(tilt, 3, "Y")
        @ Matrix.Rotation(nod, 3, "X")
    )
    delta = Vector(offset)
    batch.verts[start:] = [
        tuple(frame @ Vector(p) + delta) for p in batch.verts[start:]
    ]


def loft(b, rows, material, loop=False):
    """Ring winding follows the right-handed frame along the centreline."""
    n = len(rows[0])
    faces = []
    for i in range(len(rows) if loop else len(rows) - 1):
        for j in range(n):
            k = (j + 1) % n
            p = i * n
            q = (i + 1) % len(rows) * n
            faces.append((p + j, p + k, q + k, q + j))
    if not loop:
        faces.extend(
            [
                tuple(reversed(range(n))),
                tuple(range((len(rows) - 1) * n, len(rows) * n)),
            ]
        )
    b.add([tuple(p) for row in rows for p in row], faces, material)


def smooth(path, steps):
    for i, (p, q) in enumerate(zip(path, path[1:])):
        a = path[max(i - 1, 0)]
        d = path[min(i + 2, len(path) - 1)]
        for j in range(steps):
            t = j / steps
            yield tuple(
                y
                + (z - y) * t * t * (3 - 2 * t)
                + 0.5 * t * (1 - t) * ((z - x) * (1 - t) - (w - y) * t)
                for x, y, z, w in zip(a, p, q, d)
            )
    yield path[-1]


def sweep(b, path, n=10, m=PAT, res=2, side=X, sculpt=None):
    """Vary both radii along the spine. Transport the section without twists."""
    pts = list(smooth([(*p, p[3]) if len(p) == 4 else p for p in path], res))
    centers = [Vector(p[:3]) for p in pts]
    section = side
    rows = []
    for i, (p, c) in enumerate(zip(pts, centers)):
        axis = (centers[min(i + 1, len(pts) - 1)] - centers[max(0, i - 1)]).normalized()
        if abs(axis.dot(section)) > 0.99:
            section = axis.orthogonal()
        v = axis.cross(section).normalized()
        section = v.cross(axis)
        ring = []
        for j in range(n):
            a = tau * j / n
            r = sculpt(a, i / (len(pts) - 1)) if sculpt else 1
            ring.append(
                c
                + section * (cos(a) * r * max(0.001, p[3]))
                + v * (sin(a) * r * max(0.001, p[4]))
            )
        rows.append(ring)
    loft(b, rows, m)


def hoop(b, c, normal, r, t, m=EDGE, n=24, vscale=1, axis=X, sides=6):
    v = Vector(normal).normalized().cross(axis).normalized()
    u = v.cross(Vector(normal)).normalized()
    rows = []
    for i in range(n):
        a = tau * i / n
        radial = cos(a) * u + sin(a) * v
        p = Vector(c) + r * (cos(a) * u + sin(a) * v * vscale)
        rows.append(
            [
                p
                + t
                * (
                    cos(tau * j / sides) * radial
                    - sin(tau * j / sides) * Vector(normal).normalized()
                )
                for j in range(sides)
            ]
        )
    loft(b, rows, m, True)


def wire(b, path, t, m=EDGE, n=6, res=2):
    sweep(b, [(*p, t) for p in path], n, m, res)


def leaf(b, p, q, w, d, side=X, m=PAT):
    # A spined lanceolate feather, with a recurved tip.
    v = Vector(q) - Vector(p)
    normal = v.normalized().cross(side)
    sweep(
        b,
        [
            (*(Vector(p) + v * f + normal * h * d), r * w, max(0.002, r * d))
            for f, r, h in [
                (0, 0.13, 0),
                (0.28, 0.92, 0.6),
                (0.6, 1, 0.6),
                (0.87, 0.53, 0),
                (1, 0.04, -0.7),
            ]
        ],
        6,
        m,
        1,
        side,
    )


def stud(b, p, r, m=EDGE, n=9):
    sweep(
        b,
        [
            (p[0], p[1] + h * r, p[2], r * s)
            for h, s in [(-0.45, 0.52), (0, 1), (0.48, 0.78), (0.68, 0.28)]
        ],
        n,
        m,
        1,
    )


def horse_head(b):
    # Cheeks form a broad upper wedge, tapering into the nasal bridge.
    sweep(
        b,
        [
            (0, -0.32, -0.05, 0.12, 0.17),
            (0, -0.2, 0, 0.24, 0.3),
            (0, 0, 0.01, 0.265, 0.32),
            (0, 0.18, -0.045, 0.22, 0.266),
            (0, 0.39, -0.16, 0.16, 0.18),
            (0, 0.59, -0.267, 0.154, 0.135),
            (0, 0.73, -0.31, 0.176, 0.126),
            (0, 0.812, -0.35, 0.143, 0.081),
            (0, 0.84, -0.36, 0.1, 0.036),
        ],
        20,
        sculpt=lambda a, u: 1 - 0.09 * cos(2 * a) * sin(2 * pi * u),
    )
    # Split lip and jaw.
    sweep(
        b,
        [
            (0, -0.13, -0.08, 0.205, 0.168),
            (0, 0.075, -0.204, 0.206, 0.157),
            (0, 0.265, -0.322, 0.14, 0.08),
            (0, 0.54, -0.453, 0.118, 0.053),
            (0, 0.656, -0.517, 0.12, 0.058),
            (0, 0.728, -0.526, 0.073, 0.04),
            (0, 0.753, -0.509, 0.041, 0.018),
        ],
        12,
    )
    wire(b, [(0, 0.43, -0.369), (0, 0.56, -0.424), (0, 0.676, -0.464)], 0.072, DARK)
    for s in (-1, 1):
        # Poll, ears, brow, eyelids and nostril rims.
        sweep(
            b,
            [
                (s * 0.129, -0.09, 0.203, 0.07, 0.07),
                (s * 0.135, -0.105, 0.316, 0.078, 0.064),
                (s * 0.161, -0.105, 0.429, 0.04, 0.05),
                (s * 0.179, -0.083, 0.524, 0.004, 0.008),
            ],
            10,
        )
        leaf(
            b,
            (s * 0.133, -0.031, 0.289),
            (s * 0.173, -0.045, 0.469),
            0.043,
            0.009,
            X,
            DARK,
        )
        sweep(
            b,
            [
                (s * 0.141, -0.19, -0.07, 0.058, 0.103),
                (s * 0.192, -0.068, -0.113, 0.104, 0.168),
                (s * 0.17, 0.096, -0.153, 0.089, 0.133),
                (s * 0.095, 0.248, -0.227, 0.061, 0.06),
            ],
            12,
        )
        sweep(
            b,
            [
                (s * 0.203, 0.089, 0.133, 0.029),
                (s * 0.229, 0.154, 0.107, 0.041),
                (s * 0.205, 0.235, 0.087, 0.013),
            ],
            10,
        )
        sweep(
            b,
            [
                (s * 0.231, 0.102, 0.049, 0.008),
                (s * 0.236, 0.15, 0.035, 0.038),
                (s * 0.215, 0.213, 0.026, 0.008),
            ],
            9,
            DARK,
        )
        wire(
            b,
            [
                (s * 0.23, 0.117, 0.037),
                (s * 0.231, 0.164, 0.012),
                (s * 0.205, 0.228, 0.029),
            ],
            0.012,
        )
        q = (s * 0.153, 0.761, -0.277)
        hoop(b, q, (s * 0.74, 0.5, 0.5), 0.05, 0.014, PAT, 12, 1.46, axis=Y)
        sweep(
            b,
            [
                (s * 0.147, 0.723, -0.256, 0.021),
                (s * 0.155, 0.756, -0.275, 0.038),
                (s * 0.164, 0.787, -0.318, 0.02),
            ],
            8,
            DARK,
        )
        wire(
            b,
            [
                (s * 0.128, 0.75, -0.431),
                (s * 0.116, 0.64, -0.42),
                (s * 0.139, 0.525, -0.38),
            ],
            0.012,
            DARK,
        )
        wire(
            b,
            [
                (s * 0.213, -0.155, 0.172),
                (s * 0.268, 0.051, 0.035),
                (s * 0.208, 0.223, -0.143),
                (s * 0.141, 0.57, -0.424),
            ],
            0.017,
        )
        hoop(b, (s * 0.151, 0.571, -0.422), (1, 0, 0), 0.052, 0.011, EDGE, 12, axis=Y)
    wire(
        b,
        [
            (-0.143, 0.562, -0.286),
            (-0.109, 0.598, -0.162),
            (0, 0.612, -0.137),
            (0.109, 0.598, -0.162),
            (0.143, 0.562, -0.286),
        ],
        0.014,
    )
    for j in range(-2, 3):
        q = j * 0.049
        sweep(
            b,
            [
                (q, -0.211, 0.256, 0.059),
                (q + 0.019, -0.041, 0.318, 0.05),
                (q - 0.017, 0.099, 0.289, 0.035),
                (q - 0.048, 0.207, 0.215, 0.005),
            ],
            7,
        )


def horse_leg(b, s, raised, back, stride):
    if back:
        # Rounded thigh to stifle, the projecting hock, cannon and fetlock.
        y = -2.18 + stride * 0.27
        foot = y - 0.36 + stride * 0.24
        coords = [
            (-2.27, 2.24, 0.232, 0.36),
            (-2.3, 1.99, 0.313, 0.46),
            (-2.29, 1.71, 0.295, 0.423),
            (-2.19, 1.39, 0.243, 0.315),
            (y - 0.206, 1.109, 0.167, 0.226),
            (y - 0.434, 0.806, 0.117, 0.171),
            (y - 0.43, 0.697, 0.117, 0.134),
            (foot - 0.05, 0.438, 0.073, 0.085),
            (foot, 0.284, 0.096, 0.114),
            (foot + 0.055, 0.172, 0.074, 0.089),
        ]
    elif raised:
        y = 0.552 + stride * 0.105
        foot = y - 0.062
        coords = [
            (-0.473, 2.23, 0.222, 0.32),
            (-0.424, 1.833, 0.242, 0.292),
            (-0.37, 1.473, 0.177, 0.206),
            (-0.19, 1.392, 0.166, 0.208),
            (0.172, 1.477 + stride * 0.125, 0.158, 0.178),
            (y - 0.074, 1.395 + stride * 0.14, 0.12, 0.137),
            (y, 1.313 + stride * 0.14, 0.11, 0.119),
            (y - 0.025, 1.13 + stride * 0.16, 0.079, 0.092),
            (foot, 0.793 + stride * 0.19, 0.074, 0.085),
            (foot - 0.018, 0.697 + stride * 0.19, 0.088, 0.101),
            (foot + 0.013, 0.556 + stride * 0.19, 0.074, 0.084),
        ]
    else:
        foot = -0.494 + stride * 0.21
        coords = [
            (-0.516, 2.27, 0.218, 0.314),
            (-0.468, 1.924, 0.267, 0.351),
            (-0.44, 1.552, 0.189, 0.241),
            (-0.513, 1.35, 0.153, 0.17),
            (-0.504, 1.129, 0.149, 0.158),
            (foot - 0.026, 0.848, 0.104, 0.127),
            (foot - 0.037, 0.742, 0.106, 0.123),
            (foot - 0.045, 0.556, 0.071, 0.089),
            (foot - 0.023, 0.322, 0.082, 0.088),
            (foot - 0.005, 0.259, 0.102, 0.107),
            (foot + 0.024, 0.15, 0.076, 0.084),
        ]
    x = s * (0.366 if back else 0.34)
    sweep(
        b,
        [(x * (1 + 0.08 * sin(z * 2)), y, z, r, d) for y, z, r, d in coords],
        12,
        sculpt=lambda a, u: 1 + 0.059 * cos(3 * a + u * 3),
    )
    h = 0.398 + stride * 0.19 if raised else 0
    # Hoof sections stay parallel to the plinth, even with oblique pasterns.
    loft(
        b,
        [
            [
                (
                    x + width * cos(tau * i / 12),
                    foot + y + depth * sin(tau * i / 12),
                    h + z,
                )
                for i in range(12)
            ]
            for z, y, width, depth in [
                (0, 0.125, 0.126, 0.163),
                (0.037, 0.119, 0.13, 0.178),
                (0.126, 0.085, 0.117, 0.144),
                (0.148, 0.054, 0.102, 0.122),
                (0.21, 0.025, 0.076, 0.078),
            ]
        ],
        EDGE,
    )


def horse(b, j):
    side = 1 if j > 0 else -1
    k = abs(j) - 1
    lead = (-1, 1, -1)[k] * side
    step = sin(2.117 * j)
    yaw = side * (0.26, 0.108, 0.863)[k] + 0.09 * step
    start = len(b.verts)
    sweep(
        b,
        [
            (0, -2.879, 1.958, 0.113, 0.163),
            (0, -2.79, 1.946, 0.362, 0.436),
            (0, -2.546, 1.974, 0.535, 0.531),
            (0, -2.24, 2.025, 0.605, 0.586),
            (0, -1.98, 2.014, 0.548, 0.563),
            (0, -1.693, 1.951, 0.541, 0.534),
            (0, -1.32, 1.92, 0.574, 0.581),
            (0, -1, 1.931, 0.602, 0.598),
            (0, -0.644, 1.97, 0.584, 0.643),
            (0, -0.382, 1.951, 0.566, 0.615),
            (0, -0.191, 1.918, 0.462, 0.477),
            (0, -0.062, 1.89, 0.291, 0.331),
            (0, -0.051, 1.847, 0.092, 0.126),
        ],
        24,
        sculpt=lambda a, u: 1 + 0.055 * cos(3 * a + 1.57) + 0.018 * cos(9 * a + u * 5),
    )
    # Flow of the throat, crest, shoulder blade and split breast musculature.
    sweep(
        b,
        [
            (0, -0.59, 1.646, 0.404, 0.418),
            (0, -0.487, 1.877, 0.491, 0.525),
            (0, -0.412, 2.229, 0.531, 0.632),
            (0, -0.355, 2.477, 0.462, 0.571),
            (0, -0.28, 2.736, 0.36, 0.448),
            (0.038 * side, -0.228, 2.971, 0.296, 0.363),
            (0.093 * side, -0.167, 3.223, 0.247, 0.302),
            (0.137 * side, -0.096, 3.387, 0.23, 0.248),
            (0.178 * side, 0.043, 3.46, 0.17, 0.211),
        ],
        24,
        sculpt=lambda a, u: 1 + 0.045 * cos(4 * a + 2 * u) + 0.043 * sin(3 * a - u * 3),
    )
    for s in (-1, 1):
        sweep(
            b,
            [
                (s * 0.126, -0.208, 1.424, 0.076, 0.104),
                (s * 0.185, -0.143, 1.632, 0.217, 0.254),
                (s * 0.211, -0.096, 1.884, 0.221, 0.291),
                (s * 0.211, -0.106, 2.058, 0.225, 0.301),
                (s * 0.175, -0.123, 2.333, 0.16, 0.154),
                (s * 0.118, -0.076, 2.443, 0.077, 0.124),
            ],
            13,
        )
        sweep(
            b,
            [
                (s * 0.382, -0.803, 2.333, 0.087, 0.133),
                (s * 0.431, -0.623, 2.114, 0.131, 0.211),
                (s * 0.447, -0.443, 1.924, 0.159, 0.229),
                (s * 0.442, -0.353, 1.721, 0.133, 0.178),
                (s * 0.362, -0.376, 1.512, 0.073, 0.098),
            ],
            12,
        )
        hip = -2.31 + 0.118 * step * s
        sweep(
            b,
            [
                (s * 0.371, hip, 2.459, 0.114, 0.166),
                (s * 0.42, hip, 2.207, 0.207, 0.308),
                (s * 0.446, hip + 0.041, 1.923, 0.18, 0.342),
                (s * 0.37, hip + 0.172, 1.539, 0.121, 0.202),
                (s * 0.333, hip + 0.14, 1.409, 0.069, 0.153),
            ],
            12,
        )
        horse_leg(b, s, s == lead, False, step)
        horse_leg(b, s, False, True, 0.86 * s * lead + 0.11 * step)

    # Collar formed by two narrow borders around a soft V-shaped chest belt.
    def strap(a):
        return (0.48 * cos(a), -0.365 + 0.585 * sin(a), 2.475 - 0.204 * sin(a) ** 3)

    for dz in (-0.084, 0.084):
        wire(
            b,
            [
                (x, y, z + dz)
                for x, y, z in map(strap, [tau * i / 36 for i in range(37)])
            ],
            0.021,
            EDGE,
            6,
            1,
        )
    loft(
        b,
        [
            [
                (
                    0.48 * cos(tau * i / 40) * 1.018,
                    -0.365 + 0.586 * sin(tau * i / 40) * 1.018,
                    2.475 - 0.204 * sin(tau * i / 40) ** 3 + dz,
                )
                for i in range(40)
            ]
            for dz in (-0.084, 0.084)
        ],
        PAT,
    )
    stud(b, (0, 0.241, 2.268), 0.123, EDGE, 14)
    hoop(b, (0, 0.297, 2.268), Y, 0.089, 0.016, PAT, 14)
    for i in range(8):
        stud(
            b,
            (0.061 * cos(tau * i / 8), 0.315, 2.268 + 0.061 * sin(tau * i / 8)),
            0.025,
            PAT,
            6,
        )
    # The mane is built from overlapping locks following the crest.
    for i in range(12):
        t = i / 11
        x = side * 0.144 * (1 - t) ** 2
        y = -0.177 - 0.87 * t**0.68
        z = 3.519 - 0.995 * t**1.43
        for s in (-1, 1):
            u = 0.186 + 0.207 * t
            sweep(
                b,
                [
                    (x + s * 0.018, y + 0.059, z - 0.084, 0.063, 0.078),
                    (x + s * 0.053, y - 0.04, z + 0.046, 0.091, 0.077),
                    (x + s * u * 0.6, y - 0.105, z + 0.033, 0.088, 0.061),
                    (x + s * u * 0.823, y - 0.107 + 0.06 * t, z - 0.059, 0.055, 0.039),
                    (
                        x + s * u,
                        y - 0.119 + 0.14 * t,
                        z - 0.135 - 0.043 * sin(i * 1.17),
                        0.007,
                        0.011,
                    ),
                ],
                8,
                PAT,
                1,
                Y,
            )
    # Falling segmented tail with a splayed end and a supporting core.
    for i in range(-4, 5):
        h = i / 4
        sweep(
            b,
            [
                (h * 0.092, -2.663, 2.328, 0.078),
                (h * 0.114, -2.94, 2.276, 0.082),
                (h * 0.141, -3.024, 2.007, 0.091),
                (h * 0.152 + 0.087 * step, -3.008 + 0.06 * h * h, 1.52, 0.092),
                (h * 0.167 + 0.13 * step, -3.081 + 0.11 * h * h, 0.917, 0.103),
                (h * 0.199 + 0.123 * step, -3.201 + 0.102 * h * h, 0.286, 0.103),
                (h * 0.267 + 0.109 * step, -3.281 + 0.137 * h * h, 0.045, 0.036),
            ],
            8,
            sculpt=lambda a, u: 1 + 0.1 * sin(3 * a + u * 4),
        )
    head = len(b.verts)
    horse_head(b)
    origin = (0.137 * side, -0.022, 3.391 + 0.042 * step)
    spin(b, head, origin, -yaw, step * 0.09, 0.114 * step)
    corner = Vector(origin) + Matrix.Rotation(-yaw, 3, "Z") @ Matrix.Rotation(
        step * 0.09, 3, "Y"
    ) @ Matrix.Rotation(0.114 * step, 3, "X") @ Vector((0.082 * side, 0.611, -0.458))
    turn = side * (0.037, 0.123, 0.212)[k]
    offset = (
        side * (0.91, 2.65, 4.52)[k],
        (-1.07, -1.192, -1.278)[k] + 0.053 * step,
        0,
    )
    spin(b, start, offset, -turn)
    return Matrix.Rotation(-turn, 3, "Z") @ corner + Vector(offset)


def face(b, helmet):
    # Classical head. Sculpt the cheek and eye sockets in a continuous mask.
    contour = [
        (-0.236, 0.051, 0.056, 0.073),
        (-0.21, 0.052, 0.09, 0.115),
        (-0.174, 0.025, 0.134, 0.137),
        (-0.123, -0.012, 0.167, 0.174),
        (-0.089, -0.018, 0.179, 0.187),
        (-0.033, -0.019, 0.19, 0.199),
        (0.022, -0.025, 0.195, 0.202),
        (0.075, -0.018, 0.198, 0.21),
        (0.136, -0.024, 0.192, 0.204),
        (0.211, -0.029, 0.146, 0.164),
        (0.253, -0.033, 0.094, 0.1),
        (0.266, -0.033, 0.03, 0.041),
    ]
    rings = []
    for z, y, width, depth in smooth(contour, 3):
        row = []
        for i in range(36):
            a = tau * i / 36
            x = width * cos(a)
            u = abs(x)
            h = depth * sin(a)

            def mound(cx, cz, rx, rz):
                return exp(-(((u - cx) / rx) ** 2) - ((z - cz) / rz) ** 2)

            h += max(0, sin(a)) * (
                0.03 * mound(0.079, 0.045, 0.08, 0.019)
                - 0.037 * mound(0.081, 0.005, 0.07, 0.029)
                + 0.026 * mound(0.109, -0.041, 0.051, 0.035)
                + 0.019 * mound(0.045, -0.103, 0.078, 0.052)
                + 0.014 * mound(0.013, -0.179, 0.07, 0.031)
            )
            row.append((x, y + h, z))
        rings.append(row)
    loft(b, rings, PAT)
    sweep(
        b,
        [
            (0, 0.161, 0.064, 0.022, 0.021),
            (0, 0.176, 0.015, 0.022, 0.026),
            (0, 0.194, -0.052, 0.027, 0.035),
            (0, 0.194, -0.073, 0.04, 0.031),
            (0, 0.172, -0.088, 0.028, 0.022),
        ],
        12,
    )
    for s in (-1, 1):
        sweep(
            b,
            [
                (s * 0.033, 0.165, 0.003, 0.006),
                (s * 0.078, 0.154, 0.005, 0.023),
                (s * 0.106, 0.139, 0.005, 0.017),
                (s * 0.13, 0.121, 0.012, 0.004),
            ],
            9,
        )
        for t in (-1, 1):
            wire(
                b,
                [
                    (s * 0.031, 0.169, 0.003),
                    (s * 0.065, 0.172, 0.003 + t * 0.016),
                    (s * 0.095, 0.161, 0.007 + t * 0.017),
                    (s * 0.13, 0.128, 0.01),
                ],
                0.007,
                EDGE,
            )
        wire(
            b,
            [
                (s * 0.028, 0.19, 0.036),
                (s * 0.065, 0.194, 0.049),
                (s * 0.112, 0.169, 0.052),
                (s * 0.154, 0.11, 0.041),
            ],
            0.012,
            PAT,
        )
        sweep(
            b,
            [
                (s * 0.181, -0.027, -0.084, 0.012),
                (s * 0.188, -0.037, -0.048, 0.024, 0.036),
                (s * 0.194, -0.044, 0.009, 0.031, 0.047),
                (s * 0.188, -0.053, 0.039, 0.017),
            ],
            10,
        )
    wire(
        b,
        [
            (-0.07, 0.162, -0.124),
            (-0.028, 0.187, -0.11),
            (0, 0.184, -0.114),
            (0.028, 0.187, -0.11),
            (0.07, 0.162, -0.124),
        ],
        0.012,
        PAT,
    )
    wire(
        b,
        [(-0.068, 0.16, -0.126), (0, 0.186, -0.138), (0.068, 0.16, -0.126)],
        0.013,
        PAT,
    )
    if helmet:
        sweep(
            b,
            [
                (0, -0.028, 0.071, 0.223, 0.233),
                (0, -0.03, 0.095, 0.244, 0.248),
                (0, -0.031, 0.137, 0.219, 0.225),
                (0, -0.025, 0.214, 0.199, 0.204),
                (0, -0.028, 0.278, 0.132, 0.136),
                (0, -0.029, 0.321, 0.036, 0.065),
            ],
            24,
            EDGE,
        )
        hoop(b, (0, -0.029, 0.08), Z, 0.228, 0.018, PAT, 24, 1.077)
        sweep(
            b,
            [
                (0, -0.313, 0.087, 0.026, 0.057),
                (0, -0.201, 0.245, 0.039, 0.067),
                (0, -0.069, 0.322, 0.053, 0.059),
                (0, 0.111, 0.287, 0.032, 0.048),
                (0, 0.194, 0.177, 0.019, 0.042),
            ],
            10,
            EDGE,
        )
        for s in (-1, 1):
            sweep(
                b,
                [
                    (s * 0.173, 0.024, 0.121, 0.035, 0.086),
                    (s * 0.203, 0.047, 0.006, 0.026, 0.079),
                    (s * 0.171, 0.059, -0.107, 0.023, 0.06),
                    (s * 0.14, 0.094, -0.169, 0.012, 0.021),
                ],
                10,
                EDGE,
            )
        for j in range(16):
            a = -0.8 + 2.24 * j / 15
            p = (0, -0.055 + 0.246 * sin(a), 0.106 + 0.239 * cos(a))
            q = (0.04 * sin(8 * a), -0.079 + 0.55 * sin(a), 0.124 + 0.529 * cos(a))
            leaf(b, p, q, 0.064, 0.048, X, EDGE)
    else:
        sweep(
            b,
            [
                (0, -0.141, -0.154, 0.093, 0.069),
                (0, -0.099, -0.078, 0.176, 0.124),
                (0, -0.081, 0.032, 0.206, 0.172),
                (0, -0.045, 0.173, 0.215, 0.209),
                (0, -0.039, 0.245, 0.163, 0.166),
                (0, -0.051, 0.29, 0.071, 0.077),
            ],
            18,
        )
        for s in (-1, 1):
            for j in range(7):
                a = 0.21 + j * 0.225
                sweep(
                    b,
                    [
                        (s * 0.096 * sin(a), 0.136 * cos(a) - 0.011, 0.218, 0.042),
                        (s * 0.175 * sin(a), 0.193 * cos(a) - 0.027, 0.192, 0.052),
                        (
                            s * 0.197 * sin(a + 0.264),
                            0.216 * cos(a + 0.264) - 0.018,
                            0.1 - 0.018 * j,
                            0.047,
                        ),
                        (
                            s * 0.205 * sin(a + 0.629),
                            0.229 * cos(a + 0.629) - 0.018,
                            0.078 - 0.024 * j,
                            0.034,
                        ),
                        (
                            s * 0.18 * sin(a + 1.024),
                            0.207 * cos(a + 1.024) - 0.019,
                            0.091 - 0.037 * j,
                            0.018,
                        ),
                    ],
                    8,
                )
            for j in range(10):
                a = j * 0.252
                p = (s * 0.211 * sin(a), 0.211 * cos(a) - 0.028, 0.161 + 0.023 * cos(a))
                q = (
                    s * 0.273 * sin(a + 0.472),
                    0.29 * cos(a + 0.472) - 0.032,
                    0.294 - 0.025 * sin(a),
                )
                leaf(b, p, q, 0.052, 0.022, Vector((cos(a), -s * sin(a), 0.03)), EDGE)


def arm(b, shoulder, elbow, hand, s, female=False):
    a, e, h = map(Vector, (shoulder, elbow, hand))
    bulk = 1.02 if female else 1.16

    def mid(x, y, t, r):
        return (*x.lerp(y, t), r * bulk)

    sweep(
        b,
        [
            mid(a, e, -0.12, 0.076),
            mid(a, e, 0.03, 0.127),
            mid(a, e, 0.185, 0.134),
            mid(a, e, 0.411, 0.106),
            mid(a, e, 0.56, 0.117),
            mid(a, e, 0.811, 0.095),
            mid(a, e, 0.973, 0.079),
            mid(e, h, 0.137, 0.097),
            mid(e, h, 0.33, 0.093),
            mid(e, h, 0.706, 0.067),
            mid(e, h, 0.849, 0.054),
            mid(e, h, 0.931, 0.07),
            mid(e, h, 1, 0.072),
        ],
        14,
        sculpt=lambda a, u: 1 + 0.055 * cos(3 * a + u * 6),
    )
    # Hand closed around a staff or a bridle.
    sweep(
        b,
        [
            (*(h + Vector((-0.006 * s, -0.012, d))), r, 0.87 * r)
            for d, r in [
                (-0.103, 0.044),
                (-0.068, 0.081),
                (0.017, 0.091),
                (0.092, 0.066),
            ]
        ],
        12,
    )
    for i in range(4):
        dz = 0.055 - 0.039 * i
        wire(
            b,
            [
                tuple(h + Vector((s * x, y, dz)))
                for x, y in [
                    (-0.06, 0.023),
                    (-0.021, 0.067),
                    (0.046, 0.065),
                    (0.072, 0.015),
                ]
            ],
            0.023,
            PAT,
        )
    wire(
        b,
        [
            tuple(h + Vector((s * x, y, dz)))
            for x, y, dz in [
                (0.047, -0.019, 0.051),
                (0.061, 0.041, 0.086),
                (0.019, 0.065, 0.079),
                (-0.019, 0.07, 0.058),
            ]
        ],
        0.032,
        PAT,
    )
    if not female:
        hoop(b, a.lerp(e, 0.546), e - a, 0.133, 0.018, EDGE, 16, axis=Y)


def guard(b, s, corner):
    """The horsemen counterbalance the outward pull of the outer pair."""
    start = len(b.verts)
    x0 = s * 6.51
    y0 = -0.966
    lean = 0.267 if s < 0 else 0.143

    def pose(p):
        return s * (p[0] + lean * max(0, p[2] - 1.422)), p[1], p[2]

    for k in (-1, 1):
        reach = (-0.601 if s < 0 else -0.363) if k < 0 else 0.333
        y = -0.39 if k < 0 else 0.18
        # Boot toe, heel and greave.
        sweep(
            b,
            [
                (s * reach, y - 0.095, 0.086, 0.068, 0.071),
                (s * reach, y, 0.088, 0.111, 0.084),
                (s * (reach + 0.043), y + 0.137, 0.083, 0.119, 0.078),
                (s * (reach + 0.076), y + 0.282, 0.06, 0.103, 0.054),
                (s * (reach + 0.088), y + 0.31, 0.044, 0.069, 0.042),
            ],
            12,
        )
        sweep(
            b,
            [
                (s * reach, y, 0.102, 0.09),
                (s * reach, y, 0.202, 0.084),
                (s * (reach - 0.041 * k), y - 0.014, 0.398, 0.103, 0.112),
                (s * (reach - 0.094 * k), y + 0.011, 0.592, 0.139, 0.148),
                (s * (reach - 0.128 * k), y + 0.081, 0.824, 0.118, 0.123),
                (s * (reach - 0.126 * k), y + 0.108, 0.905, 0.136, 0.14),
                (
                    s * (reach - 0.18 * k),
                    0.119 if k > 0 else -0.137,
                    1.187,
                    0.178,
                    0.169,
                ),
                (s * k * 0.153, 0.033, 1.478, 0.197, 0.193),
            ],
            13,
        )
        for t in (0, 0.18, 0.91):
            hoop(
                b,
                (s * (reach - 0.113 * k * t), y + 0.061 * t, 0.189 + 0.576 * t),
                Z,
                0.087 + 0.044 * t,
                0.014,
                EDGE,
                14,
            )
    # Pteryges around the tunic with individual curled brass tabs.
    sweep(
        b,
        [
            (0, 0, 0.976, 0.486, 0.346),
            (0, 0, 1.051, 0.502, 0.371),
            (0, 0, 1.399, 0.381, 0.269),
            (0, 0, 1.607, 0.289, 0.231),
        ],
        44,
        sculpt=lambda a, u: 1 + 0.046 * cos(20 * a + u * 1.52),
    )
    for j in range(20):
        a = tau * j / 20
        c, d = cos(a), sin(a)
        end = 1.025 + 0.048 * cos(3 * a)
        sweep(
            b,
            [
                (0.306 * c, 0.263 * d, 1.634, 0.049, 0.024),
                (0.413 * c, 0.321 * d, 1.384, 0.071, 0.033),
                (0.493 * c, 0.369 * d, end + 0.078, 0.078, 0.026),
                (0.512 * c, 0.384 * d, end, 0.066, 0.028),
                (0.515 * c, 0.391 * d, end - 0.029, 0.022, 0.021),
            ],
            8,
            EDGE,
            1,
            Vector((-d, c, 0)),
        )
        wire(
            b,
            [
                (0.391 * c, 0.317 * d, 1.429),
                (0.451 * c, 0.361 * d, 1.297),
                (0.510 * c, 0.391 * d, end + 0.034),
            ],
            0.011,
            PAT,
        )
    # Sculpt the upper body of the muscle cuirass as one continuous surface.
    ribs = [
        (1.394, 0.362, 0.27),
        (1.593, 0.314, 0.232),
        (1.702, 0.266, 0.216),
        (1.969, 0.303, 0.227),
        (2.101, 0.374, 0.246),
        (2.26, 0.389, 0.24),
        (2.32, 0.353, 0.197),
        (2.387, 0.198, 0.151),
        (2.473, 0.138, 0.143),
        (2.58, 0.146, 0.132),
    ]
    rows = []
    for z, r, d in smooth(ribs, 6):
        row = []
        for i in range(44):
            a = tau * i / 44
            x = r * cos(a)

            def boss(cx, cz, w, h):
                return exp(-(((abs(x) - cx) / w) ** 2) - ((z - cz) / h) ** 2)

            relief = 0.089 * boss(0.171, 2.139, 0.143, 0.116) + 0.032 * boss(
                0.091, 1.636, 0.094, 0.084
            )
            relief += 0.049 * boss(0.094, 1.927, 0.091, 0.065) + 0.046 * boss(
                0.094, 1.791, 0.098, 0.074
            )
            relief += 0.06 * boss(0.281, 1.984, 0.076, 0.198) - 0.013 * boss(
                0.0, 2.042, 0.016, 0.354
            )
            row.append(pose((x, d * sin(a) + max(0, sin(a)) * relief, z)))
        rows.append(row)
    loft(b, rows, PAT)
    for k in (-1, 1):
        wire(
            b,
            [
                pose((k * x, y, z))
                for x, y, z in [
                    (0, 0.305, 1.505),
                    (0.231, 0.223, 1.558),
                    (0.324, 0.087, 1.596),
                    (0.296, -0.13, 1.652),
                ]
            ],
            0.034,
        )
        wire(
            b,
            [
                pose((k * x, y, z))
                for x, y, z in [
                    (0, 0.239, 2.267),
                    (0.166, 0.218, 2.289),
                    (0.252, 0.146, 2.331),
                    (0.284, -0.094, 2.307),
                ]
            ],
            0.024,
        )
    stud(b, pose((0, 0.241, 1.517)), 0.112)
    hoop(b, pose((0, 0.292, 1.517)), Y, 0.077, 0.014, PAT, 12)
    u = Vector(pose((-0.358, 0.015, 2.274)))
    v = Vector(pose((0.354, -0.021, 2.219)))
    target = corner - Vector((x0, y0, 0))
    arm(b, u, u.lerp(target, 0.493) + Vector((0.021 * s, 0.008, -0.099)), target, -s)
    h = Vector((s * (0.785 + 0.545 * lean), 0.24, 1.477 if s > 0 else 1.268))
    arm(b, v, v + Vector((0.167 * s, 0.034, -0.621)), h, s)
    # Sagging cloak caught over the raised shoulder.
    for i in range(7):
        f = i / 6
        sweep(
            b,
            [
                (
                    *(u + Vector((s * (0.07 - 0.211 * f), -0.218, -0.634 - 0.264 * f))),
                    0.071,
                    0.029,
                ),
                (*(u + Vector((-s * f * 0.272, -0.211, 0.014))), 0.116, 0.068),
                (
                    *(u + Vector((-s * f * 0.238, -0.04, 0.132 + 0.082 * f))),
                    0.104,
                    0.088,
                ),
                (
                    *(u + Vector((-s * f * 0.245, 0.155, 0.09 + 0.041 * f))),
                    0.075,
                    0.067,
                ),
                (*(u + Vector((-0.231 * s, 0.191, 0.011 - 0.522 * f))), 0.075, 0.057),
                (
                    *(u + Vector((-s * (0.38 + 0.104 * f), 0.116, -0.04 - 0.492 * f))),
                    0.021,
                    0.044,
                ),
            ],
            9,
            PAT,
            2,
        )
    # Inclination and spear tip differ between left and right.
    begin = Vector((s * (0.41 if s > 0 else 0.567), 0.258, 0.008))
    end = begin + (h - begin) * ((3.367 if s > 0 else 3.125) / h.z)
    wire(b, [begin, end], 0.024, EDGE, 8, 1)
    n = (end - begin).normalized()
    sweep(
        b,
        [
            (*(end + n * f), r, d)
            for f, r, d in [
                (-0.486, 0.029, 0.029),
                (-0.449, 0.061, 0.061),
                (-0.393, 0.027, 0.027),
                (-0.315, 0.079, 0.031),
                (-0.172, 0.043, 0.024),
                (0.042, 0.003, 0.003),
            ]
        ],
        8,
        EDGE,
        1,
    )
    a = len(b.verts)
    face(b, True)
    spin(
        b, a, pose((0, 0.023, 2.664)), s * 0.762, s * (0.432 if s > 0 else 0.652), 0.147
    )
    spin(b, start, (x0, y0, 0))


def cart(b):
    # Lobed body cups upwards at the front. Behind the figure the body falls
    # away to uncover the wheels (the side elevation is not a full cylinder).
    cy = -6.93

    def rim(a, t):
        r = 1.179 + 0.743 * t - 0.114 * sin(pi * t)
        rise = (
            1.363
            + (1.427 + 0.222 * sin(a) + 1.08 * (0.5 + 0.5 * sin(a) * abs(sin(a)))) * t
        )
        return Vector((r * cos(a), cy + 1.153 * r * sin(a), rise))

    n = 72
    rows = []
    for t, bump in [
        (0, 0),
        (0.05, 0.037),
        (0.12, 0),
        (0.24, 0.013),
        (0.335, 0.035),
        (0.351, 0.048),
        (0.39, 0.01),
        (0.49, 0),
        (0.78, 0),
        (0.852, 0.021),
        (0.87, 0.052),
        (0.89, 0.049),
        (0.94, 0.035),
        (0.97, 0.071),
        (1, 0.075),
        (1.009, 0.014),
        (1.007, -0.082),
        (0.996, -0.097),
        (0.77, -0.097),
        (0.28, -0.109),
        (0.025, -0.112),
    ]:
        row = []
        for i in range(n):
            a = tau * i / n
            p = rim(a, t)
            h = bump + (0.053 * cos(24 * a) if 0.03 < t < 0.349 and bump >= 0 else 0)
            row.append(p + Vector((cos(a) * h, sin(a) * h, 0)))
        rows.append(row)
    loft(b, rows, PAT)
    for t in (0.364, 0.858, 0.991):
        wire(
            b,
            [
                rim(i * tau / n, t)
                + 0.061 * Vector((cos(i * tau / n), sin(i * tau / n), 0))
                for i in range(n + 1)
            ],
            0.036,
            EDGE,
            8,
            1,
        )
    # Repoussé laurel band and crossed lances with oval shields.
    for i in range(72):
        a = tau * i / 72
        v = Vector((cos(a), sin(a), 0))
        for d in (-1, 1):
            leaf(
                b,
                rim(a, 0.951) + 0.013 * v,
                rim(a + 0.166, 0.951 + 0.056 * d) + 0.097 * v,
                0.054,
                0.037,
                Z,
                EDGE,
            )
    for j in range(15):
        a = tau * (j + 0.25) / 15
        c = rim(a, 0.625)
        v = Vector((cos(a), sin(a), 0))
        z = Z - 0.225 * v
        w = Vector((-sin(a), cos(a), 0))
        normal = v + 0.225 * Z
        r = 0.209 + 0.049 * sin(a)
        hoop(b, c + 0.042 * v, normal, r, 0.028, EDGE, 20, 1.272, w)
        sweep(
            b,
            [
                (*(c + v * offset), radius, radius * 1.272)
                for offset, radius in [
                    (-0.09, r),
                    (0.028, r),
                    (0.131, 0.53 * r),
                    (0.148, 0.162 * r),
                ]
            ],
            16,
            PAT,
            1,
            w,
        )
        hoop(b, c + 0.103 * v, normal, r * 0.58, 0.017, EDGE, 14, 1.184, w)
        for side in (-1, 1):
            wire(
                b,
                [
                    c + v * 0.028 - 0.332 * w * side - 0.331 * z,
                    c + v * 0.04 + 0.314 * w * side + 0.311 * z,
                ],
                0.024,
                EDGE,
                6,
                1,
            )
    # Front relief and central pole with its acanthus finial.
    for s in (-1, 1):
        for j in range(7):
            leaf(
                b,
                (s * 0.043, -4.965, 2.822 - 0.021 * j),
                (s * (0.769 - 0.054 * j), -4.982 - 0.068 * j, 3.376 - 0.143 * j),
                0.094,
                0.058,
                Z,
                EDGE,
            )
    stud(b, (0, -4.891, 2.948), 0.237, EDGE)
    hoop(b, (0, -4.792, 2.94), Y, 0.159, 0.041, PAT)
    sweep(
        b,
        [
            (0, -6.871, 1.249, 0.121),
            (0, -5.529, 1.16, 0.155),
            (0, -4.324, 1.381, 0.137),
            (0, -2.678, 1.827, 0.106),
            (0, -1.647, 2.041, 0.126),
            (0, -1.317, 2.172, 0.191),
            (0, -1.127, 2.228, 0.054),
        ],
        16,
        EDGE,
    )
    for i in range(9):
        a = tau * i / 9
        leaf(
            b,
            (0.143 * cos(a), -1.159, 2.206 + 0.143 * sin(a)),
            (0.22 * cos(a), -1.63, 2.043 + 0.22 * sin(a)),
            0.067,
            0.038,
            Vector((-sin(a), 0, cos(a))),
        )
    # Tapered spokes and projecting hubs on a common axle.
    wire(b, [(-2.01, cy, 1.309), (2.01, cy, 1.309)], 0.126, DARK, 12, 1)
    for s in (-1, 1):
        c = Vector((s * 1.654, cy, 1.322))
        for a, r, t in [
            (0.0, 1.221, 0.101),
            (0.082, 1.236, 0.04),
            (0.081, 1.167, 0.041),
            (0.0, 0.286, 0.061),
        ]:
            hoop(b, c + X * a * s, X, r, t, PAT, 48, axis=Y, sides=8)
        for j in range(12):
            a = tau * j / 12
            v = Y * cos(a) + Z * sin(a)
            sweep(
                b,
                [
                    (*(c + v * t), w, d)
                    for t, w, d in [
                        (0.16, 0.103, 0.119),
                        (0.318, 0.096, 0.088),
                        (0.409, 0.058, 0.068),
                        (0.832, 0.052, 0.059),
                        (1.102, 0.067, 0.067),
                        (1.209, 0.079, 0.081),
                    ]
                ],
                8,
                PAT,
                1,
            )
        sweep(
            b,
            [
                (*(c + s * t * X), r)
                for t, r in [
                    (-0.214, 0.179),
                    (-0.116, 0.248),
                    (0.095, 0.241),
                    (0.126, 0.218),
                    (0.181, 0.184),
                    (0.225, 0.221),
                    (0.266, 0.204),
                    (0.284, 0.131),
                    (0.369, 0.098),
                    (0.391, 0.027),
                ]
            ],
            20,
            EDGE,
            1,
            Y,
        )


def wings(b):
    for s in (-1, 1):
        # Cambered wing with a high carpal joint and falling primary feathers.
        def point(u, v):
            x = s * (0.215 + 1.182 * u + 0.146 * sin(pi * u) - 0.122 * v)
            y = -6.594 - 0.564 * u - 1.554 * v - 0.171 * sin(pi * u)
            z = (
                6.918
                + 0.494 * sin(pi * u * 0.697)
                - (0.273 + 2.142 * u + 0.483 * sin(pi * u)) * v
            )
            return Vector((x, y, z))

        sweep(
            b,
            [
                (*point(u, 0.008), r, d)
                for u, r, d in [
                    (0, 0.117, 0.127),
                    (0.196, 0.156, 0.188),
                    (0.554, 0.116, 0.174),
                    (0.799, 0.146, 0.209),
                    (0.921, 0.156, 0.186),
                    (1.017, 0.107, 0.116),
                ]
            ],
            14,
            PAT,
            2,
            Y,
        )
        for j in range(10):
            t = 0.06 + 0.102 * j
            p = point(t, 0.035)
            q = point(t, 0.987 + 0.042 * sin(j * 2.7))
            sweep(
                b,
                [
                    (
                        *(
                            p.lerp(q, r)
                            + Vector(
                                (
                                    0.058 * s * sin(pi * r),
                                    -0.1 * sin(pi * r),
                                    0.071 * sin(pi * r),
                                )
                            )
                        ),
                        w,
                        d,
                    )
                    for r, w, d in [
                        (0, 0.097, 0.097),
                        (0.116, 0.149, 0.12),
                        (0.39, 0.116, 0.078),
                        (0.678, 0.111, 0.066),
                        (0.909, 0.089, 0.059),
                        (0.977, 0.082, 0.046),
                        (1.005, 0.034, 0.019),
                    ]
                ],
                9,
                PAT,
                2,
                X,
            )
            wire(
                b,
                [
                    p,
                    p.lerp(q, 0.34) + Vector((0.044 * s, -0.024, -0.016)),
                    p.lerp(q, 0.839) + Vector((0.04 * s, 0.008, -0.017)),
                    q,
                ],
                0.017,
                EDGE,
            )
        for layer in range(3):
            for j in range(8):
                t = 0.117 * j + 0.174
                v = 0.122 * (2 - layer)
                p = point(t - 0.099, v + 0.037)
                q = point(t - 0.022, v + 0.243 + 0.036 * sin(j + layer))
                for direction in (-1, 1):
                    offset = Vector(
                        (0, 0.128 * direction * (1 + 0.209 * layer), -0.049 * direction)
                    )
                    leaf(b, p + offset, q + 1.187 * offset, 0.139, 0.083, X)


def eagle(b):
    # The sceptre ornament is conditional in build(), as its state on the
    # exact date has not been established by a dated close-up.
    sweep(
        b,
        [
            (0, 0, -0.165, 0.046),
            (0, 0, -0.112, 0.163, 0.077),
            (0, 0, 0.043, 0.125, 0.11),
            (0, 0, 0.144, 0.097, 0.089),
            (0, 0, 0.178, 0.044, 0.068),
        ],
        12,
        EDGE,
    )
    for s in (-1, 1):
        sweep(
            b,
            [
                (s * 0.033, 0, 0.014, 0.066),
                (s * 0.103, 0, 0.121, 0.043),
                (s * 0.151, 0.017, 0.24, 0.051),
                (s * 0.208, 0.032, 0.272, 0.048),
                (s * 0.291, 0.049, 0.248, 0.007),
            ],
            9,
            EDGE,
        )
        sweep(
            b,
            [
                (s * 0.086, 0, 0.053, 0.041, 0.068),
                (s * 0.231, 0.016, 0.119, 0.076, 0.061),
                (s * 0.369, 0.012, 0.114, 0.082, 0.066),
                (s * 0.478, 0, 0.054, 0.07, 0.057),
                (s * 0.587, -0.01, -0.064, 0.047, 0.034),
            ],
            10,
            PAT,
            2,
            Y,
        )
        for j in range(8):
            leaf(
                b,
                (s * (0.147 + 0.049 * j), 0.015, 0.113 - 0.011 * j),
                (s * (0.23 + 0.082 * j), 0.008, -0.029 - 0.024 * j),
                0.055,
                0.045,
                Z,
                EDGE,
            )
        wire(b, [(0, 0, 0), (s * 0.087, 0, -0.144), (s * 0.182, 0, -0.206)], 0.027, PAT)
    sweep(
        b,
        [
            (0, 0, 0.172, 0.038),
            (0, 0, 0.218, 0.088),
            (0, 0, 0.282, 0.127),
            (0, 0, 0.323, 0.078),
            (0, 0, 0.349, 0.029),
        ],
        14,
        EDGE,
    )
    wire(b, [(0, 0, 0.332), (0, 0, 0.435)], 0.012)
    wire(b, [(-0.037, 0, 0.397), (0.037, 0, 0.397)], 0.011)


def standard(b, hand, ornament):
    n = Vector((0.173, 0.201, 0.965)).normalized()
    wire(b, [hand - 4.133 * n, hand + 0.174 * n], 0.032, EDGE, 8, 1)
    start = len(b.verts)
    hoop(b, (0, 0, 0.335), Y, 0.247, 0.037, EDGE, 24)
    wire(b, [(0, 0, 0.082), (0, 0, 0.671)], 0.017)
    stud(b, (0, 0, 0.335), 0.103)
    sweep(
        b,
        [
            (0, 0, 0.591, 0.201, 0.039),
            (0, 0, 0.644, 0.246, 0.046),
            (0, 0, 0.842, 0.24, 0.048),
            (0, 0, 0.873, 0.226, 0.041),
        ],
        12,
        EDGE,
        1,
    )
    spin(b, start, hand, 0, 0.173, -0.206)
    eagle(ornament)
    spin(ornament, 0, (0, 0, 1.027))
    spin(ornament, 0, hand, 0, 0.173, -0.206)


def victory(b, ornament):
    # The long peplos and the short overfold move in opposite directions.
    # Diagonal folds converge under the left shoulder and across the knee.
    for s in (-1, 1):
        sweep(
            b,
            [
                (s * 0.234, -6.487, 1.348, 0.128, 0.145),
                (s * 0.232, -6.506, 2.899, 0.163, 0.194),
                (s * 0.219, -6.294 + 0.263 * s, 4.217, 0.177, 0.223),
                (s * 0.228, -6.213 + 0.244 * s, 4.787, 0.197, 0.191),
                (s * 0.19, -6.433, 5.282, 0.216, 0.281),
                (s * 0.155, -6.39, 5.616, 0.224, 0.254),
            ],
            14,
        )

    def drape(sections, lower=False):
        rows = []
        for z, x, y, w, d in smooth(sections, 9):
            row = []
            for j in range(72):
                a = tau * j / 72
                u, v = cos(a), sin(a)
                h = (z - sections[0][0]) / (sections[-1][0] - sections[0][0])
                knee = exp(-(((z - 4.771) / 0.49) ** 2) - ((u - 0.456) / 0.46) ** 2)
                wf = (
                    1
                    + (0.067 if lower else 0.025) * cos(13 * a + h * 3.804)
                    + 0.021 * sin(21 * a + 2 * h)
                )
                depth = 0.012 * cos(16 * a + 3 * h)
                if lower:
                    wave = 0.038 * cos(12 * a + 3.45 * h + 4 * knee)
                    height = z + 0.072 * cos(6 * a) * (1 - h)
                else:
                    phase = (
                        34 * h
                        + 5.23 * u * u
                        - 3.19 * u
                        + 2.67 * cos(11 * h + u * 1.6)
                        + 2.1 * knee
                    )
                    wave = (
                        0.044
                        * (sin(phase) + 0.25 * cos(2 * phase))
                        * min(1, 5 * (1 - h))
                    )
                    height = z + (0.045 * cos(6 * a) + 0.17 * max(0, u)) * (1 - h) ** 5
                q = (0.142 if lower else 0.204) * knee + wave
                row.append(
                    (x + w * u * wf, y + v * (d * wf + depth + max(0, v) * q), height)
                )
            rows.append(row)
        loft(b, rows, PAT)
        wire(b, rows[0] + rows[0][:1], 0.031, EDGE, 6, 1)

    drape(
        [
            (1.31, 0, -6.764, 0.728, 0.833),
            (2.764, -0.146, -6.726, 0.691, 0.655),
            (3.943, -0.106, -6.643, 0.597, 0.522),
            (4.415, -0.04, -6.493, 0.481, 0.437),
            (4.856, 0, -6.416, 0.473, 0.472),
            (5.473, 0, -6.423, 0.371, 0.36),
        ],
        True,
    )
    drape(
        [
            (4.649, 0, -6.464, 0.547, 0.53),
            (4.966, -0.008, -6.447, 0.53, 0.483),
            (5.346, -0.025, -6.449, 0.463, 0.429),
            (5.645, -0.04, -6.426, 0.392, 0.333),
            (5.931, -0.051, -6.451, 0.343, 0.285),
            (6.172, -0.046, -6.453, 0.366, 0.334),
            (6.351, -0.025, -6.424, 0.42, 0.356),
            (6.508, 0.0, -6.419, 0.484, 0.413),
            (6.686, 0.009, -6.411, 0.454, 0.352),
            (6.826, 0.023, -6.403, 0.491, 0.283),
            (6.949, 0.024, -6.399, 0.324, 0.19),
            (6.986, 0.024, -6.395, 0.142, 0.144),
        ]
    )
    # A continuous pleated mantle crossing the chest, pinned on each shoulder.
    cloth = []
    for j in range(26):
        t = j / 25
        row = []
        for i in range(48):
            a = tau * i / 48
            x = -0.449 + 0.897 * t
            z = (
                6.874
                - 0.297 * sin(pi * t) ** 1.117
                - 0.053 * t
                + 0.172 * sin(a) * (0.372 + 0.75 * sin(pi * t))
            )
            y = -6.325 + 0.366 * sin(pi * t) ** 0.857 + 0.063 * cos(a)
            y += 0.029 * sin(14 * a + 0.87 * cos(4.31 * t)) * cos(a)
            row.append((x, y, z))
        cloth.append(row)
    loft(b, cloth, PAT)

    hoop(b, (-0.05, -6.45, 5.962), Z, 0.371, 0.039, EDGE, 32, 0.812)
    sweep(
        b,
        [
            (0.014, -6.425, 6.829, 0.229, 0.204),
            (0.031, -6.421, 7.011, 0.141, 0.15),
            (0.025, -6.411, 7.196, 0.133, 0.132),
            (0.02, -6.406, 7.309, 0.149, 0.153),
        ],
        16,
    )
    a = len(b.verts)
    face(b, False)
    b.verts[a:] = [tuple(Vector(pt) * 1.199) for pt in b.verts[a:]]
    spin(b, a, (0.028, -6.382, 7.329), 0.126, 0.067, -0.117)
    hand = Vector((1.093, -5.854, 8.05))
    bridle = Vector((-1.597, -5.714, 6.356))
    arm(b, (0.389, -6.421, 6.841), (0.946, -6.161, 7.286), hand, 1, True)
    arm(b, (-0.394, -6.409, 6.784), (-1.063, -6.213, 6.488), bridle, -1, True)
    for s in (-1, 1):
        stud(b, (s * 0.418, -6.203, 6.786), 0.087)
    wings(b)
    standard(b, hand, ornament)
    # Obliquely held laurel wreath.
    c = bridle + Vector((-0.229, 0.083, -0.132))
    a = len(b.verts)
    hoop(b, (0, 0, 0), Z, 0.282, 0.043, PAT, 28, 0.912)
    for j in range(24):
        t = tau * j / 24
        x, y = cos(t), sin(t)
        for k in (-1, 1):
            leaf(
                b,
                (x * 0.281, y * 0.261, 0.021),
                (
                    (0.281 + 0.047 * k) * cos(t + 0.382),
                    (0.261 + 0.047 * k) * sin(t + 0.382),
                    0.041,
                ),
                0.037,
                0.018,
                Vector((x, y, 0)),
                EDGE,
            )
    spin(b, a, c, -0.282, -0.477, 0.508)


def build_parts():
    """Return the copper group and detachable eagle with the same local datum."""
    b = Batch()
    for j in (-3, -2, -1, 1, 2, 3):
        jaw = horse(b, j)
        if abs(j) == 3:
            guard(b, j // 3, jaw)
    cart(b)
    finial = Batch()
    victory(b, finial)
    pts = b.verts + finial.verts
    xmin, ymin, _ = map(min, zip(*pts))
    xmax, ymax, zmax = map(max, zip(*pts))
    for part in (b, finial):
        part.verts = [
            (
                x * 7.81 / (xmax if x > 0 else -xmin),
                (y - ymax) * 9.59 / (ymax - ymin),
                z * 9.94 / zmax,
            )
            for x, y, z in part.verts
        ]
    return b, finial


def build(ornament=True):
    group, finial = build_parts()
    if ornament:
        i = len(group.verts)
        group.verts.extend(finial.verts)
        group.faces.extend(tuple(j + i for j in face) for face in finial.faces)
        group.slots.extend(finial.slots)
    return group
