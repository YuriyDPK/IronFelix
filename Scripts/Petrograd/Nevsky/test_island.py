"""Development checks for the island, abutments and the previous NEV_ID boundary."""

from collections import Counter
import json
from math import dist
import unittest

from continuous_install import SAVED
from expansion.coverage_grid import DX, DY
from infill_plan import mouth
from modules import Wall
from north_plan import point, signed, strip, TILE
from plan_geometry import inside
from test_peterside import noop
from test_znamenskaya import cells, low
import palace
import peterside_plan as side
import vasilyevsky as build
import vasilyevsky_plan as v


class IslandTests(unittest.TestCase):
    def assert_clear(self, name, batch, a, b, half, margin):
        axis = Wall(batch, point(*a), point(*b))
        obstacles = low(batch)
        if not obstacles:
            return
        for i in range(-4 * margin, int((axis.length + margin) * 4)):
            for offset in (-half, 0, half):
                q = axis.at(i / 4, offset, 0)[:2]
                self.assertFalse(
                    any(inside(q, r) for r in obstacles), (name, i / 4, offset)
                )

    def test_survey(self):
        members = Counter(k for keys in v.clusters().values() for k in keys)
        self.assertEqual(members, Counter(v.LOTS.keys()))
        self.assertEqual(len(v.SURVEY), 511)
        refs = {item["ref"] for item in v.LOTS.values()}
        self.assertNotIn("r4166299", refs)
        self.assertGreaterEqual(
            len(refs & {item["properties"]["ref"] for item in v.SURVEY.values()}), 277
        )
        occupied = set()
        for key in v.LOTS:
            loops = v.rings(key)
            for i, loop in enumerate(loops):
                self.assertEqual(signed(loop) > 0, i == 0, key)
            footprint = set(cells(loops))
            self.assertTrue(footprint and occupied.isdisjoint(footprint), key)
            occupied.update(footprint)
        for title, path, width in v.ROADS:
            lane = set(cells([strip(path, width)]))
            self.assertTrue(occupied.isdisjoint(lane), title)
            if path[0] == v.BRIDGES["Exchange"][2]:
                for k in side.LOTS:
                    self.assertTrue(lane.isdisjoint(cells(side.rings(k))), (title, k))

    def test_courts(self):
        unreachable = set()
        for k in v.LOTS:
            rings = v.rings(k)
            if len(rings) == 1 and not v.gates(k):
                continue
            batch = build.lot(
                k, noop, noop, [j for j in range(len(rings[0])) if v.blocked(k, j)]
            )
            connected = {0}
            arcs = []
            for a, b in v.gates(k):
                arcs.append({mouth(a, b, rings)[0], mouth(b, a, rings)[0]})
                self.assert_clear(k, batch, a, b, 0.8, 1)
            for _ in rings:
                for edge in arcs:
                    if connected & edge:
                        connected.update(edge)
            unreachable.update((k, i) for i in set(range(len(rings))) - connected)
        self.assertEqual(unreachable, {("FExtVr1242816", 1)})

    def test_crossings(self):
        patches = build.approaches(noop)
        ground = build.surfaces(noop)
        bank = palace.parcels(palace.survey())
        self.assertEqual(
            v.BRIDGES["Exchange"][2],
            dict((s[0], s[1]) for s in v.ROADS)["Зоологический переулок"][0],
        )
        for name, (title, a, b, width) in v.BRIDGES.items():
            spans = build.bridge_spans(name, dist(a,b))
            self.assertEqual(
                len(spans), {"Palace": 5, "Nicholas": 8, "Exchange": 25}[name]
            )
            self.assertAlmostEqual(
                sum(spans),
                {"Palace": 248.5, "Nicholas": 298.2, "Exchange": 328}[name],
                delta=0.03,
            )
            # Road anchors include abutments and the sloped sections on land.
            length = dist(a, b)
            self.assertAlmostEqual(
                length, dict(Palace=251, Exchange=328, Nicholas=333)[name], delta=0.5
            )
            self.assert_clear(name, build.crossing(name), a, b, 0.28 * width, 1)
            for (x, y), batch in ground.items():
                centre = ((2 * x + 1) * TILE, (2 * y + 1) * TILE)
                if min(dist(p, centre) for p in (a, b)) < 245:
                    self.assert_clear(name, batch, a, b, 0.28 * width, 3)
            for k, (batch, _) in patches.items():
                if (name, k) in (("Palace", "PQuay"), ("Exchange", "FPadExtPN2_4")):
                    self.assert_clear(k, batch, a, b, 0.28 * width, 5)
            # Bridge slabs extend 2.2 m past their anchors. Check actual bank
            # polygons every 25 cm from the first point beyond each slab.
            e, n = [(y - x) / length for x, y in zip(a, b)]
            for start, direction in ((a, -1), (b, 1)):
                for j in range(9, 65):
                    for d in (-width * 0.38, 0, width * 0.38):
                        q = (
                            start[0] + j * direction * e / 4 + d * n,
                            start[1] + j * direction * n / 4 - d * e,
                        )
                        self.assertTrue(
                            any(inside(q, r) for r in [*v.LAND, side.LAND[0]])
                            or inside(point(*q), bank),
                            (title, q),
                        )

    def test_batch(self):
        rows = json.loads((SAVED / "Continuous/V/Build/manifest.json").read_text())[
            "assets"
        ]
        old = json.loads((SAVED / "Continuous/P/Full/imported.json").read_text())
        self.assertEqual(rows.keys(), v.expected())
        self.assertEqual(rows.keys() & old.keys(), {"FPadExtPN2_4"})
        old["PQuay"] = json.loads((SAVED / "Palace/Build/imported.json").read_text())[
            "PQuay"
        ]
        for k, r in rows.items():
            self.assertEqual(r["hulls"] > 0, k != "FStreetExtVWater", k)
            if k in v.PATCHES:
                self.assertEqual(r["location"], old[k]["location"])
            if "instances" in r:
                self.assertEqual(r["hash"], old["FExtBTrees"]["hash"])
                self.assertEqual(len(r["instances"]), len(v.trees()[k]))
        self.assertEqual(rows["PQuay"]["hulls"], old["PQuay"]["hulls"])

    def test_atlas(self):
        atlas = json.loads((SAVED / "Interface/Atlas.json").read_text())
        roads = set(map(tuple, atlas["roads"]))

        def here(pt):
            return round(pt[0] - DX, 3), round(-pt[1] - DY, 3)

        labels = {(title, x, y) for x, y, title, _ in atlas["points"]}
        for title, pos in v.PLACES:
            self.assertIn((title, *here(pos)), labels)
        for title, path, _ in v.ROADS + [
            (s, [a, b], w) for s, a, b, w in v.BRIDGES.values()
        ]:
            for a, b in zip(path, path[1:]):
                self.assertIn((title, *here(a), *here(b)), roads)
        for r in v.LAND:
            for p in r:
                for x, o in zip(here(p), atlas["origin"]):
                    self.assertLess(abs(x - o), atlas["span"] / 2)
