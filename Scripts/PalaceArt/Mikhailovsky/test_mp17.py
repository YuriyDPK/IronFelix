"""Fast checks against the delivered layout, plus optional live CI17/SB17 controls."""

import unittest
from mp_common import *
from play import protocol, routes, count

layout = read(DOC / "layout.json")
models = layout["models"]
survey = read(DOC / "survey.json")
seam = read(DOC / "seam.json")
path = read(DOC / "paths.json")


def points(k):
    return [local(x, y) for x, y, *_ in models[k]["places"]]


def distance(p, a, b):
    v = [b[i] - a[i] for i in [0, 1]]
    s = sum((p[i] - a[i]) * v[i] for i in (0, 1)) / sum(t * t for t in v)
    return math.dist(p, [a[i] + v[i] * max(0, min(1, s)) for i in [0, 1]])


def inside(p, ring):
    x, y = p
    return (
        sum(
            (a[1] > y) != (b[1] > y) and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
            for a, b in zip(ring, ring[1:] + ring[:1])
        )
        % 2
        == 1
    )


class Survey(unittest.TestCase):
    def test_control_points(self):
        for k, pos in survey["anchors"].items():
            self.assertLess(math.dist(world(*pos), survey["legacy"][k]["location"]), 0.2)
        for k, v in models.items():
            for x, y, z, yaw, pitch, scale in v["places"]:
                self.assertLess(math.dist(world(*local(x, y)), [x, y, 0]), 0.001)
                self.assertGreater(scale, 0)
                self.assertEqual(pitch, 0)

    @unittest.skipUnless(
        (PROJECT / "Docs/Historical/FullCity/CI17.json").exists(), "set MP_PROJECT to city checkout"
    )
    def test_ci(self):
        self.assertEqual(validate_frame(), layout["frame"])
        self.assertEqual(sha(PROJECT / "Scripts/Petrograd/Nevsky/mikhail_data.py"), survey["sha256"])

    def test_gates(self):
        self.assertEqual(34, len(seam["points"]))
        self.assertEqual(seam["gate"], world(*path["gate"], 0.165))
        for pt in [path["gate"], path["second"]]:
            self.assertLess(min(distance(pt, a, b) for a, b, w in path["local_m"]), 0.01)
        self.assertFalse(any("Winkler" in k for k in models))

    @unittest.skipUnless(os.environ.get("SB17_SURVEY"), "optional signed-off SB17 survey absent")
    def test_live_boundary(self):
        other = read(Path(os.environ["SB17_SURVEY"]))["C03"]
        self.assertEqual(len(seam["points"]), len(other))
        delta = max(
            math.dist(world(x - 1053, y + 416, 0.165), p) for (x, y), p in zip(other, seam["points"])
        )
        print("SB17 max error in cm", delta)
        self.assertLess(delta, 0.01)

    def test_trees(self):
        outline = survey["rings"]["C03"][0]
        square = survey["rings"]["C04"][0]
        pond = survey["rings"]["CPond"][0]
        trees = [p for k in models if k.startswith("LindenOak") for p in points(k)]
        self.assertEqual(len(trees), path["trees"])
        self.assertEqual(len(set(trees)), len(trees))
        for p in trees:
            self.assertTrue(inside(p, outline) or inside(p, square))
            self.assertFalse(inside(p, pond))
            self.assertGreaterEqual(
                min(distance(p, a, b) for a, b in zip(outline[19:52], outline[20:53])), 6
            )
            self.assertGreater(min(distance(p, a, b) - w / 2 for a, b, w in path["local_m"]), 1.4)

    def test_orders(self):
        for y, n in [(29.24, 8), (-29.199, 12), (23.01, 12)]:
            self.assertEqual(sum(abs(v - y) < 0.005 for _, v in points("Corinthian")), n)
        self.assertEqual(len(points("GatePier")), 4)
        self.assertEqual(len(points("RossiTeaHouse")), 1)
        self.assertEqual(len(points("Doric")), 16)
        self.assertGreater(models["GardenSnow"]["collision"], 1)
        self.assertEqual(len(points("WestPassage")), 6)
        self.assertGreaterEqual(models["Vestibule"]["collision"], 9)

    def test_input(self):
        n, commands, shots = protocol(True)
        self.assertEqual(commands.count("Input.+key"), len(routes))
        self.assertEqual(commands.count("Input.-key"), len(routes))
        self.assertEqual(commands.count("MovementMode"), len(routes) * count)
        self.assertEqual(commands.count("LastUpdateLocation"), len(routes) * count)
        self.assertEqual(commands.count("BugItGo"), len(routes))
        self.assertEqual(len(shots), len(routes))

    def test_no_duplicate_assets(self):
        for k, m in models.items():
            self.assertTrue(m["path"].startswith(BASE + "/Meshes/" + m["hash"] + "/SM_MP17_"))
            self.assertTrue(set(m["slots"]) <= set(layout["colors"]))
            self.assertEqual(len(m["places"]), len(set(map(tuple, m["places"]))))
            if (OUT / "FBX" / m["file"]).exists():
                self.assertEqual(m["sha256"], sha(OUT / "FBX" / m["file"]))

    def test_legacy_filter(self):
        old = survey["legacy"]["CTrees"]
        used = []
        for i, (dx, dy, *_) in enumerate(old["instances"]):
            q = local(old["location"][0] + dx, old["location"][1] + dy)
            if any(inside(q, survey["rings"][k][0]) for k in ("C03", "C04")):
                used.append(i)
        print("CTrees affected", len(used), "of", len(old["instances"]))
        self.assertTrue(used)

    @unittest.skipUnless((DOC / "integration.json").is_file(), "package not sealed")
    def test_delivery(self):
        handoff = read(DOC / "integration.json")
        self.assertEqual(set(handoff["modules"]), set(models) - {"PreviewGrade"})
        for file, digest in handoff["packages"].items():
            self.assertTrue(file.startswith("Content/" + BASE[6:] + "/"))
            self.assertEqual(sha(ROOT / file), digest)
        self.assertFalse(read(DOC / "measurements.json")["collision"]["failed"])
        self.assertFalse(read(DOC / "measurements.json")["movement"]["failed"])


if __name__ == "__main__":
    unittest.main()
