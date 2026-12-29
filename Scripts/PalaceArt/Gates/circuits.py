"""Offset two lanes around a surveyed road axis. Positions are CI17 metres, saved in UE cm."""
from math import *
from pathlib import Path
import json
base=Path(__file__).parent
repo=base.resolve().parents[2]
def sample(points,radius):
    # Catmull-Rom with tangential half circle turns. Keep both teams on the right.
    axis=[]
    for i,(p,q) in enumerate(zip(points,points[1:])):
        l=points[i-1] if i>0 else 2*p-q
        r=points[i+2] if i+2<len(points) else 2*q-p
        steps=ceil(abs(q-p))
        for j in range(steps):
            t=j/steps
            axis.append(.5*(2*p+(q-l)*t+(2*l-5*p+4*q-r)*t*t+(3*p-3*q+r-l)*t**3))
    axis.append(points[-1])
    path=[]
    for a in [axis,axis[::-1]]:
        for i,p in enumerate(a):
            v=a[min(i+1,len(a)-1)]-a[max(i-1,0)]
            path.append(p+radius*1j*v/abs(v))
        for j in range(1,24):
            path.append(a[-1]+radius*v/abs(v)*complex(sin(pi*j/24),cos(pi*j/24)))
    return path
def circuit(key,axis,offset,nearest):
    data=json.loads((repo/'Saved/Gates/RoadB'/(key+'.json')).read_text())
    path=sample(axis,offset)
    z=6.1 if key=='Nev' else 0
    start=min(range(len(path)),key=lambda i:abs(nearest-path[i]))
    path=path[start:]+path[:start]
    bad=[]
    for p in path:
        h=data['rows'][round(p.imag-data['y']/100)][round(p.real-data['x']/100)][0]
        if abs(h-z)>1:bad.append([round(p.real,1),round(p.imag,1),h])
    print(key,len(path),round(sum(abs(p-path[i-1]) for i,p in enumerate(path))),path[0],len(bad),bad[:5])
    assert not bad,(key,bad[:10])
    return [[round(p.real*100,1),round(p.imag*100,1),z] for p in path]
nev=[42-230j,43.6-217j,46.8-208j,47-201j,44-189j,41-177j,37.45-160j,33-142j,28-123j,23-104j]
routes=dict(Victoria=circuit('Nev',nev,3.55,49-197j),Delivery=circuit('Nev',nev,3.55,32-150j),
 Dray=circuit('Nev',[63-192j,78-183j,92-178j,108-174j,124-171j],4.7,100-179j),
 Tourer=circuit('Guards',[307-38j,323-22j,339-8j,354+5j,369+17j],6.5,342+21j))
(base/'circuits.json').write_text(json.dumps(routes,separators=(',',':'))+'\n')
