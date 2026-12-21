"""Shared parcel adjacency and vaulted access. No dependency on UE or Blender."""

from functools import lru_cache
from math import dist
from infill_plan import mouth, project
from plan_geometry import inside, edges
from continuous_plan import midway


def parcel_rules(source, preference, adjust=lambda key, loops, ref, a, b: (ref, a, b), adjacent=None, candidates=None):
    neighbours = {**(adjacent or {}), **source["lots"]}

    @lru_cache(None)
    def rings(key):
        return [list(map(tuple, r)) for r in neighbours[key]["loops"]]

    @lru_cache(None)
    def bbox(k):
        return [(min(a), max(a)) for a in zip(*rings(k)[0])]

    @lru_cache(None)
    def nearby(key):

        box = bbox(key)
        return [
            k
            for k in (candidates(key) if candidates else neighbours)
            if k != key and all(x < b + 6 and a < y + 6 for (x, y), (a, b) in zip(box, bbox(k)))
        ]

    def occupied(p, key):
        return any(sum(inside(p, r) for r in rings(k)) == 1 for k in nearby(key))

    def outward(a, b, d):
        return (a[0] + (a[0] - b[0]) * d / dist(a, b), a[1] + (a[1] - b[1]) * d / dist(a, b))

    def blocked(key, i):
        a, b = list(edges(rings(key)[0]))[i]
        dx, dy = b[0] - a[0], b[1] - a[1]
        return all(
            occupied((a[0] + dx * t + dy * 0.45 / dist(a, b), a[1] + dy * t - dx * 0.45 / dist(a, b)), key)
            for t in (0.1, 0.5, 0.9)
        )

    @lru_cache(None)
    def passages(key):
        loops = rings(key)
        box = [(min(a) - 0.1, max(a) + 0.1) for a in zip(*loops[0])]
        found = []
        openings = []

        def add(ref, a, b):
            if not 3.8 < dist(a, b) < 40:
                return False
            pair = mouth(a, b, loops), mouth(b, a, loops)
            if not all(pair) or any(
                m[:2] == o[:2] and abs(m[2] - o[2]) < 4.4 for m in pair for o in openings
            ):
                return False
            dx, dy = (b[0] - a[0]) / dist(a, b), (b[1] - a[1]) / dist(a, b)
            for p, q in ((a, b), (b, a)):
                if any(occupied(outward(p, q, d), key) for d in (1, 3.8)):
                    return False
            for t in (0.13, 0.3, 0.5, 0.7, 0.87):
                x, y = midway(a, b, t)
                if any(
                    sum(inside((x + dy * v, y - dx * v), r) for r in loops) != 1 for v in (-1.6, 0, 1.6)
                ):
                    return False
            found.append((ref, (tuple(a), tuple(b))))
            openings.extend(pair)
            return True

        for ref, (a, b) in source["passages"].items():
            if all(u <= x <= v for x, (u, v) in zip(a, box)):
                add(*adjust(key, loops, ref, a, b))
        # Historic access is not attested by every modern tunnel. Join a courtyard to
        # a free facade only when the full vault fits, otherwise leave it unresolved.
        for j, loop in enumerate(loops[1:], 1):
            # A recorded arch between two enclosed yards is not an exit to the street.
            reachable = {0}
            for _ in loops:
                for a, b in zip(openings[::2], openings[1::2]):
                    if a[0] in reachable or b[0] in reachable:
                        reachable.update((a[0], b[0]))
            if j in reachable:
                continue
            options = []
            for a, b in edges(loop):
                if dist(a, b) < 4.2:
                    continue
                for t in (0.5, 0.25, 0.75, 0.14, 0.86):
                    p = midway(a, b, t)
                    for target in loops[:j]:
                        for c, d in edges(target):
                            u, l = project(p, c, d)
                            if 2.1 < u < dist(c, d) - 2.1 and 4 < l < 36:
                                q = midway(c, d, u / dist(c, d))
                                options.append(
                                    (
                                        l + preference(q) + (35 if target is not loops[0] else 0),
                                        p,
                                        q,
                                    )
                                )
            for _, p, q in sorted(options):
                if add("estimate", p, q):
                    break
        return found

    def gates(key):
        return [pair for _, pair in passages(key)]

    return rings, blocked, passages, gates
