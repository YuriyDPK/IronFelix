"""Original procedural masonry, glazed quatrefoils, icon studies and packed relief."""

import json, hashlib, time
import numpy as np
from PIL import Image, ImageDraw
from pathlib import Path
from math import sin, cos, pi
from layout import OUT

start = time.monotonic()
OUT.mkdir(exist_ok=True, parents=True)


def digest(b):
    return hashlib.sha256(b).hexdigest()


dest = OUT / "textures.json"
old = json.loads(dest.read_text()) if dest.is_file() else {}
source = digest(Path(__file__).read_bytes())
if old.get("source") == source and all(
    (OUT / k).exists() and digest((OUT / k).read_bytes()) == v
    for k, v in old["files"].items()
):
    print("SB17 tiles cached", time.monotonic() - start)
    raise SystemExit
rng = np.random.default_rng(1907)
files = {}
# Finishes [tile, colour, metres, roughness, metallic, relief, UV mode].
spec = dict(
    Brick=["Brick", "ffffff", 1.68, 0.78, 0, 0.49, 0],
    Marble=["Grain", "ebe2ce", 1.25, 0.51, 0, 0.13, 0],
    Granite=["Grain", "9b928c", 1, 0.76, 0, 0.47, 0],
    RedStone=["Grain", "833e32", 0.88, 0.42, 0, 0.22, 0],
    Copper=["Grain", "487065", 0.89, 0.51, 0.38, 0.16, 0],
    Iron=["Grain", "333231", 0.56, 0.46, 0.54, 0.11, 0],
    Gilt=["Grain", "ffc755", 1, 0.28, 0.84, 0.055, 0],
    Glass=["Grain", "527290", 1, 0.22, 0.21, 0.03, 1],
    Roof=["Scale", "ffffff", 2.24, 0.4, 0.06, 0.36, 0],
    Frieze=["Trim", "ffffff", 1, 0.37, 0.11, 0.31, 9],
    Smalt=["Panel", "ffffff", 1, 0.48, 0.12, 0.19, 9],
    Oak=["Grain", "5a3421", 1, 0.54, 0, 0.2, 0],
    Flags=["Setts", "ffffff", 3.65, 0.84, 0, 0.39, 0],
)
for k, rgb in zip(
    ["Azure", "Jade", "Ivory", "Amber"], ["128bc7", "559246", "f7edd1", "edb82d"]
):
    spec[k] = ["Grain", rgb, 1, 0.24, 0.14, 0.065, 0]


def grid(n):
    v, u = np.mgrid[:n, :n].astype(np.float32) / n
    return u, v, rng.normal(size=u.shape).astype(np.float32)


def write(tile, c, h, rough):
    def pack(a):
        return np.clip(a, 0, 255).astype("uint8")

    dx, dy = [np.roll(h, 1, k) - np.roll(h, -1, k) for k in (1, 0)]
    normal = np.stack([dx, dy, np.ones_like(h)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    orm = np.stack([0.87 + 0.13 * np.clip(h, 0, 1), 0.70 + rough, h * 0], -1)
    for k, data in [("C", c), ("N", 127.5 + 127.5 * normal), ("ORM", orm * 255)]:
        path = OUT / f"T_SB17_{tile}_{k}.png"
        img = Image.fromarray(pack(data))
        if not path.exists() or Image.open(path).tobytes() != img.tobytes():
            img.save(path, compress_level=3)
        files[path.name] = digest(path.read_bytes())


def masonry(tile, n, x, y, rgb, grout):
    u, v, g = grid(n)
    v = v * y + 0.008 * g
    u = u * x + 0.5 * (v // 1 % 2) + 0.009 * g
    tone = rng.normal(size=(y, x))[v.astype(int) % y, u.astype(int) % x]
    gap = np.minimum((0.5 - abs(u % 1 - 0.5)) * y / x, 0.5 - abs(v % 1 - 0.5))
    a = np.clip((gap - 0.039) * 24, 0, 1)
    tint = (
        np.array(rgb)
        + (tone * 10 + g * 6 + 3 * np.sin(u * 11 + np.sin(v * 18)))[..., None]
    )
    c = grout + (tint - grout) * a[..., None]
    write(tile, c, a * 0.87 + 0.064 * g, 0.036 * g + 0.043 * tone)


masonry("Brick", 1024, 6, 21, (158, 78, 54), 168)
masonry("Setts", 512, 7, 12, (128, 123, 119), 66)
u, v, g = grid(512)
fleck = np.sin(18.85 * u + 12.566 * v + 1.6 * np.cos(18.85 * v) + 0.1 * g)
write(
    "Grain",
    np.repeat((231 + 9 * g + 7 * fleck)[..., None], 3, axis=2),
    0.7 + 0.17 * g + 0.06 * fleck,
    0.069 * g - 0.012 * fleck,
)
row = (v * 12).astype(int)
a = u * 8 + 0.5 * (row % 2)
b = abs(a % 1 - 0.5)
colour = np.array([(25, 101, 132), (31, 119, 109), (52, 102, 157), (198, 149, 58)])
j = (a.astype(int) + row * 2) % 7
c = colour[np.array([0, 2, 1, 2, 0, 3, 2])[j]]
q = np.clip(22 * np.minimum(0.5 - b, 0.5 - abs((v * 12 + 0.46 * b) % 1 - 0.5)), 0, 1)
write(
    "Scale", c * (0.5 + 0.5 * q[..., None]) + g[..., None] * 4, q + 0.026 * g, 0.021 * g
)
d = np.hypot(u - 0.5, v - 0.5)
p = np.arctan2(v - 0.5, u - 0.5)
h = np.cos(8 * p)
c = np.zeros((*u.shape, 3))
for mask, rgb in [
    (d > 0, (99, 41, 33)),
    (np.maximum(abs(u - 0.5), abs(v - 0.5)) < 0.46, (230, 178, 65)),
    (d < 0.44, (46, 116, 130)),
    (d < 0.38, (38, 60, 114)),
    (d < 0.29 + 0.082 * h, (224, 180, 76)),
    (d < 0.221 + 0.079 * h, (235, 218, 180)),
    (d < 0.155, (45, 124, 145)),
    (d < 0.082, (161, 61, 44)),
]:
    c[mask] = rgb
write(
    "Trim",
    c + g[..., None] * 4,
    np.cos(38 * d) * 0.51 + 0.16 * h + 0.024 * g,
    0.032 * g,
)
# Original small-scale iconographic diagrams. No photographic samples or lettering.
blue = "#284764"
wine = "#893d38"
sun = "#e9b34a"
chalk = "#f2e5b7"
ink = "#3d2924"
ochre = "#bf8144"


def panel(k):
    im = Image.new("RGB", (512, 512), blue)
    d = ImageDraw.Draw(im)

    def oval(x, y, r, fill, stretch=1, outline=None, w=2):
        d.ellipse(
            (x - r, y - r * stretch, x + r, y + r * stretch), fill, outline, width=w
        )

    def poly(a, col):
        d.polygon(a, col, ink, width=2)

    def line(a, c, w):
        d.line(a, c, width=w, joint="curve")

    for j in range(22):
        d.arc(
            (10 + j * 5, 12 + j * 4, 506 - j * 5, 1000 - j * 3),
            180,
            360,
            ("#96b2bb", blue, "#344e68")[j % 3],
            4,
        )
    for x in range(10, 512, 24):
        for y in range(30, 510, 37):
            if (x + y) % 3:
                oval(x, y, 2, sun)
    oval(256, 308, 104, sun, 2.38, chalk, 11)
    for j in range(17):
        line([(256, 212), (156 + 12 * j, 425)], ochre, 2)
    poly(
        [
            (0, 438),
            (99, 358),
            (161, 423),
            (333, 399),
            (420, 358),
            (512, 438),
            (512, 512),
            (0, 512),
        ],
        "#627060",
    )

    def head(x, y, r):
        oval(x, y, 1.52 * r, sun, 1, wine, 3)
        oval(x, y, 1.34 * r, None, 1, chalk, 3)
        oval(x, y + 3, r, ink, 1.15)
        oval(x, y, r * 0.68, "#cf9360", 1.26)
        line(
            [
                (x - r * 0.44, y - 2),
                (x - 0.18 * r, y - 3),
                (x, y + 0.32 * r),
                (x + 0.27 * r, y + 0.27 * r),
            ],
            ink,
            max(1, int(r * 0.08)),
        )
        line([(x + r * 0.17, y - 2), (x + r * 0.45, y - 1)], ink, 2)
        line([(x - 0.21 * r, y + 0.56 * r), (x + 0.18 * r, y + 0.52 * r)], wine, 2)

    def figure(x, y, r, col, cloak):
        poly(
            [
                (x - r, y + r * 0.54),
                (x + r, y + r * 0.67),
                (x + r * 1.72, y + r * 6),
                (x - r * 1.72, y + r * 6),
            ],
            col,
        )
        poly(
            [(x - r, y + r * 0.69), (x + r, y + r * 0.92), (x - r * 1.31, y + 4.1 * r)],
            cloak,
        )
        for t in [-0.7, -0.2, 0.22, 0.73]:
            line(
                [(x + t * r * 0.65, y + 3 * r), (x + t * r * 1.33, y + 5.73 * r)],
                ochre,
                3,
            )
        head(x, y, r)

    for side in (-1, 1):
        for j in range(3):
            figure(
                256 + side * (104 + 41 * j),
                292 + 36 * j,
                32 - j * 5,
                [wine, blue, chalk][j],
                [blue, chalk, wine][j],
            )
    if k == 0:
        oval(256, 301, 104, "#47849a", 1.27, chalk, 7)
        figure(256, 206, 42, wine, blue)
        for s in [-1, 1]:
            line([(256 + 36 * s, 270), (256 + 89 * s, 217)], chalk, 19)
    if k in (1, 5):
        figure(256, 167, 43, chalk, "#bc6951" if k == 5 else "#afa579")
        line([(303, 349), (334, 83)], ink, 10)
        line([(295, 141), (363, 153)], ink, 9)
        line([(216, 226), (141, 257 if k == 1 else 366)], chalk, 17)
    if k == 2:
        line([(116, 368), (347, 128)], ink, 42)
        line([(156, 131), (351, 322)], ink, 38)
        figure(223, 274, 37, wine, blue)
    if k == 3:
        line([(256, 73), (256, 493)], ink, 54)
        line([(104, 202), (408, 202)], ink, 48)
        for s in [-1, 1]:
            line([(256, 263), (256 + s * 141, 194)], "#efd4ad", 20)
        line([(256, 241), (260, 350), (248, 448)], "#e4b782", 37)
        poly([(218, 317), (291, 328), (289, 378), (212, 349)], chalk)
        head(244, 223, 31)
    if k == 4:
        line([(256, 90), (256, 368)], ink, 47)
        line([(158, 193), (354, 193)], ink, 37)
        line([(167, 335), (239, 346), (354, 409)], chalk, 48)
        head(171, 321, 30)
    if k == 6:
        oval(256, 348, 176, wine, 1, sun, 9)
        figure(256, 303, 79, blue, wine)
    if k == 7:
        poly([(98, 89), (414, 89), (409, 339), (256, 471), (103, 339)], sun)
        poly([(116, 109), (396, 109), (389, 327), (256, 440), (122, 327)], wine)
        for j in range(8):
            a = pi * j / 4
            line([(256, 254), (256 + 108 * cos(a), 254 + 108 * sin(a))], chalk, 17)
        oval(256, 254, 51, sun, 1, ochre)
    return np.asarray(im)


c = np.vstack([np.hstack([panel(i + 4 * j) for i in range(4)]) for j in range(2)])
v, u = np.indices(c.shape[:2])
x = u + np.rint(3 * np.sin(v * 0.031)).astype(int)
y = v + np.rint(3 * np.sin(u * 0.035)).astype(int)
j = rng.normal(size=(257, 513))[(y // 4) % 257, (x // 4) % 513]
h = np.where((y % 4 == 0) | (x % 4 == 0), 0.46, 0.86) + 0.08 * j
write("Panel", c * (0.89 + 0.14 * h[..., None]) + j[..., None] * 12, h, 0.064 * j)
dest.write_text(json.dumps(dict(files=files, spec=spec, source=source), indent=2))
print("SB17 tiles", len(files), time.monotonic() - start)
