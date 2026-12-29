"""Read-only check of the coordinator's HLOD selection, before or after a local refresh."""

import argparse
import hashlib
import json
import re
from pathlib import Path


def scan(project, paths, plan):
    root = (
        project / "Content/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout"
    ).resolve(strict=True)
    by_cell = {record["cell"]: k for k, record in plan["before"].items()}
    report = []
    for path in paths:
        path = path.resolve(strict=True)
        if path.suffix != ".uasset" or not path.is_relative_to(root):
            raise ValueError(
                f"Expected a Petrograd_Blockout external HLOD actor, got {path}"
            )
        data = path.read_bytes()
        if b"HLOD" not in data or b"MainPartition_" not in data:
            raise ValueError(f"Check proxy identity {path.name}")
        cells = [
            c for c in by_cell if ("MainPartition_" + c).encode() + b"\x00" in data
        ]
        stale = [
            k for k in by_cell.values() if ("SM_Nev_" + k + "\x00").encode() in data
        ]
        report.append(
            dict(
                package=path.name,
                cells=cells,
                has_legacy=stale,
                palette=sorted(
                    {
                        m.decode()
                        for m in re.findall(rb"MI_(?:PA|Nev|NG17)_[A-Za-z0-9_]+", data)
                    }
                ),
                sha256=hashlib.sha256(data).hexdigest(),
            )
        )
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", type=Path, required=True)
    ap.add_argument(
        "--baseline", action="store_true", help="verify the original stale proxies"
    )
    ap.add_argument(
        "packages",
        nargs="*",
        type=Path,
        help="replacement HLOD paths if the partition assigned new packages",
    )
    args = ap.parse_args()
    base = Path(__file__).resolve().parents[3]
    plan = json.loads((base / "Saved/NevskyGates/seams.json").read_text())
    paths = args.packages or [
        args.project / v["proxy"]["package"] for v in plan["before"].values()
    ]
    result = scan(args.project, paths, plan)
    print(json.dumps(result, indent=2))
    if args.baseline:
        for key, row in plan["before"].items():
            hit = next(item for item in result if row["cell"] in item["cells"])
            if key not in hit["has_legacy"] or row["proxy"]["sha256"] != hit["sha256"]:
                raise SystemExit(f"Unexpected baseline for {key}")
    else:
        stale = [row["package"] for row in result if row["has_legacy"]]
        if stale:
            raise SystemExit(f"Old facade references in {stale}")
        if len({c for row in result for c in row["cells"]}) != len(plan["before"]):
            raise SystemExit(
                "Incomplete coverage. Verify retired cells in the coordinator's WP descriptor audit."
            )
