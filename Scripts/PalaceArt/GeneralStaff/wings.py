"""Fit repeated bays to separate Palace Square runs. Source rings remain immutable."""

from math import ceil, cos, sin, pi, tau, dist
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import numpy as np
from kit import dormer, sconce, sash
from kit import (
    Wall,
    Batch,
    P,
    S,
    I,
    G,
    Z,
    turned,
    tube,
    module,
    place,
    infill,
    corinthian,
)

# Traced clearances of 5 open courts from the published eastern floor plan.
# Adjusted in project coordinates to leave the perimeter ranges intact.
COURTS = [
    [(351, -116), (317, -112), (311, -127), (342, -134)],
    [(337, -147), (305, -144), (295, -157), (296, -167), (323, -176)],
    [(320, -192), (288, -183), (291, -199), (288, -216), (308, -221)],
    [(303, -237), (283, -231), (278, -256), (295, -261)],
    [(290, -273), (272, -269), (270, -286), (285, -300)],
]
records = []


def samples(line, count, trim=0):
    # Local tangent interpolation only. No circle fitted across the two wings.
    v = list(map(Vector, line))
    dirs = [(b - a).normalized() for a, b in zip(v, v[1:])]
    tangents = (
        [dirs[0]] + [(p + q).normalized() for p, q in zip(dirs, dirs[1:])] + [dirs[-1]]
    )
    dense = []
    for i, (p, q) in enumerate(zip(v, v[1:])):
        length = (q - p).length
        for j in range(32):
            t = j / 32
            dense.append(
                p.lerp(q, 3 * t * t - 2 * t**3)
                + length * t * (1 - t) * ((1 - t) * tangents[i] - t * tangents[i + 1])
            )
    dense.append(v[-1])
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
    at = np.linspace(max(trim, 0), arc[-1] + min(trim, 0), count + 1)
    return list(zip(*(np.interp(at, arc, axis).tolist() for axis in zip(*dense))))


def row(b, line, count, kind="Court", order=(), gates=(), trim=0, smooth=False):
    points = (
        samples(line, count, trim)
        if smooth
        else samples([line[0], line[-1]], count, trim)
    )
    order = set(order)
    records.append(
        (
            kind,
            count,
            round(sum(dist(p, q) for p, q in zip(points, points[1:])), 3),
            list(gates),
        )
    )
    for i, (p, q) in enumerate(zip(points, points[1:])):
        w = Wall(b, p, q)
        n = w.length
        court = kind in ("Court", "South")
        ordered = i in order
        # The structural skin and collision stay on the NEV actor under all streaming states.
        w.block(-0.018, n + 0.018, -0.53, -0.397, -0.2, 21.04, P)
        if ordered:
            w.block(-0.04, n + 0.04, -0.15, 0.88, 8.69, 8.946, S)
            w.block(-0.04, n + 0.04, -0.15, 0.63, 8.56, 8.7, S)
        w.block(-0.025, n + 0.025, -0.55, 0.055, -0.23, 21.02, P, True, False)
        if n < 1.46:
            w.block(0, n, -0.49, 0, -0.15, 21, P)
            continue
        key = (
            "South"
            if kind == "South"
            else (
                "Yard"
                if court
                else "Gateway" if i in gates else "ArcBay" if ordered else "Bay"
            )
        )
        place(key, w, n / 2, 0, 0, (n / 3.2, 1, 1))
        if not court:
            place("Frieze", w, n / 2, 0.154, 19.18, (n / 3.2, 1, 0.91))
            if i % 7 == 3 and i not in order and i + 1 not in order:
                place("Pipe", w, n - 0.05, 0.18, 0)
            if i % 6 == 2 and kind not in ("Street", "Moika"):
                place("Dormer", w, n / 2, -2.14, 21.64)
            if i % 4 == 1:
                place("Chimney", w, n / 2, -3.87, 21)
            if ordered:
                col = "Tuscan" if kind == "Moika" else "Corinthian"
                if i - 1 in order or kind not in ("Moika", "WestCurve"):
                    place(col, w, 0, 0.235, 8.94)
                if i + 1 not in order and kind not in ("Moika", "EastCurve"):
                    place(col, w, n, 0.235, 8.94)
            if i in gates and kind not in ("Street", "Moika"):
                place("Balcony", w, n / 2, 0, 8.87, (n / 3.2, 1, 1))
    return points


def plain(b, p, q):
    w = Wall(b, p, q)
    w.block(0, w.length, -0.43, 0, -0.25, 21.03, P, True)


def service(b, line):
    for p, q in zip(line, line[1:]):
        if dist(p, q) < 2.2:
            plain(b, p, q)
        else:
            row(b, [p, q], max(1, round(dist(p, q) / 3.52)))


def roof(b, rings):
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
        h = np.linalg.norm(pt - p - proj[:, None] * delta, axis=1).min()
        return (*pt, 20.98 + min(3.24, 0.355 * h))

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
            b.face([(*v[i], 20.98), mids[i], mids[i - 1]], Z)
        b.face(mids, Z)
    for a, c in zip(p, q):
        b.face([(*a, 20.81), (*a, 20.98), (*c, 20.98), (*c, 20.81)], Z)


def lantern(b):
    w = Wall(b, (222, -103), (223, -103))
    turned(w, 0, 0, [(20.92, 8.04), (23.87, 8.04), (24.12, 8.28), (24.35, 8.12)], Z, 64)

    def dome(a, t, off=0):
        return (
            (7.92 + off) * cos(t) * cos(a),
            (7.92 + off) * cos(t) * sin(a),
            24.27 + (6.4 + off) * sin(t),
        )

    for j in range(40):
        a, beta = j * tau / 40, (j + 1) * tau / 40
        tube(w, [dome(a, i * pi / 32, 0.047) for i in range(16)], 0.073, I, 6)
        for i in range(15):
            r, t = i * pi / 32, (i + 1) * pi / 32
            w.plane([dome(a, r), dome(beta, r), dome(beta, t), dome(a, t)], "Glazing")
    for i in range(1, 16):
        tube(
            w, [dome(j * tau / 40, i * pi / 32, 0.035) for j in range(41)], 0.038, I, 5
        )
    turned(
        w,
        0,
        0,
        [
            (30.55, 0.89),
            (30.75, 0.97),
            (31, 0.57),
            (31.1, 0.24),
            (31.68, 0.105),
            (31.88, 0.18),
            (32.18, 0.025),
        ],
        I,
        32,
    )


def furniture():
    corinthian()
    dormer()
    sconce()
    infill("Bay")
    infill("ArcBay", order=True)
    infill("Yard", court=True)
    wall = module("South")
    wall.block(-1.6, 1.6, -0.4, -0.31, -0.2, 21, P)
    for i in range(5):
        bottom = i * 4.18
        m = G if i == 0 else P
        wall.panel(-1.6, 1.6, bottom - 0.2 if not i else bottom, bottom + 0.91, 0, m)
        wall.panel(-1.6, 1.6, bottom + 3.32, bottom + 4.18, 0, m)
        for a, b in [(-1.6, -0.69), (0.69, 1.6)]:
            wall.panel(a, b, bottom + 0.91, bottom + 3.32, 0, m)
        sash(wall, bottom + 0.91, bottom + 3.32, 1.38, 3, grate=i == 0)
        wall.block(-1.6, 1.6, -0.03, 0.185, bottom + 4.07, bottom + 4.2, S)
    wall.block(-1.6, 1.6, -0.21, 0.39, 20.86, 21.13, Z)
    infill("Gateway", gate=True)
    w = module("Chimney")
    for r, z, t, m in [
        (0.41, -0.14, 2.88, P),
        (0.49, 2.86, 3.01, S),
        (0.41, 2.99, 3.25, P),
        (0.48, 3.23, 3.31, Z),
        (0.345, 3.31, 3.39, I),
    ]:
        w.block(-r, r, -r * 0.78, r * 0.78, z, t, m)
    w = module("Pipe")
    tube(
        w,
        [
            (0, 0.24, 0.14),
            (0, 0.22, 0.33),
            (0, 0, 1),
            (0, 0, 7.36),
            (0, 0.49, 8.25),
            (0, 0.5, 9.12),
            (0, 0.04, 9.79),
            (0, 0.04, 18.3),
            (0, 1.04, 20.99),
        ],
        0.084,
        Z,
        12,
    )
    for i in range(2, 18, 3):
        w.ring(0, 0, i, i + 0.08, 0.113, 0.113, I)
    w = module("Balcony")
    w.block(-2.7, 2.7, 0, 1.42, -0.31, 0.04, S)
    for i in range(-2, 3):
        tube(
            w,
            [(i, 0, -0.89), (i, 0.23, -0.83), (i, 0.54, -0.54), (i, 1.25, -0.27)],
            0.124,
            S,
            8,
        )
    for z in [0.15, 0.89, 1.03]:
        w.block(-2.64, 2.64, 1.27, 1.35, z, z + 0.05, I)
        for s in (-1, 1):
            w.block(2.6 * s - 0.04, 2.6 * s + 0.04, 0, 1.31, z, z + 0.05, I)
    for j in range(-13, 14):
        w.ring(j * 0.2, 1.3, 0, 1.05, 0.024, 0.024, I, 6)
        if j < 13:
            tube(
                w,
                [
                    (
                        j * 0.2 + 0.1 + 0.094 * cos(i * tau / 12),
                        1.31,
                        0.52 + 0.315 * sin(i * tau / 12),
                    )
                    for i in range(13)
                ],
                0.013,
                "Bronze",
                5,
            )
    for s in (-1, 1):
        for j in range(7):
            w.ring(s * 2.6, j * 0.2, 0, 1.05, 0.024, 0.024, I, 6)


def wings(d):
    furniture()
    west, east, ret = [d[k][0] for k in ("PStaffWest", "PStaffEast", "PStaffReturn")]
    w, e, r = Batch(), Batch(), Batch()
    # Palace Square: the West run continues across the boundary of the return mesh.
    wp = row(
        w, west[39:48] + [ret[12]], 39, "WestCurve", range(8), [13, 26, 34], 3.05, True
    )
    ep = row(
        e, east[31:] + [east[0]], 39, "EastCurve", range(31, 39), [12, 25], -3.05, True
    )
    row(r, [ret[12], ret[0]], 31, "Straight", range(9, 22), [15])
    row(e, east[10:14], 25, "Pevchesky", range(7, 18), [12], smooth=True)
    row(e, east[13:19], 23, "River", (), [5, 17])
    row(e, east[18:27], 23, "Moika", [1, 2, 3, *range(8, 15), 19, 20, 21], [5, 11, 18])
    row(e, east[26:29], 18, "Moika", (), [6, 14])
    service(e, east[28:31])
    row(e, east[30:32], 22, "South")
    row(e, east[1:4], 5, "Street", (), [2])
    row(e, east[7:9], 1, "Street")
    row(e, east[8:11], 7, "Street", (), [3], smooth=True)
    row(w, west[36:39], 5, "Street", (), [2])
    row(w, west[29:33], 7, "Street", (), [3], smooth=True)
    for path, b in [
        (east[:2], e),
        (east[3:8], e),
        (west[32:37], w),
        (west[38:40], w),
        (west[47:49], w),
        (ret[10:12], r),
    ]:
        for a, q in zip(path, path[1:]):
            plain(b, a, q)
    service(w, west[48:] + west[:30])
    service(r, ret[:11])
    # Hide the terminal portions behind the widened arch piers.
    plain(w, west[39], wp[0])
    plain(e, ep[-1], east[0])
    for b, rings in [
        (w, d["PStaffWest"]),
        (r, d["PStaffReturn"]),
        (e, [east] + COURTS),
    ]:
        for loop in rings[1:]:
            if len(loop) == 25:
                row(b, loop + [loop[0]], 26, smooth=True)
            else:
                service(b, loop + [loop[0]])
        roof(b, rings)
    lantern(w)
    return {"PStaffWest": w, "PStaffEast": e, "PStaffReturn": r}
