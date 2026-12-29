"""Architectural sections in survey metres. Wall.at uses positive depth outwards."""

from math import sin, cos, pi, tau, atan2, degrees
from mathutils import Vector
from modules import Wall, Batch

P, S, O, R, G, I, Z = (
    "Plaster",
    "Stucco",
    "Order",
    "Relief",
    "Plinth",
    "Ironwork",
    "Roof",
)
models, poses = {}, {}


def module(name):
    assert name not in models
    models[name] = Batch()
    return Wall(models[name], (0, 0), (1, 0))


def place(name, w, x=0, y=0, z=0, scale=(1, 1, 1), rot=0):
    poses.setdefault(name, []).append(
        (*w.at(x, y, z), degrees(atan2(w.s, w.c)) + rot, *scale)
    )


def tube(w, path, r, mat, n=8):
    pts = list(map(Vector, path))
    verts, faces = [], []
    u = None
    for i, p in enumerate(pts):
        tangent = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        if u is None:
            u = tangent.orthogonal().normalized()
        v = tangent.cross(u).normalized()
        u = v.cross(tangent)
        for j in range(n):
            a = tau * j / n
            verts.append(
                w.at(
                    *(
                        p
                        + (u * cos(a) + v * sin(a))
                        * (r[i] if isinstance(r, list) else r)
                    )
                )
            )
            if i:
                k, l = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                faces.append((k, l, l + n, k + n))
    faces.extend((tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts)))))
    w.b.add(verts, faces, mat)


def turned(w, x, y, profile, mat, n=24):
    pts = [
        w.at(x + r * cos(j * tau / n), y + r * sin(j * tau / n), z)
        for z, r in profile
        for j in range(n)
    ]
    faces = []
    for i in range(len(profile) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.extend((tuple(reversed(range(n))), tuple(range(len(pts) - n, len(pts)))))
    w.b.add(pts, faces, mat)


def corinthian():
    w = module("Corinthian")
    w.block(-0.655, 0.655, -0.655, 0.655, 0, 0.135, G)
    turned(
        w,
        0,
        0,
        [
            (0.13, 0.62),
            (0.16, 0.66),
            (0.22, 0.67),
            (0.26, 0.65),
            (0.29, 0.57),
            (0.34, 0.54),
            (0.36, 0.585),
            (0.405, 0.585),
            (0.44, 0.55),
            (0.48, 0.52),
        ],
        G,
        40,
    )
    # Twenty cut channels with narrow lands, straight fillets and stopped ends.
    rows = []
    for z, r, f, slot in [
        (0.464, 0.533, 0, "Watermark"),
        (0.54, 0.526, 0, "Watermark"),
        (0.635, 0.523, 1, "Watermark"),
        (0.96, 0.521, 1, O),
        (2.65, 0.503, 1, O),
        (4.1, 0.481, 1, O),
        (6.1, 0.446, 1, O),
        (7.98, 0.402, 1, O),
        (8.085, 0.4, 0, O),
        (8.16, 0.403, 0, O),
    ]:
        row = []
        for i in range(20):
            for t in (0, 0.062, 0.17, 0.32, 0.5, 0.68, 0.83, 0.938):
                a = tau * (i + t) / 20
                d = max(0, 1 - ((t - 0.5) / 0.438) ** 2) ** 0.71
                radius = r - 0.032 * d * f
                row.append((radius * cos(a), radius * sin(a), z))
        if rows:
            for j in range(len(row)):
                w.plane([rows[-1][j - 1], rows[-1][j], row[j], row[j - 1]], slot)
        rows.append(row)
    turned(
        w,
        0,
        0,
        [
            (8.11, 0.402),
            (8.15, 0.45),
            (8.23, 0.45),
            (8.26, 0.428),
            (8.78, 0.486),
            (9.05, 0.59),
            (9.29, 0.74),
        ],
        O,
        48,
    )
    # Serrated, cupped acanthus leaves, two staggered whorls and curled tips.
    for layer in (0, 1):
        for j in range(8):
            a = (j + 0.5 * layer) * tau / 8

            def offset(r, x, z):
                return (cos(a) * r - sin(a) * x, sin(a) * r + cos(a) * x, z)

            rows = []
            for t, rad, width in [
                (0, 0.432, 0.06),
                (0.17, 0.48, 0.117),
                (0.3, 0.51, 0.157),
                (0.36, 0.52, 0.094),
                (0.51, 0.54, 0.164),
                (0.6, 0.56, 0.11),
                (0.73, 0.59, 0.15),
                (0.8, 0.62, 0.082),
                (0.94, 0.663, 0.095),
                (1, 0.718, 0.066),
                (0.952, 0.75, 0.01),
            ]:
                rows.append(
                    [
                        offset(
                            rad + layer * 0.065 + 0.026 * cos(k * pi / 2),
                            width * k / 3,
                            8.205
                            + 0.32 * layer
                            + t * (0.58 + 0.125 * layer)
                            - 0.034 * abs(k) / 3,
                        )
                        for k in range(-3, 4)
                    ]
                )
            for row, nxt in zip(rows, rows[1:]):
                for k in range(6):
                    w.plane([row[k], row[k + 1], nxt[k + 1], nxt[k]], O)
            tube(w, [r[3] for r in rows], 0.014, O, 5)
    for i in range(4):
        v = Wall(w.b, (0, 0), (cos(i * pi / 2), sin(i * pi / 2)))
        for s in (-1, 1):
            path = [(0.25 * s, 0.497, 8.73), (0.32 * s, 0.545, 8.95)]
            for j in range(19):
                a = pi - j * 0.33
                r = 0.205 - 0.008 * j
                path.append(
                    (s * (0.55 + r * cos(a)), 0.577 + 0.005 * j, 9.118 + r * sin(a))
                )
            tube(v, path, 0.048, O)
        for z, r in [(9.29, 0.737), (9.36, 0.772), (9.455, 0.797)]:
            v.block(-r, r, r - 0.39, r, z, z + 0.073, O)
    w.block(-0.74, 0.74, -0.74, 0.74, 9.29, 9.55, O)
    w.block(-0.655, 0.655, -0.655, 0.655, 0, 0.46, G, True, False)
    w.block(-0.503, 0.503, -0.503, 0.503, 0.46, 9.55, G, True, False)

    def metres(q):
        return [(x * 1.36, y * 1.36, z * 13.34 / 9.55) for x, y, z in q]

    w.b.verts = metres(w.b.verts)
    w.b.hulls = [metres(q) for q in w.b.hulls]


def balusters(w, x, y, z, width, count, mat=S):
    for j in range(count):
        u = x + width * ((j + 0.5) / count - 0.5)
        turned(
            w,
            u,
            y,
            [
                (z, 0.072),
                (z + 0.083, 0.073),
                (z + 0.105, 0.041),
                (z + 0.23, 0.07),
                (z + 0.38, 0.032),
                (z + 0.44, 0.054),
                (z + 0.505, 0.058),
            ],
            mat,
            7,
        )
    w.block(x - width / 2, x + width / 2, y - 0.122, y + 0.122, z + 0.5, z + 0.586, mat)
