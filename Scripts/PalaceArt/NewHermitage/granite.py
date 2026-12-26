"""Original repeatable polished aggregate. 53 cm, DirectX normals, no slab edges."""

from pathlib import Path
import zlib
import struct
import numpy as np


def png(rgb):
    h, w, _ = rgb.shape

    def block(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data))
        )

    scanlines = b"".join(b"\0" + row.tobytes() for row in rgb)
    return (
        b"\x89PNG\r\n\x1a\n"
        + block(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + block(b"IDAT", zlib.compress(scanlines, 6))
        + block(b"IEND", b"")
    )


def write(folder):
    # Periodic spectral fields approximate mixed mineral sizes. All three maps
    # refer to the same grains, without baking a light direction into the colour.
    rng = np.random.default_rng(1848)
    n = 512
    fx = np.fft.rfftfreq(n)[None, :]
    fy = np.fft.fftfreq(n)[:, None]

    def field(scale):
        kernel = np.exp(-(scale**2) * ((fx * 1.12 - 0.12 * fy) ** 2 + (0.93 * fy) ** 2))
        a = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((n, n))) * kernel)
        return a / a.std()

    coarse, spots, crystals, dust = map(field, (53, 13, 5.3, 1.7))
    grain = 0.34 * coarse + 0.75 * spots + 0.95 * crystals + 0.51 * dust
    mica = np.clip((grain - 1.42) * 2, 0, 1)
    feldspar = np.clip((-spots - 0.48 * crystals - 1.22) * 1.8, 0, 1)
    light = 128 + 10.2 * grain + 23 * mica - 19 * feldspar
    height = 0.017 * coarse + 0.096 * spots + 0.068 * crystals + 0.038 * dust
    x = np.roll(height, 1, 1) - np.roll(height, -1, 1)
    y = np.roll(height, 1, 0) - np.roll(height, -1, 0)
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    layers = {
        "C": (light + 4 * feldspar, light, light + 3 * mica),
        "N": (127.5 + 127.5 * x, 127.5 + 127.5 * y, 127.5 + 127.5 * z),
        "ORM": (np.full_like(x, 255), 178 + 7 * spots - 18 * mica, np.zeros_like(x)),
    }
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    for mode, channels in layers.items():
        p = folder / f"T_NH17_Polished_{mode}.png"
        encoded = png(np.clip(np.rint(np.stack(channels, -1)), 0, 255).astype("uint8"))
        if not p.exists() or p.read_bytes() != encoded:
            p.write_bytes(encoded)
