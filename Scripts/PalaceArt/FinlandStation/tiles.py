"""Procedural winter finishes, relief, edges and packed channels."""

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
source = digest(
    Path(__file__).read_bytes() + Path(__file__).with_name("stone.py").read_bytes()
)
if old.get("source") == source and all(
    (OUT / k).exists() and digest((OUT / k).read_bytes()) == v
    for k, v in old["files"].items()
):
    print("FS17 tiles cached", time.monotonic() - start)
    raise SystemExit
rng = np.random.default_rng(1917)
files = {}
# Finishes [tile, colour, metres, roughness, metallic, relief, UV mode].
spec = dict(
    Painted=["Grain", "22483c", 0.67, 0.43, 0.27, 0.11, 0],
    Wine=["Grain", "872f27", 0.65, 0.43, 0.34, 0.15, 0],
    Carriage=["Wood", "a36739", 1.33, 0.5, 0, 0.2, 0],
    Velvet=["Grain", "274655", 0.85, 0.85, 0, 0.21, 0],
    Steel=["Grain", "a6a69c", 0.6, 0.33, 0.79, 0.05, 0],
    China=["Grain", "ffe4ae", 0.65, 0.32, 0.01, 0.03, 0],
    Signs=["Letters", "ffffff", 1, 0.53, 0.13, 0.06, 9],
    Tiled=["Minton", "fff7e2", 1.28, 0.6, 0, 0.2, 0],
    Ballast=["Grain", "75665b", 0.44, 0.95, 0, 0.91, 0],
    Lime=["Grain", "e4cba3", 2.45, 0.82, 0, 0.24, 0],
    Sand=["Grain", "c8a47a", 2.8, 0.83, 0, 0.29, 0],
    Ivory=["Grain", "f6efdb", 1.3, 0.65, 0, 0.15, 0],
    Limestone=["Grain", "cebfab", 1.8, 0.72, 0, 0.25, 0],
    Granite=["Grain", "90857d", 1.5, 0.75, 0, 0.4, 0],
    Zinc=["Sheet", "82928e", 2.1, 0.48, 0.32, 0.5, 0],
    Verdigris=["Sheet", "647e75", 1.4, 0.39, 0.45, 0.21, 0],
    Iron=["Grain", "2d302c", 0.7, 0.45, 0.63, 0.1, 0],
    Gilt=["Grain", "d7a654", 0.77, 0.33, 0.79, 0.08, 0],
    Glass=["Grain", "385063", 0.98, 0.25, 0.16, 0.03, 1],
    Oak=["Wood", "603d2c", 1.45, 0.55, 0, 0.22, 0],
    Bark=["Wood", "574d43", 1.22, 0.91, 0, 0.87, 0],
    Acanthus=["Relief", "fff2d6", 1, 0.71, 0, 0.74, 9],
    Snow=["Grain", "ecf1f5", 3.9, 0.94, 0, 0.28, 0],
    Frost=["Grain", "c2c1b6", 3.16, 0.85, 0, 0.61, 0],
    Flags=["Setts", "ffffff", 2.12, 0.84, 0, 0.39, 0],
)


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
        path = OUT / f"T_FS17_{tile}_{k}.png"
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


masonry("Setts", 512, 7, 12, (128, 123, 119), 66)
u, v, g = grid(512)
fleck = np.sin(18.85 * u + 12.566 * v + 1.6 * np.cos(18.85 * v) + 0.1 * g)
write(
    "Grain",
    np.repeat((231 + 9 * g + 7 * fleck)[..., None], 3, axis=2),
    0.7 + 0.17 * g + 0.06 * fleck,
    0.069 * g - 0.012 * fleck,
)

# Folded roof seams and cross joints
edge = np.exp(-((np.sin(4 * pi * u) / 0.08) ** 2))
seam = np.maximum(edge, 0.56 * np.exp(-((np.sin(2 * pi * v) / 0.045) ** 2)))


def grey(z):
    return np.repeat(z[..., None], 3, axis=2)


write(
    "Sheet",
    grey(216 + g * 4 - seam * 34 + 6 * np.cos(8 * pi * u)),
    0.61 + seam * 0.85 + 0.02 * g,
    0.026 * g,
)
wood = np.sin(154 * u + np.sin(12.566 * v + u * 31) * 2 + np.sin(188 * u) * 0.5)
write("Wood", grey(208 + wood * 18 + g * 14), 0.5 + 0.17 * wood + 0.078 * g, 0.06 * g)
# One repeat of a palmette between raised astragals
x = u - 0.5
profile = np.zeros_like(u)
for j in range(-4, 5):
    a = 0.296 * j
    s, t = x * np.cos(a) - (v - 0.144) * np.sin(a), x * np.sin(a) + (
        v - 0.144
    ) * np.cos(a)
    leaf = np.maximum(
        0, 1 - (s / 0.048) ** 2 - ((t - 0.36) / (0.314 - abs(j) * 0.022)) ** 2
    )
    profile = np.maximum(profile, leaf**0.52)
for y in (0.057, 0.94):
    profile += np.exp(-(((v - y) / 0.022) ** 2))
profile = np.maximum(
    profile, np.clip(1 - ((x / 0.088) ** 2 + ((v - 0.149) / 0.097) ** 2), 0, 1) ** 0.5
)
write("Relief", grey(197 + profile * 46 + g * 3), profile * 5 + 0.05 * g, 0.03 * g)
from PIL import ImageFont
from stone import titles

canvas = Image.new("RGB", (1024, 2048), "#143632")
pen = ImageDraw.Draw(canvas)
for i, title in enumerate(titles):
    font = ImageFont.truetype(
        "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf", 81
    )
    pen.rounded_rectangle(
        (7, i * 128 + 7, 1017, i * 128 + 120), 16, outline="#deac5e", width=4
    )
    pen.text((512, i * 128 + 66), title, font=font, fill="#ffe9ad", anchor="mm")
a = np.asarray(canvas)
write("Letters", a, a[:, :, 0].astype(float) / 230, np.zeros((2048, 1024)))
x, y = (u + v) * 3, (u - v) * 3
line = np.minimum(0.5 - abs(x % 1 - 0.5), 0.5 - abs(y % 1 - 0.5))
pixel = np.clip(55 * line, 0, 1)
cc = np.where(((x // 1 + y // 1) % 2 == 1)[:, :, None], [110, 80, 61], [214, 192, 159])
write(
    "Minton",
    cc * (0.65 + 0.35 * pixel[:, :, None]) + g[:, :, None] * 5,
    pixel * 0.38 + 0.04 * g,
    0.02 * g,
)
dest.write_text(json.dumps(dict(files=files, spec=spec, source=source), indent=2))
print("FS17 tiles", len(files), time.monotonic() - start)
