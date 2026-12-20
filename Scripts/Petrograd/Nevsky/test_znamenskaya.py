"""Development checks for the eastward corridor. No engine or FBX rebuild."""

import json
from math import ceil, floor, dist
import unittest

from continuous import build_lot
from continuous_install import SAVED
from continuous_plan import ADDITIONS, rings as previous
from modules import Wall
from infill_plan import mouth
from north_plan import strip, signed, point
from plan_geometry import edges, inside
from znamenskaya import expected, detail, church, monument
from znamenskaya_plan import (
    LOTS,
    rings,
    gates,
    passages,
    blocked,
    ROADS,
    LAND,
    MONUMENT,
    SQUARE,
)


def cells(loops):
    # One-metre cell centres. This survey extends past the original finite coverage grid.
    ys = [p[1] for p in loops[0]]
    for i in range(floor(min(ys)), ceil(max(ys))):
        y = i + 0.5
        xs = sorted(
            x + (u - x) * (y - b) / (v - b)
            for r in loops
            for (x, b), (u, v) in edges(r)
            if (b > y) != (v > y)
        )
        for a, b in zip(xs[::2], xs[1::2]):
            for j in range(ceil(a - 0.5), ceil(b - 0.5)):
                yield (j, i)


def low(batch):
    return [
        [p[:2] for p in hull[:4]]
        for hull in batch.hulls
        if min(p[2] for p in hull) < 2.05 and max(p[2] for p in hull) > 0.21
    ]


class ZnamenskayaTests(unittest.TestCase):
    def test_plots_and_roads(self):
        occupied = set()
        for key in ADDITIONS:
            if max(p[0] for p in previous(key)[0]) > 1800:
                occupied.update(cells(previous(key)))
        for key, cfg in LOTS.items():
            loops = rings(key)
            self.assertTrue(all((signed(r) > 0) == (i == 0) for i, r in enumerate(loops)), key)
            self.assertTrue(all(inside(p, loops[0]) for hole in loops[1:] for p in hole), key)
            self.assertGreater(min(cfg["levels"]), 2.7)
            raster = set(cells(loops))
            self.assertTrue(raster, key)
            self.assertFalse(occupied.intersection(raster), key)
            occupied.update(raster)
        for name, path, width in ROADS:
            self.assertFalse(occupied.intersection(cells([strip(path, width)])), name)
            for a, b in zip(path, path[1:]):
                for i in range(ceil(dist(a, b))):
                    p = tuple(x + (y - x) * i / ceil(dist(a, b)) for x, y in zip(a, b))
                    self.assertTrue(inside(p, LAND) or (p[0] < 1880 and -665 < p[1] < -470), p)
        self.assertTrue(inside(MONUMENT, SQUARE))
        for mesh in (church(), monument()):
            for hull in low(mesh):
                for name, line, width in ROADS:
                    self.assertFalse(
                        any(inside(p, [point(*v) for v in strip(line, width)]) for p in hull), name
                    )

    def test_vaults(self):
        for key in LOTS:
            graph = {0}
            loops = rings(key)
            links = [(mouth(a, b, loops)[0], mouth(b, a, loops)[0]) for a, b in gates(key)]
            for _ in loops:
                for i, j in links:
                    if i in graph or j in graph:
                        graph.update((i, j))
            self.assertEqual(graph, set(range(len(loops))), key)
            if not links:
                continue
            party = [i for i in range(len(loops[0])) if blocked(key, i)]
            batch = build_lot(
                key,
                lambda *_: None,
                lambda *_: None,
                lots=LOTS,
                rings=rings,
                gates=gates,
                detail=detail,
                party=party,
            )
            obstacles = low(batch)
            for ref, (a, b) in passages(key):
                w = Wall(batch, point(*a), point(*b))
                for i in range(-4, ceil(w.length * 4) + 5):
                    for off in (-0.81, 0, 0.81):
                        p = w.at(i * 0.25, off, 0)[:2]
                        self.assertFalse(any(inside(p, r) for r in obstacles), (key, ref, i, off))

    def test_batch(self):
        assets = json.loads((SAVED / "Continuous/Z/Build/manifest.json").read_text())["assets"]
        self.assertEqual(assets.keys(), expected())
        for key, row in assets.items():
            self.assertGreater(row["hulls"], 0, key)
            self.assertGreater(row["triangles"], 0, key)
        atlas = json.loads((SAVED / "Interface/Atlas.json").read_text())
        self.assertTrue(
            {"Знаменская церковь", "Николаевский вокзал", "Знаменская площадь"}
            <= {p[2] for p in atlas["points"]}
        )
        from expansion.coverage_grid import DX, DY

        for key in LOTS:
            for e, n in rings(key)[0]:
                for v, o in zip((e - DX, -n - DY), atlas["origin"]):
                    self.assertLess(abs(v - o), atlas["span"] / 2, key)
        roads = {tuple(road) for road in atlas["roads"]}
        for name, line, _ in ROADS:
            coords = [(round(e - DX, 3), round(-n - DY, 3)) for e, n in line]
            for a, b in zip(coords, coords[1:]):
                self.assertIn((name, *a, *b), roads)
