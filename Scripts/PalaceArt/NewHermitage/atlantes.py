"""New Hermitage. Granite telamons, December 1917. See NewHermitageAtlantes.md.

The axial sections below are artistic estimates in metres. The shoulder
cavities and their returning arms share topology with the thorax. All ten
stations have the same silhouette within the tolerances of the published scan.
"""

from math import cos, sin, exp, hypot, tau, pi, copysign
from modules import Batch

STONE = "GraniteDark"
HEIGHT = 5.26
BEAM_HALF_WIDTH = 0.39
SIDES = (-1, 1)


def _g(x):
    return exp(-x * x)


def _mix(a, b, t):
    return tuple(x + t * (y - x) for x, y in zip(a, b))


def _unit(a):
    d = hypot(*a)
    return tuple(x / d for x in a)


def _cross(a, b):
    x, y, z = a
    u, v, w = b
    return y * w - z * v, z * u - x * w, x * v - y * u


def _curve(rows, count):
    """Catmull-Rom splines in section space."""
    for k in range(len(rows) - 1):
        a, b, c, d = (rows[max(0, min(len(rows) - 1, k + t))] for t in (-1, 0, 1, 2))
        for i in range(count):
            u = i / count
            yield tuple(
                q
                + 0.5
                * u
                * (
                    r
                    - p
                    + u * (2 * p - 5 * q + 4 * r - s + u * (3 * q - p - 3 * r + s))
                )
                for p, q, r, s in zip(a, b, c, d)
            )
    yield rows[-1]


def _theta(n):
    return (i * tau / n for i in range(n))


def _loft(b, rings, flip=False):
    """Stitched closed rings. Fans allow a non-planar cut on an occluded end."""
    rings = list(rings)
    n = len(rings[0])
    pts = [p for row in rings for p in row]
    faces = []
    for j in range(len(rings) - 1):
        for i in range(n):
            a, c = n * j + i, n * j + (i + 1) % n
            faces.append((a, c, c + n, a + n))
    for j in (0, len(rings) - 1):
        anchor = len(pts)
        pts.append(tuple(sum(axis) / n for axis in zip(*rings[j])))
        for i in range(n):
            a, c = n * j + i, n * j + (i + 1) % n
            faces.append((anchor, a, c) if j else (anchor, c, a))
    b.add(pts, [f[::-1] for f in faces] if flip else faces, STONE)


def _strand(b, control, n=8, sub=2, flatten=1.0, grooves=0):
    """Transport a tapered, optionally fluted lock or a carved edge."""
    path = list(_curve(control, sub))
    rings = []
    up = None
    for i, (x, y, z, r) in enumerate(path):
        start, end = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        tangent = _unit(tuple(q - p for p, q in zip(start[:3], end[:3])))
        if up is None:
            up = (0, 1, 0) if abs(tangent[1]) < 0.92 else (1, 0, 0)
        across = _unit(_cross(up, tangent))
        up = _cross(tangent, across)
        # A curl must not double back inside its own bend. Limit the
        # radius at tight turns by the local radius of curvature.
        if 0 < i < len(path) - 1:
            prev = tuple(p - q for p, q in zip((x, y, z), start))
            nxt = tuple(q - p for p, q in zip((x, y, z), end))
            bend = hypot(*(p - q for p, q in zip(_unit(prev), _unit(nxt))))
            r = min(r, 0.34 * (hypot(*prev) + hypot(*nxt)) / max(1e-6, bend))
        ring = []
        for t in _theta(n):
            radius = r * (1.0 + 0.135 * cos(grooves * t + i * 0.14)) if grooves else r
            ring.append(
                tuple(
                    p + radius * (a * cos(t) + flatten * c * sin(t))
                    for p, a, c in zip((x, y, z), across, up)
                )
            )
        rings.append(ring)
    _loft(b, rings)


def _plate(b):
    def corners(hx, hy, z):
        bevel = 0.012
        return [
            (sx * x, sy * y, z)
            for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))
            for x, y in (
                [(hx, hy - bevel), (hx - bevel, hy)]
                if sx * sy > 0
                else [(hx - bevel, hy), (hx, hy - bevel)]
            )
        ]

    _loft(
        b,
        [
            corners(0.61 - d, 0.46 - d, z)
            for d, z in ((0.009, 0), (0, 0.009), (0, 0.17), (0.009, 0.18))
        ],
    )


def _leg(b, s):
    # The long axis travels from a turned-out sole through the Achilles,
    # gastrocnemius, patella and paired vasti to the hip.
    stations = [
        # Z, foot-axis X, Y, half width, heel, forefoot
        (0.176, 0.252, -0.165, 0.135, 0.163, 0.54),
        (0.197, 0.252, -0.165, 0.155, 0.187, 0.592),
        (0.234, 0.252, -0.165, 0.151, 0.18, 0.599),
        (0.273, 0.252, -0.165, 0.140, 0.171, 0.525),
        (0.315, 0.250, -0.164, 0.132, 0.155, 0.414),
        (0.372, 0.249, -0.166, 0.126, 0.133, 0.28),
        (0.422, 0.248, -0.175, 0.124, 0.125, 0.192),
        (0.48, 0.247, -0.18, 0.117, 0.127, 0.158),
        (0.60, 0.246, -0.167, 0.126, 0.145, 0.154),
        (0.82, 0.243, -0.137, 0.162, 0.197, 0.155),
        (1.03, 0.236, -0.108, 0.198, 0.237, 0.179),
        (1.19, 0.233, -0.066, 0.208, 0.249, 0.18),
        (1.33, 0.23, -0.022, 0.19, 0.207, 0.18),
        (1.47, 0.226, 0.017, 0.168, 0.172, 0.177),
        (1.555, 0.224, 0.036, 0.166, 0.167, 0.177),
        (1.64, 0.224, 0.049, 0.18, 0.193, 0.18),
        (1.733, 0.229, 0.05, 0.188, 0.196, 0.183),
        (1.79, 0.235, 0.044, 0.194, 0.204, 0.19),
        (1.92, 0.243, 0.038, 0.224, 0.228, 0.226),
        (2.12, 0.259, 0.022, 0.261, 0.271, 0.272),
        (2.35, 0.27, 0.005, 0.284, 0.319, 0.302),
        (2.50, 0.27, -0.015, 0.29, 0.357, 0.319),
        (2.65, 0.255, -0.048, 0.292, 0.386, 0.333),
        (2.78, 0.243, -0.05, 0.278, 0.36, 0.33),
        (2.95, 0.23, -0.012, 0.23, 0.27, 0.24),
    ]
    rings = []
    for z, x, y, w, heel, fore in _curve(stations, 2):
        row = []
        for t in _theta(32):
            a, c = cos(t), sin(t)
            front = max(c, 0)
            turn = _g(max(0, z - 0.21) / 0.25)
            # The metatarsal heads form a broad diagonal shelf under the toes.
            ball = _g(max(0, z - 0.21) / 0.096) * front
            dy = (fore if c > 0 else heel) * c
            dx = a * w
            if c > 0:
                dy += ball * fore * (c**0.55 - c) - 0.074 * ball * a
                dx += w * ball * (1.34 * copysign(abs(a) ** 0.72, a) - a)
            if z < 0.7:
                dx += 0.26 * turn * max(dy, 0)
                # The outer metatarsals continue into the little toe.
                dx += 0.024 * ball * _g((a - 0.68) / 0.31)
                dy += 0.009 * sin(13 * t + 0.35) * ball * _g((z - 0.27) / 0.04)
                dx += (
                    a
                    * 0.031
                    * _g((z - 0.392 + 0.029 * a) / 0.054)
                    * _g((c + 0.15) / 0.4)
                )
                dy += 0.026 * front * _g((a - 0.08) / 0.21) * _g((z - 0.42) / 0.10)
                dy -= 0.02 * _g((a + 0.86) / 0.25) * _g((z - 0.23) / 0.055) * front
            shin = _g((z - 1.11) / 0.42)
            dy += (
                front
                * shin
                * (
                    0.033 * _g((a + 0.13) / 0.14)
                    + 0.027 * _g((a - 0.34) / 0.30)
                    - 0.009 * _g((a - 0.11) / 0.137)
                )
            )
            dy -= (
                max(-c, 0)
                * shin
                * (0.032 * _g((a + 0.34) / 0.41) - 0.014 * _g(a / 0.16))
            )
            dx += (
                a
                * (
                    0.018 * _g((z - 1.11 - 0.13 * a) / 0.18)
                    + 0.021 * _g((z - 1.67) / 0.054)
                )
                * _g(c / 0.4)
            )
            # Faceted kneecap and the medial bulge above it.
            dy += front * (
                0.063 * _g((z - 1.65) / 0.109) * _g(a / 0.55)
                - 0.018 * _g((z - 1.548) / 0.034) * _g(a / 0.53)
                - 0.012 * _g((z - 1.768) / 0.042) * _g(a / 0.50)
                + 0.057 * _g((a + 0.48) / 0.34) * _g((z - 1.846) / 0.111)
                + 0.043 * _g((a - 0.36) / 0.42) * _g((z - 2.10) / 0.30)
            )
            dx += a * 0.018 * _g((z - 2.18) / 0.31)
            row.append((s * (x + dx), y + dy, z))
        rings.append(row)
    _loft(b, rings, s < 0)

    # Five toes, with the longer big toe close to the medial edge.
    for j, (end, r) in enumerate(
        zip((0.528, 0.51, 0.493, 0.463, 0.429), (0.047, 0.036, 0.034, 0.031, 0.028))
    ):
        x = (0.272, 0.350, 0.416, 0.477, 0.533)[j]
        rows = []
        start = 0.331 - 0.030 * j
        for t, w, h in (
            (0, 0.93, 1.0),
            (0.23, 1.0, 1.0),
            (0.38, 1.04, 0.98),
            (0.52, 0.97, 0.94),
            (0.68, 1.0, 0.96),
            (0.79, 1.0, 0.93),
            (0.905, 0.91, 0.85),
            (0.966, 0.76, 0.69),
            (1, 0.27, 0.25),
        ):
            y = start + (end - start) * t
            row = []
            for u in _theta(14):
                # Broad bed of the nail and the short incised recess behind it.
                cap = max(0, -sin(u)) ** 3
                nail = 0.003 * cap * (_g((t - 0.815) / 0.112) - _g((t - 0.66) / 0.05))
                z = 0.175 + r * (0.97 - 0.93 * h * sin(u)) - 0.009 * t * t + nail
                row.append(
                    (s * (x - (0.036 + 0.012 * j) * (1 - t) + r * w * cos(u)), y, z)
                )
            rows.append(row)
        _loft(b, rows, s < 0)


def _trunk(t, z, x, y):
    # Surface carving on the continuous torso, in the local anatomical frame.
    u, v = abs(x), sin(t)
    f = max(0, v)
    pec = _g((u - 0.27) / 0.281) * _g((z - 4.109 + 0.04 * u) / 0.185)
    chest_line = 3.921 + 0.103 * u + 0.10 * _g((u - 0.56) / 0.091)
    groove = _g((z - chest_line) / 0.028) * _g((u - 0.24) / 0.28)
    chest = (
        0.100 * pec - 0.035 * groove - 0.038 * _g(u / 0.041) * _g((z - 4.067) / 0.26)
    )
    chest += 0.017 * _g((u - 0.355) / 0.034) * _g((z - 4.017) / 0.029)
    collar = 0.033 * _g((z - 4.284 - 0.18 * u) / 0.038) * _g((u - 0.25) / 0.29)
    ribs = 0.0
    for i in range(3):
        curve = 3.63 + 0.118 * i + 0.29 * (u - 0.37) - 0.21 * (y - 0.15)
        ribs += (
            0.033
            * _g((z - curve) / 0.043)
            * _g((u - 0.48) / 0.145)
            * _g((y - 0.17) / 0.226)
        )
    # Serratus, rib margin, rectus and external obliques.
    arch = 3.823 - 0.66 * (u**1.25)
    ribs += 0.031 * _g((z - arch) / 0.058) * _g((u - 0.227) / 0.194) * f
    ribs -= 0.022 * _g((z - arch + 0.069) / 0.045) * _g((u - 0.26) / 0.147) * f
    gut = 0.056 * _g((u - 0.129) / 0.121) * _g((z - 3.569) / 0.286)
    gut -= 0.025 * _g(u / 0.029) * _g((z - 3.618) / 0.326)
    gut -= 0.028 * _g((u - 0.282) / 0.048) * _g((z - 3.438) / 0.285)
    gut -= 0.015 * _g((z - 3.289 + 0.07 * u) / 0.032) * _g((u - 0.12) / 0.12)
    gut += 0.037 * _g((z - 3.155) / 0.16) * _g(u / 0.19)
    gut -= 0.048 * _g(u / 0.043) * _g((z - 3.22) / 0.026)
    gut += 0.035 * _g((u - 0.359) / 0.080) * _g((z - 3.177) / 0.128)
    spine = 0.043 * _g(u / 0.053) * _g((z - 3.81) / 0.7)
    neck = 0.034 * _g((u - 0.063 - 0.47 * (z - 4.29)) / 0.048) * _g((z - 4.465) / 0.19)
    return (
        x + cos(t) * ribs,
        max(
            -0.46, y + f * (chest + collar + gut + neck) + v * ribs + max(-v, 0) * spine
        ),
        z,
    )


def _arm(s, n):
    # Pairs of section poles (Y,Z) run along the outside and inside of
    # the flexed arm. This preserves the tight V at the elbow.
    controls = [
        # lateral axis, half width, lower (outside) and upper (inside) poles
        (0.601, 0.140, 0.191, 4.024, -0.299, 4.343),
        (0.643, 0.201, 0.211, 4.126, -0.292, 4.514),
        (0.671, 0.237, 0.252, 4.234, -0.201, 4.643),
        (0.68, 0.230, 0.344, 4.314, -0.06, 4.714),
        (0.683, 0.208, 0.468, 4.393, 0.123, 4.765),
        (0.682, 0.195, 0.627, 4.488, 0.317, 4.844),
        (0.68, 0.164, 0.788, 4.62, 0.464, 4.872),
        (0.676, 0.143, 0.901, 4.732, 0.515, 4.907),
        (0.668, 0.139, 0.944, 4.823, 0.53, 4.928),
        (0.66, 0.141, 0.938, 4.914, 0.518, 4.945),
        (0.65, 0.15, 0.836, 5.013, 0.482, 4.95),
        (0.643, 0.162, 0.644, 5.12, 0.410, 4.956),
        (0.638, 0.147, 0.452, 5.181, 0.297, 4.968),
        (0.635, 0.122, 0.265, 5.203, 0.179, 4.999),
        (0.632, 0.101, 0.097, 5.206, 0.054, 5.034),
        (0.641, 0.105, 0.004, 5.238, -0.056, 5.055),
        (0.65, 0.093, -0.061, 5.290, -0.165, 5.075),
        (0.663, 0.076, -0.131, 5.355, -0.282, 5.106),
        (0.666, 0.062, -0.197, 5.387, -0.348, 5.155),
    ]
    for j, (x, w, a, c, d, e) in enumerate(_curve(controls, 2)):
        # The elbows draw in over the head while the upper arms flare.
        t0 = min(1.0, max(0.0, (j - 4.0) / 25.0))
        x += (BEAM_HALF_WIDTH - 0.63) * t0 * t0 * (3 - 2 * t0) - 0.044 * _g(
            (j - 8) / 7.0
        )
        w += 0.023 * _g((j - 18) / 6.0) - 0.022 * _g((j - 6) / 5.0)
        row = []
        for t in _theta(n):
            u, v = cos(t), sin(t)
            turn = min(1.0, j / 4.0)
            # Deltoid, triceps and returning brachioradialis.
            muscle = (
                1
                + 0.075 * _g((j - 7) / 3) * cos(3 * t - 0.7)
                + 0.071 * _g((j - 22) / 4.0) * cos(3 * t + 1.6)
                + 0.025 * _g((j - 28) / 6.0) * cos(5 * t)
            )
            y = (a + d) / 2 + v * (a - d) / 2 * muscle - u * 0.028 * (1 - turn)
            z = (c + e) / 2 + v * (c - e) / 2 * muscle - u * 0.17 * (1 - turn)
            z += 0.067 * _g((j - 12) / 7.0)
            row.append((s * (x + u * w * muscle), y, z))
        yield row


def _trunk_with_arms(b):
    # Neck and back are carried forward under the weight of the architrave.
    stations = [
        (2.52, -0.02, 0.446, 0.306),
        (2.65, -0.021, 0.494, 0.34),
        (2.78, -0.003, 0.509, 0.351),
        (2.94, 0.04, 0.496, 0.336),
        (3.08, 0.063, 0.471, 0.314),
        (3.24, 0.039, 0.452, 0.31),
        (3.40, 0.017, 0.462, 0.326),
        (3.58, -0.012, 0.51, 0.359),
        (3.74, -0.034, 0.565, 0.388),
        (3.89, -0.04, 0.595, 0.402),
        (4.0, -0.044, 0.609, 0.403),
        (4.122, -0.04, 0.623, 0.393),
        (4.24, -0.033, 0.609, 0.354),
        (4.355, -0.017, 0.537, 0.307),
        (4.445, 0.029, 0.384, 0.251),
        (4.52, 0.083, 0.301, 0.238),
        (4.615, 0.147, 0.258, 0.242),
        (4.712, 0.198, 0.213, 0.212),
    ]
    n = 64
    rows = list(_curve(stations, 4))
    points = [
        _trunk(t, z, w * cos(t), y + d * sin(t))
        for z, y, w, d in rows
        for t in _theta(n)
    ]
    faces = []
    lo, hi, half = 40, 56, 6

    def ix(j, i):
        return j * n + i % n

    for j in range(len(rows) - 1):
        for i in range(n):
            if lo <= j < hi and (i + half) % (n // 2) < 2 * half:
                continue
            faces.append((ix(j, i), ix(j, i + 1), ix(j + 1, i + 1), ix(j + 1, i)))
    for j in (0, len(rows) - 1):
        a = len(points)
        points.append((0, rows[j][1], rows[j][0]))
        for i in range(n):
            faces.append(
                (a, ix(j, i), ix(j, i + 1)) if j else (a, ix(j, i + 1), ix(j, i))
            )
    smooth = set()
    for s in SIDES:
        base = 0 if s == 1 else n // 2
        patch = [(lo, i) for i in range(half)] + [(j, half) for j in range(lo, hi)]
        patch += [(hi, i) for i in range(half, -half, -1)]
        patch += [(j, -half) for j in range(hi, lo, -1)] + [
            (lo, i) for i in range(-half, 0)
        ]
        prev = [ix(j, base + s * i) for j, i in patch]
        smooth.update(prev)
        m = len(prev)
        # The first section starts at the most lateral pole. Match it
        # with the inferior end of the opening before raising the arm.
        for j, ring in enumerate(_arm(s, m)):
            curr = list(range(len(points), len(points) + m))
            points.extend(ring)
            if j < 5:
                smooth.update(curr)
            for i in range(m):
                f = (prev[i - 1], prev[i], curr[i], curr[i - 1])
                faces.append(f if s > 0 else f[::-1])
            prev = curr
        anchor = len(points)
        points.append(tuple(sum(a) / m for a in zip(*ring)))
        for i in range(m):
            f = (prev[i - 1], prev[i], anchor)
            faces.append(f if s > 0 else f[::-1])
    for _ in range(2):
        smooth.update(
            {i for face in faces if any(j in smooth for j in face) for i in face}
        )
    links = {i: set() for i in smooth}
    for face in faces:
        for j, i in enumerate(face):
            if i in links:
                links[i].update((face[j - 1], face[(j + 1) % len(face)]))
    for _ in range(12):
        revised = {
            i: _mix(
                points[i],
                tuple(sum(a) / len(v) for a in zip(*(points[k] for k in v))),
                0.63,
            )
            for i, v in links.items()
        }
        for i, p in revised.items():
            points[i] = p
    # Remove unused shoulder samples.
    used = sorted({i for face in faces for i in face})
    remap = {i: j for j, i in enumerate(used)}
    b.add([points[i] for i in used], [tuple(remap[i] for i in f) for f in faces], STONE)


def _hand(b, s):
    first = len(b.verts)
    # Fingers clasp the vertical cheek of the beam. The nail beds and
    # tendons run on the exposed surface, the thumb beneath the cornice.
    for i, (y, z, dy, dz, r) in enumerate(
        (
            (-0.287, 5.174, -0.183, 0.120, 0.033),
            (-0.241, 5.218, -0.169, 0.186, 0.039),
            (-0.206, 5.266, -0.143, 0.224, 0.041),
            (-0.160, 5.298, -0.117, 0.210, 0.037),
        )
    ):
        rows = []
        for t, w in (
            (-0.17, 0.86),
            (0.08, 1.10),
            (0.26, 0.98),
            (0.49, 1.04),
            (0.63, 0.93),
            (0.8, 0.96),
            (0.916, 0.93),
            (0.97, 0.72),
            (1, 0.33),
        ):
            yy = y + dy * t + 0.011 * t * (1 - t) * (i - 1)
            zz = z + dz * t + 0.026 * t * (1 - t)
            axis = _unit((dz, -dy))
            rows.append(
                [
                    (
                        s
                        * (
                            0.661
                            + r * w * cos(u)
                            + 0.005 * sin(t * pi)
                            + 0.003 * max(0, cos(u)) ** 3 * _g((t - 0.856) / 0.082)
                        ),
                        yy + r * w * axis[0] * sin(u),
                        zz + r * w * axis[1] * sin(u),
                    )
                    for u in _theta(12)
                ]
            )
        _loft(b, rows, s < 0)
        _strand(
            b,
            [
                (s * 0.720, -0.018, 5.167, 0.004),
                (s * 0.730, (y - 0.035) * 0.49, (z + 5.176) * 0.5, 0.012),
                (s * 0.713, y, z, 0.014),
                (s * 0.692, y + 0.25 * dy, z + 0.25 * dz, 0.004),
            ],
            7,
            2,
        )
    _strand(
        b,
        [
            (s * 0.647, -0.063, 5.145, 0.048),
            (s * 0.672, -0.177, 5.119, 0.061),
            (s * 0.658, -0.287, 5.089, 0.052),
            (s * 0.636, -0.371, 5.106, 0.045),
            (s * 0.622, -0.408, 5.125, 0.023),
        ],
        12,
        2,
    )
    for i in range(first, len(b.verts)):
        x, y, z = b.verts[i]
        b.verts[i] = (
            x + s * (BEAM_HALF_WIDTH - 0.63),
            y + 0.025 * _g((y + 0.49) / 0.077),
            z,
        )


def _pelt(b):
    def skin(t, h):
        # H is distance along the skin, from its scalloped hem to rolled rim.
        u, v = cos(t), sin(t)
        front, back = max(v, 0), max(-v, 0)
        bottom = (
            2.547 - 0.325 * front**2 + 0.193 * back + 0.088 * u - 0.042 * sin(3 * t)
        )
        bottom += 0.018 * sin(13 * t) + 0.014 * cos(21 * t)
        crest = (
            3.11
            - 0.167 * front**2
            + 0.055 * back
            - 0.029 * u
            + 0.025 * sin(2 * t + 0.25)
        )
        bight = 0.45 + 0.066 * cos(3 * t + 0.57)
        z = bottom * (1 - h) + crest * h
        line = h - bight
        fur = 1 - min(1, max(0, (line - 0.05) / 0.12))
        relief = 0.012 * sin(28 * t + 1.5 * sin(7 * h + 5 * t)) + 0.006 * cos(
            47 * t - 9 * h
        )
        fur *= relief + 0.009 * sin(13 * t - 4 * h)
        drape = 0.047 * _g((line - 0.02) / 0.105) - 0.028 * _g((line - 0.162) / 0.044)
        drape += 0.040 * _g((line - 0.228 - 0.056 * u) / 0.093)
        drape -= 0.017 * _g((h - 0.884 - 0.05 * sin(2 * t)) / 0.049)
        drape += 0.035 * _g((h - 0.96) / 0.044)
        profile = drape + fur
        rx = 0.591 - 0.115 * h**2 + 0.031 * (1 - h) * back
        ry = 0.364 - 0.047 * h + 0.045 * front + 0.031 * back
        return (u * (rx + profile), 0.005 + 0.042 * front + (ry + profile) * v, z)

    rings = []
    for h in (
        0,
        0.047,
        0.107,
        0.177,
        0.247,
        0.322,
        0.40,
        0.48,
        0.543,
        0.594,
        0.649,
        0.715,
        0.768,
        0.828,
        0.868,
        0.917,
        0.963,
        1.0,
    ):
        rings.append([skin(t, h) for t in _theta(96)])
    # Fold the ends back into the waist and upper legs rather than
    # draping a broad planar cap across them.
    for end in (-1, 0):
        edge = [
            (x * 0.8, y * 0.76, z + (0.06 if end == 0 else -0.074))
            for x, y, z in rings[end]
        ]
        if end == -1:
            rings.append(edge)
        else:
            rings.insert(0, edge)
    _loft(b, rings)
    # The long paw on the figure's anatomical left tapers under its fur.
    rows = [
        (2.067, -0.563, 0.011, 0.036, 0.051),
        (2.09, -0.58, 0.012, 0.057, 0.089),
        (2.195, -0.598, 0.009, 0.064, 0.109),
        (2.388, -0.589, 0.005, 0.076, 0.124),
        (2.624, -0.554, -0.011, 0.092, 0.146),
        (2.877, -0.518, -0.034, 0.058, 0.11),
    ]
    _loft(
        b,
        [
            [
                (x + w * cos(t) * v, y + d * sin(t) * v, z)
                for t in _theta(28)
                for v in [
                    1 + 0.092 * sin(8 * t + z * 13) + 0.043 * cos(11 * t - 21 * z)
                ]
            ]
            for z, x, y, w, d in _curve(rows, 3)
        ],
    )
    # Carved tufts turn along the hem and continue down the pendant.
    for i in range(24):
        t = -0.45 + i * 0.171
        h = 0.46 + 0.04 * cos(i * 2.9)
        tuft = []
        for dt, frac, r in (
            (-0.04, 1, 0.014),
            (-0.012, 0.72, 0.041),
            (0.025, 0.40, 0.035),
            (0.009, 0.208, 0.023),
            (-0.037, 0.019, 0.005),
        ):
            x, y, z = skin(t + dt, h * frac)
            tuft.append((x * 0.995, y * 0.995, z, r))
        _strand(b, tuft, 7, 2, 0.79)
    for i in range(8):
        x = -0.644 + 0.008 * cos(i * 3)
        y = -0.061 + 0.042 * (i % 4)
        z = 2.553 - 0.213 * (i // 4)
        _strand(
            b,
            [
                (x + 0.06, y - 0.06, z + 0.075, 0.021),
                (x, y, z, 0.034),
                (x - 0.012, y + 0.042, z - 0.089, 0.029),
                (x + 0.014, y + 0.003, z - 0.20, 0.007),
            ],
            7,
            2,
        )


def _head(b):
    # Modelled in an upright frame about the eye line before inclining
    # the whole assembly forward. No screen-facing cards or inset texture.
    h = Batch()
    sections = [
        # z, half-width, front plane, occipital plane
        (-0.277, 0.044, 0.194, 0.099),
        (-0.266, 0.082, 0.226, 0.06),
        (-0.243, 0.117, 0.234, -0.007),
        (-0.221, 0.145, 0.226, -0.064),
        (-0.204, 0.165, 0.218, -0.105),
        (-0.177, 0.179, 0.223, -0.142),
        (-0.146, 0.19, 0.22, -0.187),
        (-0.105, 0.206, 0.212, -0.222),
        (-0.074, 0.211, 0.211, -0.246),
        (-0.044, 0.214, 0.207, -0.265),
        (-0.022, 0.214, 0.195, -0.269),
        (0.004, 0.213, 0.194, -0.275),
        (0.029, 0.21, 0.214, -0.28),
        (0.055, 0.21, 0.228, -0.28),
        (0.095, 0.212, 0.22, -0.268),
        (0.135, 0.211, 0.208, -0.259),
        (0.187, 0.20, 0.179, -0.231),
        (0.244, 0.17, 0.13, -0.197),
        (0.29, 0.109, 0.083, -0.144),
        (0.314, 0.044, 0.021, -0.08),
    ]
    rings = []
    for z, w, f, d in _curve(sections, 2):
        row = []
        for t in _theta(52):
            x = w * cos(t)
            v = sin(t)
            u = abs(x)
            y = (f + d) / 2 + v * (f - d) / 2
            if v > 0:
                orbit = -0.028 * _g((u - 0.086) / 0.057) * _g((z + 0.004) / 0.041)
                ridge = (
                    0.026 * _g((u - 0.087) / 0.081) * _g((z - 0.045 - 0.15 * u) / 0.024)
                )
                cheek = 0.032 * _g((u - 0.126) / 0.067) * _g((z + 0.066) / 0.05)
                hollow = -0.016 * _g((u - 0.148) / 0.046) * _g((z + 0.138) / 0.04)
                philtrum = 0.008 * _g((u - 0.016) / 0.009) * _g((z + 0.136) / 0.022)
                sneer = (
                    -0.008
                    * _g((u - 0.048 + 0.5 * (z + 0.11)) / 0.012)
                    * _g((z + 0.134) / 0.043)
                )
                # Squared lower jaw and flatter frontal plane of the brow.
                y += v * (
                    orbit + ridge + cheek + hollow + philtrum + sneer + 0.061 * (1 - v)
                )
            row.append((x, y, z))
        rings.append(row)
    _loft(h, rings)
    # High straight bridge, nasal wings, undercut septum.
    nose = [
        (-0.126, 0.013, 0.235, 0.012),
        (-0.112, 0.033, 0.25, 0.022),
        (-0.103, 0.046, 0.242, 0.043),
        (-0.09, 0.043, 0.249, 0.048),
        (-0.076, 0.035, 0.251, 0.041),
        (-0.053, 0.03, 0.232, 0.039),
        (-0.015, 0.026, 0.214, 0.039),
        (0.04, 0.033, 0.203, 0.036),
        (0.074, 0.042, 0.20, 0.017),
    ]
    _loft(
        h,
        [
            [(r * cos(t), y + d * sin(t), z) for t in _theta(16)]
            for z, r, y, d in _curve(nose, 2)
        ],
    )
    for s in SIDES:
        _strand(
            h,
            [
                (s * 0.018, 0.245, -0.10, 0.009),
                (s * 0.04, 0.232, -0.091, 0.02),
                (s * 0.051, 0.221, -0.101, 0.015),
                (s * 0.042, 0.216, -0.11, 0.007),
            ],
            9,
            2,
        )
        # Recessed, unpainted eyes and individually cut upper and lower lids.
        _strand(
            h,
            [
                (s * 0.038, 0.192, -0.012, 0.008),
                (s * 0.063, 0.187, -0.009, 0.022),
                (s * 0.092, 0.18, -0.007, 0.027),
                (s * 0.124, 0.167, -0.004, 0.022),
                (s * 0.141, 0.149, -0.007, 0.01),
            ],
            10,
            2,
            0.75,
        )
        for upper in (True, False):
            dz = 0.006 if upper else -0.017
            _strand(
                h,
                [
                    (s * 0.033, 0.206, -0.014, 0.006),
                    (s * 0.061, 0.207, dz - 0.002, 0.009),
                    (s * 0.094, 0.201, dz + 0.002, 0.009),
                    (s * 0.127, 0.18, dz, 0.008),
                    (s * 0.148, 0.16, -0.006, 0.003),
                ],
                8,
                2,
            )
        _strand(
            h,
            [
                (s * 0.186, -0.014, -0.118, 0.014),
                (s * 0.209, -0.024, -0.085, 0.024),
                (s * 0.221, -0.045, -0.02, 0.033),
                (s * 0.201, -0.047, 0.031, 0.023),
            ],
            9,
            2,
        )
        _strand(
            h,
            [
                (s * 0.217, -0.024, -0.092, 0.007),
                (s * 0.24, -0.058, -0.05, 0.013),
                (s * 0.242, -0.067, 0.014, 0.014),
                (s * 0.224, -0.025, 0.027, 0.014),
                (s * 0.218, -0.008, -0.011, 0.009),
            ],
            7,
            2,
        )
    for upper in (True, False):
        _strand(
            h,
            [
                (
                    x,
                    0.224 - 0.024 * (x / 0.077) ** 2,
                    (
                        (-0.155 + 0.006 * _g((abs(x) - 0.02) / 0.021))
                        if upper
                        else -0.178 + 0.012 * (x / 0.077) ** 2
                    ),
                    (0.011 if upper else 0.013) * (0.16 + 0.96 * _g(x / 0.058)),
                )
                for x in (-0.078, -0.059, -0.039, -0.021, 0, 0.021, 0.039, 0.059, 0.078)
            ],
            10,
            2,
            1.22,
        )
    _hair(h)
    first = len(b.verts)
    for x, y, z in h.verts:
        # A small tilt and turn; the gaze follows the line of the descending steps.
        x, z = 0.9992 * x + 0.04 * z, 0.9992 * z - 0.04 * x
        y, z = 0.839 * y + 0.544 * z, 0.839 * z - 0.544 * y
        b.verts.append(
            (
                1.12 * (x * 0.9968 + y * 0.08),
                0.31 + 1.07 * (y * 0.9968 - x * 0.08),
                4.878 + 1.14 * z,
            )
        )
    b.faces.extend(tuple(i + first for i in f) for f in h.faces)
    b.slots.extend(h.slots)


def _hair(h):
    # Heavy divided curls roll back from the temples to a compressed crown.
    # The asymmetry of the middle lock breaks up the reflected hairline.
    for s in SIDES:
        strands = [
            [
                (s * 0.025, 0.001, 0.278, 0.047),
                (s * 0.066, 0.121, 0.277, 0.072),
                (s * 0.053, 0.207, 0.22, 0.077),
                (s * 0.02, 0.236, 0.153, 0.045),
                (s * 0.055, 0.232, 0.117, 0.029),
                (s * 0.086, 0.221, 0.127, 0.013),
            ],
            [
                (s * 0.074, -0.021, 0.265, 0.06),
                (s * 0.138, 0.093, 0.239, 0.081),
                (s * 0.168, 0.178, 0.182, 0.063),
                (s * 0.147, 0.19, 0.122, 0.054),
                (s * 0.117, 0.196, 0.137, 0.028),
                (s * 0.141, 0.204, 0.156, 0.01),
            ],
            [
                (s * 0.169, -0.091, 0.19, 0.071),
                (s * 0.206, 0.063, 0.17, 0.083),
                (s * 0.214, 0.118, 0.098, 0.067),
                (s * 0.206, 0.123, 0.052, 0.045),
                (s * 0.204, 0.082, 0.038, 0.023),
            ],
            [
                (s * 0.161, 0.036, 0.155, 0.03),
                (s * 0.227, 0.079, 0.049, 0.043),
                (s * 0.213, 0.083, -0.004, 0.038),
                (s * 0.207, 0.047, -0.045, 0.025),
                (s * 0.202, 0.062, -0.069, 0.007),
            ],
            [
                (s * 0.072, -0.176, 0.212, 0.067),
                (s * 0.168, -0.172, 0.153, 0.085),
                (s * 0.23, -0.098, 0.097, 0.074),
                (s * 0.245, -0.108, 0.033, 0.043),
                (s * 0.219, -0.129, 0.018, 0.021),
            ],
            [
                (s * 0.071, -0.22, 0.131, 0.06),
                (s * 0.155, -0.214, 0.073, 0.069),
                (s * 0.216, -0.162, -0.005, 0.064),
                (s * 0.214, -0.128, -0.079, 0.042),
                (s * 0.185, -0.11, -0.107, 0.018),
            ],
            [
                (s * 0.016, -0.242, 0.062, 0.071),
                (s * 0.12, -0.239, -0.031, 0.066),
                (s * 0.167, -0.181, -0.1, 0.063),
                (s * 0.159, -0.158, -0.161, 0.046),
                (s * 0.118, -0.175, -0.192, 0.012),
            ],
            [
                (s * 0.035, -0.173, 0.212, 0.06),
                (s * 0.127, -0.078, 0.262, 0.064),
                (s * 0.198, -0.013, 0.217, 0.052),
                (s * 0.247, 0.022, 0.175, 0.038),
                (s * 0.259, 0.009, 0.195, 0.015),
            ],
        ]
        # Tight secondary rolls across the brow and sideburn.
        for curl in (
            [
                (0.094, 0.194, 0.233, 0.023),
                (0.092, 0.244, 0.193, 0.035),
                (0.049, 0.252, 0.14, 0.026),
                (0.065, 0.238, 0.103, 0.018),
                (0.098, 0.221, 0.115, 0.008),
            ],
            [
                (0.18, 0.084, 0.21, 0.025),
                (0.209, 0.163, 0.171, 0.036),
                (0.199, 0.203, 0.13, 0.032),
                (0.168, 0.204, 0.102, 0.019),
                (0.158, 0.199, 0.122, 0.007),
            ],
            [
                (0.234, 0.014, 0.115, 0.013),
                (0.256, 0.057, 0.07, 0.028),
                (0.256, 0.012, 0.039, 0.027),
                (0.23, 0.007, -0.02, 0.021),
                (0.23, 0.021, -0.039, 0.011),
            ],
        ):
            _strand(h, [(s * x, y, z, r) for x, y, z, r in curl], 9, 2, 1.0, 3)
        for lock in strands:
            _strand(h, lock, 16, 2, 0.95, 4)
    _strand(
        h,
        [
            (-0.095, 0.108, 0.248, 0.041),
            (-0.064, 0.199, 0.204, 0.051),
            (-0.036, 0.247, 0.155, 0.034),
            (0.009, 0.239, 0.113, 0.025),
            (0.048, 0.233, 0.114, 0.008),
        ],
        12,
        2,
        0.96,
        4,
    )


def _model():
    b = Batch()
    _plate(b)
    for s in SIDES:
        _leg(b, s)
        _hand(b, s)
    _trunk_with_arms(b)
    _pelt(b)
    _head(b)
    # Compress the inner palms against the sides of the architrave.
    # A shallow seating allowance avoids a hairline light leak.
    for i, (x, y, z) in enumerate(b.verts):
        if z <= HEIGHT - 0.078:
            continue
        if y > 0.17 and abs(x) < 0.21:
            b.verts[i] = (x, y, min(z, HEIGHT))
        elif abs(x) < BEAM_HALF_WIDTH:
            t = min(1.0, 1.0 + (z - HEIGHT) / 0.078)
            x += (copysign(BEAM_HALF_WIDTH, x) - x) * 0.94 * t * t * (3 - 2 * t)
            b.verts[i] = (x, y, z)
    return b


def build():
    """Atlas01–06 run left to right from the street; 07–08 and 09–10
    return along the respective flanks. Submillimetre carving variations
    are interpretive. The bearing surfaces keep common dimensions.
    """
    base = _model()
    modules = {}
    for i in range(1, 11):
        b = Batch()
        phi = i * 2.39996323
        for x, y, z in base.verts:
            if 0.185 < z < 5.19 and y > -0.449:
                w = 0.00055 * sin(11 * x + 5 * y + phi) * sin(13 * z - phi)
                x += w * cos(7 * y + phi)
                y += w * sin(9 * x + phi)
                z += w * sin(5 * y - phi)
            b.verts.append((x, y, z))
        b.faces = base.faces.copy()
        b.slots = base.slots.copy()
        modules[f"Atlas{i:02d}"] = b
    return modules
