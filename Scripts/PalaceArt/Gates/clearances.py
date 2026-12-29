"""Fast second check of swept corners, pedestrian paths and player start in city centimetres.
Usage: python3 clearances.py Saved/Gates/Life03/lanes.json
The engine traces for static world geometry remain mandatory.
"""
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
import json
import math
import sys

def xy(p):
    return complex(p[0],p[1])

def cell(p):
    return int(p.real // 500), int(p.imag // 500)

def footprint(path,half):
    # Same centre/chord as AStreetTraffic::Place. Sample through the closing turn.
    pts=[xy(p) for p in path]+[xy(path[0])]
    marks=[0.]
    for p,q in zip(pts,pts[1:]):
        marks.append(marks[-1]+abs(p-q))
    def sample(d):
        d%=marks[-1]
        j=bisect_right(marks,d)-1
        return pts[j]+(pts[j+1]-pts[j])*((d-marks[j])/(marks[j+1]-marks[j]))
    for d in range(0,math.ceil(marks[-1]),10):
        chord=sample(d+half)-sample(d-half)
        yield sample(d), (chord/abs(chord)).conjugate()

def check(lanes):
    near=defaultdict(list)
    assert len(lanes)==24
    for name,lane in lanes.items():
        prev=xy(lane['points'][0])
        for raw in lane['points']:
            cur=xy(raw)
            count=max(1,math.ceil(abs(cur-prev)/10))
            for j in range(count):
                p=cur+(prev-cur)*(j/count)
                near[cell(p)].append((name,p,32))
            prev=cur
    spawn=complex(5150,-22100)
    near[cell(spawn)].append(('review',spawn,45))
    routes=json.loads(Path(__file__).with_name('circuits.json').read_text())
    findings={}
    for name,points in routes.items():
        half=253 if name in ('Victoria','Dray') else 190
        minimum=(math.inf,'')
        for p,local in footprint(points,half):
            for (a,b),samples in near.items():
                # Bounding circles for the grid square and the vehicle including player radius.
                if abs(p-complex(a*500+250,b*500+250)) > minimum[0]+355+math.hypot(half,81)+45:
                    continue
                for tag,q,radius in samples:
                    w=(q-p)*local
                    gap=math.hypot(max(0,abs(w.real)-half),max(0,abs(w.imag)-81))-radius
                    minimum=min(minimum,(gap,tag))
        findings[name]=minimum
    print({k:(round(v,1),who) for k,(v,who) in findings.items()})
    assert all(v>15 for v,_ in findings.values()),'Review affected pedestrian path before deployment'

if __name__=='__main__':
    check(json.loads(Path(sys.argv[1]).read_text())['ready'])
