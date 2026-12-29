"""Paired visibility test on one build. Alternate A/B/B/A and B/A/A/B in one process."""
import json
import statistics
import sys
import time
from pathlib import Path

src=Path(__file__).resolve().parent
sys.path[:0]=[str(src.parent/"City"),str(src.parent/"Ensemble")]
from lease import lease
from scheduling import choices
import benchmark as b

folder=b.root/"Saved/Gates"/sys.argv[1]
common=choices["--nearby"].replace("Editor.AsyncStaticMeshPlayInEditorDistance=100","Editor.AsyncStaticMeshPlayInEditorDistance=60")
stations=json.loads((src/"stations.json").read_text())
stations["Crossing"]="4740 -23720 150 8 106 0"
stations["Victoria"]="5150 -22100 150 -3 109 0"
cmds=[]
blocks=[]
frame=110
for i,site in enumerate(["Nevsky","GuardIn","Crossing","Victoria"]):
    pose=stations[site]
    cmds += [f"{frame}:BugItGo {pose}",f"{frame+129}:BugItGo {pose}",f"{frame+132}:Walk"]
    frame+=300
    for setting in ([1,0,0,1] if i%2 else [0,1,1,0]):
        cmds.extend([f"{frame}:r.Visibility.FrustumCull.UseOctree {setting}",
                     f"{frame+1}:r.Visibility.FrustumCull.UseSphereTestFirst {setting}"])
        blocks.append((site,setting,frame+23))
        frame+=125

def quiet():
    for _ in range(90):
        s=b.load()
        if not s["unreal"] and s["build_cpu"]<20 and s["blender"]<5:
            return
        time.sleep(2)
    raise RuntimeError("Busy before comparison")

if "--read" not in sys.argv:
    with lease("Gates/visibility"):
        b.quiet=quiet
        b.capture(folder,cmds,[],frame+20,[common,"-ExecCmds=r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6"],cold_cache=True)
log=(folder/"game.log").read_text(errors="replace")
b.verify_game(log)
assert 'Error: ' not in log and log.count('r.Visibility.FrustumCull.UseOctree = "')>=16
rows=b.read(folder,frame)
loads=[json.loads(line) for line in (folder/'load.jsonl').read_text().splitlines()]
report={"max_blender":max(x['blender'] for x in loads),"mean_other_cpu":round(statistics.mean(x['other_cpu'] for x in loads),1)}
for site in list(dict.fromkeys(x[0] for x in blocks))+["Overall"]:
    report[site]={}
    for state in [0,1]:
        subset=[r for name,v,f in blocks if v==state and site in (name,"Overall") for r in rows[f:f+100]]
        def avg(k):
            return statistics.mean(float(t[k]) for t in subset)
        ft=sorted(float(t["FrameTime"]) for t in subset)
        report[site]["spatial" if state else "stock"]=dict(n=len(ft),fps=round(1000/avg('FrameTime'),2),ms=round(avg('FrameTime'),2),
            p95=ft[len(ft)*95//100-1],p99=ft[len(ft)*99//100-1],gpu=round(avg('GPUTime'),2),visibility=round(avg('Exclusive/RenderThread/EventWait/Visibility'),2))
    print(site,report[site])
(folder/'visibility.json').write_text(json.dumps(report,indent=2)+'\n')
