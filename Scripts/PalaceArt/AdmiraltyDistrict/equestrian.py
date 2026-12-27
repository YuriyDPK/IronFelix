"""IronFelix horse anatomy rearticulated for the Senate Square bronze."""

from math import sin, cos, pi, tau
from mathutils import Vector, Matrix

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
    step = sin(2.117 * j)
    yaw = side * (0.26, 0.108, 0.863)[k] + 0.09 * step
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
        horse_leg(b, s, True, False, 0.62 * s)
        horse_leg(b, s, False, True, 0.31 * s)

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
    head = len(b.verts)
    horse_head(b)
    origin = (0.137 * side, -0.022, 3.391 + 0.042 * step)
    spin(b, head, origin, -yaw, step * 0.09, 0.114 * step)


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
