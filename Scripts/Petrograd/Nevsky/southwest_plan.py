"""South-west survey. East/north metres, open street ends, late December 1917."""

import json
from collections import defaultdict
from functools import lru_cache
from math import dist, floor
from pathlib import Path
from random import Random

from north_plan import strip, tiles, TILE
from parcel_plan import parcel_rules
from plan_geometry import inside
import density_plan as prev

SOURCE = json.loads(Path(__file__).with_name("southwest.json").read_text())
LOTS, LAND, WATER, POND, GREEN, ROADS, PATHS, BRIDGES = (
    SOURCE[k] for k in ("lots", "land", "water", "pond", "green", "roads", "paths", "bridges")
)
rings, blocked, passages, gates = parcel_rules(SOURCE, lambda p: 0, adjacent=SOURCE["previous"])
TITLES = {
    "Saviour": "Спас на Сенной",
    "Yusupov": "Юсуповский дворец на Мойке",
    "Fontanka": "Юсуповский дворец на Фонтанке",
    "Mariinsky": "Мариинский театр",
    "Conservatory": "Консерватория",
    "Nicholas": "Никольский морской собор",
    "Belfry": "Колокольня Никольского собора",
    "Guard": "Гауптвахта Сенной площади",
    "Synagogue": "Большая хоральная синагога",
    "Rows": "Никольские ряды",
    "Pokrov": "Покровская церковь в Коломне",
}
PLACES = [
    (title, tuple((min(v) + max(v)) / 2 for v in zip(*rings("FExtS" + k)[0])))
    for k, title in TITLES.items()
]
PLACES += [
    ("Сенная площадь", (316, -1134)),
    ("Сенной рынок", (272, -1143)),
    ("Юсуповский сад", (42, -1460)),
    ("Театральная площадь", (-846, -1286)),
    ("Покровская площадь", (-1260, -2088)),
]
PLACES.extend(
    (name, tuple((x + y) / 2 for x, y in zip(a, b))) for name, a, b, _, _ in BRIDGES.values()
)
ROUTES = ROADS + [("", r, 2.4) for r in PATHS]


def cell(p):
    return tuple(floor(x / (2 * TILE)) for x in p)


def pad(q):
    return ("FPadExtS%d_%d" % q).replace("-", "N")


@lru_cache(None)
def clusters():
    out = defaultdict(list)
    for k in LOTS:
        (x, X), (y, Y) = [(min(q), max(q)) for q in zip(*rings(k)[0])]
        name = (
            k
            if k[5:] in TITLES or max(X - x, Y - y) > 160
            else (f"FExtSBlock{int((x+X+4600)//244)}_{int((y+Y+4800)//244)}")
        )
        out[name].append(k)
    return dict(out)


@lru_cache(None)
def pads():
    result = defaultdict(list)
    # The pond is a cutout in Spassky Island. Its three islands are real land.
    for j, r in enumerate(LAND + POND[1:]):
        for (x, y), tile in tiles([r, POND[0]] if j == 4 else [r]):
            result[x // 2, y // 2].append(tile)
    return dict(result)


@lru_cache(None)
def revised():
    # Keep every previously installed W key and the same pivot. Only change
    # cells whose actual clipped survey changed at the Moyka and Kryukov.
    changes = defaultdict(list)
    for (x, y), tile in tiles([SOURCE["patch"]]):
        changes[x // 2, y // 2].append(tile)
    old = prev.pads()
    assert set(changes) == {q for q in old if q[0] < 0 and q[1] < 0}
    return {q: r for q, r in changes.items() if q[1] <= -3 and r != old[q]}


def replacements():
    return {prev.pad(*q) for q in revised()}


@lru_cache(None)
def trees():
    rng = Random(19171228)
    out = defaultdict(list)
    clear = [strip(r, w + 3) for _, r, w in ROUTES]
    for i, ring in enumerate(GREEN):
        bounds = [range(int(min(v)) + 5, int(max(v)), 12) for v in zip(*ring)]
        for x in bounds[0]:
            for y in bounds[1]:
                p = (x + rng.uniform(-2, 2), y + rng.uniform(-2, 2))
                if (
                    inside(p, ring)
                    and not inside(p, POND[0])
                    and not any(inside(p, line) for line in clear)
                    and not any(inside(p, rings(k)[0]) for k in LOTS)
                ):
                    out[f"FExtSGarden{i}Trees"].append(
                        (*p, rng.randrange(360), rng.uniform(0.78, 1.08))
                    )
    return dict(out)


def face_cell(p):
    q = cell(p)
    if q in pads():
        return q
    return min(pads(), key=lambda a: dist(a, q))


def expected():
    return (
        set(clusters())
        | set(trees())
        | replacements()
        | {pad(q) for q in pads()}
        | {"FPadExtSBridge" + k for k in BRIDGES}
        | {"FStreetExtSWater" + str(i) for i in range(len(WATER) + 1)}
    )
