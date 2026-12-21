"""Checks for the P delivery. All coordinates here are local EN metres."""

from collections import Counter
import json
from math import dist
import unittest

from continuous_install import SAVED
from expansion.coverage_grid import DX, DY
from infill_plan import mouth
from modules import Wall, Batch
from north_plan import strip, point, signed
from north_surfaces import surfaces
from plan_geometry import inside
from test_znamenskaya import cells, low
import peterside as generator
import peterside_plan as side


def noop(*args):
    pass


class PetrogradSideTests(unittest.TestCase):
    def assert_clear(self, name, batch, a, b, half_width, start=-1, end=None):
        axis = Wall(batch, point(*a), point(*b))
        obstacles = low(batch)
        if not obstacles:
            return
        for i in range(
            round(4 * start), round(4 * (end if end is not None else axis.length + 1))
        ):
            for d in (-half_width, 0, half_width):
                p = axis.at(i / 4, d, 0)[:2]
                self.assertFalse(
                    any(inside(p, ring) for ring in obstacles), (name, i / 4, d)
                )

    def test_buildings_and_streets(self):
        occupied = {}
        for key in side.LOTS:
            loops = side.rings(key)
            for i, loop in enumerate(loops):
                self.assertEqual(signed(loop) > 0, i == 0, key)
            for p in cells(loops):
                self.assertNotIn(p, occupied, key)
                occupied[p] = key
        for title, path, width in side.ROADS:
            for p in cells([strip(path, width)]):
                self.assertNotIn(p, occupied, title)

    def test_courtyards(self):
        for key in side.LOTS:
            loops = side.rings(key)
            paths = side.gates(key)
            if key == "FExtPCitizens":
                self.assertLess(abs(signed(loops[1])), 25)  # light well
                continue
            links = [(mouth(a, b, loops)[0], mouth(b, a, loops)[0]) for a, b in paths]
            connected = {0}
            for _ in loops:
                for i, j in links:
                    if i in connected or j in connected:
                        connected.update((i, j))
            self.assertEqual(connected, set(range(len(loops))), key)
            if paths:
                party = [i for i in range(len(loops[0])) if side.blocked(key, i)]
                batch = generator.lot(key, noop, noop, party)
                for a, b in paths:
                    self.assert_clear(key, batch, a, b, 0.8)

    def test_approaches(self):
        change = surfaces(lambda k, b, o: b, noop, open_trinity=True)
        self.assertEqual(set(change), side.PATCHES)
        for key, batch in change.items():
            self.assert_clear(key, batch, *side.BRIDGES["Trinity"][1:3], 6, -24, 24)
        terrain = generator.terrain(noop)
        for key, (_, a, b, width) in side.BRIDGES.items():
            for (x, y), batch in terrain.items():
                centre = (x * 256 + 128, y * 256 + 128)
                if (
                    dist(centre, tuple((u + v) / 2 for u, v in zip(a, b)))
                    <= 240 + dist(a, b) / 2
                ):
                    self.assert_clear(
                        key, batch, a, b, min(3, width * 0.31), -3, dist(a, b) + 3
                    )
            self.assert_clear(key, generator.bridge(key), a, b, width * 0.29)
        for key, passages in side.GATES.items():
            batch = generator.forms.fort(key, noop)
            for a, b, name in passages:
                self.assert_clear(name, batch, a, b, 1.52)

    def test_delivery(self):
        root = SAVED / "Continuous"
        assets = json.loads((root / "P/Build/manifest.json").read_text())["assets"]
        previous = json.loads((root / "T/Full/imported.json").read_text())
        banks = json.loads((SAVED / "Castle/Build/imported.json").read_text())
        self.assertEqual(assets.keys(), side.expected())
        self.assertTrue(previous.keys().isdisjoint(assets))
        self.assertEqual(
            Counter(k for group in side.clusters().values() for k in group),
            Counter(side.LOTS.keys()),
        )
        tree = json.loads((root / "BC/Build/manifest.json").read_text())["assets"][
            "FExtBTrees"
        ]
        for k, r in assets.items():
            self.assertGreater(r["triangles"], 0, k)
            self.assertEqual(r["hulls"] > 0, k != "FStreetExtPWater", k)
            if k in side.PATCHES:
                self.assertEqual(r["location"], banks[k]["location"])
                self.assertLess(r["hulls"], banks[k]["hulls"])
            if k in side.trees():
                self.assertEqual((r["mesh"], r["hash"]), (tree["mesh"], tree["hash"]))
                self.assertEqual(len(r["instances"]), len(side.trees()[k]))
        spire = Batch()
        generator.forms.cathedral(spire)
        self.assertAlmostEqual(max(p[2] for p in spire.verts), 122.5)

    def test_atlas(self):
        atlas = json.loads((SAVED / "Interface/Atlas.json").read_text())
        names = {p[2] for p in atlas["points"]}
        self.assertLessEqual(
            {v[0] for v in [*side.TITLES.values(), *side.PLACES]}, names
        )
        roads = set(map(tuple, atlas["roads"]))
        for name, path, _ in side.ROADS + [
            (s, [a, b], w) for s, a, b, w in side.BRIDGES.values()
        ]:
            q = [(round(e - DX, 3), round(-n - DY, 3)) for e, n in path]
            for a, b in zip(q, q[1:]):
                self.assertIn((name, *a, *b), roads)
        for r in side.LAND:
            for e, n in r:
                for v, o in zip((e - DX, -n - DY), atlas["origin"]):
                    self.assertLess(abs(v - o), atlas["span"] / 2)
