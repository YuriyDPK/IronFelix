"""Use the city builder only for modified HLOD sources (not all city proxies)."""

import json, sys
from pathlib import Path

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src.parent / "City"))
import proxies


def prior_meshes():
    site = json.loads(
        (src.parents[2] / "Docs/Historical/Union/Deployment.json").read_text()
    )
    before = site["legacy"]
    labels = set(site["replaced"]) | {"NEV_FExtBGardens"}
    return {before[k]["mesh"].split("/")[-1] for k in labels}


if __name__ == "__main__":
    proxies.sources_before = prior_meshes
    proxies.build(sys.argv[1])
