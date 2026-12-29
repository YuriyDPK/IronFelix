"""Fixed city stress route on Metal, with separate streams of relocation and settled frames."""
import csv, json, math, sys, time, statistics, re
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here.parent / "City"), str(here.parent / "Ensemble")]
from lease import lease
import benchmark as b
from city_views import exterior, short_retention, active

tag = sys.argv[1]
assert re.fullmatch(r"[a-zA-Z0-9]+", tag)
out = b.root / "Saved/MenuAndTravel" / tag
stride = 780
sites = dict(Nevsky=exterior["Nevsky"], Bank=exterior["Wawelberg"],
             Smolny=exterior["Portico"], Return=exterior["Nevsky"])
cmds = []
for i, pose in enumerate(sites.values()):
    for f, command in [(0,"BugItGo "+pose),(315,"BugItGo "+pose),(320,"Walk"),
                       (725,"getall CharacterMovementComponent MovementMode"),(741,"shot")]:
        cmds.append(f"{i*stride+120+f}:{command}")
count = len(sites)*stride+120
walk_start = count
if "--walk" in sys.argv:
    # Same held-input segment as the Gates traverse, after all fixed camera windows.
    for offset, command in [(0, "BugItGo 4230 -21400 150 1 101 0"), (8, "Walk"),
                            (230, "BugItGo 4230 -21400 150 1 101 0"), (232, "Walk"),
                            (295, "getall CharacterMovementComponent LastUpdateLocation"),
                            (300, "Input.+key W true"), (540, "getall CharacterMovementComponent MovementMode"),
                            (782, "Input.-key W"), (815, "getall CharacterMovementComponent LastUpdateLocation"),
                            (823, "getall CharacterMovementComponent MovementMode")]:
        cmds.append(f"{count + offset}:{command}")
    count += 870

def quiet():
    n = 0
    for _ in range(125):
        s = b.load()
        ready = not s["unreal"] and s["build_cpu"]<10 and s["blender"]<5 and s["other_cpu"]<245 and s["max_cpu"]<80
        n = n+1 if ready else 0
        if n>=3:
            return
        time.sleep(2)
    raise RuntimeError("Other work competing with Metal")

launch=short_retention()
if "--unified" in sys.argv:
    # Per-process only. Let registration use unused package time, and vice versa.
    launch += ",[ConsoleVariables]:s.UseUnifiedTimeBudgetForStreaming=1,[ConsoleVariables]:s.AsyncLoadingTimeLimit=2.5"

if "--read" not in sys.argv:
    with lease("Avenue/" + tag):
        b.quiet = quiet
        b.capture(out, cmds, list(sites), count, [launch, "-ExecCmds="+active], cold_cache=True)
log = (out/"game.log").read_text(errors="replace")
b.verify_game(log)
rows = b.read(out,count)

def stats(window):
    def avg(k):
        return round(statistics.mean(float(r[k] or 0.) for r in window),3)
    ft = sorted(float(t["FrameTime"]) for t in window)
    return dict(n=len(ft), fps=round(1000/statistics.mean(ft),2), ms=avg("FrameTime"),
                p95=ft[math.ceil(len(ft)*.95)-1], p99=ft[math.ceil(len(ft)*.99)-1],
                gt=avg("GameThreadTime"), rt=avg("RenderThreadTime"), gpu=avg("GPUTime"),
                visibility=avg("Exclusive/RenderThread/EventWait/Visibility"), ram=avg("PhysicalUsedMB"),
                loading=sum(any(float(t["LevelStreaming/"+k] or 0)>0 for k in ("NumLevelsLoading","NumLevelsMakingVisible")) for t in window),
                peak=ft[-1], above_budget=sum(t>1000/60 for t in ft), over50=sum(t>50 for t in ft),
                over100=sum(t>100 for t in ft))
loads=[json.loads(line) for line in (out/"load.jsonl").read_text().splitlines()]
result = dict(sites=sites,protocol=json.loads((out/"protocol.json").read_text()),
              walking=log.count("MovementMode = MOVE_Walking"), vsm=log.count("[VSM]"),
              errors=log.count("Error: "), cpu=statistics.median(s["other_cpu"] for s in loads),
              competing=sum(s["unreal"]>1 or s["build_cpu"]>35 or s["blender"]>10 for s in loads),
              mesh_waits=log.count("Waiting on static mesh StaticMesh"),timings={})
waits = re.findall(r"Waiting on static mesh StaticMesh ([^ .]+)", log)
result["repeat_waits"] = len(waits) - len(set(waits))
result["slow_cell_updates"] = log.count("UWorld::AddToWorld: updating components for")
result["held_bytes"] = max([int(x) for x in re.findall("CITY_FACADES kept=[0-9]+ bytes=([0-9]+)",log)] or [0])
for label, start, end in (("transfer",0,420),("view",420,720)):
    total=[]
    street=[]
    data=result['timings'][label]={}
    for i, site in enumerate(sites):
        k=119+stride*i
        assert 'CsvExecCommand : BugItGo' in rows[k]['EVENTS']
        window=rows[k+start:k+end]
        data[site]=stats(window)
        total.extend(window)
        if site!='Smolny':
            street.extend(window)
    data['Avenue']=stats(street)
    data['All']=stats(total)
    print(tag,label,data['All'])
if "--walk" in sys.argv:
    coords = re.findall(r"CharMoveComp[.]LastUpdateLocation = [(]X=([-0-9.]+),Y=([-0-9.]+),Z=([-0-9.]+)[)]",log)
    assert len(coords)==2, coords
    a, c = (tuple(map(float,pt)) for pt in coords)
    result["walk_m"] = round(math.dist(a[:2],c[:2])*.01,2)
    result["walk"] = stats(rows[walk_start+300:walk_start+782])
    print("W",result["walk_m"],result["walk"])
(out/"avenue.json").write_text(json.dumps(result,indent=2)+"\n")
