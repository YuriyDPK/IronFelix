"""Interleave visibility schedules in one game. No changes to quality or device profiles."""

from pathlib import Path
import sys, time, json, statistics, math

src = Path(__file__).resolve().parent
sys.path[:0] = [str(src.parent / "City"), str(src.parent / "Ensemble")]
from lease import lease
import benchmark as b

folder = b.root / "Saved/Districts" / sys.argv[1]
from city_views import exterior, stream as common, base as execs

views = list(exterior.values())
sites = {"Portico": 0, "Station": 2, "Nevsky": 4, "Bank": 5}
settings = [
    "r.NumBufferedOcclusionQueries",
    "r.ExpandAllOcclusionTestedBBoxesAmount",
    "r.Visibility.TaskSchedule",
]
variants = {"Base": (2, 60, 1), "Buffered": (3, 120, 1), "Direct": (2, 60, 0)}
if "--batches" in sys.argv:
    # Adjust scheduling granularity only. The set of passes and draw commands
    # stays the same. Put the two busiest locations first to avoid cache bias.
    sites = {"Nevsky": 4, "Bank": 5, "Portico": 0}
    settings = ["r.RHICmdWidth", "r.RHICmd.ParallelTranslate.MaxCommandsPerTranslate",
                "r.RDG.ParallelExecute.PassMin"]
    variants = {"Base": (8, 256, 1), "Batch": (4, 768, 4), "Translate": (8, 1024, 1)}
if "--visibility" in sys.argv:
    from city_views import short_retention
    common = short_retention()
    sites = {"Nevsky": 4, "Bank": 5, "Portico": 0}
    settings = ["r.Visibility.FrustumCull.NumPrimitivesPerTask",
                "r.Visibility.OcclusionCull.MaxQueriesPerTask", "r.Visibility.Relevance.NumPrimitivesPerPacket"]
    variants = {"Base": (0, 0, 0), "Compact": (512, 96, 128), "Wide": (2048, 384, 512)}
cmds = []
blocks = []
frame = 110
for i, (site, index) in enumerate(sites.items()):
    pos = "BugItGo " + views[index]
    cmds += [f"{frame}:{pos}", f"{frame + 207}:{pos}", f"{frame + 211}:Walk"]
    frame += 299
    sequence = list(variants)
    sequence = sequence[i % 3 :] + sequence[: i % 3]
    for key in sequence + sequence[::-1]:
        cmds.extend(
            f"{frame + offset}:{setting} {value}"
            for offset, (setting, value) in enumerate(zip(settings, variants[key]))
        )
        blocks.append((site, key, frame + 23))
        frame += 115
    if site == "Station":
        cmds.extend([f"{frame}:ListTextures", f"{frame + 5}:shot"])
        frame += 20
if "--read" not in sys.argv:
    with lease("Districts/scheduling"):

        def quiet():
            for _ in range(90):
                s = b.load()
                if not s["unreal"] and s["build_cpu"] < 10 and s["blender"] < 5:
                    return
                time.sleep(2)
            raise TimeoutError("busy")

        b.quiet = quiet
        b.capture(
            folder,
            cmds,
            ["Station"] if "Station" in sites else [],
            frame + 20,
            [common, "-ExecCmds=" + execs],
            cold_cache=True,
        )
log = (folder / "game.log").read_text(errors="replace")
b.verify_game(log)
assert "Error: " not in log and all(
    log.count(k + ' = "') >= len(blocks) for k in settings
)
rows = b.read(folder, frame)
report = {
    "switches": dict(
        zip(variants, [dict(zip(settings, row)) for row in variants.values()])
    ),
    "samples": {},
}
for site in list(sites) + ["Overall"]:
    data = report["samples"][site] = {}
    for key in variants:
        sample = [
            r
            for name, v, f in blocks
            if v == key and site in (name, "Overall")
            for r in rows[f : f + 90]
        ]

        def avg(k):
            return statistics.mean(float(t[k]) for t in sample)

        ft = sorted(float(t["FrameTime"]) for t in sample)
        data[key] = dict(
            n=len(ft),
            fps=round(1000 / avg("FrameTime"), 2),
            ms=round(avg("FrameTime"), 3),
            p95=ft[math.ceil(len(ft) * 0.95) - 1],
            p99=ft[math.ceil(len(ft) * 0.99) - 1],
            gpu=round(avg("GPUTime"), 3),
            visibility=round(avg("Exclusive/RenderThread/EventWait/Visibility"), 3),
            late=sum(x > 1000 / 60 for x in ft),
        )
    print(site, [(k, v["fps"], v["p95"], v["visibility"]) for k, v in data.items()])
(folder / "tune.json").write_text(json.dumps(report, indent=2) + "\n")
