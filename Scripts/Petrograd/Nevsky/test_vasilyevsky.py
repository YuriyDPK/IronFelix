"""Validate V survey input offline, before any game geometry is produced."""

from collections import Counter
import json
from pathlib import Path
import unittest

from geography import area, local


class VasilyevskySurveyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = (
            Path(__file__).resolve().parents[3]
            / "Docs/Historical/Vasilyevsky_preparation.geojson"
        )
        data = json.loads(path.read_text())
        cls.features = {f["id"]: f for f in data["features"]}
        if len(cls.features) != len(data["features"]) or data["target"] != "1917-12":
            raise ValueError("Duplicate reference or wrong historical period")

    def test_survey(self):
        for key, feature in self.features.items():
            shape = feature["geometry"]
            coords = shape["coordinates"]
            if shape["type"] == "LineString":
                self.assertGreaterEqual(len(coords), 2)
                lines = [coords]
            else:
                self.assertIn(shape["type"], ("Polygon", "MultiPolygon"))
                polys = [coords] if shape["type"] == "Polygon" else coords
                lines = [ring for poly in polys for ring in poly]
                for poly in polys:
                    for i, ring in enumerate(poly):
                        self.assertEqual(ring[0], ring[-1], key)
                        self.assertGreater(area(ring) * (1 if i == 0 else -1), 0, key)
            for loop in lines:
                for p in loop:
                    x, y = local(p)
                    self.assertTrue(-2400 < x < 0 and -950 < y < 1450, (key, p))

    def test_interpretation(self):
        rows = {k: v["properties"] for k, v in self.features.items()}
        for name in (
            "Point",
            "Exchange",
            "RostralSouth",
            "RostralNorth",
            "Kunstkamera",
            "Collegia",
            "Menshikov",
            "Bank",
            "Lane",
        ):
            self.assertIn("V." + name, rows)
        bridges = {k: r for k, r in rows.items() if r["category"] == "bridge_reference"}
        self.assertEqual(
            set(bridges), {"V.Palace", "V.Tuchkov", "V.Nicholas", "V.ExchangeBridge"}
        )
        self.assertTrue(
            all(b["status"] == "modern_reference_only" for b in bridges.values())
        )
        self.assertEqual(bridges["V.ExchangeBridge"]["rule"], "exclude_axis")
        self.assertEqual(bridges["V.Nicholas"]["rule"], "right_bank_swing")
        labels = Counter(r.get("label_1917") for r in rows.values())
        for title in (
            "Тучкова набережная",
            "Университетская линия",
            "Университетская набережная",
        ):
            self.assertGreater(labels[title], 0)
