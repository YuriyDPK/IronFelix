"""Report medians/tails, resource contention, and matching run conditions."""

import json
import math
import statistics
import sys

from benchmark import out, read, samples, stride, views


def compare(names):
    reference = None
    for name in names:
        folder = out / name
        info = json.loads((folder / "protocol.json").read_text())
        profile = {k: info[k] for k in ("commands", "frames", "profile", "shots")}
        if reference is not None:
            assert profile == reference
        reference = profile
        summary = json.loads((folder / "summary.json").read_text())
        load = [
            json.loads(line)
            for line in (folder / "load.jsonl").read_text().splitlines()
        ]
        busy = [
            x["elapsed"]
            for x in load
            if x["blender"] >= 8 or x["max_cpu"] >= 65 or x.get("unreal", 1) > 1
        ]
        print(
            name,
            info.get("hashes", {}).get("libUnrealEditor-IronFelix.dylib", "")[:10],
            info["extra"],
            "busy",
            busy,
        )
        rows = read(folder, info["frames"])
        data = {}
        for i, k in enumerate(views):
            group = rows[i * stride + 370 : i * stride + 370 + samples]
            s = summary[k]
            ft = [float(r["FrameTime"]) for r in group]
            values = dict(
                fps=s["fps"],
                p50=round(statistics.median(ft), 2),
                p95=s["p95_ms"],
                p99=round(sorted(ft)[math.ceil(0.99 * len(ft)) - 1], 2),
                worst=max(ft),
            )
            for a in (
                "GameThreadTime",
                "RenderThreadTime",
                "GPUTime",
                "GPU/VolumetricCloud",
                "Exclusive/RenderThread/EventWait/Visibility",
                "peak_MiB",
                "over_budget_pct",
                "over33ms",
            ):
                values[a] = s[a]
            data[k] = values
            print(k, *values.values())
        (folder / "tails.json").write_text(json.dumps(data, indent=2))


if __name__ == "__main__":
    compare(sys.argv[1:])
