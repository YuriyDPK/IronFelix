"""Read the actual UE PNGs without external libraries. No resampling or colour correction."""

import hashlib
import json
import struct
import zlib
import math
from pathlib import Path
from statistics import median

out = Path(__file__).resolve().parents[3] / "Saved/NevskyGates"


def pixels(raw, rect):
    # Non-interlaced RGB8 / RGBA8 as written by ExportRenderTarget and Shot.
    assert raw[:8] == bytes.fromhex("89504e470d0a1a0a")
    i = 8
    stream = []
    while i < len(raw):
        n, kind = struct.unpack_from(">I4s", raw, i)
        block = raw[i + 8 : i + n + 8]
        assert zlib.crc32(kind + block) == struct.unpack_from(">I", raw, i + 8 + n)[0]
        if kind == b"IHDR":
            w, h, depth, t, cm, f, interlace = struct.unpack(">IIBBBBB", block)
            assert depth == 8 and t in (2, 6) and not (cm or f or interlace)
            stride = 3 if t == 2 else 4
        if kind == b"IDAT":
            stream.append(block)
        i += 12 + n
        if kind == b"IEND":
            break
    buf = zlib.decompress(b"".join(stream))
    line = w * stride + 1
    assert len(buf) == line * h
    x0, y0, x1, y1 = [int(a * b) for a, b in zip(rect, (w, h, w, h))]
    limit = x1 * stride
    prev = bytearray(limit)
    for y in range(y1):
        p = y * line
        mode = buf[p]
        assert 0 <= mode <= 4
        row = bytearray(buf[p + 1 : p + 1 + limit])
        if mode:
            for j in range(limit):
                left = row[j - stride] if j >= stride else 0
                up = prev[j]
                if mode == 1:
                    delta = left
                elif mode == 2:
                    delta = up
                elif mode == 3:
                    delta = (left + up) // 2
                else:
                    diag = prev[j - stride] if j >= stride else 0
                    a = abs(up - diag)
                    b = abs(left - diag)
                    c = abs(left + up - 2 * diag)
                    delta = left if a <= b and a <= c else (up if b <= c else diag)
                row[j] = (row[j] + delta) & 255
        if y >= y0:
            for j in range(x0 * stride, limit, stride):
                yield tuple(row[j : j + 3])
        prev = row


def sample(key, rect, folder=out):
    raw = (folder / (key + ".png")).read_bytes()
    px = list(pixels(raw, rect))
    return dict(
        sha256=hashlib.sha256(raw).hexdigest(),
        rect=rect,
        pixels=len(px),
        median_rgb=[median(v) for v in zip(*px)],
        warm_pct=round(100 * sum(r - b >= 15 for r, g, b in px) / len(px), 3),
        white_pct=round(
            100 * sum(min(p) >= 200 and max(p) - min(p) < 15 for p in px) / len(px), 3
        ),
    )


def validate():
    metal = json.loads((out / "metal.json").read_text())
    records = {}
    for name, p, q, fov in metal["views"]:
        if name.startswith("Guard"):
            # Crop fixed central ~48 m x 12 m on the plane of the west elevation.
            d = math.dist(p, q)
            width = 2 * d * math.tan(math.radians(fov / 2))
            u, v = 24 / width, 10 / width
            x = sample("UE_" + name, (0.5 - u, 0.5 - v, 0.5 + u, 0.5 + v))
            x.update(distance_m=round(d, 2), hfov=fov)
            records[name] = x
    assert set(records) == {"Guard", "GuardFar", "GuardWide", "GuardLOD3"}
    assert metal["last_lod_components"] > 0
    # Actual standalone Shot images use the default pawn lens at both stations.
    # Measure only the central wall so neither sky nor ground enters the sample.
    standalone = {}
    for k, s in [("Guard", 1), ("GuardFar", 0.2)]:
        x = sample(
            "Game_" + k, (0.5 - 0.1 * s, 0.5 - 0.04 * s, 0.5 + 0.1 * s, 0.5 + 0.04 * s)
        )
        x["distance_m"] = records[k]["distance_m"]
        standalone[k] = x
    report = dict(
        standalone=standalone,
        layout=metal["layout"],
        views=records,
        forced_components=metal["last_lod_components"],
        measurement="8-bit PNG. Warm if R-B >= 15, bright neutral if min(RGB) >= 200 and spread < 15. Includes windows and shadows.",
    )
    (out / "color.json").write_text(json.dumps(report, indent=2))
    print(
        "NG17_COLOUR",
        [
            (k, v["median_rgb"], v["warm_pct"], v["white_pct"])
            for k, v in records.items()
        ],
    )
    for k, item in list(records.items()) + list(standalone.items()):
        r, g, b = item["median_rgb"]
        assert r > b + 15 and item["white_pct"] < 3 and item["warm_pct"] > 50, k
    for series in (records, standalone):
        assert (
            min(m["warm_pct"] for m in series.values())
            >= series["Guard"]["warm_pct"] - 16
        )
    return report


if __name__ == "__main__":
    validate()
