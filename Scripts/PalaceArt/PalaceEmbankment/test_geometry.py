"""Portable collision tests for the generated UCX envelopes without an editor."""

import math, unittest
from unittest.mock import patch
import blocks
from blocks import transform
from handoff import joints


def overlap(v, p, rad):
    if min(t[2] for t in v) > p[2] + 0.9 or max(t[2] for t in v) < p[2] - 0.9:
        return False
    x, y = v[0][:2]
    a, b = p[0] - x, p[1] - y
    dist2 = 0
    for pt in [v[1], v[3]]:
        dx, dy = pt[0] - x, pt[1] - y
        length = math.hypot(dx, dy)
        z = (a * dx + b * dy) / length
        dist2 += max(0, -z, z - length) ** 2
    return dist2 <= rad * rad


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(blocks, "hip", return_value=None):
            cls.rows, cls.models = blocks.generate()
        cls.solid = [
            v
            for r in cls.rows.values()
            if r["mode"] == "candidate"
            for v in cls.models[r["model"]].hulls
        ]

    def sweep(self, k, a, b, radius=0.42):
        r = self.rows[k]
        colliders = self.models[r["model"]].hulls
        n = math.ceil(math.dist(a, b) / 0.11)
        return any(
            overlap(
                v,
                (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, 1.12),
                radius,
            )
            for i in range(n + 1)
            for v in colliders
        )

    def test_junctions(self):
        self.assertEqual(len([s for s in joints(self.rows) if s["gap_cm"] == 0]), 12)

    def test_lots(self):
        self.assertEqual(sum(r["mode"] == "candidate" for r in self.rows.values()), 15)
        self.assertEqual(len(self.solid), 402)
        self.assertEqual(sum(r.get("courts", 0) for r in self.rows.values()), 20)

    def test_windows(self):
        for k, r in self.rows.items():
            for part, instances in r.get("groups", {}).items():
                self.assertIn(part, self.models)
                self.assertFalse(self.models[part].hulls)
                self.assertTrue(all(min(t[4:]) > 0 for t in instances))

    def test_frontage(self):
        for k, r in self.rows.items():
            if r["mode"] != "candidate" or k == "06G":
                continue
            w = r["width_m"]
            self.assertFalse(self.sweep(k, (0, -6), (w, -6)), k)
            for x in [0.18 * w, 0.5 * w, 0.89 * w]:
                self.assertTrue(self.sweep(k, (x, -5), (x, 3.8)), (k, x))

    def test_passages(self):
        for k in ["32", "06", "06G"]:
            row = self.rows[k]
            a, b = row["passage_cm"]
            angle = math.radians(row["yaw"])
            s, c = math.sin(angle), math.cos(angle)

            def local(p):
                x, y = [(t - v) / 100 for t, v in zip(p, row["pivot_cm"])][:2]
                return (x * c + y * s, y * c - x * s)

            a, b = local(a), local(b)
            length = math.dist(a, b)
            dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
            for offset in [-0.89, 0, 0.89]:

                def point(f):
                    return (a[0] + f * dx - offset * dy, a[1] + f * dy + offset * dx)

                self.assertFalse(
                    self.sweep(k, point(-1.1), point(length + 1.1)), (k, offset)
                )

    def test_neva(self):
        for k, r in self.rows.items():
            if r["mode"] != "candidate":
                continue
            self.assertLess(
                math.dist(transform(r, (r["width_m"], 0, 0)), r["edge_cm"][1]), 0.01
            )


if __name__ == "__main__":
    unittest.main()
