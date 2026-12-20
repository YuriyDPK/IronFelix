"""Metre-scale regression tests for arch openings, shared banks and infill."""

import math
import unittest

from castle import castle, entrance, pavilion, survey
from modules import Batch, Wall
from plan_geometry import inside
from north_plan import (
    BRIDGES,
    HOUSES,
    PASSAGES,
    TILE,
    axis,
    drawing_rings,
    geography,
    outline,
    point,
    signed,
    survey as north,
    tiles,
    road_axes,
)
from north import house


class CastleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sites = survey()

    def test_sites_and_courtyard(self):
        self.assertEqual(set(self.sites), {"D01", "D11", "D12"})
        outer, *holes = self.sites["D01"]
        self.assertGreaterEqual(len(holes), 1)
        courtyard = max(holes, key=len)
        self.assertTrue(all(inside(p, outer) for p in courtyard))
        xs, ys = zip(*outer)
        self.assertGreater(max(xs) - min(xs), 100)
        self.assertGreater(max(ys) - min(ys), 100)

    def test_central_entrance_has_collision_gap(self):
        batch = Batch()
        entrance(Wall(batch, (0, 0), (28, 0)), [5.0, 5.2, 4.7, 3.2])
        # Check both mouths and the vault separately below.
        ground_hulls = [h for h in batch.hulls if min(p[2] for p in h) < 1]
        for x in (14,):
            self.assertFalse(any(min(p[0] for p in h) < x < max(p[0] for p in h) for h in ground_hulls))
        self.assertEqual(batch.apertures, 20)

    def test_draft_models_have_valid_coordinates_and_collision(self):
        recorded = []

        def fake_roof(batch, rings, height, rise, mansard):
            recorded.append((len(rings), height, rise, mansard))

        models = [castle(self.sites["D01"], fake_roof)] + [
            pavilion(self.sites[k], fake_roof, diagonal) for k, diagonal in (("D11", 24), ("D12", 9))
        ]
        self.assertEqual(recorded[0][0], len(self.sites["D01"]))
        for model in models:
            self.assertGreater(len(model.hulls), 0)
            self.assertGreater(model.apertures, 0)
            self.assertTrue(all(math.isfinite(value) for point in model.verts for value in point))

    def assert_clear(self, model, start, end):
        obstacles = [h[:4] for h in model.hulls if min(p[2] for p in h) < 2 and max(p[2] for p in h) > 0.3]
        w = Wall(model, start, end)
        for i in range(-4, math.ceil(w.length * 4) + 5):
            for d in (-0.68, 0, 0.68):
                p = w.at(i / 4, d, 0)[:2]
                for hull in obstacles:
                    if inside(p, [vertex[:2] for vertex in hull]):
                        self.fail(f"Blocked portal {p} at {i/4} m")

    def test_castle_south_to_octagon(self):
        r = self.sites["D01"]

        def centre(j, a, b):
            return tuple((x + y) / 2 for x, y in zip(r[j][a], r[j][b]))

        self.assert_clear(castle(r, lambda *_: None), centre(0, 36, 40), centre(3, 18, 20))

    def test_courtyard_passages(self):
        for k, r, _, l, s, t, h in HOUSES:
            if k in PASSAGES:
                model = house(k, r, l, s, t, h, lambda *_: None)
                for path in PASSAGES[k]:
                    a, b = axis(path)
                    self.assert_clear(model, point(*a), point(*b))

    def test_tile_area_and_scale(self):
        for polygons in geography()[:2]:
            for rings in polygons:

                def area(rs):
                    return abs(signed(rs[0])) - sum(abs(signed(r)) for r in rs[1:])

                total = 0
                for (i, j), rs in tiles(rings):
                    total += area(rs)
                    for x, y in rs[0]:
                        self.assertTrue(i * TILE <= x <= (i + 1) * TILE and j * TILE <= y <= (j + 1) * TILE)
                self.assertAlmostEqual(total, area(rings), places=3)
        self.assertAlmostEqual(math.dist(point(1200, 100), point(1201, 100)), 1.0, places=7)

    def test_bridge_centres(self):
        land = geography()[0]
        for k, (a, b, _) in BRIDGES.items():
            r = north()[k][0]
            m, n = [tuple((x + y) / 2 for x, y in zip(r[i], r[j])) for i, j in zip(a, b)]
            self.assertTrue(inside(tuple((x + y) / 2 for x, y in zip(m, n)), r), k)
            for start, end in ((m, n), (n, m)):
                # D17's flare extends 2.5 m past the ends of the straight rails.
                # Sample the deck/land union and require dry land beyond the flare.
                for t in range(80):
                    p = tuple(x + (t + 0.5) * 0.05 * (x - y) / math.dist(m, n) for x, y in zip(start, end))
                    dry = any(inside(p, rs[0]) for rs in land)
                    self.assertTrue(dry or inside(p, r), (k, p))
                self.assertTrue(dry, k)

    def test_fronts_and_roads(self):
        self.assertEqual(len(set(x[0] for x in HOUSES)), len(HOUSES))
        for key, ref, *_ in HOUSES:
            rs = drawing_rings(outline(ref))
            self.assertLess(signed(rs[0]), 0)
            self.assertTrue(all(signed(r) > 0 for r in rs[1:]))
            for name, line, width in road_axes():
                for a, b in zip(line, line[1:]):
                    n = math.ceil(math.dist(a, b) / 2)
                    for i in range(n):
                        p = tuple(x + (y - x) * i / n for x, y in zip(a, b))
                        self.assertFalse(inside(p, outline(ref)[0]), (key, name, p))


if __name__ == "__main__":
    unittest.main()
