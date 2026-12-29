"""Run with python3 -B -m unittest -v test_pf17. No engine writes."""

from pf_common import *
from paths import shops, sites, tracks, samples, barriers, routes, views, ground, homes, basins
from handoff import validate, graph
from crew import stations, lane_turn
from paths import office_routes
from play import protocol
import unittest


class Source(unittest.TestCase):
    def setUp(self):
        self.data = read(DOC / "layout.json")["models"]
        self.prior = read(DOC / "Existing.json")

    def test_survey(self):
        from axis import source, rails, rail_y, highway

        self.assertEqual(self.prior["source"], sha(source))
        self.assertEqual(self.prior["schema"], validate_frame())
        for i, r in enumerate(rails):
            for x, y in r[-2:]:
                self.assertAlmostEqual(y, rail_y(i, x), 6)
            for x in (-218, 732):
                self.assertGreater(rail_y(i, x), 365)
        for link in self.prior["seams_cm"].values():
            self.assertLess(math.dist(world(*local(*link[:2]), link[2] / 100), link), 0.0001)
        self.assertEqual(self.prior["blocks"]["FExtXFactoryChurch"]["action"], "protect")
        self.assertEqual(len([s for b in self.prior["blocks"].values() for s in b["keep_in_block"]]), 5)

    def test_setbacks(self):
        boxes = []
        for k, x, y, bays, w, *_ in shops + sites:
            limit = x + 6 * bays
            for x0, y0, x1, y1 in basins:
                self.assertFalse(max(x0, x) < min(x1, limit) and max(y0, y - w / 2) < min(y1, y + w / 2), k)
            for key, lo, hi, a, b in boxes:
                self.assertFalse(
                    max(lo, x) < min(hi, limit) and max(y - w * 0.5, a) < min(y + w * 0.5, b), (k, key)
                )
            boxes.append((k, x, limit, y - w * 0.5, y + w * 0.5))
        for x, y, t in homes:
            self.assertFalse(-185 < x < -88 and 241 < y < 300)
        self.assertEqual(len(sites), 20)

    def test_parts(self):
        self.assertEqual(len(self.data), 98)
        paths = set()
        for k, r in self.data.items():
            self.assertTrue(r["path"].startswith(BASE + "/" + storage(k) + "/Meshes/" + r["hash"] + "/"))
            self.assertNotIn(r["path"], paths)
            paths.add(r["path"])
            self.assertGreater(r["triangles"], 0)
            self.assertTrue(r["slots"])
            for x, y, z, yaw, pitch, scale in r["places"]:
                self.assertEqual(pitch, 0)
                self.assertGreater(scale, 0)
                self.assertTrue(math.isfinite(x + y + z + yaw + scale))
            if k.startswith("A_"):
                self.assertEqual(r["collision"], 0)
            if k in [
                "DeckMachine",
                "DeckSmith",
                "DeckFoundry",
                "Snow",
                "Channel",
                "I_Lathe",
                "I_Press",
                "I_Drill",
                "I_Anvil",
                "Office",
                "Entrance",
                "Stockade",
            ]:
                self.assertGreater(r["collision"], 0)
        self.assertEqual(sum(len(r["places"]) for r in self.data.values()), 3954)

    def test_moving_clearances(self):
        from paths import cranes

        for hall, _, centre, _, span, style in shops:
            row = self.data["A_Bridge" + hall]
            a, b, z, _, _, _ = row["places"][0]
            x, y = local(a, b)
            start, travel = cranes[hall]
            self.assertAlmostEqual(x, start, 5)
            self.assertAlmostEqual(y, centre, 5)
            lo, hi = row["bounds_cm"]
            self.assertGreater(z + lo[2], 350)
            self.assertLess(z + hi[2], 799)
            left, right = x + lo[0] / 100, x + travel + hi[0] / 100
            for key in ["I_Pendant", "I_Cupola", "I_Hearth", "I_Shaft", "I_Press", "I_Drill", "I_Engine"]:
                other = self.data[key]
                limits = other["bounds_cm"]
                for a, b, h, *_ in other["places"]:
                    u, v = local(a, b)
                    if abs(v - y) > span * 0.5 or h + limits[1][2] < z - 23:
                        continue
                    self.assertTrue(
                        u + limits[1][0] / 100 < left or u + limits[0][0] / 100 > right, (hall, key, u)
                    )

    def test_stations(self):
        roster = read(DOC / "Stations.json")
        self.assertEqual(len(roster), len(stations))
        self.assertEqual(len({s["label"] for s in roster}), len(roster))
        for d, (role, spot, idx, angle, pts) in zip(roster, stations):
            self.assertEqual(d["role"], role)
            self.assertEqual(d["target"], spot)
            self.assertAlmostEqual(d["look_yaw"], YAW + angle if len(pts) == 1 else lane_turn[spot])
            self.assertEqual(d["pavement"], [world(x, y, ground(x, y)) for x, y in pts])
            self.assertTrue(d["mesh"].startswith("/Game/Characters/"))
            self.assertTrue(d["clip"].startswith("/Game/Characters/"))

    def test_walk_protocol(self):
        self.assertEqual(len(routes), 11)
        self.assertEqual(len(tracks), 39)
        self.assertEqual(len(barriers), 14)
        _, cmds, names = protocol(True)
        self.assertEqual(len(names), len(routes))
        self.assertEqual(cmds.count("Input.+key W true"), len(routes))
        self.assertEqual(cmds.count("Input.-key W"), len(routes))
        self.assertEqual(cmds.count("LastUpdateLocation"), len(routes) * 10)
        self.assertEqual(cmds.count("BugItGo"), len(routes))
        self.assertEqual(len(list(samples())), 13494)
        _, cmds, names = protocol(True, office_routes)
        self.assertEqual(len(names), 5)
        self.assertEqual(cmds.count("Input.+key W true"), 5)
        self.assertEqual(cmds.count("LastUpdateLocation"), 50)
        self.assertAlmostEqual(ground(65, 29.4) - ground(36.85, 29.4), 6.96)


class Delivery(unittest.TestCase):
    def test_levels(self):
        maps = {tag: validate(tag) for tag in LEVELS}
        all_ids = [(k, v) for tag, m in maps.items() if tag != "Winter" for k, v in m["actors"].items()]
        self.assertEqual(maps["Winter"]["actors"], dict(all_ids))
        self.assertEqual(len(set(v for k, v in all_ids)), len(all_ids))
        deps = read(DOC / "dependencies.json")
        for k, v in LEVELS.items():
            linked = set(graph(deps, v)) & set(LEVELS.values())
            self.assertEqual(linked, set(LEVELS.values()) if k == "Winter" else {v})
        stats = read(DOC / "mesh_stats.json")
        self.assertEqual(sum(row["nanite"] for row in stats.values()), 1)
        self.assertGreater(sum(len(row["lods"]) == 3 for row in stats.values()), 30)

    def test_streaming(self):
        results = read(DOC / "Loads.json")
        self.assertEqual(results["level"], PREVIEW_LEVEL)
        self.assertEqual(results["capture_sha256"], sha(DOC / "load_frames.csv"))
        self.assertEqual(len((DOC / "load_frames.csv").read_text().splitlines()), 1801)
        self.assertEqual(set(results["zones"]), {"Chimneys", "Sparks", "Transmission", "Workers", "Skyline"})
        for key, z in results["zones"].items():
            baseline = z["Before"]["actors"]
            self.assertEqual(z["Before"]["position_cm"], z["Out"]["position_cm"])
            self.assertEqual(z["Before"]["position_cm"], z["Back"]["position_cm"])
            self.assertEqual(baseline["People"], 19)
            self.assertEqual(baseline["HLOD"], 0)
            for layer in (
                "Works",
                "Shops",
                "Settlement",
                "Admin",
                "Effects",
                "Motion",
                "Sheds",
                "People",
                "HLOD",
            ):
                self.assertEqual(baseline[layer], z["Back"]["actors"][layer], (key, layer))
                expected = 0 if z["layer"] == layer else baseline[layer]
                if key == "Skyline" and layer == "HLOD":
                    self.assertGreater(z["Out"]["actors"][layer], 0)
                else:
                    self.assertEqual(z["Out"]["actors"][layer], expected, (key, layer))
        for name, digest in results["images"].items():
            self.assertEqual(sha(DOC / "Views" / name), digest)
        self.assertEqual(len(results["images"]), 4)

    def test_plan(self):
        import re

        page = (DOC / "Plan.html").read_text()
        gallery = (DOC / "Tour.html").read_text()
        data = json.loads(re.search(r"const data=(.*?),\$=id=>", page)[1])
        shots = json.loads(re.search(r"const frames=(.*?), get=id=>", gallery)[1])
        self.assertEqual(len(data), page.count('role="button" class="spot '))
        self.assertEqual([sum(v["cat"] == i for v in data) for i in range(5)], [6, 20, 24, 16, 19])
        for item in data:
            self.assertIn("Views/" + item["pic"] + ".png", {s["path"] for s in shots})
            self.assertLess(math.dist(local(*item["ue"]), item["xy"]), 0.01)
        self.assertEqual(len(shots), 35)
        self.assertTrue(all((DOC / q["path"]).is_file() for q in shots))

    def test_game(self):
        d = read(DOC / "measurements.json")
        self.assertEqual(d["game"]["capsule_cm"], [35, 90])
        self.assertEqual(d["motion"]["crew"], len(stations))
        self.assertEqual(set(d["motion"]["actors"]), set(read(DOC / "motion_Motion.json")))
        for item in d["motion"]["actors"].values():
            self.assertGreater(len(set(item["values"])), 1)
        self.assertFalse(d["collision"]["failed"])
        self.assertEqual(d["collision"]["support"], len(list(samples())))
        self.assertEqual(d["collision"]["capsules"], len(list(samples())))
        self.assertEqual(d["collision"]["barriers"], [list(t) for t in barriers])
        self.assertFalse(d["movement"]["failed"])
        for name, x, y, a, b in routes + office_routes:
            path = d["movement"]["samples"][name]
            self.assertEqual(len(path), 10)
            window=d["walk_frames"][name]
            self.assertGreater(window["frames"], 0)
            self.assertGreaterEqual(window["peak_ms"], window["median_ms"])
            self.assertEqual({p[3] for p in path}, {"MOVE_Walking"})
            self.assertLess(math.dist(path[-1][:2], (a, b)), 2.5)
            self.assertLess(math.dist(path[0][:2], (x, y)), 0.41)
        shots = read(DOC / "images.json")
        self.assertEqual(len(shots), len(views) + 1 + len(routes) + len(office_routes))
        for name, digest in shots.items():
            self.assertEqual(sha(DOC / "Views" / name), digest, name)


if __name__ == "__main__":
    unittest.main()
