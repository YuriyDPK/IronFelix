"""Development checks for S, limited to changed cells, exits and shared atlas."""

import json
from math import dist
import unittest
from continuous_install import SAVED, expected_keys
from expansion.coverage_grid import DX, DY
from infill_plan import quarter_ground, edge_support
from isaac_data import survey
from north_plan import strip, point
from plan_geometry import inside
from southwest_checks import traces
import southwest_plan as s


def region(r):
    (x, X), (y, Y) = [(min(a), max(a)) for a in zip(*r)]
    return lambda p: x <= p[0] <= X and y <= p[1] <= Y and inside(p, r)


class SouthWestTests(unittest.TestCase):
    def test_delivery(self):
        rows = json.loads((SAVED / "Continuous/S/Build/manifest.json").read_text())["assets"]
        prior = json.loads((SAVED / "Continuous/W/Full/imported.json").read_text())
        self.assertEqual(expected_keys("S"), rows.keys())
        self.assertEqual(rows.keys() & prior.keys(), s.replacements())
        self.assertEqual(set(s.TITLES), {k[5:] for k in rows if k[5:] in s.TITLES})
        for k, r in rows.items():
            if k.startswith("FPad"):
                self.assertGreater(r["hulls"], 0, k)
            if k in s.replacements():
                self.assertEqual(r["location"], prior[k]["location"])
        self.assertEqual(sum(k.startswith("FExtSSennoy") for k in s.LOTS), 4)

    def test_joints(self):
        # Accepted sheets underneath the north ends of the new streets.
        d = survey()
        a, b = d["west"], d["east"]
        isaac = [
            [(-5, a[0][1])] + a + [(-410, 777), (-600, 582), (-600, 430), (-12, 430)],
            [(470, b[0][1]), (470, 387.6), (460, 732), (118, 874), (-157, 854)] + b[::-1],
        ]
        terrain = [
            *s.LAND,
            *quarter_ground().values(),
            *edge_support().values(),
            s.SOURCE["patch"],
            s.prev.LAND[4],
        ]
        terrain.extend([[point(*v) for v in r] for r in isaac])
        dry = [region(r) for r in terrain]
        decks = [region(strip([a, b], w)) for _, a, b, w, _ in s.BRIDGES.values()]
        for n, a, b, w, _ in s.BRIDGES.values():
            for p, q in ((a, b), (b, a)):
                x, y = [(t - r) / dist(p, q) for t, r in zip(p, q)]
                for d in (-w * 0.45, 0, w * 0.45):
                    self.assertTrue(any(f((p[0] - y * d, p[1] + x * d)) for f in dry), (n, p, d))
        for name, x, y in traces(1):
            p = (x, y)
            self.assertTrue(any(f(p) for f in dry + decks), (name, p))
            self.assertFalse(inside(p, s.POND[0]), (name, p))

    def test_atlas(self):
        plan = json.loads((SAVED / "Interface/Atlas.json").read_text())
        pts = {(n, x, y) for x, y, n, _ in plan["points"]}
        for n, (x, y) in s.PLACES:
            self.assertIn((n, round(x - DX, 3), round(-y - DY, 3)), pts)
        roads = set(map(tuple, plan["roads"]))
        for name, r, _ in s.ROADS:
            for a, b in zip(r, r[1:]):
                self.assertIn(
                    (
                        name,
                        round(a[0] - DX, 3),
                        round(-a[1] - DY, 3),
                        round(b[0] - DX, 3),
                        round(-b[1] - DY, 3),
                    ),
                    roads,
                )
        self.assertNotIn("Сенной мост", {r[0] for r in roads})
