"""Local T checks. No asset mutation or reliance on a finite legacy survey raster."""

from collections import Counter
import json
from math import ceil, dist
import unittest

from continuous_install import SAVED
from expansion.coverage_grid import DX, DY
from infill_plan import mouth
from modules import Wall
from north_plan import strip, point, signed
from plan_geometry import inside
from test_znamenskaya import cells, low
import taurida as generator
import taurida_plan as t


class TauridaTests(unittest.TestCase):
    def test_connections(self):
        from liteiny_plan import ROADS, LAND
        from itertools import chain

        points = {tuple(p) for name, line, width in t.ROADS for p in line}
        for i in [5, 6, 8, 9, 10, 11]:
            # EN station coordinates are rounded to millimetres.
            self.assertLessEqual(min(dist(ROADS[i][1][-1], p) for p in points), 0.001001, ROADS[i][0])
        protected = set(chain.from_iterable(cells(t.rings(k)) for k in t.ADJACENT))
        for key in t.LOTS:
            loops = t.rings(key)
            self.assertTrue(all((signed(r) > 0) == (i == 0) for i, r in enumerate(loops)), key)
            self.assertTrue(all(inside(p, t.LAND) for p in loops[0]), key)
            self.assertTrue(all(inside(p, loops[0]) for hole in loops[1:] for p in hole), key)
            plot = set(cells(loops))
            self.assertTrue(plot, key)
            self.assertFalse(protected.intersection(plot), key)
            protected.update(plot)
        for name, path, w in t.ROADS:
            self.assertFalse(protected.intersection(cells([strip(path, w)])), name)
            for a, b in zip(path, path[1:]):
                n = ceil(dist(a, b))
                for i in range(n + 1):
                    p = tuple(x + (y - x) * i / n for x, y in zip(a, b))
                    self.assertTrue(inside(p, t.LAND) or inside(p, LAND), (name, p))

    def test_passages(self):
        lane = {p for _, path, _ in t.ROADS for p in cells([[point(*p) for p in strip(path, 3)]])}
        for k in t.LOTS:
            r = t.rings(k)
            reach = {0}
            for _ in r:
                for a, b in t.gates(k):
                    i, j = mouth(a, b, r)[0], mouth(b, a, r)[0]
                    if i in reach or j in reach:
                        reach.update((i, j))
            wells = {1, 2, 3, 4} if k == "FExtTr1403227" else set()
            self.assertEqual(set(range(len(r))) - reach, wells, k)
            for i in wells:
                self.assertLess(abs(signed(r[i])), 26)
            if not t.gates(k) and k not in t.TITLES:
                continue
            batch = generator.build(
                k, lambda *_: None, lambda *_: None, [i for i in range(len(r[0])) if t.blocked(k, i)]
            )
            obstacles = low(batch)
            for h in obstacles:
                self.assertFalse(lane.intersection(cells([h])), k)
            for ref, (a, c) in t.passages(k):
                w = Wall(batch, point(*a), point(*c))
                for i in range(-4, ceil(w.length * 4) + 5):
                    for d in (-0.81, 0, 0.81):
                        self.assertFalse(
                            any(inside(w.at(i * 0.25, d, 0)[:2], r) for r in obstacles), (k, ref, i, d)
                        )

    def test_delivery(self):
        package = SAVED / "Continuous/T/Build"
        assets = json.loads((package / "manifest.json").read_text())["assets"]
        self.assertEqual(assets.keys(), t.expected())
        self.assertEqual(
            Counter(k for group in t.clusters().values() for k in group), Counter(t.LOTS.keys())
        )
        self.assertLessEqual(t.TITLES.keys(), assets.keys())
        self.assertFalse(
            assets.keys() & json.loads((SAVED / "Continuous/L/Full/imported.json").read_text()).keys()
        )
        tree = json.loads((SAVED / "Continuous/BC/Build/manifest.json").read_text())["assets"]["FExtBTrees"]
        for k, v in assets.items():
            self.assertGreater(v["triangles"], 0, k)
            self.assertEqual(v["hulls"] > 0, k != "FStreetExtTNeva", k)
            if k in t.trees():
                self.assertEqual((v["mesh"], v["hash"]), (tree["mesh"], tree["hash"]))
                self.assertEqual(len(v["instances"]), len(t.trees()[k]))
        self.assertAlmostEqual(
            max(p[2] for p in generator.forms.cathedral(lambda *_: None, lambda *_: None).verts), 93.7
        )

    def test_atlas(self):
        atlas = json.loads((SAVED / "Interface/Atlas.json").read_text())
        names = {p[2] for p in atlas["points"]}
        self.assertEqual(atlas["span"], 7296 if "Биржевой мост" in names else 5888)
        self.assertTrue({v[0] for v in [*t.TITLES.values(), *t.PLACES]} <= names)
        roads = set(map(tuple, atlas["roads"]))
        for name, path, _ in t.ROADS:
            q = [(round(e - DX, 3), round(-n - DY, 3)) for e, n in path]
            for a, b in zip(q, q[1:]):
                self.assertIn((name, *a, *b), roads)
        for key in t.LOTS:
            for e, n in t.rings(key)[0]:
                for v, o in zip((e - DX, -n - DY), atlas["origin"]):
                    self.assertLess(abs(v - o), atlas["span"] / 2, key)

    def test_park(self):
        road = [strip(path, width + 1) for _, path, width in t.ROADS]
        for group in t.trees().values():
            for e, n, _, _ in group:
                self.assertFalse(t.water_at((e, n)))
                self.assertTrue(inside((e, n), t.LAND))
                self.assertFalse(any(inside((e, n), r) for r in road))
        for x, y, w, h in t.BEDS:
            bed = {(u, v) for u in range(x, x + w) for v in range(y, y + h)}
            self.assertTrue(
                all(inside(p, t.LAND) for p in ((x, y), (x + w, y), (x + w, y + h), (x, y + h)))
            )
            for r in road:
                self.assertFalse(bed.intersection(cells([r])))
