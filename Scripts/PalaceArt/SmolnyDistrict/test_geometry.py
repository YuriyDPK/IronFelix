"""Early offline checks. The authority on collision is the subsequent UE capsule sweep."""

from blocks import generate
from routes import *
from math import hypot, ceil
import time, os


def volume(r, h):
    a, b, c, d, top, *_ = [transform(r, p) for p in h]
    u, v = (b[0] - a[0], b[1] - a[1])
    l = hypot(u, v)
    t = hypot(d[0] - a[0], d[1] - a[1])
    assert min(l, t, top[2] - a[2]) > 0.01
    return tuple(a[:2]) + (
        u / l,
        v / l,
        l,
        t,
        a[2],
        top[2],
        (d[0] - a[0]) / t,
        (d[1] - a[1]) / t,
    )


def distance(h, x, y):
    i, j, u, v, w, l, lo, hi, p, q = h
    a = (x - i) * u + (y - j) * v
    b = (x - i) * p + (y - j) * q
    return hypot(max(-a, a - w, 0), max(-b, b - l, 0))


def blocked(hulls, x, y, z):
    for h in hulls:
        dz = max(z - 48 - h[7], h[6] - z - 48, 0)
        if dz < 42 and hypot(distance(h, x, y), dz) < 41.998:
            return True
    return False


def segment(hulls, a, b):
    n = max(1, ceil(math.dist(a, b) / 18))
    return any(blocked(hulls, *mix(a, b, i / n)) for i in range(n + 1))


def test():
    start = time.monotonic()
    rows, models = generate()
    assert max(z for x, y, z in models["Lantern"].v) == 93.7
    assert len(models["Resurrection"].groups["Campanile"]) == 4
    assert sum(len(g.groups.get("CornerChurch", [])) for g in models.values()) == 4
    assert len({k for r in rows.values() for k in r["groups"]} | set(rows)) == len(
        models
    )
    assert all(
        len(g.f) == len(g.slots) and all(0 <= idx < len(g.v) for f in g.f for idx in f)
        for g in models.values()
    )
    assert all(all(math.isfinite(c) for c in p) for g in models.values() for p in g.v)
    bad = []
    for level, sections in [
        (
            "Exterior",
            ["Institute", "Monastery", "Grounds", "Review", "Closure", "Cathedral"],
        ),
        (
            "Interior",
            ["Institute", "Monastery", "Grounds", "Review", "Interior", "Cathedral"],
        ),
        ("Guard", ["Guard"]),
        ("VRC", ["VRC"]),
    ]:
        hulls = [
            volume(r, h)
            for k, r in rows.items()
            if r["section"] in sections
            for h in models[k].hulls
        ]
        paths, pads = checks(level)
        for key, (expected, a, b) in paths.items():
            if segment(hulls, a, b) == expected:
                bad.append([level, key])
        for key, (x, y, z) in pads.items():
            if not segment(hulls, (x, y, z + 132), (x, y, z + 64)):
                bad.append([level, key, "no ground"])
        for key, points in stairpoints(level).items():
            assert max(abs(a[2] - b[2]) for a, b in zip(points, points[1:])) < 19
            for i, (x, y, z) in enumerate(points):
                if not any(
                    abs(h[7] - z) < 0.5 and distance(h, x, y) < 0.1 for h in hulls
                ) or blocked(hulls, x, y, z + 125):
                    bad.append([level, key, i])
        print(
            level,
            "hulls",
            len(hulls),
            "sweeps",
            len(paths),
            "floor",
            len(pads),
            "treads",
            sum(map(len, stairpoints(level).values())),
            flush=True,
        )
    print("elapsed", time.monotonic() - start)
    assert not bad, bad


if __name__ == "__main__":
    test()
