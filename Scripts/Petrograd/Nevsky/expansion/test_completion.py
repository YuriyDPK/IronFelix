"""Regression tests for the stage A snapshot. No Engine installation or Saved/ required."""

import json, unittest
from collections import Counter
import xml.etree.ElementTree as ET
from completion import DOC, REF, ZONES, areas, route, roads, status, zone
from coverage_grid import WEST, EAST, NORTH, SOUTH, DX, DY, cell, W, H, spans


class Completion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = json.loads((DOC / "Completion_index.json").read_text())
        cls.fs = json.loads((DOC / "Completion_A.geojson").read_text())["features"]
        cls.rows = {f["id"]: f["properties"] for f in cls.fs}

    def test_scan_clip_hole(self):
        def rect(a, b, c, d):
            return [(WEST + x, NORTH - y) for x, y in [(a, b), (c, b), (c, d), (a, d)]]

        for outer in (rect(-2, -3, 8, 7), rect(-2, -3, 8, 7)[::-1]):
            runs = list(spans([outer, rect(1, 1, 3, 4)]))
            self.assertEqual(sum(b - a for a, b in runs), 50)
            self.assertTrue(all(0 <= a < b <= W * H for a, b in runs))
        self.assertIsNone(cell(WEST - 0.1, NORTH))
        self.assertEqual(cell(WEST, NORTH), 0)
        self.assertIsNone(cell(EAST, NORTH))
        self.assertIsNone(cell(WEST, SOUTH))

    def test_windows(self):
        self.assertEqual(sum((c - a) * (d - b) for _, a, b, c, d, _ in ZONES.values()), W * H)
        for k, (_, a, b, c, d, _) in ZONES.items():
            for e in (a, c - 0.1):
                for n in (b + 0.1, d):
                    self.assertEqual(zone(e, n), k)
        for k, p in self.rows.items():
            if "state" in p:
                self.assertEqual(zone(*p["xy_m"]), p["sector"], k)

    def test_road_samples(self):
        x, y = WEST + 0.1, NORTH - 0.5
        r = route(
            [(x, y), (x + 8, y)],
            bytes([1, 1, 0, 0, 0, 1, 0, 1]),
            bytes([0, 1, 1, 0, 0, 0, 0, 0]),
            bytes([1] * 8),
        )
        self.assertEqual(
            (r["m"], r["no_surface_m"], r["max_break_m"], r["under_roof_m"]), (8, 4, 3, 2)
        )
        self.assertEqual(roads({"highway": "service", "tunnel": "building_passage"}), "passage")
        self.assertEqual(roads({"highway": "pedestrian", "area": "yes"}), None)
        self.assertEqual(areas({"building": "no"}), None)

    def test_identity(self):
        self.assertEqual(len(self.rows), len(self.fs))
        self.assertFalse(self.index["unresolved"])
        self.assertEqual(len(self.index["actors"]), 231)
        self.assertEqual(sum(x["copies"] for x in self.index["actors"].values()), 1525)
        for f in self.fs:
            p = f["properties"]
            self.assertIn(p["sector"], ZONES)
            if p["kind"] == "yard":
                self.assertEqual(self.rows[p["parent"]]["kind"], "building")
            if p.get("accepted_ids"):
                self.assertEqual(p["review"], "protect")
                self.assertNotEqual(p["state"], "gap", f["id"])
            if f["geometry"]["type"] == "Polygon":
                for r in f["geometry"]["coordinates"]:
                    self.assertEqual(r[0], r[-1])
            if p.get("ref"):
                self.assertEqual(p["osm"], REF[p["ref"]]["osm"])
            e, n = p["xy_m"]
            self.assertAlmostEqual(p["ue_cm"][0], (n + DY) * 100, delta=1.1)
            self.assertAlmostEqual(p["ue_cm"][1], (e - DX) * 100, delta=1.1)

    def test_buildings(self):
        b = [p for p in self.rows.values() if p["kind"] == "building" and p["central"]]
        self.assertEqual(
            Counter(x["state"] for x in b), dict(overlap=205, gap=804, partial=13, small=37)
        )
        for p in b:
            self.assertEqual(p["state"], status(p["cells"], p["coverage"]))
            if p["state"] == "gap":
                self.assertFalse(p["accepted_ids"])
            if p["coverage"] is not None:
                self.assertAlmostEqual(
                    p["coverage"], sum(p["actors"].values()) / p["cells"], delta=0.000051
                )
        self.assertEqual(self.rows["r2000648"]["state"], "overlap")
        self.assertEqual(self.rows["r6598561"]["review"], "late_hint")
        self.assertEqual(self.rows["r238571"]["sector"], "K")
        self.assertEqual(self.rows["r238571"]["state"], "gap")

    def test_water_and_bridges(self):
        for key in ("r1201708", "r1201709", "r3298111", "r1114249", "r2599821"):
            self.assertGreater(self.rows[key]["cells"], 10000)
        self.assertEqual(self.rows["r5519281"]["review"], "hold_2garden")
        self.assertEqual(self.rows["r3289866"]["review"], "exclude_2winter")
        self.assertEqual(self.rows["r15750441"]["review"], "retain_2engineer")
        ids = {n["id"] for n in self.index["notes"]}
        self.assertEqual({i for p in self.rows.values() for i in p["notes"]}, ids)

    def test_sheet(self):
        root = ET.parse(DOC / "Completion_A.svg")
        self.assertEqual(root.getroot().get("viewBox"), "0 0 1720 1210")
        html = (DOC / "Completion_A.html").read_text()
        self.assertFalse(any(t in html for t in ("@STYLE@", "@DATA@", "@MAP@")))
        self.assertEqual(
            html.count('data-key="'),
            sum(p["central"] or p["kind"] in {"bridge", "water"} for p in self.rows.values()),
        )
        self.assertIn("© OpenStreetMap", html)
        self.assertIn("HC17", html)

    def test_vsm(self):
        m = self.index["vsm"]
        self.assertFalse(m["unmatched"])
        self.assertEqual(
            sum(i.get("vsm", {}).get("lines", 0) for i in self.index["actors"].values()),
            sum(i["lines"] for i in m["logs"].values()),
        )
        self.assertTrue(all(not v["nanite"] for v in self.index["actors"].values() if v.get("vsm")))


if __name__ == "__main__":
    unittest.main()
