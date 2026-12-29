"""Submit changed parent cells, with stale-proxy search over all retired meshes."""

import json, sys
from pathlib import Path

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src.parent / "City"))
import proxies


def sources():
    rows = json.loads(
        (proxies.root / "Docs/Historical/Districts/Legacy.json").read_text()
    )
    return {entry["path"].rsplit("/", 1)[1] for entry in rows.values()}


proxies.sources_before = sources
if __name__ == "__main__":
    proxies.build(sys.argv[1])
