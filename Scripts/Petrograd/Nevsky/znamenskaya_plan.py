"""Anichkov – Znamenskaya. Cached EN survey in metres, late December 1917 overlay."""

from functools import lru_cache
import json
from math import dist, cos, sin, pi
from pathlib import Path
from infill_plan import mouth, project
from plan_geometry import inside, edges
from continuous_plan import midway

SOURCE = json.loads(Path(__file__).with_name("znamenskaya.json").read_text())
LOTS = SOURCE["lots"]
CHURCH = (2696, -634)
MONUMENT = (2769, -705)
LAND = [
    (1880, -470),
    (1880, -665),
    (1800, -665),
    (1800, -1030),
    (3050, -1030),
    (3050, -160),
    (1960, -160),
    (1960, -470),
]
SQUARE = [
    (2723, -693),
    (2749, -630),
    (2760, -636),
    (2837, -689),
    (2834, -725),
    (2798, -765),
    (2733, -778),
    (2714, -739),
]
ROADS = [
    (
        "Невский проспект",
        [
            (1858, -480.5),
            (1991, -513),
            (2150, -552.5),
            (2322, -596),
            (2425, -620),
            (2559, -654),
            (2664, -679),
            (2726, -695),
        ],
        21,
    ),
    ("Невский проспект", [(2820, -718), (2844, -724), (2977, -758), (3026, -770)], 17),
    ("Литейный проспект", [(1991, -513), (2000, -209)], 11.5),
    ("Владимирский проспект", [(1991, -513), (1988, -656), (1980, -791), (1975, -892)], 11.5),
    ("Троицкая улица", [(1893, -489), (1825, -735), (1806, -800)], 8),
    ("Графский переулок", [(1980, -791), (1947, -783), (1825, -735)], 6.6),
    (
        "Стремянная улица",
        [(1988, -656), (2100.5, -681.5), (2142.9, -691.8), (2249.7, -717.6), (2376.7, -748.3)],
        7,
    ),
    ("Дмитровский переулок", [(2142.9, -691.8), (2126.7, -757.8), (2102, -858)], 6),
    ("Поварской переулок", [(2249.7, -717.6), (2216, -860)], 6),
    ("Надеждинская улица", [(2322, -596), (2369, -396), (2377, -305)], 8),
    ("Николаевская улица", [(2420, -619), (2397, -685), (2382, -750), (2323, -945)], 10),
    ("Пушкинская улица", [(2559, -654), (2496, -892), (2480, -960)], 8),
    ("Знаменская улица", [(2663, -679), (2667, -625), (2677, -342)], 8),
    (
        "Лиговская улица",
        [(2650, -950), (2684, -840), (2721, -757), (2726, -695), (2746, -615), (2790, -485)],
        12,
    ),
    ("Гончарная улица", [(2800, -738), (2832, -762), (2875, -794), (3020, -900)], 7),
    (
        "Знаменская площадь",
        [(2725, -695), (2742, -688), (2763, -681), (2785, -683), (2804, -696), (2820, -718)],
        13,
    ),
    (
        "Знаменская площадь",
        [(2725, -695), (2745, -721), (2760, -729), (2781, -732), (2800, -728), (2820, -718)],
        13,
    ),
]
RAIL_LOOP = [(2769 + 33 * cos(t * pi / 24), -705 + 21 * sin(t * pi / 24)) for t in range(49)]


@lru_cache(None)
def rings(key):
    return [list(map(tuple, r)) for r in LOTS[key]["loops"]]


@lru_cache(None)
def nearby(key):
    def bbox(k):
        return [(min(a), max(a)) for a in zip(*rings(k)[0])]

    box = bbox(key)
    return [
        k for k in LOTS if k != key and all(x < b + 6 and a < y + 6 for (x, y), (a, b) in zip(box, bbox(k)))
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
        if not all(pair) or any(m[:2] == o[:2] and abs(m[2] - o[2]) < 4.4 for m in pair for o in openings):
            return False
        dx, dy = (b[0] - a[0]) / dist(a, b), (b[1] - a[1]) / dist(a, b)
        for p, q in ((a, b), (b, a)):
            if any(occupied(outward(p, q, d), key) for d in (1, 3.8)):
                return False
        for t in (0.13, 0.3, 0.5, 0.7, 0.87):
            x, y = midway(a, b, t)
            if any(sum(inside((x + dy * v, y - dx * v), r) for r in loops) != 1 for v in (-1.6, 0, 1.6)):
                return False
        found.append((ref, (tuple(a), tuple(b))))
        openings.extend(pair)
        return True

    for ref, (a, b) in SOURCE["passages"].items():
        if all(u <= x <= v for x, (u, v) in zip(a, box)):
            if key == "FExtZStation" and ref == "w332920877":
                # Set the estimated portal between two piers of the pre-rebuild facade.
                # Keep the unmodified survey in SOURCE, and both jambs clear of the return.
                def shift(p, i, offset):
                    u, v = list(edges(loops[0]))[i]
                    along, _ = project(p, u, v)
                    return midway(u, v, (along + offset) / dist(u, v))

                add("estimate:" + ref, shift(a, 10, -1.9), shift(b, 18, 3.34))
            else:
                add(ref, a, b)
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
                                    l
                                    + 0.09 * abs(q[1] + q[0] / 4 + 15)
                                    + (35 if target is not loops[0] else 0),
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
