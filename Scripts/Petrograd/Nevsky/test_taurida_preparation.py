"""Only the offline envelope. No stage 3 activation or changes to the game atlas."""

from collections import Counter
import json
from math import dist
import unittest

from continuous_install import SAVED
from geography import local, area
from liteiny_plan import LOTS, ROADS
from north_plan import strip
from test_znamenskaya import cells


class TauridaPreparationTests(unittest.TestCase):
    def test_survey(self):
        path = SAVED.parent / "Docs/Historical/Taurida_preparation.geojson"
        rows = json.loads(path.read_text())["features"]
        index = {f["id"]: f for f in rows}
        self.assertEqual(len(index), len(rows))
        self.assertTrue({"TGarden", "TPalace", "TCathedral", "TInstitute", "TComplex"} <= index.keys())
        self.assertTrue(index["TComplex"]["properties"]["exclude_from_mesh"])
        self.assertEqual(Counter(f["properties"]["category"] for f in rows)["pond"], 2)

        def path_en(key):
            return list(map(local, index[key]["geometry"]["coordinates"]))

        axis = path_en("TShpalernaya")
        self.assertLess(dist(axis[0], ROADS[6][1][-1]), 0.001)
        self.assertTrue(all(0 < b[0] - a[0] < 40 for a, b in zip(axis, axis[1:])))
        lane = set(cells([strip(axis, 9)]))
        active = {v["ref"] for v in LOTS.values()}
        plots = {}
        for f in rows:
            key = f["id"]
            geo, props = f["geometry"], f["properties"]
            if props["category"] == "entry":
                self.assertLess(dist(local(geo["coordinates"]), ROADS[int(key[5:])][1][-1]), 0.001)
            if geo["type"] != "Polygon":
                continue
            rings = geo["coordinates"]
            for i, ring in enumerate(rings):
                self.assertEqual(ring[0], ring[-1], key)
                self.assertEqual(area(ring) > 0, i == 0, key)
            if props["category"] not in ("landmark", "parcel", "survey_reference"):
                continue
            self.assertNotIn(props["ref"], active)
            mask = set(cells([[local(p) for p in r[:-1]] for r in rings]))
            self.assertTrue(mask, key)
            self.assertFalse(lane.intersection(mask), key)
            if key in ("TComplex", "TInstitute"):
                plots[key] = mask
        self.assertTrue(plots["TInstitute"] < plots["TComplex"])
