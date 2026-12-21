"""Cross-check only released geometry, route clearance, and immutable previous keys."""

import json
from math import ceil
import unittest
from continuous_install import expected_keys, SAVED
from continuous_plan import (
    HERE,
    ADDITIONS,
    STAGES,
    BATCHES,
    rings,
    gates,
    roads,
    registry,
    gallery,
    arcade,
)
from infill_plan import LOTS
from continuous import build_lot, senate_link
from north_plan import point, strip
from plan_geometry import inside
from expansion.coverage_grid import WORK, spans
from modules import Wall


class ContinuousTests(unittest.TestCase):
    def test_inventory(self):
        items = json.loads((HERE.parents[2] / "Docs/Historical/Continuous.geojson").read_text())
        self.assertEqual(items, json.loads(json.dumps(registry())))
        self.assertEqual(len({lot["ref"] for lot in ADDITIONS.values()}), len(ADDITIONS))
        for key, cfg in ADDITIONS.items():
            self.assertTrue(cfg["source"].startswith("https://"), key)
            self.assertNotIn(cfg["ref"], [v["ref"] for v in LOTS.values()])
            self.assertGreater(min(cfg["levels"]), 2.7)

    def test_delivery(self):
        for stage in BATCHES:
            keys = expected_keys(stage)
            self.assertTrue(keys.isdisjoint(LOTS))
            if stage == "A":
                self.assertEqual(len(keys), 46)
                self.assertIn("FExtAArch", keys)
            folder = SAVED / "Continuous" / stage / "Full"
            if not (folder / "imported.json").exists():
                continue
            rows = json.loads((folder / "imported.json").read_text())
            previous = set(json.loads((folder / "previous.json").read_text()))
            # A local generation may extend an installed batch, never silently shrink it.
            manifest = json.loads((folder.parent / "Build/manifest.json").read_text())["assets"]
            self.assertEqual(keys, manifest.keys())
            self.assertLessEqual(rows.keys() - previous, keys - {"DGround13_0"})
            if (folder / "installed.json").is_file():
                receipt = set(json.loads((folder / "installed.json").read_text()))
                self.assertLessEqual(previous, receipt)
                self.assertLessEqual(receipt, rows.keys())
            self.assertEqual(keys & previous, {"FPadExtPN2_4"} if stage == "V" else set())
            base = json.loads((SAVED / "Infill/Build/imported.json").read_text())
            self.assertEqual({k: rows[k] for k in base}, base)

    def test_mask(self):
        if not (WORK / "built.bin").exists():
            self.skipTest("Original city raster required")
        from continuous_audit import baseline, mark

        built, ground, green, river, paving = baseline()
        from continuous_audit import footprint

        footprint(ground, river, STAGES)
        for k in ADDITIONS:
            for a, b in spans(rings(k)):
                self.assertFalse(any(built[a:b]), k)
                self.assertFalse(any(river[a:b]), k)
                self.assertFalse(any(paving[a:b]), k)
                self.assertTrue(all(ground[a:b]), k)
            mark(built, rings(k))
        for stage in STAGES:
            for name, line, width in roads(stage):
                self.assertGreater(len(line), 1)
                for a, b in spans([strip(line, width)]):
                    self.assertFalse(any(built[a:b]), name)
                    self.assertTrue(all(ground[a:b]), name)

    def test_eastern_support(self):
        # The older acceptance raster ends at E=1825. Use its scan converter in a
        # shifted frame for the extension, without altering the approved masks.
        from continuous_plan import shore
        from expansion.coverage_grid import W, WEST, EAST

        def east(loops):
            if max(p[0] for p in loops[0]) < EAST:
                return set()
            shifted = [[(x - 400, y) for x, y in loop] for loop in loops]
            return {i for a, b in spans(shifted) for i in range(a, b) if i % W + WEST >= EAST - 400}

        support = set()
        for stage in "BC":
            for polygon in shore(stage)[0]:
                support.update(east([polygon]))
        taken = set()
        for key in ADDITIONS:
            cells = east(rings(key))
            self.assertFalse(cells - support, key)
            self.assertFalse(cells & taken, key)
            taken.update(cells)
        self.assertTrue(taken)
        for stage in "BC":
            for name, line, width in roads(stage):
                cells = east([strip(line, width)])
                self.assertFalse(cells - support, name)
                self.assertFalse(cells & taken, name)

    def test_corridors(self):
        def probe(key, batch, axis):
            w = Wall(batch, *(point(*p) for p in axis))
            obstacles = [
                [p[:2] for p in hull[:4]]
                for hull in batch.hulls
                if min(p[2] for p in hull) < 2.05 and max(p[2] for p in hull) > 0.2
            ]
            for i in range(-4, ceil(w.length * 4) + 5):
                for off in (-0.81, 0, 0.81):
                    self.assertFalse(any(inside(w.at(i * 0.25, off, 0)[:2], r) for r in obstacles), key)

        for key in ADDITIONS:
            lines = list(gates(key))
            if key == "FExtA18":
                lines.append(gallery())
            if lines:
                mesh = build_lot(key, lambda *_: None, lambda *_: None)
                for line in lines:
                    probe(key, mesh, line)
        probe("Senate", senate_link(), ((-606, -204), (-571, -181)))

    def test_bridge_clearance(self):
        from continuous_landmarks import crossing
        from north_surfaces import surfaces
        from continuous_plan import DECKS, surveyed, shore
        from north_plan import divide
        from north_surfaces import quay

        def no_slab(*args):
            pass

        patch = surfaces(lambda k, b, o: b, no_slab, open_simeon=True)
        self.assertEqual(set(patch), {"DGround13_0"})
        for stage, line in (
            ("B", [(1699, -441), (1785, -462)]),
            ("C", [(1691, 79), (1764, 93)]),
        ):
            batch = crossing(stage, no_slab)
            deck = surveyed(DECKS[stage][0])
            for chain in shore("B")[2]:
                for _, a, b in divide(chain):
                    quay(Wall(batch, point(*a), point(*b)))
            wall = Wall(batch, *(point(*p) for p in line))
            hulls = batch.hulls + patch["DGround13_0"].hulls
            solids = [[p[:2] for p in h[:4]] for h in hulls if max(p[2] for p in h) > 0.19]
            for step in range(ceil(wall.length * 4)):
                for offset in (-3, -1.5, 0, 1.5, 3):
                    sample = wall.at(step * 0.25, offset, 0)[:2]
                    self.assertFalse(any(inside(sample, r) for r in solids), (stage, step, offset))
            self.assertTrue(inside(tuple((a + b) * 0.5 for a, b in zip(*line)), deck))

    def test_cached_asset(self):
        from dev_cache import Cache
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as d:
            folder = Path(d)
            f = folder / "SM_Nev_One.fbx"

            def write():
                f.write_bytes(b"checked")
                return dict(mesh="SM_Nev_One")

            a = Cache(folder, "v")
            original = a.asset("One", 1, write)
            b = Cache(folder, "v")
            self.assertEqual(b.asset("One", 1, self.fail), original)
            f.write_bytes(b"incomplete")
            b.asset("One", 1, write)
            b.asset("One", 2, write)
            self.assertEqual(b.hits, 1)
            self.assertEqual(f.read_bytes(), b"checked")

    def test_current_atlas(self):
        plan = SAVED / "Interface/Atlas.json"
        if not plan.exists():
            self.skipTest("Generate the shared atlas first")
        atlas = json.loads(plan.read_text())
        from continuous_plan import TITLES, DECKS

        names = {p[2] for p in atlas["points"]}
        self.assertFalse((set(TITLES.values()) | {s[3] for s in DECKS.values()}) - names)
        for x, y, *_ in atlas["points"]:
            self.assertLess(max(abs(v - o) for v, o in zip([x, y], atlas["origin"])), atlas["span"] / 2)
        from expansion.coverage_grid import DX, DY

        for key in ADDITIONS:
            for e, n in rings(key)[0]:
                for v, o in zip((e - DX, -n - DY), atlas["origin"]):
                    self.assertLess(abs(v - o), atlas["span"] / 2, key)
