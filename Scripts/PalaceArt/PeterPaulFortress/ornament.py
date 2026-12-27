"""Modelling details in a tangent frame, with the facade on the negative Y side."""

from math import *
from fabric import Body

P = "Verdigris"
H = "Ormolu"
B = "Statuary"
D = "Steel"


def oval(w, x, y, z, a, b, c, m=B, n=10, k=8):
    w.lathe(
        x,
        y,
        [
            (z - c * cos(pi * i / k), max(0.002, a * sin(pi * i / k)))
            for i in range(k + 1)
        ],
        m,
        n,
        b / a,
    )


def unit(p):
    d = hypot(*p)
    return tuple(i / d for i in p)


def cross(u, v):
    a, b, c = u
    x, y, z = v
    return (b * z - c * y, c * x - a * z, a * y - b * x)


def pipe(w, pts, r, m=B, n=6):
    ring = []
    fs = []
    axis = None
    for i, p in enumerate(pts):
        tangent = unit(
            tuple(
                b - a for a, b in zip(pts[max(0, i - 1)], pts[min(i + 1, len(pts) - 1)])
            )
        )
        if not axis:
            axis = (0, 1, 0) if abs(tangent[1]) < 0.9 else (0, 0, 1)
        u = unit(cross(tangent, axis))
        axis = cross(u, tangent)
        radius = r if isinstance(r, (int, float)) else r[i]
        for j in range(n):
            angle = 2 * pi * j / n
            ring.append(
                w.p(
                    *(
                        a + radius * (b * cos(angle) + c * sin(angle))
                        for a, b, c in zip(p, u, axis)
                    )
                )
            )
            if i:
                a = n * i + j
                b = n * i + (j + 1) % n
                fs.append((a - n, b - n, b, a))
    w.g.add(
        ring, [list(reversed(range(n))), *fs, list(range(len(ring) - n, len(ring)))], m
    )
