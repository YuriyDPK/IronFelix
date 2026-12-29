"""Archive comparison of development runs before final capture replaces the R2 study.

This historical appendix is optional. Do not regenerate from unrelated builds.
"""

from pf_common import *
import re


def archive():
    target = DOC / "Iterations.json"
    runs = {}
    for key in ("Views1", "Views2", "Views3", "Walk2", "WalkAdmin2", "WalkAdmin3", "Loads2"):
        root = OUT / key
        log = root / "ue.log"
        text = log.read_text(errors="replace")
        assert "CSV finalize time" in text
        entries = re.findall(
            r"UWorld::AddToWorld: updating components for .*L_PF17_(\w+)_1917(?:_R\d+)? took \(less than\) ([.0-9]+) ms",
            text,
        )
        regs = {}
        for layer, millis in entries:
            regs[layer] = max(regs.get(layer, 0), float(millis))
        mem = read(root / "memory.json")["elapsed_ue_count_rss_kb"]
        rec = dict(
            csv=sha(root / "results.csv"),
            log=sha(log),
            peak_rss_mib=round(max(v[2] for v in mem) / 1024, 2),
            seconds=mem[-1][0],
            concurrent_ue=max(v[1] for v in mem),
            add_to_world_reported_max_ms=regs,
        )
        if key.startswith("Views"):
            rec.update(read(root / "perf.json"))
            assert rec["size"] == "1600 x 900"
        if key == "Loads2":
            original = read(DOC / "Loads.json")
            assert original["csv"] == rec["csv"] and original["level"].endswith("_R2")
            for name, zone in original["zones"].items():
                rec[name] = {
                    k: dict(median_ms=zone[k]["FrameTime"][1], peak_stream_ms=zone[k]["stream_frame_peak_ms"])
                    for k in ("Before", "Out", "Back")
                }
        runs[key] = rec
    assert not target.exists() or read(target) == runs
    write(target, runs)


if __name__ == "__main__":
    archive()
