"""Refresh only proxies referencing a replaced source or its previous LODs."""

from pathlib import Path
import sys, json

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src.parent / "City"))
import proxies


def sources():
    if len(sys.argv) > 2:
        group = "CityUnion" if "--union" in sys.argv else "Trio"
        source = src.parents[2] / "Saved" / group / sys.argv[2] / "variants.json"
        return {p.rsplit("/", 1)[1] for p in json.loads(source.read_text())}
    layout = json.loads((src.parents[2] / "Docs/Historical/Trio/Site.json").read_text())
    return {item["mesh"].rsplit("/", 1)[1] for item in layout["legacy"].values()}


if __name__ == "__main__":
    proxies.sources_before = sources
    proxies.build(sys.argv[1])
