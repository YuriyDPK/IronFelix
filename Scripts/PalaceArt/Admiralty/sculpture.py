"""Admiralty, December 1917. Original sculptural studies, see AdmiraltySculpture.md.

All figures face +Y, dimensions in metres. Only closed lofts, swept profiles and
modelled drapery. No reference images or external meshes are runtime inputs.
"""

from math import cos, sin, tau, pi, exp, hypot
from modules import Batch

STONE = "Marble"
STUCCO = "Carving"


def mix(a, b, u):
    return tuple(i + u * (j - i) for i, j in zip(a, b))


def plus(a, b):
    return tuple(i + j for i, j in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y * w - z * v, z * u - x * w, x * v - y * u


def unit(a):
    d = hypot(*a)
    return tuple(i / d for i in a)


def frame(b, src, xyz=(0, 0, 0), yaw=0, tilt=0, scale=(1, 1, 1), lean=0, slot=None):
    """Tilt in XZ, nod about X and then turn about vertical."""
    ca, sa, ct, st, cl, sl = (
        cos(yaw),
        sin(yaw),
        cos(tilt),
        sin(tilt),
        cos(lean),
        sin(lean),
    )
    x0, y0, z0 = xyz
    start = len(b.verts)
    for x, y, z in src.verts:
        x, z = ct * x + st * z, ct * z - st * x
        y, z = cl * y - sl * z, cl * z + sl * y
        b.verts.append(
            (
                x0 + scale[0] * (ca * x - sa * y),
                y0 + scale[1] * (ca * y + sa * x),
                z0 + scale[2] * z,
            )
        )
    reverse = scale[0] * scale[1] * scale[2] < 0
    for f in src.faces:
        b.faces.append(tuple(i + start for i in (f[::-1] if reverse else f)))
    b.slots.extend(src.slots if slot is None else [slot] * len(src.faces))


def fit(b, w=None, h=None, depth=None, center=True):
    """Constrain elevation without affecting the surveyed axis of a pair."""
    (x0, x1), (y0, y1), (z0, z1) = [(min(q), max(q)) for q in zip(*b.verts)]
    vertical = h / (z1 - z0) if h else 1
    lateral = w / (x1 - x0) if w else vertical
    d = depth / (y1 - y0) if depth else vertical
    b.verts = [
        (
            (x - ((x0 + x1) / 2 if center else 0)) * lateral,
            (y - y0) * d - 0.02 if depth else (y - (y0 + y1) / 2) * d,
            (z - z0) * vertical,
        )
        for x, y, z in b.verts
    ]
    return b


def loft(b, rings, mat=STONE):
    n = len(rings[0])
    faces = []
    for j in range(len(rings) - 1):
        for i in range(n):
            x = j * n + i
            y = j * n + (i + 1) % n
            faces.append((x, y, y + n, x + n))
    # Centre fans keep non-planar end cuts triangulable.
    pts = [p for r in rings for p in r]
    for j, flip in ((0, True), (len(rings) - 1, False)):
        anchor = len(pts)
        pts.append(tuple(sum(q) / n for q in zip(*rings[j])))
        for i in range(n):
            tri = (j * n + i, j * n + (i + 1) % n, anchor)
            faces.append(tri[::-1] if flip else tri)
    b.add(pts, faces, mat)


def shape(b, rows, n=12, mod=None, mat=STONE):
    rings = []
    for row in rows:
        z, x, y, a, d, *rest = row
        r = []
        for i in range(n):
            t = tau * i / n
            u, v = cos(t), sin(t)
            p = (x + a * u, y + d * v, z)
            r.append(mod(t, p, *rest) if mod else p)
        rings.append(r)
    loft(b, rings, mat)


def bud(b, p, size, n=8, m=5, mat=STONE):
    x, y, z = p
    a, d, h = size
    shape(
        b,
        [
            (z + h * sin(t), x, y, a * cos(t), d * cos(t))
            for t in ((i / (m - 1) - 0.5) * 2.85 for i in range(m))
        ],
        n,
        mat=mat,
    )


def sweep(b, path, r, n=7, flat=1, mat=STONE):
    """Sections transported along a centreline. Radii can vary along it."""
    rings = []
    axis = None
    for i, p in enumerate(path):
        start, end = path[max(0, i - 1)], path[min(i + 1, len(path) - 1)]
        forward = unit(tuple(k - j for k, j in zip(end, start)))
        if axis is None:
            axis = (0, 1, 0) if abs(forward[1]) < 0.9 else (0, 0, 1)
        right = unit(cross(axis, forward))
        axis = cross(forward, right)
        a = r[i] if isinstance(r, (list, tuple)) else r
        rings.append(
            [
                tuple(
                    x + a * (v * cos(t) + flat * w * sin(t))
                    for x, v, w in zip(p, right, axis)
                )
                for t in (tau * j / n for j in range(n))
            ]
        )
    loft(b, rings, mat)


def fold(b, path, r, n=7, flat=1, mat=STONE):
    """Round off deep folds, retaining hard edges only at their ends."""
    points = [path[0]]
    radii = [r[0]]
    for i in range(1, len(path) - 1):
        for j in (i - 1, i + 1):
            points.append(mix(path[i], path[j], 0.258))
            radii.append(r[i] * 0.742 + r[j] * 0.258)
    sweep(b, points + [path[-1]], radii + [r[-1]], n, flat, mat)


def coronal(b, x, y, z, rx, ry, r, slant=0, n=22):
    path = [
        (x + rx * cos(t), y + ry * sin(t), z + slant * cos(t))
        for t in (tau * i / n for i in range(n + 1))
    ]
    sweep(b, path, r, 6)


def hair_and_face(fine=True, beard=False, diadem=True):
    """Jaw, cheekbones, brow and bridge follow one continuous cranial surface."""
    b = Batch()
    rows = [
        (-0.213, 0.094, 0.048, 0.067),
        (-0.19, 0.075, 0.096, 0.107),
        (-0.14, 0.033, 0.145, 0.145),
        (-0.094, 0.018, 0.17, 0.158),
        (-0.041, 0.01, 0.183, 0.182),
        (0.002, 0.006, 0.185, 0.165),
        (0.052, 0.007, 0.188, 0.186),
        (0.11, 0.001, 0.192, 0.19),
        (0.17, 0.0, 0.16, 0.157),
        (0.208, 0.0, 0.075, 0.07),
    ]

    def chisel(t, p):
        x, y, z = p
        u = abs(x)
        if sin(t) > 0.2:
            y += 0.035 * exp(-(((u - 0.1) / 0.05) ** 2) - ((z + 0.05) / 0.05) ** 2)
            y -= 0.028 * exp(-(((u - 0.079) / 0.04) ** 2) - (z / 0.025) ** 2)
        return x, y, z

    shape(b, [(z, 0, y, a, d) for z, y, a, d in rows], 22 if fine else 11, chisel)
    shape(
        b,
        [
            (-0.086, 0, 0.187, 0.024, 0.022),
            (-0.069, 0, 0.19, 0.04, 0.043),
            (-0.052, 0, 0.202, 0.03, 0.048),
            (0.058, 0, 0.175, 0.023, 0.022),
        ],
        8 if fine else 5,
    )
    for s in (-1, 1):
        sweep(
            b,
            [
                (s * 0.028, 0.185, 0.025),
                (s * 0.058, 0.187, 0.042),
                (s * 0.105, 0.159, 0.05),
                (s * 0.15, 0.105, 0.032),
            ],
            [0.009, 0.019, 0.016, 0.005],
            7 if fine else 4,
        )
        bud(b, (s * 0.075, 0.158, -0.001), (0.043, 0.024, 0.02), 8 if fine else 5, 4)
        if fine:
            for k in (-1, 1):
                sweep(
                    b,
                    [
                        (s * x, y, z * k)
                        for x, y, z in [
                            (0.028, 0.181, 0.001),
                            (0.061, 0.184, 0.016),
                            (0.09, 0.175, 0.015),
                            (0.123, 0.14, 0.001),
                        ]
                    ],
                    [0.006, 0.009, 0.009, 0.004],
                    6,
                )
            bud(b, (s * 0.077, 0.18, -0.002), (0.012, 0.006, 0.013), 6, 4)
            bud(b, (s * 0.181, 0.003, -0.02), (0.027, 0.047, 0.061))
            bud(b, (s * 0.029, 0.198, -0.067), (0.017, 0.02, 0.014))
        sweep(
            b,
            [(s * 0.05, 0.166, -0.119), (s * 0.018, 0.183, -0.108), (0, 0.187, -0.113)],
            [0.005, 0.013, 0.01],
            5,
        )
    sweep(
        b,
        [(-0.05, 0.166, -0.12), (0, 0.183, -0.132), (0.05, 0.166, -0.12)],
        [0.005, 0.014, 0.005],
        6,
    )
    bud(b, (0, -0.055, 0.084), (0.227, 0.23, 0.186), 14 if fine else 8, 6)
    for s in (-1, 1):
        for j in range(4 if fine else 2):
            sweep(
                b,
                [
                    (s * 0.008, 0.174 - j * 0.026, 0.126 + j * 0.039),
                    (s * 0.081, 0.186 - j * 0.025, 0.096 + j * 0.041),
                    (s * 0.16, 0.152 - j * 0.012, 0.086 + j * 0.037),
                    (s * 0.208, 0.07, 0.043 + j * 0.037),
                    (s * 0.205, -0.078, 0.005 + j * 0.036),
                    (s * 0.073, -0.23, 0.035 + j * 0.023),
                ],
                [0.019, 0.031, 0.047, 0.036, 0.045, 0.02],
                7 if fine else 4,
            )
        if fine:
            for j in range(3):
                x = s * (0.157 + 0.019 * j)
                sweep(
                    b,
                    [
                        (x, 0.112 - 0.046 * j, 0.083),
                        (x + 0.018 * s, 0.105 - 0.046 * j, 0.04),
                        (x, 0.086 - 0.04 * j, 0.004),
                        (x + 0.014 * s, 0.086 - 0.038 * j, -0.015),
                    ],
                    [0.019, 0.032, 0.02, 0.009],
                    6,
                )
    if diadem:
        if fine:
            coronal(b, 0, -0.011, 0.133, 0.216, 0.213, 0.015)
        bud(b, (0, -0.198, 0.161), (0.115, 0.148, 0.098), 9 if fine else 6)
    if beard:
        for i in range(-3, 4, 1 if fine else 3):
            q = i / 3
            sweep(
                b,
                [
                    (0.134 * q, 0.142 - 0.064 * q * q, -0.067),
                    (0.151 * q, 0.177 - 0.07 * q * q, -0.165),
                    (0.139 * q, 0.185 - 0.04 * q * q, -0.244 + 0.037 * abs(q)),
                    (0.096 * q + 0.026 * sin(i), 0.145, -0.352 + 0.073 * abs(q)),
                ],
                [0.014, 0.048, 0.042, 0.006],
                6 if fine else 3,
            )
    return b


def arm(b, a, e, h, tip, fine=False):
    """Deltoid, biceps, elbow, forearm, wrist, palm and fingers."""
    bud(b, mix(a, e, 0.114), (0.141, 0.143, 0.152), 8 if fine else 5, 5 if fine else 4)
    sweep(
        b,
        [
            a,
            mix(a, e, 0.18),
            mix(a, e, 0.51),
            mix(a, e, 0.86),
            e,
            mix(e, h, 0.19),
            mix(e, h, 0.47),
            mix(e, h, 0.9),
            h,
        ],
        [0.137, 0.159, 0.129, 0.094, 0.097, 0.109, 0.092, 0.057, 0.058],
        12 if fine else 7,
    )
    bud(b, h, (0.061, 0.062, 0.059), 7 if fine else 5, 4)
    sweep(
        b,
        [h, mix(h, tip, 0.28), mix(h, tip, 0.58), tip],
        [0.064, 0.093, 0.083, 0.018],
        8 if fine else 6,
        0.55,
    )
    if fine:
        for i in range(4):
            off = (i - 1.5) * 0.039
            sweep(
                b,
                [
                    plus(mix(h, tip, 0.38), (off, 0, 0)),
                    plus(mix(h, tip, 0.77), (off, 0, 0.012)),
                    plus(tip, (off * 1.25, -0.016, -0.025 * abs(i - 1.5))),
                ],
                [0.022, 0.02, 0.013],
                6,
            )
        k = -1 if a[0] > 0 else 1
        sweep(
            b,
            [
                h,
                plus(mix(h, tip, 0.3), (k * 0.088, 0, 0.01)),
                plus(mix(h, tip, 0.58), (k * 0.135, -0.024, 0.004)),
            ],
            [0.04, 0.033, 0.018],
            6,
        )


def chest(b, fine=True, male=False):
    """Trunk in canonical standing pose. Shoulder height 3, hips 1.83."""

    def contour(t, p):
        x, y, z = p
        u = abs(x)
        if sin(t) > 0:
            y += 0.091 * exp(-(((u - 0.162) / 0.121) ** 2) - ((z - 2.67) / 0.135) ** 2)
            y -= 0.02 * exp(-((u / 0.042) ** 2) - ((z - 2.74) / 0.26) ** 2)
        return x * (1.12 if male else 1), y, z

    shape(
        b,
        [
            (1.69, 0, 0, 0.32, 0.195),
            (1.85, 0, 0, 0.365, 0.238),
            (2.12, -0.012, 0, 0.305, 0.217),
            (2.29, -0.019, 0, 0.278, 0.215),
            (2.52, 0, 0.01, 0.321, 0.235),
            (2.58, 0, 0.02, 0.338, 0.228),
            (2.656, 0, 0.025, 0.365, 0.228),
            (2.721, 0, 0.014, 0.379, 0.222),
            (2.8, 0, 0.007, 0.395, 0.216),
            (2.925, 0, 0, 0.427, 0.207),
            (3.012, 0, 0, 0.4, 0.178),
            (3.075, 0, 0, 0.19, 0.146),
            (3.135, 0, 0.027, 0.133, 0.131),
            (3.31, 0, 0.048, 0.125, 0.139),
        ],
        30 if fine else 11,
        contour,
    )


def gown(b, variant=0, fine=True):
    """Peplos with tubular pleats tightening into the cincture."""

    def fall(t, p, wave, amount):
        x, y, z = p
        a = 11 * t + variant * 1.1 + wave + 0.49 * sin(4 * t + wave)
        r = amount * (
            0.78 * sin(a) + 0.21 * cos(2 * a + 0.5) + 0.39 * sin(4 * t + wave)
        )
        return x + r * cos(t), y + r * sin(t), z + 0.025 * sin(4 * t + wave)

    shape(
        b,
        [
            (0.025, 0.004, -0.06, 0.407, 0.323, 0.52, 0.057),
            (0.178, 0.014, -0.068, 0.392, 0.304, 0.45, 0.054),
            (0.455, 0.032, -0.062, 0.375, 0.264, 0.344, 0.052),
            (0.913, 0.056, -0.035, 0.358, 0.25, 0.102, 0.049),
            (1.36, 0.018, 0.012, 0.354, 0.267, -0.59, 0.042),
            (1.72, -0.03, 0.026, 0.419, 0.298, -0.88, 0.038),
            (1.87, -0.017, 0.02, 0.425, 0.281, -1.02, 0.051),
            (2.05, 0.017, 0.018, 0.371, 0.266, -0.93, 0.038),
            (2.38, 0, 0.017, 0.331, 0.24, -0.56, 0.026),
            (2.49, 0, 0.021, 0.347, 0.257, -0.64, 0.022),
            (2.54, 0, 0.025, 0.363, 0.274, -0.7, 0.036),
        ],
        60 if fine else 24,
        fall,
    )
    coronal(b, 0, 0.018, 2.447, 0.354, 0.262, 0.04, 0.021, 20 if fine else 11)
    for i in range(4 if fine else 2):
        pts = []
        for j in range(11):
            a = pi * (0.05 + 0.9 * j / 10)
            pts.append(
                (
                    0.401 * cos(a) - 0.025,
                    0.028 + 0.291 * sin(a),
                    1.996
                    - 0.142 * i
                    - (0.183 + 0.06 * i) * sin(a)
                    + (0.118 + 0.026 * i) * cos(a),
                )
            )
        fold(
            b,
            pts,
            [
                0.018,
                0.042,
                0.062,
                0.059,
                0.057,
                0.049,
                0.048,
                0.049,
                0.048,
                0.034,
                0.013,
            ],
            7 if fine else 4,
        )
    if fine:
        for i in range(4):
            path = [
                (0.33, 0.07, 2.455),
                (0.222 - 0.037 * i, 0.248 + 0.019 * i, 2.38 - 0.038 * i),
                (0.036 - 0.03 * i, 0.281 + 0.012 * i, 2.26 - 0.052 * i),
                (-0.172, 0.22 + 0.012 * i, 2.29 - 0.024 * i),
                (-0.302 + 0.028 * i, 0.152 + 0.011 * i, 2.446),
            ]
            fold(b, path, [0.012, 0.025, 0.023, 0.021, 0.01])


def mantle(b, s, fine=True):
    """Shoulder cloth flowing from one raised arm to the plinth."""

    def flutes(t, p):
        x, y, z = p
        a = sin(7 * t + z * 0.8) * 0.047
        return x + cos(t) * a, y + sin(t) * a, z

    shape(
        b,
        [
            (0.025, 0.444 * s, -0.138, 0.244, 0.269),
            (0.17, 0.436 * s, -0.144, 0.203, 0.212),
            (0.824, 0.415 * s, -0.158, 0.183, 0.193),
            (1.477, 0.49 * s, -0.08, 0.184, 0.236),
            (1.931, 0.469 * s, 0.036, 0.159, 0.246),
            (2.468, 0.431 * s, 0.054, 0.123, 0.208),
            (2.845, 0.397 * s, 0.062, 0.146, 0.207),
            (3.064, 0.419 * s, 0.022, 0.15, 0.167),
            (3.179, 0.481 * s, 0, 0.087, 0.085),
        ],
        34 if fine else 16,
        flutes,
    )
    for i in range(3 if fine else 1):
        fold(
            b,
            [
                (s * (0.24 + 0.085 * i), -0.062, 3.126),
                (s * (0.258 + 0.083 * i), 0.161, 3.071),
                (s * (0.288 + 0.086 * i), 0.22, 2.91),
                (s * (0.348 + 0.07 * i), 0.256, 2.434),
                (s * (0.328 + 0.075 * i), 0.291, 1.763),
                (s * (0.287 + 0.082 * i), 0.24, 1.255),
                (s * (0.359 + 0.085 * i), 0.173, 0.826),
                (s * (0.478 + 0.075 * i), 0.153, 0.086),
            ],
            [0.037, 0.061, 0.066, 0.059, 0.05, 0.058, 0.043, 0.018],
            8 if fine else 4,
        )


def foot(b, p, yaw, fine=True):
    q = Batch()
    shape(
        q,
        [
            (0.006, 0, 0.096, 0.117, 0.244),
            (0.065, 0, 0.104, 0.123, 0.24),
            (0.108, 0, 0.056, 0.117, 0.21),
            (0.156, 0, 0.026, 0.092, 0.146),
            (0.222, 0, 0, 0.081, 0.094),
        ],
        10 if fine else 7,
    )
    if fine:
        for i in range(5):
            bud(
                q,
                ((i - 2) * 0.044, 0.337 - 0.016 * i, 0.049),
                (0.029 - i * 0.002, 0.071 - i * 0.005, 0.048 - i * 0.004),
                6,
                4,
            )
    frame(b, q, p, yaw)


def nymphs():
    b = Batch()
    b.add(
        [
            (x, y, z)
            for z in [0, 0.148]
            for x, y in [
                (-1.38, -1.4),
                (1.38, -1.4),
                (1.4, -1.38),
                (1.4, 1.38),
                (1.38, 1.4),
                (-1.38, 1.4),
                (-1.4, 1.38),
                (-1.4, -1.38),
            ]
        ],
        [tuple(reversed(range(8))), tuple(range(8, 16))]
        + [(i, (i + 1) % 8, (i + 1) % 8 + 8, i + 8) for i in range(8)],
        STONE,
    )
    for i, angle in enumerate([-0.151, 1.911, -2.196]):
        q = Batch()
        s = 1 if i != 1 else -1
        chest(q)
        gown(q, i)
        mantle(q, s)
        # One knee breaks the hem. Turned foot advances slightly beyond the stola.
        x = -0.151 * s
        sweep(
            q,
            [
                (x, 0.297, 0.127),
                (x, 0.261, 0.287),
                (x, 0.209, 0.649),
                (x, 0.226, 0.818),
                (x, 0.269, 1.015),
                (x, 0.204, 1.177),
                (x, 0.09, 1.512),
            ],
            [0.078, 0.088, 0.149, 0.143, 0.126, 0.159, 0.178],
            12,
        )
        foot(q, (x, 0.274, 0.006), 0.243 * s)
        for k in range(3):
            sweep(
                q,
                [
                    (x + 0.19 * s, 0.128, 0.568 + 0.122 * k),
                    (x + 0.138 * s, 0.269, 0.932 + 0.098 * k),
                    (x + 0.086 * s, 0.383, 1.034 + 0.093 * k),
                    (x, 0.393, 1.073 + 0.102 * k),
                    (x - 0.095 * s, 0.359, 1.066 + 0.093 * k),
                    (x - 0.158 * s, 0.25, 0.961 + 0.102 * k),
                    (x - 0.171 * s, 0.074, 0.72 + 0.077 * k),
                ],
                [0.012, 0.05, 0.058, 0.053, 0.041, 0.039, 0.017],
                7,
            )
        frame(
            q,
            hair_and_face(),
            (0, 0.153, 3.288),
            (0.117, -1.042, 1.134)[i],
            -0.16 * s,
            lean=-0.281,
        )
        for k in (-1, 1):
            high = k == s
            wrist = (
                k * (0.61 if high else 0.703),
                -0.067 if high else -0.211,
                3.727 if high else 3.529,
            )
            tip = (
                k * (0.634 if high else 0.707),
                -0.108 if high else -0.192,
                4.004 if high else 3.823,
            )
            shoulder = (k * 0.329, 0.0, 2.974)
            elbow = (
                k * (0.767 if high else 0.808),
                -0.094 if high else -0.21,
                3.243 if high else 3.107,
            )
            if i:
                # The two rear figures each support the globe from underneath
                # with one arm. The other hand extends around its equator.
                if not high:
                    elbow = (0.504 * k, -0.365, 2.77)
                    wrist = (0.162 * k, -0.814, 2.813)
                    tip = (0.063 * k, -1.065, 2.83)
                else:
                    elbow = (0.861 * k, 0.173, 3.14)
                    wrist = (0.749 * k, 0.061, 3.577)
                    tip = (0.77 * k, 0.081, 3.847)
            arm(q, shoulder, elbow, wrist, tip, True)
        frame(
            b,
            q,
            (-0.946 * sin(angle), 0.946 * cos(angle), 0.134),
            angle + (0, -0.34, 0.33)[i],
        )
    # Inclined double fillet as seen on the stone globe, with narrow bands
    # crossing the lower hemisphere. No inferred zodiac appliqués.
    g = Batch()
    levels = [-1.555 + i * 3.11 / 30 for i in range(31)]
    for centre in (-0.351, 0.061):
        levels = [i for i in levels if abs(i - centre) > 0.064]
        levels.extend([centre + x for x in (-0.061, -0.053, 0.052, 0.059)])
    rings = []
    for a in sorted(levels):
        r = 1.069 + (0.012 if min(abs(a + 0.351), abs(a - 0.061)) < 0.055 else 0)
        rings.append(
            [
                (r * cos(a) * cos(t), r * cos(a) * sin(t), r * sin(a))
                for t in (tau * i / 52 for i in range(52))
            ]
        )
    loft(g, rings, "Globe")
    frame(b, g, (0, 0, 3.931), tilt=0.514)
    # Keep the axis of the stone slab fixed despite asymmetry of the figures.
    scale = 5 / max(z for _, _, z in b.verts)
    b.verts = [(x, y, z * scale) for x, y, z in b.verts]
    return b


def mask(i):
    """Siniaver, plate XXXIII. Lower masks have trailing hair, upper ones ray crowns."""
    q = hair_and_face(False, bool(i % 2), False)
    b = Batch()
    frame(b, q, scale=(0.86, 0.47, 1), slot=STUCCO)
    if i < 2:
        for s in (-1, 1):
            sweep(
                b,
                [
                    (s * 0.034, 0.074, 0.198),
                    (s * 0.108, 0.082, 0.141),
                    (s * 0.163, 0.056, 0.076),
                    (s * 0.181, 0.04, -0.043),
                    (s * 0.173, 0.037, -0.163),
                    (s * 0.144, 0.06, -0.279),
                ],
                [0.021, 0.039, 0.037, 0.036, 0.028, 0.007],
                5,
                mat=STUCCO,
            )
        if i == 0:
            sweep(
                b,
                [
                    (-0.13, 0.027, -0.179),
                    (-0.071, 0.068, -0.239),
                    (0.018, 0.074, -0.251),
                    (0.081, 0.059, -0.211),
                    (0.119, 0.031, -0.163),
                ],
                [0.014, 0.023, 0.024, 0.021, 0.014],
                5,
                mat=STUCCO,
            )
    else:
        for j in range(-3, 4):
            t = 0.368 * j
            sweep(
                b,
                [
                    (0.187 * sin(t), 0.063, 0.043 + 0.169 * cos(t)),
                    (0.249 * sin(t), 0.035, 0.051 + 0.26 * cos(t)),
                ],
                [0.046, 0.011],
                3,
                mat=STUCCO,
            )
        sweep(
            b,
            [
                (0.197 * sin(0.369 * j), 0.077, 0.051 + 0.146 * cos(0.369 * j))
                for j in range(-3, 4)
            ],
            0.023,
            4,
            mat=STUCCO,
        )
        if i == 2:
            for j in range(2):
                sweep(
                    b,
                    [
                        (
                            0.139 * cos(t),
                            0.034 + 0.043 * sin(t),
                            -0.061 - (0.185 + j * 0.077) * sin(t),
                        )
                        for t in (k * pi / 5 for k in range(6))
                    ],
                    0.016,
                    3,
                    mat=STUCCO,
                )
    return fit(b, h=0.4, depth=0.17)


def helmet(b, fine=True):
    shape(
        b,
        [
            (0.014, 0, 0.0, 0.242, 0.261),
            (0.079, 0, 0, 0.247, 0.249),
            (0.153, 0, -0.013, 0.217, 0.227),
            (0.251, 0, -0.023, 0.15, 0.166),
            (0.276, 0, -0.052, 0.044, 0.059),
        ],
        18 if fine else 9,
    )
    coronal(b, 0, 0, 0.064, 0.239, 0.252, 0.024, n=14)
    sweep(
        b,
        [(0, -0.247, 0.111), (0, -0.184, 0.285), (0, 0.047, 0.374), (0, 0.181, 0.346)],
        [0.028, 0.055, 0.05, 0.024],
        6,
    )
    for i in range(10 if fine else 5):
        a = pi * (i / (9 if fine else 4) - 0.35)
        sweep(
            b,
            [
                (0, -0.053 + 0.221 * sin(a), 0.087 + 0.221 * cos(a)),
                (0, -0.054 + 0.305 * sin(a), 0.109 + 0.301 * cos(a)),
                (0, -0.111 + 0.337 * sin(a), 0.121 + 0.332 * cos(a)),
            ],
            [0.017, 0.043, 0.03],
            5,
        )


def mantle_sash(b, fine=True):
    for i in range(4 if fine else 2):
        a = i * (1 if fine else 2)
        fold(
            b,
            [
                (0.412, 0.027, 3.051),
                (0.283, 0.211, 3.035 - 0.071 * a),
                (0.039, 0.267, 2.946 - 0.105 * a),
                (-0.184, 0.285, 2.921 - 0.144 * a),
                (-0.384, 0.225, 2.97 - 0.105 * a),
                (-0.437, 0.032, 3.021 - 0.049 * a),
            ],
            [0.025, 0.063, 0.071, 0.061, 0.049, 0.021],
            8 if fine else 5,
        )
    bud(b, (0.331, 0.193, 3.032), (0.079, 0.045, 0.079))


def warrior(variant=0):
    """Seated warriors. Individual identities and poses are uncertain."""
    b = Batch()
    q = Batch()
    chest(q, male=True)
    mantle_sash(q)
    coronal(q, 0, 0, 2.235, 0.355, 0.234, 0.051)
    head = hair_and_face(True, variant in (1, 3), False)
    helmet(head)
    gaze = (-0.737, 0.47, 0.058, -0.36)[variant]
    frame(q, head, (0, 0.024, 3.313), gaze, lean=(-0.06, 0.082, -0.18, 0.015)[variant])
    wrist, fingers = [
        ((0.379, 0.647, 2.048), (0.199, 0.711, 2.091)),
        ((0.357, 0.467, 2.636), (0.174, 0.437, 2.713)),
        ((0.533, 0.728, 2.175), (0.423, 0.865, 2.081)),
        ((0.201, 0.469, 2.213), (0.021, 0.482, 2.31)),
    ][variant]
    arm(
        q,
        (0.392, 0, 2.958),
        (0.718, 0.117, 2.297),
        wrist,
        fingers,
        True,
    )
    arm(
        q,
        (-0.394, 0, 2.958),
        (-0.792, 0.074, 2.441),
        (-0.631, 0.55, 2.709),
        (-0.641, 0.715, 2.631),
        True,
    )
    for i in range(7):
        a = i * pi / 7
        sweep(
            q,
            [
                (0.44 + 0.084 * cos(a), 0.131 * sin(a), 2.99),
                (0.519 + 0.124 * cos(a), 0.036 + 0.137 * sin(a), 2.827),
                (0.622 + 0.13 * cos(a), 0.089 + 0.162 * sin(a), 2.62),
            ],
            [0.039, 0.046, 0.043],
            6,
        )
    frame(b, q, (0, -0.323, -0.584))

    # Rock seat, cascading mantle hanging behind, and stacked leather skirt strips.
    def crag(t, p):
        x, y, z = p
        return x + 0.033 * cos(7 * t + z), y + 0.059 * sin(10 * t + 0.3 * z), z

    shape(
        b,
        [
            (0.021, 0, -0.235, 0.753, 0.57),
            (0.283, 0, -0.245, 0.699, 0.524),
            (0.728, 0, -0.226, 0.628, 0.477),
            (0.886, 0, -0.251, 0.696, 0.521),
            (1.277, 0, -0.239, 0.642, 0.403),
            (1.347, 0, -0.256, 0.476, 0.394),
        ],
        30,
        crag,
    )
    shape(
        b,
        [
            (0.025, 0, -0.568, 0.695, 0.304),
            (0.329, 0, -0.566, 0.581, 0.253),
            (1.331, 0, -0.595, 0.54, 0.196),
            (2.018, 0, -0.611, 0.563, 0.174),
            (2.326, 0, -0.51, 0.497, 0.176),
            (2.454, 0, -0.437, 0.365, 0.162),
        ],
        37,
        crag,
    )
    for s in (-1, 1):
        x = s * 0.375
        y = 0.802 + (0.123, -0.184, 0.018, 0.212)[variant] * s
        sweep(
            b,
            [
                (s * 0.158, -0.349, 1.211),
                (s * 0.23, -0.063, 1.275),
                (x, 0.249, 1.263),
                (x, 0.509, 1.162),
                (x, 0.575, 1.057),
                (x, 0.591, 0.826),
                (x, y * 0.82, 0.578),
                (x, y, 0.219),
                (x, y, 0.121),
            ],
            [0.243, 0.258, 0.234, 0.2, 0.16, 0.173, 0.166, 0.095, 0.102],
            13,
        )
        foot(b, (x, y, 0), -0.117 * s)
        for i in range(3):
            coronal(
                b,
                x,
                y - 0.044 * i,
                0.221 + 0.086 * i,
                0.112 + 0.019 * i,
                0.104 + 0.018 * i,
                0.017,
                s * 0.035,
                14,
            )
        for i in range(6):
            a = pi * i / 5
            sweep(
                b,
                [
                    (x + 0.191 * cos(a), -0.21, 1.33 + 0.14 * sin(a)),
                    (x + 0.211 * cos(a), 0.086, 1.276 + 0.209 * sin(a)),
                    (x + 0.223 * cos(a), 0.331, 1.223 + 0.232 * sin(a)),
                ],
                [0.046, 0.081, 0.071],
                6,
            )
    # Round shield held nearly edge-on.
    d = Batch()
    shape(
        d,
        [
            (-0.074, 0, 0, 0.267, 0.267),
            (-0.035, 0, 0, 0.734, 0.734),
            (0.039, 0, 0, 0.735, 0.735),
            (0.064, 0, 0, 0.547, 0.547),
            (0.152, 0, 0, 0.156, 0.156),
            (0.208, 0, 0, 0.071, 0.071),
        ],
        28,
    )
    coronal(d, 0, 0, 0.039, 0.693, 0.693, 0.039, n=26)
    frame(
        b,
        d,
        (-0.785, 0.125, 1.39),
        yaw=(0.183, -0.15, 0.34, 0.047)[variant],
        tilt=-1.321,
    )
    return fit(b, h=3.35)


def element(i):
    """Four elemental, seasonal and wind variations, Urania and Isis."""
    b = Batch()
    chest(b, False, i in (0, 3, 7, 9, 10))
    s = (-1) ** i
    gown(b, i, False)
    foot(b, (0.148 * s, 0.169, 0.003), -0.233 * s, False)
    if i % 3 == 1:
        mantle(b, -s, False)
    else:
        mantle_sash(b, False)
    frame(
        b,
        hair_and_face(False, i in (0, 7, 9), True),
        (0, 0.087, 3.307),
        -0.22 * s + 0.402 * sin(i * 1.52),
        0.145 * sin(i),
        lean=-0.128,
    )
    holds = [
        (0.553, 0.394, 2.843),
        (0.421, 0.447, 1.823),
        (0.196, 0.375, 2.113),
        (0.203, 0.178, 3.48),
        (0.44, 0.451, 2.19),
        (0.581, 0.24, 2.8),
        (0.08, 0.437, 2.309),
        (0.087, 0.373, 2.658),
        (0.421, 0.17, 3.021),
        (0.586, 0.164, 2.769),
        (0.399, 0.188, 2.131),
        (0.139, 0.313, 3.207),
        (0.576, 0.196, 2.205),
        (0.028, 0.405, 2.346),
    ]
    x, y, z = holds[i]
    p = (s * x, y, z)
    elbow = (
        s * (0.722 + 0.092 * cos(i)),
        0.085 + 0.117 * sin(i),
        2.421 + 0.696 * max(z - 2.37, 0),
    )
    arm(b, (0.349 * s, 0, 2.957), elbow, p, (s * (x - 0.136), y + 0.05, z + 0.031))
    arm(
        b,
        (-0.348 * s, 0, 2.957),
        (-0.543 * s, 0.146, 2.401),
        (-0.334 * s, 0.283, 2.053 + 0.31 * sin(i)),
        (-0.218 * s, 0.309, 1.898 + 0.33 * sin(i)),
    )
    if i in (0, 5):
        sweep(
            b,
            [
                (s * x, y, z - 0.166),
                p,
                (s * (x - 0.008), y, z + 0.416),
                (s * (x - 0.072), y, z + 0.554),
                (s * (x - 0.036), y, z + 0.726),
            ],
            [0.041, 0.043, 0.114, 0.081, 0.009],
            7,
        )
    elif i in (1, 2, 6):
        sweep(
            b,
            [
                p,
                (s * (x - 0.011), y, z + 0.193),
                (s * (x - 0.027), y, z + 0.329),
                (s * (x - 0.037), y, z + 0.481),
                (s * (x - 0.055), y, z + 0.561),
            ],
            [0.046, 0.151, 0.137, 0.071, 0.085],
            9,
        )
    elif i in (4, 13):
        for j in range(6):
            a = tau * j / 6
            sweep(
                b,
                [
                    p,
                    (s * x + 0.125 * cos(a), y + 0.097 * sin(a), z + 0.283),
                    (
                        s * x + 0.172 * cos(a),
                        y + 0.121 * sin(a),
                        z + 0.417 + 0.085 * sin(a),
                    ),
                ],
                [0.027, 0.073, 0.028],
                5,
            )
    elif i == 12:
        bud(b, (s * (x - 0.014), y, z + 0.203), (0.204, 0.204, 0.204), 12, 8)
        coronal(b, s * (x - 0.014), y, z + 0.203, 0.211, 0.211, 0.015, 0.048)
    elif 8 <= i <= 11:
        for j in range(3):
            sweep(
                b,
                [
                    (-0.29 * s, -0.056, 2.862),
                    (-0.535 * s, -0.133, 3.076),
                    (-0.77 * s, -0.211, 3.398 - 0.259 * j),
                    (-0.812 * s, -0.346, 3.557 - 0.293 * j),
                ],
                [0.034, 0.119, 0.086, 0.009],
                6,
            )
    return fit(b, h=2.8)


def wings(b):
    # Three rows of overlapping primary feathers and coverts. The shoulder
    # of the wing turns down towards the body.
    for layer, count in enumerate((12, 8, 6)):
        for i in range(count):
            u = i / (count - 1)
            p = (2.135 + 0.253 * u, 0.021 + 0.055 * layer, 1.36 + 0.145 * u)
            root = (2.329 + 0.26 * u, 0.045 + 0.061 * layer, 1.593 + 0.183 * u)
            shoulder = (2.548 + 0.327 * u, 0.045 + 0.086 * layer, 1.719 + 0.29 * u)
            joint = (2.89 + 0.398 * u, 0.027 + 0.085 * layer, 1.398 + 0.432 * u)
            end = (
                3.279 + 0.928 * u - 0.351 * layer,
                0.016 + 0.072 * layer,
                1.13 + 0.129 * u + 0.089 * layer,
            )
            elbow = mix(joint, end, 0.645)
            fold(
                b,
                [p, root, shoulder, joint, elbow, end],
                [0.036, 0.107, 0.116, 0.087, 0.068, 0.011],
                7,
                0.59,
            )
            if layer == 0:
                fold(
                    b,
                    [plus(pt, (0, 0.043, 0)) for pt in (joint, elbow, end)],
                    [0.016, 0.012, 0.003],
                    5,
                )
    fold(
        b,
        [
            (2.077, 0.198, 1.483),
            (2.321, 0.207, 1.808),
            (2.683, 0.209, 2.035),
            (2.961, 0.191, 1.992),
            (3.269, 0.083, 1.834),
        ],
        [0.041, 0.103, 0.071, 0.056, 0.021],
        9,
    )
    for i in range(10):
        a = i * 0.164
        fold(
            b,
            [
                (1.951, 0.038, 1.544),
                (1.834 - 0.081 * a, 0.033, 1.808),
                (1.681 - 0.122 * a, 0.049, 1.899),
                (1.326 - 0.129 * a, 0.021, 1.806 - 0.105 * a),
            ],
            [0.013, 0.061, 0.071, 0.011],
            5,
            0.62,
        )


def standards(b):
    # The outer hand holds the staff low. Folds turn around the inner fist.
    sweep(
        b,
        [(2.108, 0.322, 0.593), (1.029, 0.348, 1.166), (-0.873, 0.186, 2.019)],
        [0.057, 0.039, 0.037],
        8,
    )
    fold(
        b,
        [(-0.79, 0.188, 1.976), (-0.904, 0.166, 2.034), (-1.032, 0.161, 2.093)],
        [0.047, 0.082, 0.009],
    )
    for i in range(13):
        t = i / 12
        v = 0.104 + 0.029 * sin(12 * t)
        p0 = (-0.795 + 1.663 * t, v, 1.975 - 0.763 * t)
        p1 = (-0.746 + 0.992 * t, v + 0.024, 1.609 - 0.629 * t)
        p2 = (-0.49 + 0.469 * t, v + 0.081, 0.962 - 0.153 * t)
        p3 = (0.238 + 0.378 * t, v + 0.052, 0.824 + 0.038 * t)
        p4 = (0.813 + 0.096 * t, v + 0.047, 1.049 + 0.096 * t)
        fold(b, [p0, p1, p2, p3, p4], [0.078, 0.102, 0.107, 0.089, 0.056], 8, 0.786)
    for i in range(5):
        fold(
            b,
            [
                (1.043, 0.331, 1.1),
                (1.083 + 0.053 * i, 0.22, 0.961),
                (1.084 + 0.092 * i, 0.221 + 0.059 * sin(i * 1.67), 0.729),
                (1.023 + 0.104 * i, 0.27, 0.603 + 0.046 * cos(i * 1.5)),
            ],
            [0.024, 0.044, 0.078, 0.051],
            7,
        )


def trumpet(b):
    # Bell throat, outward flare, rolled rim and a return to the bore.
    rings = []
    for x, r in [
        (1.483, 0.042),
        (1.428, 0.042),
        (1.396, 0.026),
        (1.222, 0.026),
        (1.134, 0.034),
        (0.913, 0.042),
        (0.657, 0.067),
        (0.496, 0.108),
        (0.408, 0.162),
        (0.37, 0.168),
        (0.37, 0.147),
        (0.412, 0.132),
        (0.503, 0.078),
        (0.678, 0.041),
    ]:
        rings.append(
            [
                (x, 0.368 + r * cos(t), 1.586 + 0.27 * (1.483 - x) + r * sin(t))
                for t in (tau * i / 18 for i in range(18))
            ][::-1]
        )
    loft(b, rings)
    for x in (1.225, 1.011, 0.722):
        z = 1.586 + 0.27 * (1.483 - x)
        sweep(
            b,
            [
                (x + 0.031, 0.368, z - 0.009),
                (x, 0.368, z),
                (x - 0.031, 0.368, z + 0.009),
            ],
            [0.044, 0.061, 0.047],
            9,
        )


def fame(horn=False):
    b = Batch()
    wings(b)
    # Pose drawn in projected coordinates of the left-hand spandrel.
    q = Batch()
    chest(q)
    frame(b, q, (3.822, 0.189, -0.167), tilt=-0.911, scale=(0.962, 0.826, 0.918))
    frame(
        b,
        hair_and_face(),
        (1.594, 0.312, 1.746),
        yaw=0.713 if not horn else 1.008,
        tilt=-0.457,
        lean=-0.287,
    )
    if horn:
        arm(
            b,
            (1.912, 0.291, 1.581),
            (1.541, 0.483, 1.223),
            (1.137, 0.417, 1.573),
            (0.982, 0.331, 1.764),
            True,
        )
    else:
        arm(
            b,
            (1.912, 0.291, 1.581),
            (1.614, 0.527, 1.28),
            (1.198, 0.417, 1.191),
            (1.037, 0.338, 1.102),
            True,
        )
    arm(
        b,
        (1.689, 0.161, 1.252),
        (1.469, 0.19, 0.767),
        (1.813, 0.307, 0.651),
        (2.06, 0.342, 0.57),
    )
    for j in range(3):
        fold(
            b,
            [
                (2.278, 0.141, 1.518),
                (2.079, 0.414, 1.284 - 0.078 * j),
                (1.858, 0.413, 1.126 - 0.069 * j),
                (1.717, 0.289, 1.159 - 0.048 * j),
            ],
            [0.016, 0.05, 0.058, 0.013],
            7,
        )
    for j in range(2):
        k = 1 - j
        points = [
            (2.558 + 0.119 * j, 0.169 + 0.105 * j, 0.917 + 0.126 * j),
            (2.842 + 0.112 * j, 0.169 + 0.102 * j, 0.729 + 0.211 * j),
            (3.204 + 0.091 * j, 0.178 + 0.146 * j, 0.516 + 0.231 * j),
            (3.386 + 0.113 * j, 0.206 + 0.147 * j, 0.443 + 0.165 * j),
            (3.781 + 0.049 * j, 0.169 + 0.136 * j, 0.335 + 0.138 * j),
            (4.008 + 0.097 * j, 0.16 + 0.105 * j, 0.167 + 0.067 * j),
            (4.064 + 0.102 * j, 0.164 + 0.12 * j, 0.133 + 0.045 * j),
        ]
        fold(b, points, [0.212, 0.232, 0.159, 0.124, 0.136, 0.07, 0.07], 12)
        footpath = [
            points[-1],
            (4.10 + 0.109 * j, 0.177 + 0.128 * j, 0.078 + 0.058 * j),
            (4.231 + 0.059 * j, 0.224 + 0.117 * j, 0.055 + 0.047 * j),
            (4.314 + 0.067 * j, 0.224 + 0.119 * j, 0.051 + 0.033 * j),
        ]
        fold(b, footpath, [0.082, 0.089, 0.068, 0.03], 8)
        for i in range(4):
            fold(
                b,
                [
                    (
                        4.228 + 0.053 * j,
                        0.153 + 0.095 * j + 0.034 * i,
                        0.059 + 0.045 * j,
                    ),
                    (
                        4.323 + 0.054 * j + 0.009 * i,
                        0.153 + 0.095 * j + 0.035 * i,
                        0.042 + 0.035 * j,
                    ),
                ],
                [0.024, 0.016],
                5,
            )
        for i in range(4):
            a = i * 0.06
            fold(
                b,
                [
                    (2.434 + 0.03 * i, 0.167, 1.14),
                    (2.84 + 0.082 * i, 0.124, 1.025 - 0.773 * k + a),
                    (3.339 + 0.043 * i, 0.117, 0.966 - 0.672 * k + 0.67 * a),
                    (3.661 + 0.035 * i, 0.047, 0.79 - 0.459 * k + a),
                    (3.951 + 0.057 * i, 0.072, 0.85 - 0.406 * k + a),
                    (4.073 + 0.115 * i, 0.071, 0.655 - 0.312 * k + 0.068 * cos(2 * i)),
                ],
                [0.026, 0.069, 0.083, 0.101, 0.078, 0.043],
                8,
            )
    # Rolled edge of the girdle and helical overfolds around both hips.
    for i in range(6):
        a = i * 0.096
        fold(
            b,
            [
                (2.065, 0.044, 0.611),
                (2.237 + 0.11 * a, 0.32, 0.519 + 0.079 * i),
                (2.453 + 0.059 * i, 0.463, 0.637 + 0.086 * i),
                (2.529 + 0.089 * i, 0.518, 0.924 + 0.05 * i),
                (2.755 + 0.103 * i, 0.41, 1.224 + 0.05 * sin(i)),
                (2.926 + 0.131 * i, 0.319, 1.184 - 0.051 * i),
                (3.164 + 0.115 * i, 0.135, 0.973 - 0.062 * i),
            ],
            [0.019, 0.069, 0.092, 0.084, 0.08, 0.063, 0.029],
            9,
        )
    if horn:
        trumpet(b)
    else:
        standards(b)
    b.slots = [STUCCO] * len(b.slots)
    return fit(b, h=2.1, depth=0.393, center=False)


def man(b, x, y, z, height, style, turn, tilt, pose):
    """Actor within Terebenev's narrative. Foot line in the canonical pose z=0."""
    q = Batch()
    sea = style == "triton"
    male = style not in ("Minerva", "Russia", "Fame")
    # Leaning upper body pivots around hips, with arms under individual loads.
    t = Batch()
    torso = Batch()
    chest(torso, False, male)
    frame(t, torso, (0, 0, -1.8))
    head = hair_and_face(False, style in ("Neptune", "triton"), not male)
    if style == "Minerva":
        helmet(head, False)
    if style == "Russia":
        coronal(head, 0, 0, 0.204, 0.212, 0.211, 0.028, n=10)
        for k in range(5):
            a = pi * (k + 0.5) / 5
            sweep(
                head,
                [
                    (0.17 * cos(a), 0.181 * sin(a), 0.178),
                    (0.209 * cos(a), 0.218 * sin(a), 0.31),
                ],
                [0.051, 0.019],
                5,
            )
    frame(t, head, (0, 0.075, 1.52), yaw=turn, lean=-0.118)
    for s, (ex, ez, hx, hz) in zip((-1, 1), pose):
        end = (hx, 0.39, hz)
        wrist = mix((ex, 0.211, ez), end, 0.781)
        arm(t, (s * 0.366, 0.027, 1.141), (ex, 0.211, ez), wrist, end)
    if style in ("Peter", "Minerva", "Russia", "Fame", "Mercury"):
        for j in range(3):
            sweep(
                t,
                [
                    (0.319, 0, 1.249),
                    (0.229, 0.244, 1.189 - 0.091 * j),
                    (-0.146, 0.294, 1.061 - 0.154 * j),
                    (-0.425, 0.171, 1.191 - 0.098 * j),
                ],
                [0.022, 0.059, 0.063, 0.029],
                5,
            )
    frame(q, t, (0, 0, 1.8), tilt=tilt)
    if sea:
        # Coiling tail at the waterline in the space of the relief.
        side = 1 if turn < 0 else -1
        tail = [
            (0, 0, 1.86),
            (0.023 * side, 0.091, 1.348),
            (-0.092 * side, 0.33, 0.768),
            (-0.186 * side, 0.369, 0.384),
            (0.132 * side, 0.27, 0.189),
            (0.705 * side, 0.05, 0.255),
            (0.901 * side, -0.036, 0.501),
            (0.849 * side, -0.095, 0.793),
            (0.679 * side, -0.163, 0.973),
        ]
        sweep(
            q, tail, [0.334, 0.451, 0.402, 0.285, 0.212, 0.158, 0.138, 0.093, 0.027], 10
        )
        for k in (-1, 1):
            sweep(
                q,
                [
                    tail[-2],
                    (0.845 * side, -0.13, 1.065),
                    ((0.83 + 0.41 * k) * side, -0.095, 1.292),
                ],
                [0.091, 0.191, 0.013],
                7,
                0.39,
            )
        for i in range(6):
            sweep(
                q,
                [
                    (-0.39, 0.311, 0.569 + i * 0.128),
                    (-0.064, 0.741, 0.469 + i * 0.128),
                    (0.341, 0.326, 0.627 + i * 0.128),
                ],
                [0.025, 0.05, 0.022],
                5,
            )
    elif style == "Russia":
        for s in (-1, 1):
            sweep(
                q,
                [
                    (s * 0.132, 0, 1.882),
                    (0.538 + s * 0.171, 0.101, 1.501),
                    (0.612 + s * 0.23, 0.111, 1.409),
                    (0.594 + s * 0.27, 0.127, 0.493),
                    (0.86 + s * 0.26, 0.191, 0.308),
                ],
                [0.236, 0.272, 0.261, 0.183, 0.072],
                7,
            )
        for j in range(5):
            sweep(
                q,
                [
                    (0.348, 0.056, 2.184),
                    (-0.262, 0.147, 1.636 - 0.218 * j),
                    (0.203, 0.43, 1.502 - 0.189 * j),
                    (0.599, 0.429, 1.677 - 0.208 * j),
                ],
                [0.093, 0.122, 0.148, 0.061],
                6,
            )
    else:
        for s in (-1, 1):
            k = 0.371
            if style == "Neptune":
                k = 0.598 if s > 0 else 0.478
            sweep(
                q,
                [
                    (s * 0.133, 0, 1.83),
                    (k * s, 0.115, 1.227),
                    ((k - 0.102) * s, 0.251, 0.952),
                    (k * s, 0.104, 0.711),
                    ((k + 0.151) * s, 0.044, 0.218),
                    ((k + 0.145) * s, 0.104, 0.107),
                    ((k + 0.204) * s - 0.171, 0.225, 0.093),
                ],
                [0.196, 0.186, 0.131, 0.153, 0.079, 0.102, 0.049],
                8,
            )
        if style in ("Minerva", "Peter", "Fame"):
            hem = {"Minerva": 0.06, "Peter": 1.089, "Fame": 1.356}[style]

            def folds(a, p):
                x, y, z = p
                return (
                    x + 0.058 * cos(8 * a + z),
                    y + 0.067 * sin(8 * a + z),
                    z + 0.066 * cos(5 * a),
                )

            shape(
                q,
                [
                    (hem, 0.036, 0.091, 0.514, 0.348),
                    (1.646, 0.009, 0.038, 0.443, 0.341),
                    (1.971, 0, 0.006, 0.374, 0.296),
                    (2.192, 0, 0, 0.332, 0.262),
                ],
                22,
                folds,
            )
    scale = height / 3.62
    frame(b, q, (x, y, z), scale=(scale, scale, scale))


def line(b, path, y=0.0, r=0.025, n=6):
    sweep(b, [(x, y, z) for x, z in path], r, n)


def vessel(b, x, z, d, warship):
    # Carved stem bent into a volute above an open shell.
    u = -1 if warship else 1

    def linework(path, y, r):
        line(b, [(x + a * d * u, z + c * d) for a, c in path], y, r)

    for i in range(4):
        h = 0.07 * i
        linework(
            [
                (-1.03 - h, 0.514 + h),
                (-0.737, 0.124 + h),
                (-0.318, 0.013 + h),
                (0.651, 0.023 + h),
                (0.978, 0.076 + h),
                (1.151 + 0.386 * h, 0.365 + h),
            ],
            -0.03,
            0.063,
        )
    if warship:
        for i in range(8):
            linework(
                [(-0.797 + 0.212 * i, 0.282), (-0.955 + 0.256 * i, 0.499)], 0.023, 0.031
            )
        for i in range(5):
            linework(
                [
                    (-0.829 + 0.448 * i, 0.451),
                    (-1.101 + 0.469 * i, 0.556),
                    (-1.339 + 0.485 * i, 0.773),
                ],
                0.072,
                0.022,
            )
    else:
        linework(
            [
                (-1.086, 0.452),
                (-1.266, 0.834),
                (-1.082, 1.046),
                (-0.931, 0.94),
                (-0.957, 0.813),
                (-1.065, 0.848),
            ],
            0.101,
            [0.126, 0.129, 0.101, 0.063, 0.041, 0.016],
        )
        linework(
            [(1.126, 0.387), (1.259, 0.831), (1.479, 1.074), (1.589, 1.041)],
            0.123,
            [0.133, 0.138, 0.101, 0.026],
        )


def frieze():
    b = Batch()
    # Maritime procession at left. The ship is carved behind three Tritons.
    for sign in (-1, 1):
        cx = 10.16 * sign
        for j in range(5):
            a = j * 0.167
            line(
                b,
                [
                    (cx + sign * (-0.619 - a * 0.2), 1.219 + a),
                    (cx, 1.411 + a),
                    (cx + sign * (0.667 + 0.059 * a), 1.288 + a),
                ],
                -0.245,
                0.049,
            )
        for j in range(7):
            a = (j - 3) * 0.204
            line(
                b,
                [(cx + a, 1.05), (cx + a * 1.12, 2.157 - 0.224 * abs(a))],
                -0.21,
                0.039,
            )
    pose1 = ((-1.027, 0.763, -1.332, 1.179), (0.478, 0.451, -0.033, 0.522))
    pose2 = ((-0.486, 0.602, -0.908, 0.149), (0.64, 0.989, 0.837, 1.667))
    for j, (x, z) in enumerate(
        [
            (10.461, 1.567),
            (9.938, 1.38),
            (9.411, 1.422),
            (8.813, 1.519),
            (6.322, 1.708),
            (4.993, 1.783),
            (4.389, 1.59),
            (3.862, 1.422),
        ]
    ):
        man(
            b,
            x,
            0.167 * (j % 2),
            0.128,
            z,
            "triton",
            (-1) ** j * 0.824,
            -0.438 + 0.198 * (j % 4),
            pose2 if j in (0, 3, 4) else pose1,
        )
    man(
        b,
        7.65,
        0.011,
        0.217,
        1.643,
        "Fame",
        -0.8,
        0.941,
        ((-0.888, 0.752, -1.224, 1.197), (0.543, 1.251, 0.613, 1.853)),
    )
    for i in range(8):
        line(
            b,
            [
                (8.11, 1.216),
                (7.996, 1.608),
                (7.565, 1.923),
                (6.957 + 0.059 * i, 2.08 - 0.064 * i),
            ],
            0.001,
            [0.029, 0.073, 0.079, 0.017],
        )
    line(b, [(7.789, 0.512), (8.652, 2.239)], 0.132, 0.036)
    for i in range(5):
        h = i * 0.109
        fold(
            b,
            [
                (8.569 - h * 0.479, 0.103, 2.111 - h),
                (8.875 - h * 0.346, 0.094, 2.051 - h),
                (9.188 - h * 0.152, 0.161, 2.162 - h),
                (9.508, 0.075, 2.023 - h),
            ],
            [0.069, 0.083, 0.086, 0.055],
            6,
        )
    # Neptune offers his trident. A wind-blown scarf arcs above his back.
    vessel(b, 2.397, 0.092, 0.813, False)
    man(
        b,
        2.473,
        0.169,
        0.416,
        1.736,
        "Neptune",
        0.977,
        -0.234,
        ((-0.741, 0.594, -1.31, 0.531), (0.39, 0.759, -0.708, 1.146)),
    )
    for i in range(3):
        line(
            b,
            [
                (2.574, 1.882),
                (2.99, 2.111 + 0.083 * i),
                (3.427, 2.081 + 0.087 * i),
                (3.594, 1.78),
                (3.317, 1.476 - 0.079 * i),
                (2.791, 1.332),
                (3.482, 1.029 - 0.097 * i),
            ],
            -0.094,
            [0.046, 0.072, 0.077, 0.081, 0.069, 0.061, 0.03],
        )
    line(b, [(2.489, 0.487), (1.784, 1.893)], 0.374, 0.033)
    line(b, [(1.578, 1.782), (1.948, 1.97)], 0.374, 0.033)
    for i in range(3):
        x, z = 1.579 + i * 0.184, 1.79 + i * 0.097
        line(
            b,
            [(x, z), (x - 0.11, z + 0.216), (x - 0.129, z + 0.28)],
            0.374,
            [0.029, 0.031, 0.011],
        )
    # Peter, Minerva and a small Victory.
    for j in range(5):
        x = -0.471 + j * 0.373
        line(b, [(x, 0.076), (x, 0.32)], 0.012, 0.12)
    line(b, [(-0.684, 0.329), (1.494, 0.329)], 0.069, 0.069)
    man(
        b,
        0.925,
        0.114,
        0.331,
        1.821,
        "Peter",
        -0.679,
        0.057,
        ((-0.484, 0.62, -0.09, 0.503), (0.817, 0.868, 1.589, 0.812)),
    )
    man(
        b,
        0.122,
        0.017,
        0.336,
        1.732,
        "Minerva",
        0.604,
        -0.082,
        ((-0.866, 0.809, -1.173, 0.992), (0.484, 0.49, 0.266, 0.318)),
    )
    line(
        b,
        [(-0.501, 1.605), (-0.449, 1.924), (-0.396, 2.093)],
        0.146,
        [0.099, 0.061, 0.038],
    )
    bud(b, (-0.385, 0.145, 2.123), (0.062, 0.066, 0.081))
    for s in (-1, 1):
        line(
            b,
            [(-0.436, 1.933), (-0.418 + 0.137 * s, 2.065), (-0.398 + 0.169 * s, 2.163)],
            0.072,
            [0.029, 0.061, 0.013],
        )
    # Rock, laurel tree, enthroned Russia, Vulcan and Mercury.
    for j in range(7):
        line(
            b,
            [
                (-0.464 - j * 0.23, 0.041),
                (-0.65 - j * 0.201, 0.41),
                (-0.511 - j * 0.218, 0.566 + 0.168 * sin(j)),
            ],
            -0.027,
            [0.153, 0.171, 0.143],
        )
    line(
        b,
        [(-2.409, 0.141), (-2.146, 1.21), (-2.354, 1.674), (-2.1, 2.057)],
        -0.235,
        [0.19, 0.128, 0.097, 0.04],
    )
    for j in range(14):
        a = j * 2.399
        pt = (-2.188 + 0.779 * cos(a), 1.993 + 0.224 * sin(a))
        line(b, [(-2.358, 1.614), pt], -0.247, 0.032)
        for k in (-1, 1):
            line(
                b,
                [
                    pt,
                    (pt[0] + k * 0.139, pt[1] + 0.027),
                    (pt[0] + k * 0.267, pt[1] + 0.114),
                ],
                -0.262,
                [0.021, 0.096, 0.019],
            )
    man(
        b,
        -1.653,
        0.145,
        0.096,
        1.774,
        "Russia",
        -0.503,
        -0.19,
        ((-0.633, 0.42, -0.899, 1.213), (0.578, 0.712, 1.115, 0.607)),
    )
    man(
        b,
        -0.762,
        0.267,
        0.099,
        1.246,
        "Vulcan",
        0.821,
        -0.411,
        ((-0.588, 0.731, -0.733, 0.399), (0.716, 0.664, 0.558, 0.464)),
    )
    man(
        b,
        -2.564,
        -0.035,
        0.059,
        1.623,
        "Mercury",
        -0.858,
        0.348,
        ((-0.687, 0.669, -0.291, 0.353), (0.711, 0.642, 0.982, 1.123)),
    )
    line(b, [(-2.102, 0.421), (-2.313, 1.745)], 0.227, 0.023)
    line(
        b,
        [(-1.898, 0.943), (-2.191, 1.365), (-2.143, 1.503)],
        0.334,
        [0.042, 0.144, 0.158],
    )
    for i in range(7):
        bud(
            b,
            (-2.146 + 0.151 * cos(i * 2.39), 0.325, 1.531 + 0.097 * sin(i)),
            (0.064, 0.061, 0.058),
            6,
            4,
        )
    for j in range(6):
        x = -2.864 - 0.213 * j
        line(
            b, [(x, 0.116), (x - 0.211, 0.682 + 0.227 * sin(j))], 0.106, [0.069, 0.013]
        )
    # Right-hand shore and shipyard behind the hauling team.
    line(b, [(-3.23, 1.392), (-6.461, 1.335), (-8.718, 1.441)], -0.21, 0.052)
    for x in (-5.172, -6.122, -6.961, -7.451):
        line(
            b,
            [
                (x + 0.298, 1.371),
                (x + 0.249, 1.535),
                (x, 1.704),
                (x - 0.249, 1.535),
                (x - 0.286, 1.396),
            ],
            -0.191,
            0.047,
        )
        for i in range(-2, 3):
            line(b, [(x + 0.085 * i, 1.343), (x + 0.085 * i, 1.536)], -0.202, 0.024)
    line(
        b,
        [(-5.47, 1.358), (-5.47, 1.767), (-5.47, 1.938), (-5.47, 2.28)],
        -0.197,
        [0.121, 0.109, 0.059, 0.009],
    )
    for x, y, z, a in [
        (-3.704, 0.146, 1.385, -0.653),
        (-4.812, 0.067, 1.241, 0.322),
        (-5.629, 0.157, 1.292, 0.404),
        (-6.182, 0.041, 1.368, 0.131),
        (-7.36, 0.137, 1.501, 0.43),
        (-8.084, 0.044, 1.253, 0.681),
    ]:
        man(
            b,
            x,
            y,
            0.078,
            z,
            "triton",
            -0.36,
            a,
            ((-0.763, 1.041, -0.993, 1.573), (0.758, 1.196, 1.447, 1.43)),
        )
    for j in range(2):
        line(
            b,
            [
                (-8.504, 2.224 - 0.123 * j),
                (-7.176, 1.331 - 0.136 * j),
                (-6.101, 1.06 - 0.117 * j),
                (-5.206, 0.931 - 0.141 * j),
            ],
            0.197,
            0.025,
        )
    vessel(b, -9.538, 0.141, 0.954, True)
    # Wave-cut baseline beneath both sea processions.
    for s in (-1, 1):
        for j in range(3):
            pts = [
                (
                    s * (2.988 + 0.102 * i),
                    0.093 + 0.086 * j + 0.056 * sin(0.614 * i + 0.555 * j),
                )
                for i in range(79)
            ]
            line(b, pts, -0.063 + 0.096 * j, 0.043, 5)
    fit(b, w=21.86, h=2.286, depth=0.31)
    b.verts = [(x, y, z + 0.055) for x, y, z in b.verts]
    b.slots = [STUCCO] * len(b.slots)
    from modules import BOX, cuboid

    b.add(cuboid(-11, 11, -0.023, 0.005, 0, 2.4), BOX, STUCCO)
    return b


def build():
    return {
        "Nymphs": nymphs(),
        "Warrior": warrior(),
        **{f"ElementHero{i}": warrior(i) for i in range(1, 4)},
        "Fame": fame(),
        "FameHorn": fame(True),
        "Frieze": frieze(),
        **{f"Element{i}": element(i) for i in range(14)},
        **{f"Mask{i}": mask(i) for i in range(4)},
    }


def wheel(b, x, z, r, spokes=0):
    for radius in (r, r * 0.851):
        line(
            b,
            [
                (x + radius * cos(a), z + radius * sin(a))
                for a in (tau * j / 20 for j in range(21))
            ],
            0.171,
            0.051,
        )
    for i in range(spokes):
        a = tau * i / spokes
        line(b, [(x, z), (x + r * 0.94 * cos(a), z + r * 0.94 * sin(a))], 0.141, 0.053)
    if spokes:
        bud(b, (x, 0.18, z), (0.124, 0.109, 0.124))


def swags(b, x, s):
    for j in range(5):
        h = 0.148 * j
        line(
            b,
            [
                (x, 0.982 + h),
                (x + 0.442 * s, 0.633 + h),
                (x + 1.348 * s, 0.153 + h),
                (x + 2.106 * s, 0.118 + 0.463 * h),
                (x + 3.511 * s, 0.394 + 0.144 * h),
            ],
            0.068 + 0.014 * j,
            [0.069, 0.137, 0.123, 0.107, 0.041],
            7,
        )


def standing_panel(b, naval):
    # South facade. An enthroned central figure, two paired groups,
    # then winged figures and low emblems at the cornice returns.
    man(
        b,
        0,
        0.126,
        0.041,
        3.966,
        "Russia",
        -0.499,
        -0.145,
        ((-0.726, 0.864, -1.031, 1.203), (0.59, 0.79, 0.991, 1.271)),
    )
    for s in (-1, 1):
        wheel(b, 0.955 * s, 2.788, 0.286)
        line(
            b,
            [(1.127 * s, 0.219), (1.127 * s, 2.537), (1.105 * s, 2.63)],
            -0.074,
            [0.143, 0.113, 0.146],
        )
        if s < 0 and naval:
            man(
                b,
                -2.116,
                0.01,
                0.043,
                3.395,
                "Neptune",
                0.735,
                0.129,
                ((-0.853, 1.019, -1.308, 1.154), (0.476, 0.701, 0.597, 1.169)),
            )
            line(b, [(-1.497, 0.033), (-1.646, 3.305)], 0.336, 0.069)
            for i in (-1, 0, 1):
                line(
                    b,
                    [
                        (-1.639, 3.168),
                        (-1.644 + 0.192 * i, 3.228),
                        (-1.647 + 0.201 * i, 3.546),
                    ],
                    0.336,
                    [0.047, 0.048, 0.019],
                )
        elif naval:
            man(
                b,
                2.293,
                0.062,
                0.032,
                3.213,
                "Minerva",
                -0.941,
                -0.114,
                ((-0.43, 0.577, -0.52, 0.861), (0.566, 0.694, 1.034, 1.346)),
            )
            wheel(b, 2.961, 0.612, 0.481)
            line(b, [(2.91, 0.068), (3.36, 3.209)], 0.207, 0.043)
        else:
            man(
                b,
                s * 2.091,
                0.02,
                0.031,
                3.163,
                "Vulcan" if s > 0 else "Russia",
                s * 0.814,
                -0.149 * s,
                ((-0.457, 0.543, -0.828, 0.323), (0.716, 0.668, 0.823, 0.921)),
            )
            if s > 0:
                bud(b, (2.802, 0.174, 0.743), (0.58, 0.236, 0.633))
                wheel(b, 2.811, 0.711, 0.578)
            else:
                for k in range(5):
                    a = (k - 2) * 0.138
                    line(
                        b,
                        [(-3, 0.048), (-3 + a, 1.37), (-3 + a * 2.261, 1.986)],
                        0.207,
                        [0.046, 0.102, 0.018],
                    )
        for j in range(3):
            x = s * (3.92 + j * 1.686)
            h = 2.927 - 0.38 * j
            pose = ((-0.69, 0.956, -1.112, 1.223), (0.713, 0.816, 0.934, 0.466))
            man(
                b,
                x,
                0.02,
                0.04,
                h,
                "Fame",
                s * 0.811,
                -s * (0.212 if j == 2 else 0.081),
                pose,
            )
            for i in range(7):
                line(
                    b,
                    [
                        (x + 0.245 * s, h * 0.72),
                        (x + 0.563 * s, h * 0.921),
                        (x + 0.754 * s, h * (0.923 - 0.041 * i)),
                        (x + s * (1.042 + 0.042 * i), h * (0.561 - 0.051 * i)),
                    ],
                    -0.139,
                    [0.081, 0.107, 0.119, 0.017],
                )
        if naval and s > 0:
            wheel(b, 8.589, 0.569, 0.467, 6)
            wheel(b, 6.127, 1.06, 0.418)
            line(
                b,
                [(7.874, 1.092), (8.422, 1.122), (9.693, 1.017), (9.836, 1.016)],
                0.041,
                [0.164, 0.137, 0.105, 0.15],
                9,
            )
        elif not naval and s > 0:
            # Frame and warp threads of a loom.
            for k in range(7):
                u = 7.712 + k * 0.238
                line(
                    b,
                    [(u, 0.133), (u - 0.256, 1.386)],
                    0.122,
                    0.027 if 0 < k < 6 else 0.087,
                )
            for k in range(3):
                line(
                    b,
                    [(7.477, 1.381 - 0.613 * k), (9.179, 1.381 - 0.613 * k)],
                    0.124,
                    0.068,
                )
        else:
            for k in range(4):
                line(
                    b,
                    [(8.835 * s, 0.07), (s * (9.411 + k * 0.186), 1.229 - k * 0.111)],
                    0.107,
                    0.046,
                )
        swags(b, 9.614 * s, s)
        for i in range(4):
            bud(b, (s * (13.493 + 0.304 * i), 0, 0.227), (0.16, 0.146, 0.156), 7)


def winged_panel(b, science):
    # Side fronts: two Victories flying towards a wreath high in the apex.
    wheel(b, 0, 3.394, 0.465)
    for s in (-1, 1):
        q = Batch()
        man(
            q,
            2.366,
            0.247,
            1.317,
            2.518,
            "Fame",
            0.84,
            -0.832,
            ((-0.876, 0.747, -1.313, 1.194), (0.462, 0.836, -0.962, 1.522)),
        )
        for i in range(8):
            line(
                q,
                [
                    (1.619, 2.613),
                    (2.131, 3.136),
                    (2.477 + 0.044 * i, 3.213 - 0.036 * i),
                    (3.886 - 0.112 * i, 2.632 - 0.099 * i),
                ],
                0.019,
                [0.054, 0.129, 0.143, 0.018],
            )
        for j in range(4):
            line(
                q,
                [
                    (1.926, 2.239),
                    (2.686, 2.279 - j * 0.142),
                    (3.488, 2.132 - 0.149 * j),
                    (4.322, 2.197 - 0.16 * j),
                    (4.827, 1.887 - 0.121 * j),
                ],
                0.168,
                [0.071, 0.159, 0.145, 0.096, 0.029],
            )
        line(q, [(0.348, 3.625), (0.673, 3.252), (1.318, 3.149)], 0.243, 0.041)
        frame(b, q, scale=(s, 1, 1))
        swags(b, 5.851 * s, s)
        for j in range(5):
            x = s * (9.448 + 0.785 * j)
            radius = 0.511 - 0.051 * j
            wheel(b, x, 0.104 + radius, radius, 6 if j % 2 else 4)
        for j in range(4):
            line(
                b,
                [
                    (s * (4.283 + j * 0.363), 0.183),
                    (s * (7.946 + j * 0.448), 1.464 - j * 0.196),
                ],
                -0.04,
                0.041,
            )
            line(
                b,
                [(s * (13.61 + 0.28 * j), 0.078), (s * (15.158 + 0.047 * j), 0.313)],
                0.117,
                0.074,
            )
        if science:
            # Books, globe, dividers and easel.
            if s > 0:
                bud(b, (1.971, 0.068, 0.723), (0.661, 0.496, 0.651), 13, 8)
                wheel(b, 1.971, 0.723, 0.679)
                for k in range(3):
                    line(
                        b,
                        [(0.023, 0.214 + k * 0.187), (1.273, 0.193 + k * 0.171)],
                        0.136,
                        0.117,
                    )
            else:
                line(
                    b, [(-1.034, 0.093), (-1.731, 1.52), (-2.401, 0.136)], 0.143, 0.071
                )
                line(b, [(-1.208, 0.489), (-2.266, 0.489)], 0.151, 0.06)
                wheel(b, -3.488, 0.586, 0.466, 4)
        else:
            for i in range(6):
                line(
                    b,
                    [
                        (0.277 * s, 0.118 + i * 0.187),
                        (s * (1.326 + 0.17 * i), 0.207 + i * 0.119),
                        (s * (2.473 + 0.169 * i), 0.013 + 0.09 * i),
                    ],
                    -0.094,
                    0.082,
                )
            wheel(b, 3.661 * s, 0.622, 0.489, 5)
    if not science:
        d = Batch()
        shape(
            d,
            [
                (-0.176, 0, 0, 0.431, 0.431),
                (0.016, 0, 0, 0.793, 0.793),
                (0.159, 0, 0, 0.695, 0.695),
                (0.288, 0, 0, 0.178, 0.178),
            ],
            17,
        )
        frame(b, d, (0, 0.17, 0.922), lean=-pi / 2)
        wheel(b, 0, 0.922, 0.776)


def pediments():
    panels = {}
    for name in ("Navigation", "Industry", "Science", "Trophies"):
        b = Batch()
        if name in ("Navigation", "Industry"):
            standing_panel(b, name == "Navigation")
        else:
            winged_panel(b, name == "Science")
        fit(b, w=31, h=4.25, depth=0.47)
        b.slots = [STUCCO] * len(b.slots)
        panels[name] = b
    return panels
