"""Individual standing-seam hipped roofs, valley junctions and staggered chimney heads."""

from math import dist
from kit import place, module, tube, O, P, Z, I
from siteplan import IN, OUT
from palace import shell


def point(a, b, t):
    return tuple(x + t * (y - x) for x, y in zip(a, b))


def make():
    w = shell("Roof")

    def slope(a, b, d, c):
        if (b[0] - a[0]) * (c[1] - a[1]) < (b[1] - a[1]) * (c[0] - a[0]):
            a, b, c, d = b, a, d, c
        flat = dist(c, d) < 0.002
        if flat:
            w.plane([a, b, c], Z)
        else:
            w.plane([a, b, d, c], Z)
            tube(w, [c, d], 0.068, "Rib", 6)
        n = round(dist(a, b) / 0.734)
        for j in range(1, n):
            tube(w, [point(a, b, j / n), point(c, d, j / n)], 0.022, "Rib", 5)
        tube(w, [a, c], 0.051, "Rib", 6)

    def o(i):
        return (*OUT[i], 15.202)

    def u(i):
        return (*IN[i], 15.201)

    a, b, c, d = (
        (4.418, -6.793, 19.033),
        (64.71, -6.672, 19.033),
        (65.691, -48.451, 18.929),
        (6.12, -54.832, 18.843),
    )
    slope(o(6), o(0), b, a)
    slope(u(0), u(2), a, b)
    slope(o(0), o(1), c, b)
    slope(u(20), u(21), b, c)
    slope(u(21), u(22), b, b)
    slope(u(22), u(0), b, b)
    e = point(c, d, 0.16)
    slope(o(1), o(2), e, c)
    slope(o(2), o(3), d, e)
    for j in range(11, 20):
        p, q = [
            point(d, c, (IN[i][0] - IN[11][0]) / (IN[20][0] - IN[11][0]))
            for i in (j, j + 1)
        ]
        slope(u(j), u(j + 1), q, p)
    for j in range(3, 5):
        slope(o(j), o(j + 1), d, d)
    f = (4.504, -14.194, 15.201)
    g = (4.978, -46.945, 15.201)
    # Drop from the party ridge to the lower court pitch without a floating parapet.
    slope(f, g, d, a)
    slope(f, u(2), a, a)
    slope(u(11), g, d, d)
    for i, peak in [(2, f), (11, g)]:
        h = u(i)
        tri = [peak, h, (*IN[i], 11.561)]
        w.plane(tri if i == 2 else tri[::-1], P)
    for j in range(2, 11):
        v, r = IN[j], IN[j + 1]
        l, n = [point(f, g, (p[1] - IN[2][1]) / (IN[11][1] - IN[2][1])) for p in (v, r)]
        slope((*v, 11.561), (*r, 11.561), n, l)
    slope(o(5), o(6), a, d)
    slope(o(6), u(2), a, a)
    slope(o(5), u(11), d, d)
    # Boxed gutter heads and rolled seams at the eaves.
    for j in range(6):
        tube(w, [o(j), o(j + 1)], 0.057, "Rib", 7)
    v = module("Chimney")
    for z, b, t, r, m in [
        (0, 1.2, 0.51, 0.433, P),
        (1.2, 0.113, 0.567, 0.489, O),
        (1.313, 0.236, 0.53, 0.45, P),
        (1.549, 0.076, 0.607, 0.524, O),
        (1.625, 0.061, 0.639, 0.557, Z),
        (1.686, 0.042, 0.611, 0.497, "Frost"),
    ]:
        v.block(-t, t, -r, r, z, z + b, m)
    for x in (-0.232, 0.232):
        v.block(x - 0.167, x + 0.167, -0.306, 0.306, 1.725, 1.741, I)
    for j, x in enumerate(
        [10.4, 18.071, 22.011, 31.493, 41.739, 46.54, 50.345, 57.131, 60.744, 65.027]
    ):
        place("Chimney", w, x, -6.686, 18.149 + (j % 3) * 0.123, scale=(1, 1, 1.58))
    for j, y in enumerate([11.74, 18.13, 23.921, 32.32, 41.145, 45.371]):
        place("Chimney", w, 64.71 + y * 0.024, -y, 18.34, rot=90, scale=(1, 1, 1.54))
    for j, x in enumerate([14, 21, 32, 43, 59]):
        place(
            "Chimney",
            w,
            *point(d, c, (x - 6.12) / 59.571)[:2],
            18.176,
            rot=5,
            scale=(1, 1, 1.386),
        )
