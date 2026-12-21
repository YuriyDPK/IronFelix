"""One EN survey, five independently checkpointed sheets. All coordinates in metres."""

import json
from collections import defaultdict
from functools import lru_cache
from math import floor
from pathlib import Path
from north_plan import TILE, tiles
from parcel_plan import parcel_rules
from liteiny_plan import pad as liteiny_pad

SHEETS = {
    k: json.loads(Path(__file__).with_name(f"industrial_{k}.json").read_text())
    for k in "abcde"
}


def combine(key):
    return [entry for s in SHEETS.values() for entry in s[key]]


def index(key):
    out = {k: v for s in SHEETS.values() for k, v in s[key].items()}
    if key != "passages":
        assert len(out) == sum(len(s[key]) for s in SHEETS.values())
    return out


LOTS = index("lots")
TITLES = index("titles")
BRIDGES = index("bridges")
ROADS = combine("roads")
PATHS = combine("paths")
RAILS = combine("rails")
GREEN = combine("green")
WATER = combine("water")
BANK = combine("bank")
GATE = SHEETS["b"]["gate"]
CRANES = SHEETS["c"]["cranes"]


def centre(r):
    return tuple((min(v) + max(v)) / 2 for v in zip(*r))


PLACES = (
    combine("places")
    + [(title, centre(LOTS[k]["loops"][0])) for k, title in TITLES.items()]
    + [(name, centre((a, b))) for name, a, b, _, _ in BRIDGES.values()]
)


def bins(r):
    return [
        range(floor((min(x) - 6) / 96), floor((max(x) + 6) / 96) + 1) for x in zip(*r)
    ]


def buckets(k):
    xs, ys = bins(LOTS[k]["loops"][0])
    for x in xs:
        for y in ys:
            yield (x, y)


near = defaultdict(set)
for k in LOTS:
    for q in buckets(k):
        near[q].add(k)


def candidates(k):
    return sorted(set().union(*(near[q] for q in buckets(k))))


rings, blocked, passages, gates = parcel_rules(
    dict(lots=LOTS, passages=index("passages")), lambda p: 0, candidates=candidates
)


def name(prefix, x, y):
    return (prefix + "%d_%d" % (x, y)).replace("-", "N")


@lru_cache(None)
def clusters():
    out = defaultdict(list)
    for k in sorted(LOTS):
        x, y = centre(rings(k)[0])
        key = k if k in TITLES else name("FExtXBlock", floor(x / 224), floor(y / 224))
        out[key].append(k)
    return dict(out)


def support():
    for s in SHEETS.values():
        for i, r in enumerate(s["land"]):
            pond = s.get("pond")
            yield [r, pond[1]] if pond and i == pond[0] else [r]


# Adjacent supports always share the survey edge. Collision stays resident.
@lru_cache(None)
def pads():
    out = defaultdict(list)
    for poly in support():
        for (x, y), tile in tiles(poly):
            out[x // 4, y // 4].append(tile)
    # These routes cross existing pads. Place only the new visual ribbons here.
    for _, line, _ in ROADS:
        for a in line[:-1]:
            out[cell(a)]
    return out


def cell(p):
    return tuple(floor(x / (4 * TILE)) for x in p)


def pad(q):
    return name("FPadExtX", *q)


def decoration(q):
    return name("FStreetExtX", *q)


def surface_name(q):
    return pad(q) if pads()[q] else decoration(q)


def trees():
    result = defaultdict(list)
    for v in combine("trees"):
        result[
            name("FExtXPark", floor(v[0] / 210), floor(v[1] / 210)) + "Trees"
        ].append(v)
    return dict(result)


def replacements():
    return {liteiny_pad(7, 5), liteiny_pad(8, 5)}


def expected():
    return (
        set(clusters())
        | set(trees())
        | replacements()
        | {surface_name(q) for q in pads()}
        | {"FPadExtXBridge" + k for k in BRIDGES}
        | {"FStreetExtXWater" + str(j) for j in range(len(WATER))}
        | {"FExtXNarva", "FExtXCranes", "FExtXYardCranes"}
    )


def piers():
    from math import cos, sin

    x, y, t = GATE
    for a, b in ((-12.2, -4.11), (4.11, 12.2)):
        yield [
            (x + u * cos(t) - v * sin(t), y + u * sin(t) + v * cos(t))
            for u, v in ((a, -5.5), (b, -5.5), (b, 5.5), (a, 5.5))
        ]
