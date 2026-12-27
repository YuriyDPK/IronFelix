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


def frame(w, x, y, theta=0):
    return Wall(w.b, w.at(x, y, 0)[:2], w.at(x + cos(theta), y + sin(theta), 0)[:2])


def solid(w, poly, d0, d1, m=S):
    # Arbitrary section in the vertical plane. Positive normal is outward.
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) < 0:
        poly = poly[::-1]
    n = len(poly)
    faces = [tuple(range(n)), tuple(reversed(range(n, n * 2)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j, j))
    w.b.add([w.at(x, y, z) for y in (d0, d1) for x, z in poly], faces, m)


def arc(w, x, z, a, h, r, d, e, m=S, st=-pi / 2, end=pi / 2, n=24):
    for i in range(n):
        s, t = [st + (end - st) * (i + j) / n for j in (0, 1)]
        solid(
            w,
            [
                (x + (a + u) * sin(v), z + (h + u) * cos(v))
                for u, v in [(0, s), (r, s), (r, t), (0, t)]
            ],
            d,
            e,
            m,
        )


def oval(w, x, z, a, h, r, d, e, m=S, n=36):
    arc(w, x, z, a, h, r, d, e, m, -pi, pi, n)


def curl(w, x, y, z, rad, sign=1, phi=0, m=R, r=0.027):
    path = []
    th = []
    for i in range(24):
        t = i / 23
        a = phi + t * 2.85 * pi
        k = rad * (1 - 0.89 * t)
        path.append((x + sign * k * cos(a), y + 0.033 * t, z + k * sin(a)))
        th.append(r * (1.12 - 0.56 * t))
    tube(w, path, th, m, 6)


def leaf(w, x, y, z, angle, h, r, m=R):
    # Cupped lobes with central ridge, cut margins and rolled tip.
    rows = []
    for t, b, d in [
        (0, 0.12, 0),
        (0.21, 0.64, 0.19),
        (0.33, 0.9, 0.32),
        (0.39, 0.48, 0.42),
        (0.51, 1, 0.54),
        (0.6, 0.65, 0.64),
        (0.68, 0.91, 0.72),
        (0.81, 0.44, 0.8),
        (0.89, 0.5, 0.92),
        (0.96, 0.2, 0.96),
        (1, 0.028, 0.79),
    ]:
        row = []
        for j in range(-2, 3):
            u, v = j * 0.5 * r * b, h * (t - 0.073 * abs(j) * b)
            row.append(
                w.at(
                    x + u * cos(angle) + v * sin(angle),
                    y + r * (d + 0.31 * (1 - abs(j))),
                    z + v * cos(angle) - u * sin(angle),
                )
            )
        rows.append(row)
    pts = [p for row in rows for p in row]
    faces = [(i, i + 5, i + 6, i + 1) for i in range(len(pts) - 5) if i % 5 != 4]
    w.b.add(pts, faces, m)
    tube(
        w,
        [
            (x + sin(angle) * h * t, y + r * (t + 0.21), z + cos(angle) * h * t)
            for t in (0, 0.26, 0.54, 0.8, 0.93)
        ],
        r * 0.115,
        m,
        5,
    )


def fan(w, x, y, z, h, r, m=R, n=7):
    for j in range(n):
        a = (2 * j / (n - 1) - 1) * 1.23
        leaf(w, x, y, z, a, h * (1 - abs(a) * 0.23), r, m)


def rectangle(w, x, z, a, b, d, r, m):
    for i in (-1, 1):
        w.block(x - a, x + a, d, d + r, z + i * b - r * 0.5, z + i * b + r * 0.5, m)
        w.block(x + i * a - r * 0.5, x + i * a + r * 0.5, d, d + r, z - b, z + b, m)
