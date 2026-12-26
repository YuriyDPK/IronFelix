"""Populate the local CC0 source cache. Requires curl and the Python standard library."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess, hashlib, json

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "Saved/Art"
sources = "cobblestone_02 cobblestone_floor_08 grey_plaster_03 grey_plaster_02 granite_tile_03 dark_wooden_planks park_dirt sparse_grass brick_wall_001 bark_brown_02 marble_01".split()


def get(url, p, digest=None):
    if p.exists() and (not digest or hashlib.md5(p.read_bytes()).hexdigest() == digest):
        return
    assert url.startswith(
        (
            "https://api.polyhaven.com/",
            "https://dl.polyhaven.org/file/ph-assets/Textures/",
        )
    )
    tmp = p.with_suffix(p.suffix + ".tmp")
    subprocess.run(
        [
            "curl",
            "-fsSL",
            "--retry",
            "2",
            "--max-time",
            "35",
            "-A",
            "IronFelix environment art",
            "-o",
            str(tmp),
            url,
        ],
        check=True,
    )
    if digest and hashlib.md5(tmp.read_bytes()).hexdigest() != digest:
        raise ValueError(url)
    tmp.replace(p)


def download(k):
    p = CACHE / (k + ".json")
    get("https://api.polyhaven.com/files/" + k, p)
    d = json.loads(p.read_text())
    for name in ["Diffuse", "nor_dx", "arm" if "arm" in d else "Rough"]:
        t = d[name]["1k"]["jpg"]
        get(t["url"], CACHE / (k + "_" + name + ".jpg"), t["md5"])
    print(k, "ok", flush=True)


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True, parents=True)
    get("https://api.polyhaven.com/assets?t=textures", CACHE / "poly.json")
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(download, sources))
