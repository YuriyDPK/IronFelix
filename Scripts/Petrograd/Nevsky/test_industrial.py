"""Bounds, parcel integrity and incrementality for X, without running gameplay."""

import json
from math import dist
import unittest
from continuous_install import SAVED
import industrial_checks as checks
import industrial_plan as s
from north_plan import signed
from infill_plan import mouth


class IndustrialBatch(unittest.TestCase):
    def test_delivery(self):
        manifest = json.loads((SAVED / "Continuous/X/Build/manifest.json").read_text())[
            "assets"
        ]
        prior = json.loads((SAVED / "Continuous/S/Full/imported.json").read_text())
        self.assertEqual(set(manifest), s.expected())
        self.assertEqual(manifest.keys() & prior.keys(), s.replacements())
        self.assertEqual(
            len([k for group in s.clusters().values() for k in group]), len(s.LOTS)
        )
        for key, row in manifest.items():
            if key in prior:
                self.assertEqual(row["location"], prior[key]["location"])
                self.assertNotEqual(row["hash"], prior[key]["hash"])
            if key.endswith("Trees"):
                self.assertEqual(row["shared"], "FExtBTrees")
                self.assertEqual(len(row["instances"]), len(s.trees()[key]))
            elif key.startswith("FStreet"):
                self.assertEqual(row["hulls"], 0)
            else:
                self.assertGreater(row["hulls"], 0, key)
                self.assertGreater(row["triangles"], 0, key)

    def test_navigation(self):
        self.assertLess(checks.estimate(checks.TILE_CM), 1048576)
        for cell in [19, 38]:
            self.assertEqual(checks.TILE_CM % cell, 0)

        def inside(e, n):
            x, y = (n + checks.DY) * 100, (e - checks.DX) * 100
            return any(
                x0 <= x <= x1 and y0 <= y <= y1
                for x0, x1, y0, y1 in checks.VOLUMES.values()
            )

        for poly in s.support():
            for e, n in poly[0]:
                self.assertTrue(inside(e, n), (e, n))
        for title, e, n in checks.traces():
            self.assertTrue(inside(e, n), (title, e, n))

    def test_parcels(self):
        self.assertTrue(
            {
                "FExtX" + k
                for k in (
                    "Sampson",
                    "Academy",
                    "Ericsson",
                    "Finland",
                    "Lessner",
                    "Tea",
                    "Customs",
                    "Epiphany",
                    "Works",
                    "Wharf",
                    "Towers",
                )
            }
            <= s.TITLES.keys()
        )
        for k in s.LOTS:
            loops = s.rings(k)
            for i, r in enumerate(loops):
                self.assertEqual(signed(r) > 0, i == 0, k)
                self.assertEqual(len(r), len(set(r)), k)
            for a, b in s.gates(k):
                self.assertTrue(mouth(a, b, loops) and mouth(b, a, loops), k)
                self.assertLess(dist(a, b), 40)

    def test_atlas(self):
        atlas = json.loads((SAVED / "Interface/Atlas.json").read_text())
        labels = {p[2] for p in atlas["points"]}
        self.assertFalse({name for name, pt in s.PLACES} - labels)
        self.assertEqual(atlas["maskSize"], 8192)
        for row in atlas["roads"]:
            for p in (row[1:3], row[3:5]):
                self.assertTrue(
                    all(
                        abs(x - o) < atlas["span"] / 2
                        for x, o in zip(p, atlas["origin"])
                    ),
                    row,
                )
        lengths = {tuple(seg) for seg in atlas["roads"]}
        for title, a, b, width, _ in s.BRIDGES.values():
            self.assertTrue(
                any(
                    seg[0] == title and abs(dist(seg[1:3], seg[3:]) - dist(a, b)) < 0.01
                    for seg in lengths
                ),
                title,
            )
