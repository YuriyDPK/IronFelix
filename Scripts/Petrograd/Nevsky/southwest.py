"""One incremental S delivery. Ground, quays and bridge collision are resident."""
import json
from collections import defaultdict
from math import dist, ceil
from modules import Batch, Wall, STONE, SLATE, ROAD, RIVER, PLASTER
from north_plan import strip, drawing_rings, point, TILE
from north_surfaces import EARTH, PAVING, quay
from continuous import build_lot
from taurida import reuse_trees
from taurida_landmarks import append
from palace_forms import rod, solid
from znamenskaya import recipe
import density, density_forms
import southwest_plan as s
import southwest_forms as forms


def lot(key,roof,slab,party):
    b=build_lot(key,roof,slab,lots=s.LOTS,rings=s.rings,gates=s.gates,
                detail=forms.detail,party=party)
    forms.finish(b,key[5:])
    return b


def bridge(name):
    # FPad is recognised by both vehicle and pedestrian teleport ground filters.
    _,a,b,width,form=s.BRIDGES[name]
    batch=Batch()
    w=Wall(batch,point(*a),point(*b))
    L=w.length
    half=width/2
    # The outer ends are buried in the approaches. Keep the deck surface flush.
    w.block(0,L,-half,half,-.6,.035,PAVING,True)
    if form in ('three','timber'):
        for x in (L/3,2*L/3):
            if form=='three':
                w.block(x-.74,x+.74,-half,half,-4.1,-.5,STONE,True)
                for side in (-1,1):
                    w.ring(x,side*half,-4.1,-.52,1.31,.84,STONE,12)
            else:
                for j in range(5):
                    w.ring(x,(j-2)*.42*half,-4.1,-.52,.23,.22,SLATE,10)
    for side in (-1,1):
        d=side*(half-.13)
        margin=3.0
        if width>5:
            w.block(0,L,*sorted((d,d-side*1.25)),.025,.092,PLASTER)
        w.block(margin,L-margin,d-.11,d+.11,0,1.13,STONE,True,False)
        w.block(margin,L-margin,d-.11,d+.11,.06,.22,STONE)
        w.block(margin,L-margin,d-.14,d+.14,1.04,1.14,SLATE)
        n=ceil((L-2*margin)/.45)
        for j in range(n+1):
            x=margin+(L-2*margin)*j/n
            w.block(x-.032,x+.032,d-.036,d+.036,.21,1.07,SLATE)
        if form=='arch':
            for j in range(30):
                w.block(L*j/30,L*(j+1)/30,d-.43,d+.43,-.68-2.95*((j+.5)/15-1)**2,-.54,SLATE)
        if form=='chain':
            def chain(t):
                return (margin+(L-2*margin)*t,d,1.21+2.55*(2*t-1)**2)
            for j in range(24):
                t=j/24
                rod(w,chain(t),chain(t+1/24),.069)
                x,_,z=chain(t)
                rod(w,(x,d,1.06),(x,d,z),.029)
        for x in (margin,L-margin):
            h=3.91 if form=='chain' else 1.48
            w.block(x-.33,x+.33,d-.33,d+.33,-.57,h,STONE,True)
            w.block(x-.4,x+.4,d-.4,d+.4,h-.09,h+.08)
            if form=='three' or name=='Kisses':
                w.ring(x,d,h,h+2.56,.127,.064,SLATE)
                solid(w,x,d,h+2.84,.22,.22,.37,PLASTER)
    return batch


def segments(a,b,bridges=s.BRIDGES):
    # Subtract bridge entrances from the bank in deck coordinates. Splitting
    # just at survey vertices would leave bars protruding across skew roads.
    ranges=[(0.,1.)]
    for _,p,q,width,_ in bridges.values():
        u,v=((j-i)/dist(p,q) for i,j in zip(p,q))
        lo,hi=0.,1.
        for x,y,limit,stop in [(u,v,-.23,dist(p,q)+.23),(-v,u,-width/2-.06,width/2+.06)]:
            k=(a[0]-p[0])*x+(a[1]-p[1])*y
            delta=(b[0]-a[0])*x+(b[1]-a[1])*y
            if abs(delta)<1e-8:
                if not limit<=k<=stop:hi=-1
                continue
            l,r=sorted(((limit-k)/delta,(stop-k)/delta))
            lo,hi=max(lo,l),min(hi,r)
        if lo<hi:
            ranges=[part for l,r in ranges for part in ((l,min(lo,r)),(max(hi,l),r)) if part[0]<part[1]]
    def at(t):
        return tuple(v+(z-v)*t for v,z in zip(a,b))
    for l,r in ranges:
        if (r-l)*dist(a,b)>.035:
            yield at(l),at(r)


def surfaces(slab):
    out=defaultdict(Batch)
    for q,tiles in s.pads().items():
        for tile in tiles:
            slab(out[q],drawing_rings(tile),-.53,-.043,ROAD,True)
    for a,b in s.SOURCE["bank"]:
        for p,q in segments(a,b):
            quay(Wall(out[s.face_cell(p)],point(*p),point(*q)))
    for i,ring in enumerate(s.GREEN):
        holes=[s.POND[0]] if i==0 else []
        slab(out[s.face_cell(ring[0])],drawing_rings([ring]+holes),-.073,-.015,EARTH,False)
    for i,(name,line,width) in enumerate(s.ROUTES):
        bands=[(width,.015+.00019*i,PAVING if name else EARTH)]
        if width>4:
            bands.extend([(width+2.5,-.002+.000074*i,PLASTER),(width+.29,.008+.00004*i,ROAD)])
        for size,z,mat in bands:
            path=strip(line,size)
            for j,(a,b) in enumerate(zip(line,line[1:])):
                vertices=(path[j],path[j+1],path[-j-2],path[-j-1])
                out[s.face_cell(a)].face([(*point(*v),z) for v in vertices],mat)
    return out


def generate(stage,export,roof,slab,xyz,cache):
    assert stage=='S'
    out={}
    base=recipe(lot,append,density_forms.detail,forms.detail)
    special=recipe(forms.finish,forms.theatre,forms.lantern,forms.drum,forms.onion,forms.belfry)
    for key,group in s.clusters().items():
        parties={k:[i for i in range(len(s.rings(k)[0])) if s.blocked(k,i)] for k in group}
        def cluster():
            b=Batch()
            for k in group:
                append(b,lot(k,roof,slab,parties[k]))
            return export(key,b,point(*s.rings(group[0])[0][0]))
        out[key]=cache.asset(key,(base,special if any(k[5:] in s.TITLES or k[5:].startswith("Sennoy") for k in group) else "",
            [(k,s.LOTS[k],s.gates(k),parties[k]) for k in group]),cluster)
    cached=cache.wrap(export)
    for k,(_,a,b,_,_) in s.BRIDGES.items():
        key='FPadExtSBridge'+k
        out[key]=cached(key,bridge(k),point(*a))
    for i,ring in enumerate(s.WATER+[s.POND[0]]):
        key='FStreetExtSWater'+str(i)
        b=Batch()
        pond=i==len(s.WATER)
        z=-.63 if pond else -3.69
        slab(b,drawing_rings(s.POND if pond else [ring]),z-.1,z,RIVER,False)
        out[key]=cached(key,b,point(*ring[0]))
    old=density.surfaces(slab,s.revised())
    for q in s.revised():
        key=s.prev.pad(*q)
        out[key]=cached(key,old[q],point(*[(2*x+1)*TILE for x in q]))
    for q,b in surfaces(slab).items():
        key=s.pad(q)
        out[key]=cached(key,b,point(*[(2*x+1)*TILE for x in q]))
    tree=json.loads((cache.folder.parents[1]/"BC/Build/manifest.json").read_text())["assets"]["FExtBTrees"]
    for k,pts in s.trees().items():
        out[k]=reuse_trees(pts,xyz,tree)
    assert out.keys()==s.expected(),out.keys()^s.expected()
    return out
