"""Offline agreement of display pixels and travel exclusion bits. No UE or third-party modules."""
import base64
import json
from pathlib import Path
import struct
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[2]


class SharedPlan(unittest.TestCase):
    def test_surface(self):
        plan = json.loads((ROOT / "Content/Cartography/Atlas.json").read_text())
        n = plan["maskSize"]
        bits = zlib.decompress(base64.b64decode(plan["blocked"], validate=True))
        self.assertEqual(len(bits) * 8, n * n)
        self.assertEqual(len({d[2] for d in plan["districts"]}), len(plan["districts"]))
        self.assertTrue(all(max(abs(v-o) for v, o in zip(row[:2], plan["origin"])) < plan["span"]/2
                            for row in plan["districts"]))
        file = ROOT / "Saved/Interface/T_CityPlan.png"
        if not file.exists():
            self.skipTest("Generate the presentation PNG before comparing the two layers")
        data = file.read_bytes()
        self.assertEqual(struct.unpack_from(">II", data, 16), (n, n))
        compressed = bytearray()
        pos = 8
        while pos < len(data):
            size, kind = struct.unpack_from(">I4s", data, pos)
            if kind == b"IDAT":
                compressed.extend(data[pos+8:pos+8+size])
            pos += 12 + size
        pixels = zlib.decompress(compressed)
        self.assertEqual(len(pixels), n*(n+1))
        table = bytes(49 if i in (1, 3, 6, 8) else 48 for i in range(256))
        for y in range(n):
            start = y*(n+1)
            self.assertEqual(pixels[start], 0)
            line = pixels[start+1:start+n+1].translate(table)
            self.assertEqual(int(line, 2).to_bytes(n//8, "big"), bits[y*n//8:(y+1)*n//8], y)


if __name__ == "__main__":
    unittest.main()
