"""Regressions for new street beds, courtyard access and separate sector manifests."""

import json
import math
import unittest
from infill_plan import LOTS, HERE, registry, walls, streets, tunnels, gate_axis, apron, edge_support, quarter_ground, quarter_roads
from expansion.coverage_grid import WORK, spans
from infill import make
from modules import Wall
from north_plan import strip, geography, HOUSES, outline, survey, point, axis
from plan_geometry import inside


class InfillTests(unittest.TestCase):
    def test_book(self):
        actual = json.loads((HERE.parents[2] / "Docs/Historical/Infill_register.geojson").read_text())
        self.assertEqual(actual, json.loads(json.dumps(registry())))
        for added, totals in [(False, (104, 42, 49)), (True, (281, 80, 109))]:
            keys = [k for k in LOTS if k.startswith("FBlock") == added]
            self.assertEqual((len(keys), sum(len(walls(k)) - 1 for k in keys),
                              sum(len(tunnels(k)) for k in keys)), totals)
        self.assertEqual(len(quarter_roads()), 46)

    def test_shared_ground(self):
        if not (WORK / "ground.bin").exists():
            self.skipTest("Generate the stage A collision masks first")
        ground = bytearray((WORK / "ground.bin").read_bytes())
        built = bytearray((WORK / "built.bin").read_bytes())
        river = (WORK / "water.bin").read_bytes()
        green = (WORK / "green.bin").read_bytes()

        def mark(mask, rings):
            for a, b in spans(rings):
                mask[a:b] = b"\x01" * (b - a)

        for rings in geography()[0]:
            mark(ground, rings)
        for ring in [apron(), *edge_support().values(), *quarter_ground().values()]:
            for a, b in spans([ring]):
                self.assertFalse(any(river[a:b]))
            mark(ground, [ring])
        for _, ref, *_ in HOUSES:
            mark(built, outline(ref))
        for key in ("D01", "D11", "D12"):
            mark(built, survey()[key])
        for ref in ("r1502550", "w28691689", "w28691685", "w105218767", "r1025845"):
            mark(built, outline(ref))
        for k in LOTS:
            for a, b in spans(walls(k)):
                self.assertFalse(any(built[a:b]), k)
                if k.startswith("FBlock"):
                    self.assertFalse(any(green[a:b]) or any(river[a:b]), k)
                self.assertTrue(all(ground[a:b]), k)
            mark(built, walls(k))
        new_streets = quarter_roads()
        for name, line, width in streets() + new_streets:
            for a, b in spans([strip(line, width)]):
                self.assertFalse(any(built[a:b]), name)
                if (name, line, width) in new_streets:
                    self.assertFalse(any(green[a:b]) or any(river[a:b]), name)
                self.assertTrue(all(ground[a:b]), name)

    def test_passage_collision(self):
        # A two-metre-high corridor including one metre in front of each mouth.
        for key in LOTS:
            if not tunnels(key):
                continue
            mesh = make(key, lambda *_: None, lambda *_: None)
            walls_at_head = [
                [p[:2] for p in h[:4]]
                for h in mesh.hulls
                if min(p[2] for p in h) < 2 and max(p[2] for p in h) > 0.25
            ]
            for way in tunnels(key):
                line = gate_axis(way)
                self.assertLess(math.dist(line[0], axis(way)[0]), 0.71)
                w = Wall(mesh, point(*line[0]), point(*line[-1]))
                for i in range(-4, math.ceil(w.length * 4) + 5):
                    for y in (-0.72, 0, 0.72):
                        pos = w.at(i / 4, y, 1)[:2]
                        if any(inside(pos, r) for r in walls_at_head):
                            self.fail(f"{key} / {way} obstructed at {i/4}, {y}")
