"""Source regressions; the exported UE package checks require the sealed manifests."""

import unittest
from tp_common import *
from paths import ground, routes, samples
from handoff import check_integration, graph


class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read(DOC / "layout.json")["models"]

    def test_survey(self):
        self.assertEqual(validate_frame(), read(DOC / "layout.json")["frame"])
        p = read(DOC / "survey.json")["palace"]
        for v, q in [
            (0, (-69.5, 59)),
            (6, (-69.5, 0)),
            (10, (0, 5.3)),
            (13, (69.5, 0)),
            (19, (69.5, 59)),
            (39, (3.5, -106.8)),
        ]:
            self.assertLess(math.dist(p[v], q), 0.5)
            self.assertLess(math.dist(local(*world(*q)[:2]), q), 1e-5)
        self.assertEqual(world(0), [127931.25981, 336980.55186, 0])
        self.assertGreater(world(0, 1)[0], world(0)[0])
        self.assertLess(world(1)[1], world(0)[1])

    def test_sections(self):
        library = read(DOC / "layout.json")["colors"]
        seen = set()
        for key, r in self.rows.items():
            group = "/Interiors/" if key.startswith("I_") else "/Exterior/"
            self.assertEqual(r["path"], BASE + group + "Meshes/" + r["hash"] + "/" + r["name"])
            self.assertNotIn(r["name"], seen)
            self.assertTrue(set(r["slots"]) <= set(library))
            seen.add(r["name"])
            self.assertTrue(r["places"])
            self.assertEqual(len(set(map(tuple, r["places"]))), len(r["places"]), key)
            self.assertTrue(all(x[4] == 0 and x[5] > 0 for x in r["places"]))
            fb = OUT / "FBX" / r["file"]
            if fb.is_file():
                self.assertEqual(sha(fb), r["sha256"])
        for k in (
            "PortalCaps",
            "Snow",
            "Doric",
            "I_Corridors",
            "I_Catherine",
            "I_Staircases",
            "I_Vestibule",
            "I_Duma",
            "I_Rotunda",
            "I_SideRooms",
            "I_Presidium",
        ):
            self.assertGreater(self.rows[k]["collision"], 0, k)

    def test_order_and_seating(self):
        def origins(k):
            return [
                (round(x, 3), round(y, 3), z)
                for a, b, z, *_ in self.rows[k]["places"]
                for x, y in [local(a, b)]
            ]

        self.assertEqual(sum(y > 4 for x, y, z in origins("Doric")), 6)
        for side in (-55.904, -58.854):
            self.assertEqual(sum(y == side for x, y, z in origins("I_Ionic")), 18)
        seats = origins("I_Deputy")
        self.assertTrue(760 <= len(seats) <= 820)
        poles = origins("I_Balcony")
        for x, y, z in seats:
            self.assertIn((-x, y, z), seats)
            self.assertTrue(1.47 < abs(x) < 15.62 and -86 < y < -63)
            self.assertLess(abs(z - 100 * (0.84 + (y + 86) * 2.4 / 23)), 0.009)
            self.assertGreater(min(math.hypot(x - u, y - v) for u, v, h in poles), 1.08)

    def test_walk(self):
        self.assertEqual(len(set(q[0] for q in routes)), len(routes))
        last = {}
        for i, x, y, h in samples():
            self.assertLessEqual(abs(h - last.get(i, h)), 0.201)
            last[i] = h
        self.assertEqual(ground(0, 0), 0.84)
        self.assertAlmostEqual(ground(0, -62.2), 3.24)
        self.assertAlmostEqual(ground(16.817, -18), 4.24)


@unittest.skipUnless((DOC / "measurements.json").exists(), "requires UE run and package_tp17.py")
class Seal(unittest.TestCase):
    def test_layers(self):
        deps = read(DOC / "dependencies.json")
        outer = check_integration("Exterior")
        inner = check_integration("Interiors")
        self.assertEqual(outer["seams_cm"]["Entrance"], inner["seams_cm"]["Entrance"])
        self.assertFalse(set(outer["modules"]) & set(inner["modules"]))
        self.assertIn("PortalCaps", outer["modules"])
        self.assertNotIn(outer["modules"]["PortalCaps"]["asset"], graph(deps, PREVIEW_LEVEL))
        for m, other in [(outer, inner), (inner, outer)]:
            keys = graph(deps, m["level"])
            self.assertFalse(any(o in keys for o in (other["level"], PREVIEW_LEVEL, MAIN)))
            self.assertFalse(any(row["asset"] in keys for row in other["modules"].values()))
            self.assertTrue(all(row["asset"] in keys for row in m["modules"].values()))
            self.assertEqual(m["geometry"], sha(DOC / "layout.json"))
            self.assertEqual(m["blend"], sha(DOC / "TP17.blend"))
            self.assertEqual(len(set(m["actor_guids"].values())), len(m["actor_guids"]))

    def test_game(self):
        d = read(DOC / "measurements.json")
        self.assertFalse(d["collision"]["failed"])
        self.assertEqual(d["collision"]["support"], sum(1 for _ in samples()))
        self.assertEqual(d["collision"]["support"], d["collision"]["capsules"])
        self.assertFalse(d["movement"]["failed"])
        for name, x, y, a, b in routes:
            path = d["movement"]["samples"][name]
            self.assertEqual(set(q[3] for q in path), {"MOVE_Walking"})
            self.assertLess(math.dist(path[-1][:2], (a, b)), 2.41)
            self.assertTrue((DOC / "Views" / ("Walk_" + name + ".png")).is_file())

    def test_evidence(self):
        import csv

        d = read(DOC / "measurements.json")
        self.assertEqual(d["game"]["level"], PREVIEW_LEVEL)
        self.assertLess(math.dist(d["game"]["settled_cm"], world(0, 50, 1.0415)), 3)
        stills = set(d["metrics"]["samples"])
        photos = read(DOC / "images.json")
        walks = {"Walk_" + name for name in d["movement"]["samples"]}
        self.assertEqual(set(photos), {k + ".png" for k in walks | stills})
        for name, digest in photos.items():
            self.assertEqual(sha(DOC / "Views" / name), digest)
        with (DOC / "frames.csv").open() as f:
            frames = list(csv.DictReader(f))
        self.assertEqual(len(frames), len(stills) * 120)
        for k in stills:
            ms = sorted(float(r["FrameTime"]) for r in frames if r["View"] == k)
            self.assertEqual(len(ms), 120)
            self.assertTrue(min(ms) > 0)
            self.assertAlmostEqual(d["metrics"]["samples"][k]["FrameTime"][1], ms[113], delta=0.00051)
        from gallery import tour

        exported = tour(d)
        self.assertIn(json.dumps(exported, ensure_ascii=False, separators=(",", ":")), (DOC / "Gallery.html").read_text())
        stats = read(DOC / "mesh_stats.json")
        self.assertTrue(stats["I_Deputy"]["nanite"])
        for k, r in stats.items():
            if not r["nanite"] and r["lods"][0] >= 180:
                self.assertEqual(len(r["lods"]), 3, k)
            self.assertTrue(all(n > 0 for n in r["lods"]), k)


if __name__ == "__main__":
    unittest.main()
