"""New Hermitage. Original sculptural studies in metres, all figures facing +Y.

No runtime references, external meshes or raster reliefs. The section, face,
limb and foot studies are adapted from IronFelix Admiralty/sculpture.py.
See Docs/Historical/NewHermitageStatuary.md for historical limits.
"""

from math import cos, sin, tau, pi, exp, hypot
from modules import Batch

SPELTER = "Spelter"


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


def loft(b, rings, mat=SPELTER):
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


def shape(b, rows, n=12, mod=None, mat=SPELTER):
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


def bud(b, p, size, n=8, m=5, mat=SPELTER):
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


def sweep(b, path, r, n=7, flat=1, mat=SPELTER):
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


def fold(b, path, r, n=7, flat=1, mat=SPELTER):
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


# Index in the architect's schedule, not the order of generation on individual walls.
# name, hem height, mantle over (+) right / (-) left shoulder, gaze, facial hair,
# right/left hand poses and attributes. Higher figures favour silhouettes and long folds.
MASTERS = (
    ("Raimondi", 0.75, 0, -0.20, True, "pen", "hip", "folio"),
    ("Onatas", 1.13, 1, -0.25, False, "breast", "hip", "idol"),
    ("Smilis", 0.23, 1, -0.44, True, "down", "low", "effigy"),
    ("Winckelmann", 0.47, -1, 0.32, False, "down", "breast", "torso"),
    ("Daedalus", 0.24, -1, 0.30, True, "down", "middle", "wing"),
    ("Morghen", 1.07, 1, 0.18, False, "pen", "low", "plate"),
    ("Rubens", 1.24, -1, -0.24, True, "down", "middle", "scroll"),
    ("Durer", 0.71, 0, 0.20, True, "breast", "low", "scroll"),
    ("Correggio", 1.60, 0, -0.35, True, "pen", "hip", "palette"),
    ("Titian", 0.59, 0, 0.37, True, "breast", "low", "scroll"),
    ("Pheidon", 0.49, -1, 0.32, True, "hip", "breast", "medal"),
    ("Dioscorides", 0.32, 1, -0.20, False, "breast", "low", "tablet"),
    ("Pyrgoteles", 1.22, -1, -0.30, True, "pen", "hip", "medal"),
    ("Pichler", 1.50, 1, 0.28, False, "down", "middle", "tablet"),
    ("Raphael", 0.98, 1, -0.43, False, "pen", "hip", "palette"),
    ("Leonardo", 0.22, 0, -0.17, True, "draw", "draw", "board"),
    ("Rembrandt", 0.87, -1, -0.34, True, "pen", "hip", "palette"),
    ("Ostade", 1.47, 1, 0.38, False, "hip", "low", "folio"),
    ("Timanthes", 0.22, 1, 0.16, False, "down", "breast", "brush"),
    ("Polygnotos", 0.64, -1, -0.34, False, "pen", "rest", "slab"),
    ("Zeuxis", 0.34, 1, 0.31, True, "low", "middle", "scroll"),
    ("Apelles", 0.69, 1, 0.54, False, "breast", "rest", "slab"),
    ("Parrhasius", 1.17, -1, -0.31, True, "draw", "draw", "board"),
    ("Polykleitos", 0.76, 1, 0.24, False, "hip", "down", "idol"),
    ("Phidias", 0.24, -1, 0.05, True, "low", "hip", "idol"),
    ("Skopas", 1.09, 1, -0.52, False, "breast", "low", "chisel"),
    ("Michelangelo", 1.39, -1, -0.31, True, "breast", "middle", "idol"),
    ("Cellini", 1.64, -1, 0.38, True, "hip", "down", "effigy"),
)


def robe(b, idx, hem, side):
    # Vertical flutes over the weight-bearing leg, diagonal swag on the free side.
    modern = idx in (1, 4, 6, 7, 8, 9, 10, 14, 15, 16, 17, 18, 27, 28)
    pleat = 14 if modern else 9
    s = side or 1

    def gathering(t, p, a):
        x, y, z = p
        angle = pleat * t + 0.83 * sin(3 * t + 0.57 * z) + 0.21 * idx + 0.56 * z
        r = a * (sin(angle) + 0.17 * sin(2 * angle))
        k = max(0, (1.85 - z) / (1.85 - hem))
        return (
            x + r * cos(t),
            y + r * sin(t),
            z + 0.024 * sin(3 * t) + (0.05 if modern else 0.18) * k * s * cos(t),
        )

    shape(
        b,
        [
            (hem, 0.018 * s, 0.028, 0.526 if modern else 0.458, 0.39, 0.042),
            (
                hem + 0.18 * (1.85 - hem),
                0.012 * s,
                0.037,
                0.507 if modern else 0.45,
                0.36,
                0.038,
            ),
            (hem + 0.62 * (1.85 - hem), -0.018 * s, 0.042, 0.46, 0.337, 0.036),
            (1.85, -0.031 * s, 0.024, 0.434, 0.316, 0.035),
            (2.12, -0.012 * s, 0.021, 0.372, 0.293, 0.029),
            (2.35, 0.005, 0.021, 0.353, 0.279, 0.019),
            (2.45, 0.002, 0.023, 0.34, 0.268, 0.024),
        ],
        39 if idx <= 6 else 28,
        gathering,
    )
    if modern:
        shape(
            b,
            [
                (2.29, 0, 0.01, 0.356, 0.27, 0.016),
                (2.42, 0, 0.016, 0.402, 0.314, 0.03),
                (2.65, 0, 0, 0.444, 0.30, 0.027),
                (2.87, 0, 0, 0.475, 0.25, 0.015),
                (3.01, 0, 0, 0.42, 0.196, 0.025),
                (3.10, 0, 0.021, 0.196, 0.164, 0.02),
            ],
            22,
            gathering,
        )
        coronal(b, 0, 0.02, 2.339, 0.361, 0.29, 0.042, n=15)
        coronal(b, 0, 0.012, 3.098, 0.213, 0.174, 0.047, n=14)
    if idx in (1, 8, 9, 10, 16, 17, 27, 28) or side:
        # A long open cloak turned back around the outer arm.
        length = 0.10 if idx in (2, 3, 5, 6, 9, 10, 16, 25) else max(0.18, hem - 0.38)

        def drape(t, p):
            x, y, z = p
            a = 0.051 * sin(7 * t + 0.4 * z + idx) + 0.018 * sin(3 * t + z)
            return x + a * cos(t), y + a * sin(t), z + 0.061 * sin(3 * t)

        if idx != 1:
            shape(
                b,
                [
                    (length, 0, -0.196, 0.58, 0.25),
                    (length + 0.15, 0.02, -0.227, 0.56, 0.236),
                    (1.76, 0.018, -0.226, 0.524, 0.227),
                    (2.50, 0.014, -0.184, 0.509, 0.219),
                    (2.96, 0, -0.093, 0.501, 0.198),
                    (3.08, 0.026, -0.058, 0.308, 0.112),
                ],
                20,
                drape,
            )
    if not side:
        return
    shape(
        b,
        [
            (max(0.13, hem - 0.19), 0.466 * s, -0.051, 0.163, 0.239),
            (1.64, 0.473 * s, 0.022, 0.171, 0.282),
            (2.18, 0.474 * s, 0.071, 0.168, 0.261),
            (2.54, 0.431 * s, 0.097, 0.157, 0.213),
            (2.88, 0.386 * s, 0.024, 0.16, 0.227),
            (3.04, 0.331 * s, 0.018, 0.162, 0.178),
            (3.107, 0.285 * s, -0.014, 0.115, 0.104),
        ],
        18,
        drape,
    )
    count = 5 if idx <= 6 else 4
    for i in range(count):
        u = i / (count - 1)
        path = [
            (s * (0.226 + 0.187 * u), -0.026, 3.105 - 0.024 * u),
            (s * (0.19 + 0.23 * u), 0.195, 3.043 - 0.099 * u),
            (s * (0.034 + 0.31 * u), 0.309, 2.856 - 0.332 * u),
            (s * (-0.145 + 0.28 * u), 0.364, 2.683 - 0.432 * u),
            (-s * 0.326, 0.266, 2.51 - 0.323 * u),
            (-s * 0.415, 0.108, 2.571 - 0.326 * u),
        ]
        fold(b, path, [0.045, 0.085, 0.085, 0.076, 0.064, 0.016], 6 if idx <= 6 else 4)
    for i in range(3):
        path = [
            (s * 0.416, 0.18, 2.46 - 0.11 * i),
            (s * 0.356, 0.279, 2.29 - 0.18 * i),
            (s * 0.19, 0.36, 2.092 - 0.25 * i),
            (s * -0.116, 0.387, 1.957 - 0.303 * i),
            (s * -0.34, 0.275, 2.036 - 0.172 * i),
            (s * -0.395, 0.096, 2.147 - 0.158 * i),
        ]
        fold(b, path, [0.018, 0.048, 0.067, 0.064, 0.049, 0.012], 5 if idx <= 6 else 4)


def limb(b, side, pose, idx):
    elbow, tip = {
        "down": ((0.57, 0.087, 2.375), (0.608, 0.237, 1.704)),
        "low": ((0.567, 0.07, 2.379), (0.471, 0.415, 1.816)),
        "pen": ((0.627, 0.131, 2.36), (0.142, 0.495, 2.466)),
        "middle": ((0.571, 0.131, 2.434), (-0.009, 0.489, 2.485)),
        "hip": ((0.674, 0.037, 2.431), (0.426, 0.385, 2.132)),
        "rest": ((0.552, 0.034, 2.390), (0.677, 0.235, 1.80)),
        "breast": ((0.582, 0.138, 2.427), (-0.111, 0.384, 2.81)),
        "draw": ((0.547, 0.102, 2.445), (0.412 if side < 0 else 0.024, 0.692, 2.603)),
    }[pose]
    a = (side * 0.39, 0.005, 2.924)
    e = (side * elbow[0], *elbow[1:])
    h = (side * tip[0], *tip[1:])
    wrist = mix(e, h, 0.675)
    arm(b, a, e, wrist, h, idx <= 6)
    if idx in (1, 4, 6, 7, 8, 9, 10, 14, 15, 16, 17, 18, 27, 28):
        sleeve = 0.207 if idx in (1, 16, 17, 27) else 0.164
        sweep(
            b,
            [
                a,
                mix(a, e, 0.24),
                mix(a, e, 0.77),
                e,
                mix(e, wrist, 0.3),
                mix(e, wrist, 0.81),
                wrist,
            ],
            [0.166, 0.19, sleeve, 0.157, sleeve, 0.119, 0.091],
            8,
        )
        sweep(b, [mix(e, wrist, 0.84), wrist], [0.122, 0.107], 9)
    return mix(wrist, h, 0.563)


def panel(b, p, w, d, h, tilt=0, lean=0):
    # Bevelled tablet, cover or working slab.
    q = Batch()
    corners = [
        (-w + d * 0.12, -d),
        (w - d * 0.12, -d),
        (w, -d * 0.71),
        (w, d * 0.71),
        (w - d * 0.12, d),
        (-w + d * 0.12, d),
        (-w, d * 0.71),
        (-w, -d * 0.71),
    ]
    loft(
        q,
        [
            [(x * k, y * k, z) for x, y in corners]
            for z, k in ((-h, 0.93), (-h + 0.01, 1), (h - 0.01, 1), (h, 0.93))
        ],
    )
    frame(b, q, p, tilt=tilt, lean=lean)


def atelier(b, idx, prop, right_hand, left_hand):
    # Distinct signs of the arts. Small studies on plinths accompany the sculptors.
    if prop in ("palette", "brush", "board"):
        sweep(
            b,
            [
                plus(right_hand, (-0.165, 0.06, 0.18)),
                right_hand,
                plus(right_hand, (0.287, -0.045, -0.23)),
            ],
            [0.008, 0.023, 0.014],
            6,
        )
    if prop == "palette":
        bud(b, plus(left_hand, (-0.086, 0.081, 0.013)), (0.273, 0.195, 0.04), 12, 4)
        for k in (-1, 1):
            sweep(
                b,
                [
                    plus(left_hand, (0.031 * k, 0, -0.116)),
                    left_hand,
                    plus(left_hand, (0.076 * k, 0, 0.489)),
                    plus(left_hand, (0.078 * k, 0, 0.602)),
                ],
                [0.014, 0.023, 0.036, 0.011],
                6,
            )
    elif prop == "board":
        panel(b, (0, 0.608, 2.465), 0.444, 0.05, 0.334, lean=-0.84)
    elif prop == "slab":
        panel(
            b,
            (left_hand[0], left_hand[1] - 0.06, left_hand[2] * 0.49),
            0.071,
            0.243,
            left_hand[2] * 0.497,
            tilt=-0.017,
        )
    elif prop in ("tablet", "folio", "plate"):
        palm = right_hand if prop == "tablet" else left_hand
        panel(
            b,
            plus(palm, (-0.047, 0.042, -0.13)),
            0.182,
            0.041,
            0.218,
            tilt=0.20,
            lean=-0.30,
        )
        if prop == "folio":
            panel(
                b,
                plus(palm, (-0.045, 0.021, -0.131)),
                0.19,
                0.055,
                0.225,
                tilt=0.24,
                lean=-0.30,
            )
            sweep(
                b,
                [right_hand, plus(right_hand, (-0.191, 0.042, 0.117))],
                [0.019, 0.009],
                5,
            )
    elif prop == "medal":
        bud(b, plus(left_hand, (0, 0.059, 0)), (0.127, 0.045, 0.127), 12, 5)
        bud(b, plus(left_hand, (0, 0.094, 0)), (0.067, 0.017, 0.081), 7, 4)
    elif prop in ("chisel", "scroll"):
        sweep(
            b,
            [
                plus(left_hand, (-0.107, 0, 0.215)),
                left_hand,
                plus(left_hand, (0.121, 0.02, -0.215)),
            ],
            [0.032, 0.048, 0.035] if prop == "chisel" else [0.071, 0.072, 0.077],
            8,
        )
    elif prop == "wing":
        sweep(
            b,
            [
                plus(right_hand, (0.15, -0.04, 0.09)),
                right_hand,
                plus(right_hand, (-0.121, 0.019, -0.041)),
            ],
            [0.061, 0.071, 0.058],
            7,
        )
        for j in range(6):
            u = j / 5
            sweep(
                b,
                [
                    (-0.429, -0.023, 1.778),
                    (-0.613, -0.027, 1.434),
                    (-0.652 - 0.057 * u, 0.046, 0.83 + 0.17 * u),
                    (-0.39 - 0.22 * u, 0.106, 0.08 + 0.476 * u),
                ],
                [0.064, 0.082, 0.084, 0.013],
                6,
                0.6,
            )
    elif prop in ("idol", "effigy", "torso"):
        x = 0.608 if idx in (3, 4) else -0.597
        height = 0.67 if prop == "torso" else 0.42
        shape(b, [(0.003, x, 0.012, 0.191, 0.221), (height, x, 0.018, 0.179, 0.204)], 8)
        mini = Batch()
        chest(mini, False, True)
        if prop == "torso":
            mini.verts = [(u, v, (z - 1.69) * 0.59) for u, v, z in mini.verts]
            frame(b, mini, (x, 0.014, height - 0.027), scale=(0.74, 0.90, 1.08))
        else:
            bud(mini, (0, 0.05, 3.35), (0.207, 0.22, 0.266), 7, 4)
            for s in (-1, 1):
                sweep(
                    mini,
                    [
                        (s * 0.17, 0, 1.78),
                        (s * 0.22, 0.087, 1.17),
                        (s * 0.24, 0.084, 0.68),
                        (s * 0.25, 0, 0.026),
                    ],
                    [0.21, 0.157, 0.14, 0.08],
                    5,
                )
                sweep(
                    mini,
                    [
                        (s * 0.33, 0, 2.93),
                        (s * 0.553, 0.04, 2.441),
                        (0.18 * s, 0.277, 2.185),
                    ],
                    [0.149, 0.112, 0.087],
                    5,
                )
            if prop == "idol":
                shape(
                    mini,
                    [
                        (0.018, 0, 0, 0.512, 0.329),
                        (1.2, 0, 0, 0.46, 0.321),
                        (2.33, 0, 0, 0.329, 0.262),
                    ],
                    11,
                )
            frame(b, mini, (x, 0.034, height - 0.006), scale=(0.38, 0.38, 0.38))


def portrait(idx):
    name, hem, side, turn, beard, pose_r, pose_l, prop = MASTERS[idx - 1]
    figure = Batch()
    for s in (-1, 1):
        active = s == (-1 if idx % 2 else 1)
        x = s * (0.192 if active else 0.256)
        y = 0.137 if active else -0.097
        foot(figure, (x, y, 0), -0.34 * s, False)
        shape(
            figure,
            [
                (0.123, x, y, 0.083, 0.101),
                (0.232, x, y, 0.086, 0.092),
                (0.516, x, y - 0.054, 0.131, 0.149),
                (0.648, x, y - 0.036, 0.142, 0.156),
                (0.876, x * 0.92, y + 0.102, 0.122, 0.129),
                (0.966, x * 0.91, y + 0.134, 0.144, 0.144),
                (1.121, x * 0.9, y + 0.098, 0.164, 0.173),
                (1.481, s * 0.191, 0.026, 0.192, 0.204),
                (1.88, s * 0.169, 0.015, 0.201, 0.217),
            ],
            8,
        )
    chest(figure, False, True)
    robe(figure, idx, hem, side)
    right_hand = limb(figure, 1, pose_r, idx)
    left_hand = limb(figure, -1, pose_l, idx)
    atelier(figure, idx, prop, right_hand, left_hand)
    head = hair_and_face(idx <= 6, beard, False)
    if name in ("Cellini", "Raphael", "Rembrandt", "Leonardo"):
        shape(
            head,
            [
                (0.082, 0, 0, 0.238, 0.253),
                (0.119, 0, 0.025, 0.298, 0.277),
                (0.164, 0.026, 0, 0.291, 0.266),
                (0.267, 0.041, 0, 0.216, 0.224),
                (0.304, 0.056, 0, 0.14, 0.156),
            ],
            13,
        )
    if name in (
        "Raimondi",
        "Durer",
        "Titian",
        "Raphael",
        "Leonardo",
        "Rubens",
        "Phidias",
    ):
        for s in (-1, 1):
            for j in range(4):
                sweep(
                    head,
                    [
                        (s * 0.156, 0.036 - 0.047 * j, 0.131),
                        (s * 0.203, 0.032 - 0.051 * j, 0.02),
                        (s * 0.211, 0.047 - 0.057 * j, -0.141),
                        (s * 0.262, 0.038 - 0.046 * j, -0.244),
                        (s * 0.213, -0.026 * j, -0.359 + 0.037 * j),
                    ],
                    [0.032, 0.043, 0.049, 0.052, 0.018],
                    5,
                )
    frame(
        figure,
        head,
        (0, 0.066, 3.336),
        yaw=turn,
        lean=-0.24 if prop == "board" else -0.065 + 0.059 * sin(idx),
    )
    top = max(p[2] for p in figure.verts)
    base = 0.154
    scale = (2.8 - base + 0.016) / top
    # Our working poses are anatomical. Reflect X once for the survey wall frame.
    b = Batch()
    shape(
        b,
        [
            (0, 0, 0, 0.525, 0.525),
            (0.026, 0, 0, 0.525, 0.525),
            (0.04, 0, 0, 0.511, 0.511),
            (0.145, 0, 0, 0.511, 0.511),
            (base, 0, 0, 0.502, 0.502),
        ],
        18,
    )
    frame(b, figure, (0, -0.041, base - 0.016), scale=(-scale, scale, scale))
    return b


def resolve(b, w, d, h, material="Terra", wall=False):
    """Metres. Sculptures seated on z=0. Wall pieces have a 20 mm key into the backing."""
    fit(b, w, h, d)
    if not wall:
        b.verts = [(x, y + 0.02 - 0.5 * d, z) for x, y, z in b.verts]
    b.slots = [material] * len(b.slots)
    return b


def herm():
    b = Batch()
    shape(
        b,
        [
            (0, 0, 0, 0.313, 0.191),
            (0.055, 0, 0, 0.321, 0.204),
            (0.117, 0, 0.01, 0.308, 0.187),
            (0.176, 0, 0.013, 0.193, 0.162),
            (0.29, 0, 0.016, 0.143, 0.148),
        ],
        16,
    )
    frame(b, hair_and_face(True, False, False), (0, 0.055, 0.403), lean=-0.17)
    for s in (-1, 1):
        for j in range(3):
            fold(
                b,
                [
                    (0.168 * s, 0.021 - 0.064 * j, 0.506),
                    (0.217 * s, 0.017 - 0.061 * j, 0.349),
                    (0.23 * s, 0.078 - 0.056 * j, 0.251),
                    (0.208 * s, 0.143 - 0.055 * j, 0.186),
                    (0.273 * s, 0.12 - 0.055 * j, 0.121),
                ],
                [0.026, 0.041, 0.039, 0.037, 0.01],
                5,
            )
    shape(
        b,
        [
            (0.605, 0, -0.013, 0.185, 0.182),
            (0.65, 0, -0.012, 0.259, 0.214),
            (0.683, 0, -0.011, 0.26, 0.219),
        ],
        12,
    )
    return resolve(b, 0.58, 0.46, 0.68, "GraniteDark")


def anthemion(side=0):
    # Half-palmettes on the corners and facing spiral volutes at the divisions.
    b = Batch()
    for s in (side,) if side else (-1, 1):
        pts = []
        for i in range(21):
            a = 2.92 - 9.17 * i / 20
            radius = 0.243 - 0.196 * i / 20
            pts.append((s * (0.298 + radius * cos(a)), 0.01, 0.229 + radius * sin(a)))
        sweep(b, pts, [0.069 - 0.05 * i / 20 for i in range(21)], 6)
        fold(
            b,
            [
                (0, 0, 0.059),
                (0.162 * s, 0, 0.132),
                (0.266 * s, 0, 0.074),
                (0.54 * s, 0, 0.052),
                (0.638 * s, 0, 0.114),
                (0.582 * s, 0, 0.166),
                (0.553 * s, 0, 0.119),
            ],
            [0.061, 0.071, 0.061, 0.041, 0.033, 0.021, 0.009],
            5,
        )
        for j in range(5):
            u = (j + 0.52) / 5
            tip = (0.294 * sin(u * 1.52), 0.06, 0.463 + 0.354 * cos(1.42 * u))
            sweep(
                b,
                [
                    (s * 0.028, 0, 0.21),
                    (s * 0.096 * u, 0.026, 0.419),
                    (s * tip[0] * 0.91, 0.039, tip[2] - 0.064),
                    (s * tip[0], 0.025, tip[2]),
                ],
                [0.021, 0.031, 0.052, 0.019],
                6,
                0.6,
            )
        sweep(
            b,
            [
                (s * 0.038, 0.02, 0.238),
                (s * 0.053, 0.081, 0.357),
                (s * 0.11, 0.08, 0.391),
                (s * 0.17, 0.08, 0.276),
            ],
            [0.04, 0.053, 0.041, 0.012],
            5,
        )
    shape(
        b,
        [
            (0, 0.3 * side, -0.024, 0.314 if side else 0.61, 0.108),
            (0.044, 0.3 * side, -0.024, 0.303 if side else 0.585, 0.098),
        ],
        10,
    )
    return resolve(b, 0.38 if side else 0.68, 0.24, 0.75)


def acanthus():
    b = Batch()
    for s in (-1, 1):
        for j in range(6):
            u = (j + 0.5) / 6
            dx = 0.719 * sin(1.51 * u)
            height = 0.422 + 0.959 * cos(1.33 * u)
            fold(
                b,
                [
                    (0.02 * s, 0, 0.035),
                    (s * 0.134 * u, 0.067, 0.328),
                    (s * 0.51 * dx, 0.09, height * 0.822),
                    (s * 0.79 * dx, 0.105, height),
                    (s * dx, 0.171, height - 0.032),
                    (s * 0.92 * dx, 0.22, height - 0.191),
                ],
                [0.036, 0.047, 0.087, 0.107, 0.079, 0.011],
                6,
                0.72,
            )
            for k in (-1, 1):
                sweep(
                    b,
                    [
                        (s * 0.082 * u, 0.12, 0.19),
                        (s * 0.27 * dx, 0.146, 0.489),
                        (s * (0.66 * dx + k * 0.079), 0.174, height * 0.869),
                    ],
                    [0.021, 0.044, 0.009],
                    5,
                )
        sweep(
            b,
            [
                (s * 0.023, 0.21, 0.028),
                (s * 0.107, 0.276, 0.281),
                (s * 0.182, 0.314, 0.432),
                (s * 0.323, 0.344, 0.423),
                (s * 0.374, 0.337, 0.313),
            ],
            [0.066, 0.084, 0.085, 0.057, 0.018],
            6,
        )
    return resolve(b, 1.70, 0.22, 1.35, wall=True)


def lion():
    b = Batch()
    shape(
        b,
        [
            (-0.33, 0, 0.062, 0.141, 0.129),
            (-0.249, 0, 0.106, 0.227, 0.147),
            (-0.094, 0, 0.064, 0.263, 0.19),
            (0.033, 0, 0.042, 0.334, 0.226),
            (0.166, 0, 0.021, 0.358, 0.229),
            (0.251, 0, 0.034, 0.268, 0.183),
            (0.338, 0, 0.008, 0.163, 0.124),
        ],
        14,
    )
    for j in range(20):
        a = tau * j / 20

        def radial(offset, r, depth):
            return r * cos(a + offset), depth, r * sin(a + offset)

        sweep(
            b,
            [
                radial(0, 0.224, 0.117),
                radial(0.07, 0.332, 0.155),
                radial(-0.03, 0.429, 0.083),
                radial(-0.137, 0.499 + 0.044 * sin(7 * a), -0.023),
            ],
            [0.056, 0.098, 0.074, 0.016],
            6,
        )
    for s in (-1, 1):
        bud(b, (s * 0.135, 0.246, -0.131), (0.157, 0.116, 0.106))
        bud(b, (s * 0.143, 0.241, 0.052), (0.071, 0.048, 0.045))
        sweep(
            b,
            [
                (s * 0.016, 0.236, 0.065),
                (0.088 * s, 0.301, 0.104),
                (0.233 * s, 0.224, 0.14),
                (0.311 * s, 0.145, 0.093),
            ],
            [0.025, 0.058, 0.061, 0.024],
            6,
        )
        sweep(
            b,
            [
                (0.028 * s, 0.334, -0.172),
                (0.13 * s, 0.349, -0.161),
                (0.249 * s, 0.272, -0.183),
            ],
            [0.009, 0.026, 0.013],
            5,
        )
        bud(b, (s * 0.324, 0.078, 0.24), (0.08, 0.063, 0.109))
    shape(
        b,
        [
            (-0.123, 0, 0.362, 0.051, 0.041),
            (-0.055, 0, 0.373, 0.121, 0.043),
            (0.014, 0, 0.298, 0.078, 0.07),
            (0.174, 0, 0.214, 0.063, 0.042),
        ],
        9,
    )
    bud(b, (0, 0.273, -0.246), (0.179, 0.093, 0.083))
    return resolve(b, 0.45, 0.22, 0.47, wall=True)


def eagle():
    # Paired raised wings and opposed heads on the terracotta roof finials.
    b = Batch()
    shape(
        b,
        [
            (0, 0, 0, 0.256, 0.159),
            (0.084, 0, 0, 0.258, 0.159),
            (0.118, 0, 0, 0.167, 0.119),
            (0.279, 0, 0, 0.141, 0.097),
            (0.505, 0, 0.018, 0.232, 0.149),
            (0.699, 0, 0.017, 0.19, 0.104),
            (0.754, 0, 0, 0.118, 0.098),
        ],
        14,
    )
    for s in (-1, 1):
        fold(
            b,
            [
                (s * 0.07, 0.021, 0.619),
                (s * 0.16, 0.024, 0.782),
                (s * 0.124, 0.073, 0.928),
                (s * 0.17, 0.108, 0.97),
                (s * 0.233, 0.125, 0.94),
                (s * 0.258, 0.122, 0.865),
            ],
            [0.116, 0.082, 0.069, 0.081, 0.049, 0.008],
            7,
        )
        bud(b, (s * 0.159, 0.171, 0.951), (0.022, 0.019, 0.02), 6, 4)
        for j in range(9):
            u = j / 8
            sweep(
                b,
                [
                    (s * 0.12, -0.025, 0.523),
                    (s * 0.307, -0.021, 0.535 + 0.159 * u),
                    (s * (0.541 + 0.046 * u), -0.03, 0.509 + 0.401 * u),
                    (s * (0.599 - 0.079 * u), 0, 0.495 + 0.658 * u),
                ],
                [0.067, 0.098, 0.074, 0.014],
                6,
                0.55,
            )
        for j in range(6):
            u = j / 5
            sweep(
                b,
                [
                    (s * 0.117, 0.084, 0.523),
                    (s * 0.271, 0.112, 0.566 + 0.112 * u),
                    (s * 0.408, 0.085, 0.482 + 0.32 * u),
                    (s * 0.477, 0.049, 0.478 + 0.415 * u),
                ],
                [0.044, 0.071, 0.061, 0.015],
                6,
                0.57,
            )
        for j in range(4):
            u = j / 3
            sweep(
                b,
                [
                    (0, 0, 0.41),
                    (0.136 * s, 0.031, 0.23),
                    (0.345 * s * u, 0.046, 0.09 + 0.119 * u),
                ],
                [0.102, 0.084, 0.045],
                7,
                0.67,
            )
        sweep(
            b,
            [
                (s * 0.149, 0.03, 0.472),
                (s * 0.236, 0.092, 0.331),
                (s * 0.302, 0.076, 0.287),
                (s * 0.371, 0.117, 0.321),
            ],
            [0.082, 0.04, 0.034, 0.014],
            7,
        )
    bud(b, (0, 0.117, 0.524), (0.13, 0.065, 0.167), 10, 6)
    return resolve(b, 1.35, 0.55, 1.55)


def victory(kind):
    b = Batch()
    chest(b, False, False)
    frame(
        b,
        hair_and_face(False),
        (0, 0.038, 3.349),
        yaw=0.57 if kind == "canal" else 0.17,
        lean=-0.146,
    )

    def drape(t, p):
        x, y, z = p
        d = 0.047 * sin(12 * t + 0.39 * z + 0.56 * cos(3 * t - 0.91 * z))
        return x + cos(t) * d, y + sin(t) * d, z + 0.034 * cos(5 * t)

    shape(
        b,
        [
            (0.033, 0.099, -0.033, 0.54, 0.35),
            (0.194, 0.059, -0.023, 0.472, 0.314),
            (0.821, 0.023, 0.067, 0.397, 0.29),
            (1.366, -0.043, 0.082, 0.39, 0.306),
            (1.847, -0.049, 0.032, 0.415, 0.299),
            (2.21, 0, 0.022, 0.337, 0.262),
            (2.43, 0, 0.029, 0.352, 0.263),
            (2.563, 0, 0.061, 0.401, 0.249),
        ],
        30,
        drape,
    )
    coronal(b, 0, 0.018, 2.407, 0.344, 0.28, 0.044, n=13)
    for j in range(3):
        fold(
            b,
            [
                (0.342, 0.057, 3.042),
                (0.251, 0.265, 2.872 - 0.096 * j),
                (-0.006, 0.331, 2.689 - 0.107 * j),
                (-0.287, 0.218, 2.677 - 0.086 * j),
                (-0.404, 0.014, 2.917 - 0.116 * j),
            ],
            [0.044, 0.063, 0.071, 0.061, 0.026],
            5,
        )
    for s in (-1, 1):
        a = (s * 0.369, 0.008, 2.937)
        if kind == "canal":
            e = (s * 0.635, 0.22, 3.423)
            tip = (s * 0.066, 0.104, 3.968)
        elif kind == "genius":
            e = (s * 0.79, 0.083, 2.611)
            tip = (s * 1.173, 0.094, 3.018 if s > 0 else 2.175)
        else:
            e = (s * 0.909, 0.012, 2.702)
            tip = (s * 1.456, 0.117, 2.877)
        arm(b, a, e, mix(e, tip, 0.712), tip)
        if kind == "canal" and s < 0:
            continue
        for layer, num in ((0, 9), (1, 5)):
            for j in range(num):
                u = j / (num - 1)
                if kind == "canal":
                    pts = [
                        (0.18, -0.171, 2.876),
                        (0.32, -0.21, 3.433),
                        (0.683, -0.196, 3.623),
                        (0.988, -0.166, 2.983),
                        (0.993, -0.107, 2.42 - 1.397 * u + 0.616 * layer),
                    ]
                else:
                    pts = [
                        (0.16, -0.163, 2.796),
                        (0.46, -0.216, 3.205),
                        (0.873, -0.171, 3.348 + 0.133 * u),
                        (1.121 + 0.149 * u, -0.156, 3.137 + 0.302 * u),
                        (1.316 + 0.631 * u - 0.304 * layer, -0.241, 2.887 + 0.681 * u),
                    ]
                sweep(
                    b,
                    [(s * x, y + 0.109 * layer, z) for x, y, z in pts],
                    [0.062, 0.138, 0.145, 0.096, 0.014],
                    5,
                    0.62,
                )
    return b


def foliage(b, s):
    for j, (cx, z, r) in enumerate(
        ((1.191, 0.871, 0.645), (2.558, 0.622, 0.478), (3.348, 0.417, 0.312))
    ):
        path = []
        for i in range(24):
            u = i / 23
            a = -1.52 + 9.56 * u
            radius = r * (1 - 0.913 * u)
            path.append((s * (cx + cos(a) * radius), 0.019, z + sin(a) * radius))
        sweep(b, path, [0.099 - 0.076 * i / 23 for i in range(24)], 6)
        for i in (0, 2, 4, 6, 8):
            x, y, h = path[i]
            sweep(
                b,
                [
                    (x, y, h),
                    (x + 0.078 * s, 0.041, h + 0.11),
                    (x + 0.113 * s, 0.084, h + 0.202),
                    (x + 0.014 * s, 0.065, h + 0.281),
                ],
                [0.034, 0.093, 0.074, 0.009],
                5,
            )
        bud(b, path[-1], (0.079, 0.081, 0.079), 6, 4)
        sweep(
            b,
            [
                (s * (cx - r), 0, 0.068),
                (s * cx, 0, z - r),
                (s * (cx + 1.703 * r), 0, 0.118),
            ],
            [0.051, 0.109, 0.029],
            6,
        )


def glory(genius=False):
    b = Batch()
    if genius:
        # The genii carry implements on either side of a central panel.
        q = victory("genius")
        for s in (-1, 1):
            frame(
                b,
                q,
                (s * 1.264, 0.011, 0.116),
                tilt=-0.089,
                scale=(-s * 0.784, 0.685, 0.784),
            )
        panel(b, (0, 0.079, 1.71), 0.382, 0.061, 0.461, tilt=0.062)
        for i in (-1, 1):
            sweep(
                b,
                [
                    (i * 0.316, 0.182, 1.059),
                    (-i * 0.076, 0.177, 1.941),
                    (-i * 0.344, 0.154, 2.445),
                ],
                [0.034, 0.047, 0.021],
                6,
            )
    else:
        frame(b, victory("glory"), (0, 0.026, 0.072))
    for s in (-1, 1):
        foliage(b, s)
        fold(
            b,
            [
                (s * 0.276, -0.1, 0.187),
                (s * 1.538, -0.099, 0.089),
                (s * 2.319, -0.077, 0.906),
                (s * 2.179, -0.094, 1.798),
                (s * 1.543, -0.107, 2.178),
                (s * 1.228, 0, 2.764),
            ],
            [0.061, 0.101, 0.136, 0.112, 0.087, 0.033],
            6,
        )
        for i in range(5):
            u = i / 4
            sweep(
                b,
                [
                    (s * 2.184, -0.041, 1.131),
                    (s * (2.218 + 0.133 * u), 0.031, 1.448),
                    (s * (2.359 + 0.263 * u), 0.001, 1.793 + 0.211 * u),
                    (s * (2.307 + 0.488 * u), 0, 1.89 + 0.478 * u),
                ],
                [0.028, 0.084, 0.093, 0.018],
                5,
            )
    return resolve(
        b,
        3.6 if genius else 4,
        0.27 if genius else 0.31,
        1.15 if genius else 1.55,
        wall=True,
    )


def canal():
    # Copper caryatids lean inwards, raising the round portrait frames.
    b = Batch()
    q = victory("canal")
    for s in (-1, 1):
        frame(
            b, q, (s * 1.713, 0.014, 0.028), tilt=-0.413, scale=(s * 0.269, 0.28, 0.256)
        )
        x = s * 1.541
        z = 1.179
        panel(b, (x, -0.064, z), 0.232, 0.057, 0.225)
        frame(
            b,
            hair_and_face(False),
            (x, 0.023, z),
            yaw=s * 0.55,
            scale=(0.393, 0.34, 0.414),
        )
        for radius in (0.154, 0.187):
            sweep(
                b,
                [
                    (x + radius * cos(a), 0.018, z + radius * sin(a))
                    for a in (tau * i / 20 for i in range(21))
                ],
                0.017,
                5,
            )
        for cx, h, r in (
            (1.214, 1.277, 0.112),
            (1.235, 1.081, 0.061),
            (0.597, 1.314, 0.067),
        ):
            pts = []
            for i in range(15):
                a = -1.839 - 8.914 * i / 14
                pts.append(
                    (
                        s * (cx + cos(a) * r * (1 - 0.802 * i / 14)),
                        0.017,
                        h + sin(a) * r * (1 - 0.802 * i / 14),
                    )
                )
            sweep(b, pts, [0.035 - 0.024 * i / 14 for i in range(15)], 5)
        for k in (0, 0.071):
            fold(
                b,
                [
                    (s * 1.327, -0.035, 1.175 + k),
                    (s * 1.171, -0.039, 1.122 + k),
                    (s * 0.899, -0.033, 1.354 + k),
                    (s * 0.598, -0.033, 1.345 + k),
                    (s * 0.437, -0.033, 1.381 + k),
                ],
                [0.043, 0.056, 0.059, 0.042, 0.022],
                6,
            )
    return resolve(b, 3.6, 0.25, 1.35, "Copper", True)


def person(angle, pose, female=False, crown=False):
    b = Batch()
    chest(b, False, not female)
    head = hair_and_face(False, not female, female)
    if crown:
        coronal(head, 0, 0, 0.183, 0.199, 0.221, 0.042, n=15)
        for j in range(7):
            a = pi * j / 6
            sweep(
                head,
                [
                    (0.2 * cos(a), 0.196 * sin(a), 0.152),
                    (0.236 * cos(a), 0.23 * sin(a), 0.316),
                ],
                [0.052, 0.039],
                5,
            )
    frame(b, head, (0, 0.041, 3.36), yaw=angle)
    for s, (x, z, wrist_x, wrist_z) in zip((-1, 1), pose):
        arm(
            b,
            (0.38 * s, 0.025, 2.931),
            (x, 0.157, z),
            (wrist_x, 0.321, wrist_z),
            plus((wrist_x, 0.321, wrist_z), (0.154 * s, 0.056, 0.022)),
        )
    for j in range(4):
        fold(
            b,
            [
                (0.321, 0.063, 3.082),
                (0.168, 0.301, 2.915 - 0.09 * j),
                (-0.018, 0.359, 2.838 - 0.161 * j),
                (-0.299, 0.234, 2.728 - 0.14 * j),
                (-0.421, 0.031, 2.72 - 0.11 * j),
            ],
            [0.054, 0.097, 0.083, 0.061, 0.026],
            5,
        )
    return b


def relief_group(b, group, x, z, scale):
    """Align the backs of separate repoussé groups with the same tympanum plane."""
    rear = min(y for _, y, _ in group.verts) * scale[1]
    frame(b, group, (x, -rear, z), scale=scale)


def patronage():
    """Eastern tympanum. Two eagles flank Authority. The arts face inwards."""
    b = Batch()
    core = person(
        0.13, ((-0.55, 2.397, -0.773, 2.115), (0.533, 2.467, 0.838, 2.073)), True, True
    )
    panel(core, (0, -0.196, 0.971), 0.526, 0.271, 0.87)
    for s in (-1, 1):
        k = 0.25 * s
        sweep(
            core,
            [
                (k, 0, 1.782),
                (k, 0.49, 1.695),
                (k, 0.511, 0.95),
                (k, 0.508, 0.201),
                (k, 0.738, 0.138),
            ],
            [0.259, 0.329, 0.218, 0.173, 0.108],
            9,
        )
        for i in range(4):
            x = k + 0.119 * (i - 1.5)
            fold(
                core,
                [
                    (x, 0.148, 2.327),
                    (x, 0.316, 1.994),
                    (x, 0.694, 1.731),
                    (x + 0.07, 0.717, 1.223),
                    (x, 0.606, 0.703),
                    (x + 0.062, 0.734, 0.22),
                ],
                [0.091, 0.135, 0.139, 0.109, 0.093, 0.057],
                5,
            )
        frame(core, eagle(), (s * 1.164, 0.007, 0.063), scale=(1.03, 1.1, 1.206))
    relief_group(b, core, -0.03, 0, (0.683, 0.865, 0.622))
    for s in (-1, 1):
        # Draped standing artist with one foot advanced.
        q = person(
            0.64, ((-0.516, 2.571, 0.171, 2.291), (0.611, 2.322, 0.771, 2.11)), s > 0
        )
        for k in (-1, 1):
            sweep(
                q,
                [
                    (0.172 * k, 0.018, 1.941),
                    (0.286 * k, 0.202, 1.217),
                    (0.422 * k, 0.321, 0.958),
                    (0.532 * k, 0.034, 0.516),
                    (0.64 * k, 0.102, 0.136),
                    (0.79 * k, 0.318, 0.106),
                ],
                [0.213, 0.227, 0.157, 0.152, 0.093, 0.073],
                7,
            )
        shape(
            q,
            [
                (1.21, 0.006, 0, 0.491, 0.341),
                (1.752, 0.018, 0.014, 0.447, 0.331),
                (2.227, 0.023, 0, 0.344, 0.259),
            ],
            18,
            lambda a, p: plus(
                p, (0.047 * cos(7 * a), 0.042 * sin(7 * a), 0.123 * cos(3 * a))
            ),
        )
        for i in range(5):
            fold(
                q,
                [
                    (-0.332, 0.184, 2.74),
                    (-0.327 + i * 0.066, 0.329, 2.27),
                    (-0.251 + i * 0.087, 0.395, 1.94),
                    (0.062 + i * 0.106, 0.353, 1.551),
                    (0.331 + i * 0.137, 0.096, 0.418),
                ],
                [0.043, 0.079, 0.114, 0.092, 0.032],
                5,
            )
        relief_group(b, q, s * 2.074, 0.035, (s * 0.539, 0.636, 0.416))
        # One seated, one leaning figure at either side of the panel.
        for j in (0, 1):
            a = person(
                0.733,
                ((-0.471, 2.452, -0.735, 2.01), (0.672, 2.619, 1.189, 2.522)),
                s < 0,
            )
            a.verts = [(x, y, z - 1.81) for x, y, z in a.verts]
            q = Batch()
            frame(q, a, (0, 0, 0.877), tilt=-0.22 if j else 0.321)
            for k in (-1, 1):
                sweep(
                    q,
                    [
                        (0.176 * k, 0.019, 0.842),
                        (-0.482 + k * 0.18, 0.076, 0.846),
                        (-0.737 + k * 0.152, 0.104, 0.694),
                        (-1.145 + k * 0.206, 0.207, 0.214),
                        (-1.286 + k * 0.172, 0.371, 0.097),
                    ],
                    [0.26, 0.261, 0.211, 0.119, 0.078],
                    7,
                )
            for i in range(5):
                sweep(
                    q,
                    [
                        (0.221, 0.014, 1.425),
                        (0.244 - 0.157 * i, 0.316, 1.006),
                        (-0.159 - 0.197 * i, 0.382, 0.676),
                        (-0.312 - 0.261 * i, 0.254, 0.052),
                    ],
                    [0.063, 0.151, 0.146, 0.119],
                    6,
                )
            relief_group(
                b,
                q,
                s * (3.401 + 1.551 * j),
                0.039,
                (-s * 0.628, 0.519, 0.398 - 0.156 * j),
            )
        for i in range(3):
            sweep(
                b,
                [
                    (s * 4.997, 0.064, 0.082),
                    (s * 5.49, 0.044, 0.199 - i * 0.056),
                    (s * 6.811, 0.021, 0.037),
                ],
                [0.078, 0.057, 0.024],
                6,
            )
    b.verts = [(-x, y, z) for x, y, z in b.verts]
    b.faces = [f[::-1] for f in b.faces]
    return resolve(b, 14, 0.55, 2.25, "Copper", True)


def build():
    """One reusable mesh per motif. No collision, map access or random state."""
    result = {f"Master{k:02}": portrait(k) for k in range(1, len(MASTERS) + 1)}
    result.update(
        Herm=herm(),
        Anthemion=anthemion(),
        AnthemionL=anthemion(-1),
        AnthemionR=anthemion(1),
        Acanthus=acanthus(),
        Lion=lion(),
        Eagle=eagle(),
        Glory=glory(),
        Genius=glory(True),
        Canal=canal(),
        Patronage=patronage(),
    )
    return result
