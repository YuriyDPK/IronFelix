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
    turned(
        w,
        0,
        0,
        [
            (0.47, 0.54),
            (0.52, 0.525),
            (1.6, 0.511),
            (3.1, 0.503),
            (5.4, 0.478),
            (7.5, 0.445),
            (8.12, 0.424),
            (8.15, 0.47),
            (8.23, 0.47),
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
    t = module("Tuscan")
    turned(
        t,
        0,
        0,
        [
            (0, 0.62),
            (0.15, 0.62),
            (0.22, 0.55),
            (0.31, 0.52),
            (8.78, 0.43),
            (8.88, 0.49),
            (9.13, 0.5),
            (9.32, 0.68),
            (9.4, 0.7),
        ],
        S,
        36,
    )
    t.block(-0.7, 0.7, -0.7, 0.7, 9.4, 9.55, S)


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


def architrave(w, x, b, h, r, d, mat):
    path = (
        [(x - r, d, b), (x - r, d, h)]
        + [
            (x - r * cos(i * pi / 20), d, h + r * sin(i * pi / 20))
            for i in range(1, 21)
        ]
        + [(x + r, d, b)]
    )
    tube(w, path, 0.067, mat)
    tube(w, [(u, v - 0.036, z) for u, v, z in path], 0.099, mat)


def sash(w, b, t, width, rows, arched=False, grate=False):
    a = width / 2
    h = t - a if arched else t
    # Deep jambs with separate back glass, sash, muntins and sloping sill.
    w.panel(-a, a, b, h, -0.229, "Glazing")
    for s in (-1, 1):
        w.block(s * a - 0.046, s * a + 0.046, -0.25, 0.04, b, h, S)
        w.block(
            s * (a - 0.07) - 0.047, s * (a - 0.07) + 0.047, -0.23, -0.131, b, h, "Frame"
        )
    w.block(-a, a, -0.25, 0.035, b - 0.04, b + 0.045, S)
    w.block(-a, a, -0.25, 0.03, h - 0.03, h + 0.04, S)
    w.block(-0.042, 0.042, -0.234, -0.125, b, h, "Frame")
    for j in range(rows + 1):
        z = b + (h - b) * j / rows
        w.block(-a, a, -0.216, -0.129, z - 0.032, z + 0.034, "Frame")
    if grate:
        for j in range(-3, 4):
            w.block(j * 0.16 - 0.017, j * 0.16 + 0.017, -0.07, -0.029, b, h, I)
        for z in [b + 0.18, h - 0.18]:
            w.block(-a, a, -0.074, -0.021, z, z + 0.036, I)
    if arched:
        for i in range(20):

            def arc(j, d):
                return (-a * cos(j * pi / 20), d, h + a * sin(j * pi / 20))

            w.plane([(0, -0.224, h), arc(i, -0.224), arc(i + 1, -0.224)], "Glazing")
            w.plane([arc(i, 0), arc(i, -0.23), arc(i + 1, -0.23), arc(i + 1, 0)], S)
        architrave(w, 0, b, h, a, 0.026, S)
        w.block(-0.044, 0.044, -0.23, -0.115, h, t, "Frame")
    w.block(-a - 0.126, a + 0.126, -0.22, 0.19, b - 0.102, b - 0.035, Z)
    w.block(-a - 0.092, a + 0.092, -0.12, 0.146, b - 0.21, b - 0.102, S)


from math import ceil, dist
import numpy as np
from mathutils.geometry import delaunay_2d_cdt


def roof(b, rings, h, rise):
    # Constrained Delaunay over the whole plan, with holes. Connect the medial
    # edge midpoints on adjacent triangles to form hips over irregular ranges.
    pts, edges = [], []
    for ring in rings:
        start = len(pts)
        for a, q in zip(ring, ring[1:] + ring[:1]):
            n = max(1, ceil(dist(a, q) / 2.2))
            pts += [Vector(a).lerp(Vector(q), i / n) for i in range(n)]
        edges += [
            (i, i + 1 if i + 1 < len(pts) else start) for i in range(start, len(pts))
        ]
    vv, _, tris, *_ = delaunay_2d_cdt(pts, edges, [], 1, 0.0001, False)
    flat = np.array(pts)
    p, q = flat[[a for a, _ in edges]], flat[[a for _, a in edges]]

    def inside(x, y):
        return (
            np.count_nonzero(
                ((p[:, 1] > y) != (q[:, 1] > y))
                & (
                    x
                    < p[:, 0]
                    + (q[:, 0] - p[:, 0]) * (y - p[:, 1]) / (q[:, 1] - p[:, 1] + 1e-14)
                )
            )
            % 2
        )

    def top(pt):
        delta = q - p
        proj = np.clip(
            ((pt - p) * delta).sum(axis=1) / (delta * delta).sum(axis=1), 0, 1
        )
        depth = np.linalg.norm(pt - p - proj[:, None] * delta, axis=1).min()
        return (*pt, h + min(rise, 0.34 * depth))

    ridge = {}
    for ids in tris:
        v = [np.array(vv[i]) for i in ids]
        if not inside(*np.mean(v, axis=0)):
            continue
        mids = []
        for i, j in zip(ids, ids[1:] + ids[:1]):
            key = tuple(sorted((i, j)))
            if key not in ridge:
                ridge[key] = top(np.array((vv[i] + vv[j]) * 0.5))
            mids.append(ridge[key])
        for i in range(3):
            b.face([(*v[i], h), mids[i], mids[i - 1]], Z)
        b.face(mids, Z)
    for a, c in zip(p, q):
        b.face([(*a, h - 0.17), (*a, h), (*c, h), (*c, h - 0.17)], Z)
