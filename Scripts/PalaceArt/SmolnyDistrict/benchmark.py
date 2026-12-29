"""One game per route. Unique run names. No default scalability or shared ini changes."""

import sys, json, os, subprocess
from pathlib import Path

src = Path(__file__).resolve().parent
cache = src.parents[2] / "Saved/SmolnyDistrict"
modes = ("ground", "inside", "views", "rooms", "guard", "vrc")


def run(mode, tag):
    assert mode in modes
    label = mode.capitalize() + tag
    d = cache / label
    if d.exists():
        raise FileExistsError(d)
    subprocess.run(
        [sys.executable, "-B", str(src / "session.py"), mode, label], check=True
    )
    subprocess.run([sys.executable, "-B", str(src / "profile.py"), label], check=True)
    report = json.loads((d / "stats.json").read_text())
    assert not report["overlap"], report["overlap"]
    print("SMI17", mode, report["pooled"], flush=True)


if __name__ == "__main__":
    tag = sys.argv[1]
    assert tag.isalnum()
    for mode in sys.argv[2:] or modes:
        run(mode, tag)
