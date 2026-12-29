"""Download two original CC0 game meshes from Mint, pin revisions and reuse verified local data."""

from pathlib import Path
import hashlib, subprocess

root = Path(__file__).resolve().parents[3] / "Saved/Gates/Transit"
root.mkdir(exist_ok=True, parents=True)
for slug, digest in {
    "brown-horse": "4e583bef94d0a9c7b3135c60adb87abd22f8c68356f0592c4252c26111c092c5",
    "draft-horse": "f66e490e18c3c9e36fda8b3848c1a87cbef632ebb9d6a9f4f23dfc13e4a9a4fe",
}.items():
    file = root / (slug + ".glb")
    data = (
        file.read_bytes()
        if file.exists()
        else subprocess.check_output(
            [
                "curl",
                "-fsSL",
                "--max-time",
                "60",
                "https://mint.gg/free-3d-models/download/" + slug + ".glb?direct=1",
            ]
        )
    )
    if data[:4] != b"glTF" or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(
            f"Check upstream version and license on https://mint.gg/free-3d-models/{slug}"
        )
    if not file.exists():
        with file.open("xb") as f:
            f.write(data)
    print(slug, digest[:12])
