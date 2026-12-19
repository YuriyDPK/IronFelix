"""Shared 2D predicates on open rings in sheet metres."""

from math import dist


def edges(r):
    return zip(r, r[1:] + r[:1])


def cross(a, b, p):
    return (p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])


def inside(p, r):
    for a, b in edges(r):
        if abs(cross(a, b, p)) < 0.00001 and dist(a, p) + dist(p, b) < dist(a, b) + 0.0001:
            return False
    return (
        sum(
            (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1])
            for a, b in edges(r)
        )
        % 2
    )
