"""Pack linear masks, DirectX normals and sRGB albedo for the palace library."""

from fetch import CACHE, sources
from PIL import Image
import json, numpy as np

out = CACHE / "Tiles"
out.mkdir(exist_ok=True)


def write(key, kind, x):
    im = Image.fromarray(np.uint8(np.clip(x, 0, 255)))
    im.save(out / f"T_PA_{key}_{kind}.png")


def pack(k, a, n, m):
    for suffix, data in zip(["C", "N", "ORM"], (a, n, m)):
        write(k, suffix, data)


def read(k, t, s):
    return np.array(
        Image.open(CACHE / f"{k}_{t}.jpg")
        .convert("RGB")
        .resize((s, s), Image.Resampling.LANCZOS),
        dtype="f",
    )


for k in sources:
    s = 1024 if k in sources[:6] else 512
    a, n, m = [read(k, t, s) for t in ("Diffuse", "nor_dx", "arm")]
    m[:, :, 2] = 0
    pack(k, a, n, m)
    if k == "granite_tile_03":
        # Continuous aggregate for the monolithic shaft, no slab joints.
        pack(
            "Grain",
            *[
                np.array(
                    Image.fromarray(np.uint8(t[108:364, 108:364])).resize((256, 256))
                )
                for t in (a, n, m)
            ],
        )
rng = np.random.default_rng(1917)


def field(n, s):
    v = rng.normal(size=(n, n))
    a = np.linspace(0, n, s, endpoint=False)
    f = a - a.astype(int)
    i = a.astype(int)
    f = f * f * (3 - 2 * f)
    for _ in range(2):
        v = (v[:, i] * (1 - f) + v[:, (i + 1) % n] * f).T
    return v


def bake(k, h, tone, r):
    dx, dy = [np.roll(h, -1, i) - np.roll(h, 1, i) for i in [1, 0]]
    n = np.stack((-dx, dy, np.ones_like(h)), 2)
    n = n / np.linalg.norm(n, axis=2, keepdims=True)
    pack(
        k,
        np.stack([tone] * 3, 2),
        127.5 + 127.5 * n,
        np.stack((245 + np.clip(h * 12, -80, 10), r, np.zeros_like(h)), 2),
    )


s = 512
y, x = np.indices((s, s)) / s
fine = field(256, s)
cloud = field(8, s) + 0.52 * field(23, s) + 0.21 * field(93, s)
seam = np.exp(-((np.sin(x * 4 * np.pi) / 0.068) ** 2))
bake(
    "Folds",
    seam * 2 + cloud * 0.25 + fine * 0.016,
    176 + cloud * 4 - 15 * seam,
    168 + 12 * cloud,
)
bake(
    "Cast",
    fine * 0.037 + cloud * 0.015,
    185 + cloud * 5 + fine * 4,
    144 + 11 * cloud + 8 * fine,
)
bake(
    "Neva",
    field(14, s) * 1.3 + field(49, s) * 0.37 + field(105, s) * 0.09,
    185 + cloud * 6,
    77 + cloud * 4,
)
# Relief tile for repeated acanthus / rosette frieze.
u = (x - 0.5) * 2
v = (y - 0.5) * 2
a = np.arctan2(v, u)
d = np.hypot(u, v)
h = np.maximum(0, 1 - (d / (0.53 + 0.25 * np.cos(8 * a))) ** 2) ** 2 * 10 + 3 * np.exp(
    -(((d - 0.84) / 0.035) ** 2)
)
bake("Rose", h, 206 + np.minimum(h * 2, 15), 195 + cloud * 3)
means = {
    p.stem[5:-2]: np.asarray(Image.open(p)).mean(axis=(0, 1)).tolist()
    for p in out.glob("*_C.png")
}
(CACHE / "means.json").write_text(json.dumps(means, indent=2))
