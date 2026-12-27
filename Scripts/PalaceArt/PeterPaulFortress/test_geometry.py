"""Geometry regression suite for the isolated PF17 levels. No UE needed."""

import json, sys, math
from blocks import *
from routes import checks, stairpoints


def gap(p, q, r):
    x, y = (b - a for a, b in zip(q, r))
    t = max(0, min(1, ((p[0] - q[0]) * x + (p[1] - q[1]) * y) / (x * x + y * y)))
    return span(p, mix(q, r, t))


def inside(p, ring):
    return all(area([a, b, p]) >= -1.0e-6 for a, b in edges(ring))


def test():
    rows, models = generate()
    hulls = []
    for key, g in models.items():
        assert len(g.slots) == len(g.f) > 0
        assert all(len(f) >= 3 and min(f) >= 0 and max(f) < len(g.v) for f in g.f)
        assert all(all(math.isfinite(x) for x in v) for v in g.v)
        assert all(k in models for k in g.groups)
        if key.startswith("Far"):
            assert not (g.hulls or g.groups)
        for h in g.hulls:
            p = outward(
                [
                    tuple(x / 100 for x in transform(rows[key], v)[:2])
                    for v in h[: len(h) // 2]
                ]
            )
            assert area(p) > 0.0001 and convex(p), (key, p)
            hulls.append(
                (key, p, h[0][2], h[-1][2], [(min(v), max(v)) for v in zip(*p)])
            )

    def occupied(v):
        p = v[:2]
        for k, ring, b, t, bb in hulls:
            if (
                v[2] - 0.9 >= t
                or v[2] + 0.9 <= b
                or any(x < l - 0.42 or x > r + 0.42 for x, (l, r) in zip(p, bb))
            ):
                continue
            if inside(p, ring) or min(gap(p, a, c) for a, c in edges(ring)) < 0.42:
                return k

    def height(v):
        return max(
            [
                t
                for k, ring, b, t, bb in hulls
                if t < v[2] + 0.3
                and all(l <= x <= r for x, (l, r) in zip(v, bb))
                and inside(v[:2], ring)
            ]
            + [-999]
        )

    errors = []
    paths, supports = checks()
    for k, (clear, a, b) in paths.items():
        steps = math.ceil(math.dist(a, b) / 15)
        hit = None
        for i in range(steps + 1):
            v = [x / 100 for x in mix(a, b, i / steps)]
            hit = occupied(v)
            if hit:
                break
        if clear == bool(hit):
            errors.append((k, hit, v))
    for k, v in supports.items():
        z = height([x / 100 for x in v])
        if abs(z - 0.145) > 0.14:
            errors.append((k, z))
    for k, stations in stairpoints().items():
        for n, a in enumerate(stations):
            v = [x / 100 for x in a]
            z = height(v)
            if abs(z - v[2]) > 0.015:
                errors.append((k, n, z, v))
    assert (
        max(v[2] for v in models["Spire"].v)
        == max(v[2] for v in models["FarSpire"].v)
        == 122.5
    )
    print(
        len(rows),
        "placements",
        len(models),
        "meshes",
        len(hulls),
        "hulls",
        len(paths),
        "paths",
        len(supports),
        "ground",
        sum(map(len, stairpoints().values())),
        "stairs",
        len(errors),
        "errors",
    )
    assert not errors, errors[:8]


if __name__ == "__main__":
    test()
