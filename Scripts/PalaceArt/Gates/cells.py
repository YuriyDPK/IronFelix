"""Refresh only cells replacing the three old shells; include new/modified derived HLODs."""

from pathlib import Path
import sys, json

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src.parent / "City"))
import proxies

d = json.loads((proxies.root / "Saved/NevskyGates/NG17.json").read_text())
proxies.sources_before = lambda: {v["path"].rsplit("/", 1)[1] for v in d["replace_by_id"].values()}
if __name__ == "__main__":
    proxies.build(sys.argv[1])
