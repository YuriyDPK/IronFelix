"""AD17. Geometry in local survey metres. X along elevation, Y out, Z up."""

from math import sin, cos, pi, radians, atan2, degrees
from modules import Wall, Batch

models = {}
poses = {}
counts = {}


def kit(key):
    assert key not in models
    models[key] = Batch()
    return Wall(models[key], (0, 0), (1, 0))


def place(key, x, y, z=0, yaw=0, sx=1, sy=1, sz=1):
    assert min(sx, sy, sz) > 0
    poses.setdefault(key, []).append((x, y, z, yaw, sx, sy, sz))


def along(key, w, x, y=0, z=0, yaw=0, sx=1, sy=1, sz=1):
    place(key, *w.at(x, y, z), degrees(atan2(w.s, w.c)) + yaw, sx, sy, sz)


def frame(w, x, y, yaw=0):
    a = radians(yaw)
    return Wall(w.b, w.at(x, y, 0)[:2], w.at(x + cos(a), y + sin(a), 0)[:2])


def skin(w, rows, m, closed=True, caps=False):
    n = len(rows[0])
    faces = []
    for j in range(len(rows) - 1):
        for i in range(n if closed else n - 1):
            a = j * n + i
            b = j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    if caps:
        faces.extend(
            [
                tuple(reversed(range(n))),
                tuple(range((len(rows) - 1) * n, len(rows) * n)),
            ]
        )
    w.b.add([w.at(*p) for row in rows for p in row], faces, m)


def turn(w, x, y, profile, m="Lime", n=20):
    skin(
        w,
        [
            [
                (x + r * cos(i * 2 * pi / n), y + r * sin(i * 2 * pi / n), z)
                for i in range(n)
            ]
            for z, r in profile
        ],
        m,
        caps=True,
    )


def tube(w, path, r, m="Carving", n=6):
    # Tube on a relief, binormal along the wall normal.
    rows = []
    for i, (x, y, z) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(i + 1, len(path) - 1)]
        t = atan2(b[2] - a[2], b[0] - a[0])
        radius = r[i] if isinstance(r, list) else r
        rows.append(
            [
                (
                    x - sin(t) * radius * cos(j * 2 * pi / n),
                    y + radius * sin(j * 2 * pi / n),
                    z + cos(t) * radius * cos(j * 2 * pi / n),
                )
                for j in range(n)
            ]
        )
    skin(w, rows, m, caps=True)


def wreath(w, x, y, z, r, m="Carving"):
    tube(
        w,
        [(x + r * cos(pi * i / 16), y, z + r * sin(pi * i / 16)) for i in range(33)],
        r * 0.115,
        m,
    )
    for i in range(24):
        t = i * pi / 12

        def p(a, b):
            return (
                x + r * (a * cos(t) - b * sin(t)),
                y + 0.081 * r,
                z + r * (a * sin(t) + b * cos(t)),
            )

        for sign in (-1, 1):
            tube(
                w,
                [p(1, 0), p(1 + sign * 0.09, 0.12), p(1 + sign * 0.165, 0.255)],
                [0.028 * r, 0.093 * r, 0.009 * r],
                m,
                4,
            )


def slab(w, poly, d0, d1, m):
    skin(w, [[(x, d, z) for x, z in poly] for d in (d0, d1)], m, caps=True)


def prof(w, a, b, d, profile, m="Lime"):
    # Extruded continuous cornice section. Include the back for correct end returns.
    skin(w, [[(x, d + o, z) for o, z in profile] for x in (a, b)], m, caps=True)


def crown(w, a, b, d=0):
    prof(
        w,
        a,
        b,
        d,
        [
            (-0.23, 15.59),
            (0.16, 15.59),
            (0.16, 15.67),
            (0.35, 15.75),
            (0.38, 15.88),
            (0.53, 15.93),
            (0.53, 16.05),
            (0.99, 16.065),
            (1.0, 16.22),
            (1.05, 16.24),
            (1.09, 16.37),
            (1.17, 16.43),
            (1.17, 16.51),
            (-0.23, 16.51),
        ],
    )
    w.block(a, b, d - 0.18, d + 1.195, 16.51, 16.545, "Slate")


def string(w, a, b, y=0):
    prof(
        w,
        a,
        b,
        y,
        [
            (-0.15, 4.334),
            (0.06, 4.334),
            (0.075, 4.40),
            (0.134, 4.49),
            (0.198, 4.52),
            (0.198, 4.69),
            (-0.15, 4.69),
        ],
        "Lime",
    )
    w.block(a, b, y - 0.11, y + 0.211, 4.69, 4.718, "Slate")


def opening(w, x, b, t, width, m="Glass", depth=0.245):
    l, r = x - width / 2, x + width / 2
    # True cut-out. Reveals wind towards the open interval.
    for a, c in [
        ((l, b), (r, b)),
        ((r, b), (r, t)),
        ((r, t), (l, t)),
        ((l, t), (l, b)),
    ]:
        w.plane(
            [
                (a[0], 0, a[1]),
                (a[0], -depth, a[1]),
                (c[0], -depth, c[1]),
                (c[0], 0, c[1]),
            ],
            "Lime" if m == "Glass" else "Ochre",
        )
    w.panel(l, r, b, t, -depth, m)
    w.b.apertures += 1


def panels(w, a, b, base, top, holes, material="Ochre"):
    """Tessellate around real openings, including differently spaced basement bays."""
    last = a
    for x, z, h, width, finish in sorted(holes):
        l, r = x - width / 2, x + width / 2
        assert last <= l + 0.0001 and r <= b + 0.0001 and base <= z and h <= top, (
            last,
            l,
            r,
            b,
            z,
            h,
            top,
        )
        w.panel(last, l, base, top, 0, material)
        w.panel(l, r, base, z, 0, material)
        w.panel(l, r, h, top, 0, material)
        opening(w, x, z, h, width, finish)
        last = r
    w.panel(last, b, base, top, 0, material)


def sash(w, x, b, t, width, n=4, d=-0.215):
    for i in range(3):
        q = x + width * (i * 0.5 - 0.5)
        w.block(q - 0.036, q + 0.036, d - 0.035, d + 0.05, b, t, "Frame")
    for i in range(n + 1):
        z = b + (t - b) * i / n
        k = 0.045 if i in (0, n, n - 1) else 0.018
        w.block(
            x - width / 2, x + width / 2, d - 0.029, d + 0.034, z - k, z + k, "Frame"
        )
    w.block(
        x - width / 2 - 0.08, x + width / 2 + 0.08, -0.24, 0.105, b - 0.09, b, "Slate"
    )


def baluster(w, x, y, b):
    turn(
        w,
        x,
        y,
        [
            (b, 0.076),
            (b + 0.06, 0.076),
            (b + 0.09, 0.047),
            (b + 0.14, 0.078),
            (b + 0.21, 0.081),
            (b + 0.39, 0.039),
            (b + 0.44, 0.039),
            (b + 0.47, 0.065),
            (b + 0.5, 0.052),
            (b + 0.55, 0.073),
        ],
        n=8,
    )


def rail(w, a, b, y, z, count):
    for h in (0, 0.64):
        w.block(a, b, y - 0.115, y + 0.115, z + h, z + h + 0.101, "Lime")
    for i in range(count):
        baluster(w, a + (b - a) * (i + 0.5) / count, y, z + 0.095)


def archivolt(w, r0, r1, spring, y0, y1, m, n=40, gap=0):
    def p(i, r):
        return r * cos(i), spring + r * sin(i)

    for i in range(n):
        a = i * pi / n + gap
        b = (i + 1) * pi / n - gap
        slab(w, [p(a, r0), p(b, r0), p(b, r1), p(a, r1)], y0, y1, m)


def obstacle(w, l, r, back, front, b, t):
    w.block(l, r, back, front, b, t, "Granite", True, False)


def arch(w, span, r, spring, depth, top):
    """Barrel vault, continuous walls beyond, arch clearance independent of decoration."""
    for side in (-1, 1):
        a, b = sorted([side * r, side * span])
        w.block(a, b, -depth, 0, -0.32, top, "Ochre", True)
    obstacle(w, -r, r, -depth, 0, spring + r, top)
    for i in range(48):
        a = i * pi / 48
        b = (i + 1) * pi / 48
        x, z = r * cos(a), spring + r * sin(a)
        u, v = r * cos(b), spring + r * sin(b)
        slab(w, [(x, z), (u, v), (u, top), (x, top)], -depth, 0, "Ochre")
    for side in (-1, 1):
        a, b = sorted([side * (r - 0.055), side * (r + 0.18)])
        w.block(a, b, -depth - 0.006, 0.006, -0.25, 0.48, "Granite")
        a, b = sorted([side * (r - 0.135), side * (r + 0.27)])
        w.block(a, b, -depth - 0.006, 0.006, spring - 0.21, spring, "Lime")
    for y in (0.16 - depth, -depth / 2, -0.16):
        archivolt(w, r - 0.125, r + 0.02, spring, y - 0.145, y + 0.145, "Lime")


def attach(target, source, x=0, y=0, z=0, rot=0, sx=1, sy=1, sz=1):
    a = radians(rot)

    def point(p):
        return (
            x + cos(a) * sx * p[0] - sin(a) * sy * p[1],
            y + sin(a) * sx * p[0] + cos(a) * sy * p[1],
            z + sz * p[2],
        )

    ofs = len(target.verts)
    target.verts.extend(point(p) for p in source.verts)
    target.slots.extend(source.slots)
    target.faces.extend(
        tuple(ofs + i for i in (f if sx > 0 else f[::-1])) for f in source.faces
    )
    target.hulls.extend([point(p) for p in group] for group in source.hulls)
