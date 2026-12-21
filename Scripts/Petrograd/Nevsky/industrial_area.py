"""Projected plan area from actual exported support and water triangles.

No Blender process, no access to Unreal binary packages. Cached 1 m scanlines
use a half-open fill rule at cell centres. The ground wins under a bridge.
"""

from pathlib import Path
from math import ceil
from collections import defaultdict
from expansion.coverage_grid import DX, DY
from north_plan import signed
from continuous_install import SAVED
import json
import hashlib

WORK = SAVED / "Continuous/X"


class Field:
    def __init__(self):
        self.buf = defaultdict(lambda: bytearray(16000))

    def mark(self, triangle):
        r = triangle
        for y in range(
            ceil(min(p[1] for p in r) - 0.5), ceil(max(p[1] for p in r) - 0.5)
        ):
            a, b = sorted(
                ceil(x + (y + 0.5 - j) * (u - x) / (k - j) - 0.5)
                for (x, j), (u, k) in zip(r, r[1:] + r[:1])
                if (j <= y + 0.5) != (k <= y + 0.5)
            )
            if a < b:
                assert -8000 <= a < b <= 8000
                self.buf[y][8000 + a : 8000 + b] = bytes([1]) * (b - a)


import struct, zlib, array, time


def mesh(file):
    buf = file.read_bytes()
    assert buf[:18] == b"Kaydara FBX Binary"
    fmt = "<QQQB" if struct.unpack_from("<I", buf, 23)[0] >= 7500 else "<IIIB"

    def children(i, limit):
        while i + struct.calcsize(fmt) <= limit:
            end, n, size, ln = struct.unpack_from(fmt, buf, i)
            if not end:
                break
            a = i + struct.calcsize(fmt)
            start = a + ln
            yield buf[a:start], start, start + size, end
            i = end

    def read(i):
        code = chr(buf[i])
        n, enc, size = struct.unpack_from("<III", buf, i + 1)
        data = buf[i + 13 : i + 13 + size]
        return array.array(code, zlib.decompress(data) if enc else data)

    for label, _, a, b in children(27, len(buf)):
        if label != b"Objects":
            continue
        for key, _, f, g in children(a, b):
            if key != b"Geometry":
                continue
            entries = {k: (i, j, z) for k, i, j, z in children(f, g)}
            points = read(entries[b"Vertices"][0])
            ids = read(entries[b"PolygonVertexIndex"][0])
            slots = None
            if b"LayerElementMaterial" in entries:
                for k, i, j, z in children(*entries[b"LayerElementMaterial"][1:]):
                    if k == b"Materials":
                        slots = read(i)
            return points, ids, slots
    raise ValueError(file)


def collect():
    assets = {}
    for stage in (
        ["Nevsky", "Palace", "East", "Isaac", "Mikhail", "Castle", "Infill"]
        + ["Continuous/" + k for k in ("A", "BC", "Z", "L", "T", "P", "V", "W", "S")]
        + ["QuayFix", "Continuous/X"]
    ):
        folder = SAVED / stage / "Build"
        for k, o in json.loads((folder / "manifest.json").read_text())[
            "assets"
        ].items():
            assets[k] = o, folder / (o["mesh"] + ".fbx")
    return assets


def compute():
    land, water = Field(), Field()
    count = 0
    for k, (o, f) in collect().items():
        mats = o.get("materials", [])
        if (
            "Water" not in mats
            and "Street" not in mats
            and not k.startswith(
                ("DGround", "FPad", "FVolyn", "FExtPBridge", "FExtVBridge", "DWater")
            )
            and k
            not in (
                "Bridge",
                "I04",
                "I12",
                "C12",
                "C13",
                "C14",
                "PQuay",
                "D15",
                "D16",
                "D17",
                "D18",
                "D19",
                "D20",
                "FExtBBridge",
                "FExtCBridge",
            )
        ):
            continue
        assert f.exists(), f
        pts, ids, slot = mesh(f)
        assert len(ids) % 3 == 0
        dx, dy, _ = o["location"]
        count += 1
        for j in range(0, len(ids), 3):
            a, b, c = ids[j], ids[j + 1], ~ids[j + 2]
            z = pts[3 * a + 2]
            if not (-0.27 <= z <= 0.38 or -4.5 <= z <= -0.32):
                continue
            if pts[3 * b + 2] != z or pts[3 * c + 2] != z:
                continue
            wet = "Water" in mats and (
                len(mats) == 1
                or slot
                and mats[slot[j // 3 if len(slot) > 1 else 0]] == "Water"
            )
            if not wet and z < -0.27:
                continue
            r = [
                (DX + dy * 0.01 - pts[3 * i + 1], dx * 0.01 - DY + pts[3 * i])
                for i in (a, b, c)
            ]
            if abs(signed(r)) < 0.003:
                continue
            (water if wet else land).mark(r)

    counts = dict(meshes=count, ground=0, water=0)
    for y in set(land.buf) | set(water.buf):
        mask = int.from_bytes(land.buf[y], "big")
        counts["ground"] += mask.bit_count()
        counts["water"] += (int.from_bytes(water.buf[y], "big") & ~mask).bit_count()
    counts["total"] = counts["ground"] + counts["water"]
    import re

    # Generalise the printed plan only. The reported area still uses every square metre.
    for field, name in ((land, "dry"), (water, "footprint")):
        lines = []
        for y, buf in sorted(field.buf.items()):
            if y % 6:
                continue
            for span in re.finditer(b"\x01+", buf):
                if span.end() - span.start() > 2:
                    lines.append(
                        f"M{span.start()-8000} {y}h{span.end()-span.start()}v6h{span.start()-span.end()}Z"
                    )
        (WORK / (name + ".svgpath")).write_text("".join(lines))
    return counts


if __name__ == "__main__":
    start = time.monotonic()
    signature = hashlib.sha256(Path(__file__).read_bytes())
    for k, (o, path) in sorted(collect().items()):
        signature.update(repr((k, o["hash"], o["location"])).encode())
    saved = WORK / "surface.json"
    row = json.loads(saved.read_text()) if saved.exists() else {}
    if row.get("input") != signature.hexdigest():
        row = dict(
            input=signature.hexdigest(),
            area_m2=compute(),
            seconds=round(time.monotonic() - start, 2),
        )
        saved.write_text(json.dumps(row, indent=2))
    print(row)
