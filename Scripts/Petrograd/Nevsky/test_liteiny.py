"""Local checks for the Liteiny delivery. No engine, Blender or network access."""

import json
from collections import Counter
from math import ceil, dist
import unittest

from continuous_install import SAVED
from expansion.coverage_grid import DX, DY
from infill_plan import mouth
from liteiny import parcel
import liteiny_plan as plan
from modules import Wall
from north_plan import point, strip, signed, road_axes, geography
from continuous_plan import shore
from znamenskaya_plan import LAND as Z_LAND
from plan_geometry import inside
from test_znamenskaya import cells, low


class LiteinyTests(unittest.TestCase):
    def test_plots_and_roads(self):
        occupied = set()
        for key, cfg in plan.LOTS.items():
            loops = plan.rings(key)
            self.assertTrue(all((signed(r) > 0) == (i == 0) for i, r in enumerate(loops)), key)
            self.assertTrue(all(inside(p, loops[0]) for hole in loops[1:] for p in hole), key)
            self.assertGreater(min(cfg["levels"]), 2.7)
            plot = set(cells(loops))
            self.assertTrue(plot, key)
            self.assertFalse(occupied.intersection(plot), key)
            occupied.update(plot)
        for name, line, _ in road_axes()[:4]:
            self.assertFalse(occupied.intersection(cells([strip(line, 3)])), name)
        for key in plan.ADJACENT:
            plot = set(cells(plan.rings(key)))
            self.assertFalse(occupied.intersection(plot), key)
            occupied.update(plot)
        for name, line, width in plan.ROADS:
            self.assertFalse(occupied.intersection(cells([strip(line, width)])), name)

    def test_support(self):
        # The western part lies on several earlier ground meshes.
        supports = [plan.LAND, Z_LAND, geography()[0][3][0], *shore("C")[0], *shore("B")[0]]
        for k in plan.LOTS:
            for p in plan.rings(k)[0]:
                self.assertTrue(any(inside(p, r) for r in supports), (k, p))
        lane = set()
        for name, line, _ in plan.ROADS:
            lane.update(cells([[point(*p) for p in strip(line, 3)]]))
            for a, b in zip(line, line[1:]):
                steps = ceil(dist(a, b))
                for i in range(steps + 1):
                    p = tuple(x + (y - x) * i / steps for x, y in zip(a, b))
                    self.assertTrue(any(inside(p, r) for r in supports), (name, p))
        for k in plan.TITLES:
            for hull in low(parcel(k, lambda *_: None, lambda *_: None)):
                self.assertFalse(lane.intersection(cells([hull])), k)

    def test_vaults(self):
        for key in plan.LOTS:
            loops = plan.rings(key)
            graph = {0}
            links = [(mouth(a, b, loops)[0], mouth(b, a, loops)[0]) for a, b in plan.gates(key)]
            for _ in loops:
                for i, j in links:
                    if i in graph or j in graph:
                        graph.update((i, j))
            self.assertEqual(graph, set(range(len(loops))), key)
            if not links:
                continue
            batch = parcel(key, lambda *_: None, lambda *_: None)
            obstacles = low(batch)
            for ref, (a, b) in plan.passages(key):
                w = Wall(batch, point(*a), point(*b))
                for i in range(-4, ceil(w.length * 4) + 5):
                    for off in (-0.81, 0, 0.81):
                        p = w.at(i * 0.25, off, 0)[:2]
                        self.assertFalse(any(inside(p, r) for r in obstacles), (key, ref, i, off))

    def test_batch(self):
        assets = json.loads((SAVED / "Continuous/L/Build/manifest.json").read_text())["assets"]
        self.assertEqual(
            Counter(k for group in plan.clusters().values() for k in group), Counter(plan.LOTS.keys())
        )
        self.assertEqual(assets.keys(), plan.expected())
        self.assertTrue(plan.TITLES.keys() <= assets.keys())
        for key, row in assets.items():
            self.assertEqual(row["hulls"] > 0, key != "FStreetExtLNeva", key)
            self.assertGreater(row["triangles"], 0, key)

    def test_atlas(self):
        atlas = json.loads((SAVED / "Interface/Atlas.json").read_text())
        self.assertTrue({v[0] for v in plan.TITLES.values()} <= {p[2] for p in atlas["points"]})
        for key in plan.LOTS:
            for e, n in plan.rings(key)[0]:
                for v, o in zip((e - DX, -n - DY), atlas["origin"]):
                    self.assertLess(abs(v - o), atlas["span"] / 2, key)
        roads = {tuple(road) for road in atlas["roads"]}
        for name, line, _ in plan.ROADS:
            coords = [(round(e - DX, 3), round(-n - DY, 3)) for e, n in line]
            for a, b in zip(coords, coords[1:]):
                self.assertIn((name, *a, *b), roads)
