"""Paired city screenshots using the actual third-person camera and Metal."""

import sys, json, statistics, math
from pathlib import Path

src = Path(__file__).resolve().parent
sys.path[:0] = [str(src.parent / "City"), str(src.parent / "Ensemble")]
from lease import lease
from scheduling import choices
import benchmark as b

tag = sys.argv[1]
folder = b.root / "Saved/Gates" / tag
views = {
    "Nevsky": "6040 -25900 150 10 92 0",
    "Avenue": "6730 -27850 150 11 92 0",
    "Bank": "4820 -21850 150 8 108 0",
    "Near": "5580 -19260 150 7 61 0",
    "Guard": "12582 -26283 150 3 55 0",
    "GuardWest": "10600 -23300 150 3 50 0",
    "GuardIn": "23000 -11000 150 5 54 0",
    "GuardNear": "33601 1356 150 7 53 0",
    "GuardOut": "23000 -11000 150 5 54 0",
    "GuardReturn": "12582 -26283 150 3 55 0",
}
if (src / "stations.json").is_file() and tag != "Before01":
    views = json.loads((src / "stations.json").read_text())
if tag.startswith(("After", "Street")):
    if tag.startswith("Street"):
        views = {}
    views.update(
        {
            "Shopfront": "4180 -20950 150 3 114 0",
            "Society": "5940 -18500 150 5 97 0",
            "Patrol": "36640 8460 150 3 66 0",
            "Crossing": "4740 -23720 150 8 106 0",
            "Sailors": "3980 -18600 150 1 -106 0",
            "Vitrine": "4350 -16090 150 3 98 0",
        }
    )
stream = choices["--nearby"]
if "--pipeline" in sys.argv:
    stream = stream.replace(
        "Editor.AsyncStaticMeshPlayInEditorDistance=100",
        "Editor.AsyncStaticMeshPlayInEditorDistance=60",
    )
extra_commands = ""
if "--buffer" in sys.argv:
    extra_commands = (
        ",r.NumBufferedOcclusionQueries 3,r.ExpandAllOcclusionTestedBBoxesAmount 120"
    )
if "--hzb" in sys.argv:
    extra_commands += ",r.HZBOcclusion 1"
if "--spatial" in sys.argv:
    extra_commands += ",r.Visibility.FrustumCull.UseOctree 1,r.Visibility.FrustumCull.UseSphereTestFirst 1"
if "--traffic" in sys.argv:
    views.update(json.loads((src / "traffic.json").read_text()))
cmds = []
stride = 363
for i, pose in enumerate(views.values()):
    for f, cmd in [
        (0, "BugItGo " + pose),
        (130, "BugItGo " + pose),
        (132, "Walk"),
        (325, "shot"),
    ]:
        cmds.append(f"{i * stride + 110 + f}:{cmd}")
total = len(views) * stride + 120
if "--walk" in sys.argv:
    for frame, command in [
        (0, "BugItGo 4230 -21400 150 1 101 0"),
        (8, "Walk"),
        (230, "BugItGo 4230 -21400 150 1 101 0"),
        (232, "Walk"),
        (295, "getall CharacterMovementComponent LastUpdateLocation"),
        (300, "Input.+key W true"),
        (540, "getall CharacterMovementComponent MovementMode"),
        (782, "Input.-key W"),
        (815, "getall CharacterMovementComponent LastUpdateLocation"),
        (823, "getall CharacterMovementComponent MovementMode"),
    ]:
        cmds.append(f"{total + frame}:{command}")
    total += 870
if "--check-items" in sys.argv:
    # Run input and HUD verification after all performance windows.
    views.update(dict.fromkeys(["Wheel","Aim","Action","Long"]))
    for frame, action in [
        (2, "BugItGo 4050 -19690 150 -12 32 0"), (4, "Walk"),
        (122, "BugItGo 4050 -19690 150 -12 32 0"), (124, "Walk"),
        (175,"Input.+key Tab true"),(215,"shot showui"),(228,"Input.-key Tab"),
        (234,"Input.+key Two true"),(235,"Input.-key Two"),
        (240,"Input.+key RightMouseButton true"),(285,"shot showui"),
        (303,"Input.+key LeftMouseButton true"),(304,"Input.-key LeftMouseButton"),
        (312,"Input.-key RightMouseButton"),(324,"Input.+key R true"),(325,"Input.-key R"),
        (360,"shot showui"),(545,"Input.+key Three true"),(546,"Input.-key Three"),
        (559,"Input.+key RightMouseButton true"),(639,"shot showui"),
        (653,"Input.+key LeftMouseButton true"),(654,"Input.-key LeftMouseButton"),
        (658,"Input.-key RightMouseButton"),(678,"Input.+key R true"),(679,"Input.-key R"),
        (687,"Input.+key One true"),(688,"Input.-key One"),
        (710,"Input.+key Three true"),(711,"Input.-key Three"),
        (722,"Input.+key One true"),(723,"Input.-key One")
    ]:
        cmds.append(f"{total + frame}:{action}")
    total += 765
if "--arms" in sys.argv:
    views = dict.fromkeys(["Travel","Wheel","Aim","Action","Long","Return"])
    cmds=[]
    def key(frame,name,hold=4):
        cmds.extend([f"{frame}:Input.+key {name} true", f"{frame+hold}:Input.-key {name}"])
    cmds += ["120:BugItGo 4050 -19690 150 1 4 0","240:BugItGo 4050 -19690 150 1 4 0",
             "242:Walk","319:shot","428:shot showui","555:shot showui","648:shot showui",
             "915:shot showui","1130:shot"]
    key(380,"Tab",70)
    key(465,"Two")
    key(475,"RightMouseButton",129)
    key(572,"LeftMouseButton")
    key(612,"R")
    key(812,"Three")
    key(825,"RightMouseButton",138)
    key(932,"LeftMouseButton")
    key(981,"One")
    key(1001,"V")
    key(1060,"V")
    cmds.sort(key=lambda t:int(t.split(":")[0]))
    total=1200
if "--read" not in sys.argv:
    with lease("Gates/compare"):

        def quiet():
            import time
            clear = 0
            for _ in range(120):
                s = b.load()
                clear = clear + 1 if s["unreal"] == 0 and s["build_cpu"] < 20 and s["blender"] < 5 else 0
                if clear >= 2:
                    return
                time.sleep(2)
            raise TimeoutError("Busy Mac before capture")

        b.quiet = quiet
        b.capture(
            folder,
            cmds,
            list(views),
            total,
            [
                stream,
                # Editor -game loads uncooked packages. Its loader doesn't read the
                # cooked build's s.AsyncLoadingThreadEnabled at initialization.
                *(["-AsyncLoadingThread"] if "--loader" in sys.argv else []),
                *(["-StreetAudit"] if "--audit" in sys.argv else []),
                "-ExecCmds=r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6"
                + extra_commands,
            ],
            cold_cache=True,
        )
log = (folder / "game.log").read_text(errors="replace")
b.verify_game(log)
if "--arms" in sys.argv:
    print(*[s.split("ArmsAudit")[-1] for s in log.splitlines() if "ArmsAudit " in s],sep="\n")
    sys.exit(0)
if "--check-items" in sys.argv:
    for label in ("Wheel","Aim","Action","Long"):
        views.pop(label)
    import re
    events=[s.split("ArmsAudit ")[1] for s in log.splitlines() if "ArmsAudit " in s]
    print(events)
    assert "wheel open" in events and "reloaded=7 reserve=27" in events
    assert "slot=2 loaded=4 reserve=20" in events and not any("reloaded=5" in e for e in events)
    assert sum(e.startswith("shot=") for e in events)==2
rows = b.read(folder, len(views) * stride + 120)
report = {}
for i, k in enumerate(views):
    r = rows[i * stride + 325 : i * stride + 425]
    frames = sorted(float(x["FrameTime"]) for x in r)
    avg = lambda k: round(statistics.mean(float(t[k]) for t in r), 3)
    report[k] = dict(
        fps=round(1000 / statistics.mean(frames), 2),
        ms=avg("FrameTime"),
        p95=frames[94],
        p99=frames[98],
        gt=avg("GameThreadTime"),
        rt=avg("RenderThreadTime"),
        calls=avg("RHI/DrawCalls"),
        gpu=avg("GPUTime"),
        ram=avg("PhysicalUsedMB"),
    )
(folder / "stats.json").write_text(json.dumps(report, indent=2))
print(
    tag,
    "VSM",
    log.count("[VSM]"),
    "errors",
    log.count("Error: "),
    [(k, v["fps"]) for k, v in report.items()],
)
