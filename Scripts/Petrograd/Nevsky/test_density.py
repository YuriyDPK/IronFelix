"""Focused delivery, support and clearance checks for the W package."""

from collections import Counter
import json
from math import dist
import unittest

from continuous_install import SAVED
from expansion.coverage_grid import DX, DY
from infill_plan import mouth, quarter_ground
from north_plan import strip, signed, point
from plan_geometry import inside
from test_peterside import noop
from test_znamenskaya import cells, low
import density_plan as w
import density
import znamenskaya_plan as z, liteiny_plan as l, taurida_plan as t
import peterside_plan as side, vasilyevsky_plan as v


class DensityTests(unittest.TestCase):
    def test_delivery(self):
        rows = json.loads((SAVED / "Continuous/W/Build/manifest.json").read_text())[
            "assets"
        ]
        prior = json.loads((SAVED / "Continuous/V/Full/imported.json").read_text())
        self.assertEqual(rows.keys(), w.expected())
        self.assertFalse(rows.keys() & prior.keys())
        self.assertEqual(
            Counter(k for group in w.clusters().values() for k in group),
            Counter(w.LOTS.keys()),
        )
        for k, r in rows.items():
            self.assertEqual(r["hulls"] > 0, not k.startswith("FStreet"), k)
            if "instances" in r:
                self.assertEqual(r["hash"], prior["FExtBTrees"]["hash"])
                self.assertEqual(len(r["instances"]), len(w.trees()[k]))

    def test_footprints(self):
        taken = set()
        for k in w.PREVIOUS:
            taken.update(cells(w.rings(k)))
        new = set()
        for k in w.LOTS:
            loops = w.rings(k)
            for i, r in enumerate(loops):
                self.assertEqual(signed(r) > 0, i == 0, k)
            wall = set(cells(loops))
            self.assertTrue(wall and taken.isdisjoint(wall) and new.isdisjoint(wall), k)
            new.update(wall)
        for ring in w.GREEN:
            lawn = set(cells([ring]))
            self.assertTrue(lawn.isdisjoint(new) and lawn.isdisjoint(taken))
        for title, r, width in w.ROUTES:
            lane = set(cells([strip(r, w.paved_width(title, width))]))
            self.assertTrue(lane.isdisjoint(new) and lane.isdisjoint(taken), title)
        for plan in [z, l, t, side, v]:
            for title, r, width in plan.ROADS:
                self.assertTrue(new.isdisjoint(cells([strip(r, width)])), title)

    def test_support(self):
        # Also test the outside of each flush footway and the approaches over old sheets.
        rings = w.LAND + [
            z.LAND,
            l.LAND,
            t.LAND,
            side.LAND[0],
            *v.LAND,
            *quarter_ground().values(),
        ]
        bounds = [([(min(r), max(r)) for r in zip(*loop)], loop) for loop in rings]

        def ground(q):
            x, y = q
            return any(
                a <= x <= b and c <= y <= d and inside(q, r)
                for ((a, b), (c, d)), r in bounds
            )

        for title, r, width in w.ROUTES:
            for a, b in zip(r, r[1:]):
                lane = strip([a, b], w.paved_width(title, width))
                for start, end in ((a, b), (lane[0], lane[1]), (lane[3], lane[2])):
                    n = round(dist(start, end))
                    for i in range(n + 1):
                        q = tuple(x + (y - x) * i / n for x, y in zip(start, end))
                        self.assertTrue(ground(q), (title, q))
        for k in w.LOTS:
            for q in w.rings(k)[0]:
                self.assertTrue(ground(q), (k, q))

    def test_courts(self):
        wells = set()
        conflicts = []
        for k in w.LOTS:
            rings = w.rings(k)
            if not w.gates(k) and len(rings) == 1:
                continue
            party = [i for i in range(len(rings[0])) if w.blocked(k, i)]
            hulls = low(density.lot(k, noop, noop, party))
            edges = []
            for a, b in w.gates(k):
                edges.append({mouth(a, b, rings)[0], mouth(b, a, rings)[0]})
                corridor = strip([a, b], 1.6)
                for start, end in (
                    (a, b),
                    (corridor[0], corridor[1]),
                    (corridor[3], corridor[2]),
                ):
                    count = round(dist(a, b) * 4)
                    for i in range(-4, count + 5):
                        q = point(
                            *(x + (y - x) * i / count for x, y in zip(start, end))
                        )
                        if any(inside(q, r) for r in hulls):
                            conflicts.append((k, a, b, i))
                            break
            reached = {0}
            for _ in edges:
                for e in edges:
                    if reached & e:
                        reached.update(e)
            for i in set(range(len(rings))) - reached:
                self.assertLess(abs(signed(rings[i])), 16, k)
                wells.add((k, i))
        self.assertEqual(wells, {("FExtWr1407435", 1), ("FExtWr17206186", 1)})
        self.assertFalse(conflicts, conflicts[:8])

    def test_joins(self):
        from world_plan import JOINS

        for _, name, q, _ in JOINS:
            if name == "Литейный проспект":
                # Both quays already meet the avenue at q. W adds a turn
                # from the avenue on the land side, not a lane into the river.
                old = {key: (r, width) for key, r, width in l.ROADS if q in r}
                left = old["Французская набережная"][0]
                right = old["Воскресенская набережная"][0]
                self.assertEqual((left[-1], right[0]), (q, q))
                (path,) = [r for title, r, _ in w.ROADS if title == name]
                self.assertEqual((path[0], path[-1]), (left[-2], right[1]))
                self.assertTrue(inside(path[2], strip(*old[name])))
                continue
            self.assertTrue(
                any(
                    title == name and (q in path or inside(q, strip(path, width)))
                    for title, path, width in w.ROADS
                ),
                name,
            )
        for group in w.trees().values():
            for x, y, *_ in group:
                for name, r, width in w.ROUTES:
                    self.assertFalse(
                        inside((x, y), strip(r, w.paved_width(name, width) + 0.7)), name
                    )

    def test_atlas(self):
        plan = json.loads((SAVED / "Interface/Atlas.json").read_text())

        def here(pt):
            return round(pt[0] - DX, 3), round(-pt[1] - DY, 3)

        labels = {(title, x, y) for x, y, title, _ in plan["points"]}
        roads = set(map(tuple, plan["roads"]))
        for title, pos in w.PLACES:
            self.assertIn((title, *here(pos)), labels)
        for title, r, _ in w.ROADS:
            for a, b in zip(r, r[1:]):
                self.assertIn((title, *here(a), *here(b)), roads)
        for ring in w.LAND:
            for p in ring:
                self.assertLess(
                    max(abs(x - o) for x, o in zip(here(p), plan["origin"])),
                    plan["span"] / 2,
                )
