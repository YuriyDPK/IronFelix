"""Paired city views, identical production cameras before and after deployment."""

from pathlib import Path
import sys, time, json, statistics

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here.parent / "City"), str(here.parent / "Ensemble")]
from lease import lease
import benchmark as b

from city_views import exterior, gate, stream, short_retention, active as execs

views = exterior.copy()
tag = sys.argv[1]
folder = b.root / "Saved/Districts" / tag
if "--short-retention" in sys.argv:
    # Release free pages earlier when other applications are competing for RAM.
    # Do not change residency, streaming distances or any render settings.
    stream = short_retention()
if "--inside" in sys.argv:
    views.update(
        Lobby="107535 451726 268 3 87.28 0",
        Assembly="97670 451440 753 3 -88.459 0",
        Office="117097 448073 1285 -5 -169.925 0",
    )
if "--gate" in sys.argv:
    views.update(Gate=gate)
if "--only" in sys.argv:
    views = {k: views[k] for k in sys.argv[sys.argv.index("--only") + 1].split(",")}
cmds = []
stride = 540
for i, pose in enumerate(views.values()):
    for f, c in [
        (0, "BugItGo " + pose),
        (255, "BugItGo " + pose),
        (259, "Walk"),
        (474, "getall CharacterMovementComponent MovementMode"),
        (496, "shot"),
    ]:
        cmds.append(f"{i * stride + 110 + f}:{c}")
if "--extra" in sys.argv:
    execs += "," + sys.argv[sys.argv.index("--extra") + 1]
if "--read" not in sys.argv:

    def quiet():
        good = 0
        for _ in range(100):
            s = b.load()
            if (not s["unreal"] and s["build_cpu"] < 10 and s["blender"] < 5
                    and s["other_cpu"] < 245 and s["max_cpu"] < 80):
                good += 1
            else:
                good = 0
            if good >= 3:
                return
            time.sleep(2)
        raise TimeoutError("busy")

    with lease("Districts/" + tag):
        b.quiet = quiet
        b.capture(
            folder,
            cmds,
            list(views),
            len(views) * stride + 120,
            [stream, "-ExecCmds=" + execs],
            cold_cache=True,
        )
log = (folder / "game.log").read_text(errors="replace")
b.verify_game(log)
rows = b.read(folder, len(views) * stride + 120)
report = {}
for i, k in enumerate(views):
    r = rows[i * stride + 430 : i * stride + 580]
    frames = sorted(float(x["FrameTime"]) for x in r)
    avg = lambda k: round(statistics.mean(float(t[k]) for t in r), 3)
    report[k] = dict(
        fps=round(1000 / statistics.mean(frames), 2),
        ms=avg("FrameTime"),
        p95=frames[142],
        p99=frames[148],
        gt=avg("GameThreadTime"),
        rt=avg("RenderThreadTime"),
        calls=avg("RHI/DrawCalls"),
        gpu=avg("GPUTime"),
        ram=avg("PhysicalUsedMB"),
        slow=sum(x > 16.667 for x in frames),
        max=frames[-1],
    )
print(
    tag,
    log.count("[VSM]"),
    log.count("Error: "),
    [(k, v["fps"], v["p95"]) for k, v in report.items()],
)
(folder / "stats.json").write_text(json.dumps(report, indent=2))
