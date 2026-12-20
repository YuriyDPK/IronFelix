"""Detailed buildings for the infill generator. Only the local survey frame is used."""
from collections import defaultdict
from math import cos, sin, pi, dist, ceil
from modules import Wall, Batch, PLASTER, STONE, SLATE, GLASS
from continuous_plan import ADDITIONS, rings, gates, roads, midway, arcade, gallery, mouth
from infill import drawn, vault_between, shop, paving
from north import arch, portico
from north_plan import point
from north_surfaces import PAVING, EARTH
from isaac import front
from plan_geometry import edges, inside


def row(w,cfg):
    """Shopfront bays framed by rusticated piers, with a continuous projecting belt."""
    n=max(1,round(w.length/cfg['spacing']))
    step=w.length/n
    levels=cfg['levels']
    h=sum(levels)
    w.block(0,w.length,-.31,0,-.12,h,PLASTER,True,False)
    for i in range(n):
        x=(i+.5)*step
        z=0
        for j,level in enumerate(levels):
            width=min(step*(.77 if not j else .61),3.7 if not j else 2.45)
            bottom=z+(.045 if not j else .82)
            end=z+level
            w.panel(i*step,x-width/2,z,end)
            w.panel(x+width/2,(i+1)*step,z,end)
            w.panel(x-width/2,x+width/2,z,bottom,mat=PLASTER if j else SLATE)
            w.opening(x,width,bottom,end-.56,end,arch=width*(.32 if not j else .19),door=not j,trim=True)
            z=end
        if i:
            w.column(i*step,.06,levels[0]-.2,.22,.21,True)
    w.block(0,w.length,-.05,.26,levels[0]-.17,levels[0]+.02)
    w.cornice(h)


def passage(batch,cfg,roof):
    # Two distinct rows flank a walkable central aisle. Glass is represented by the blockout glass slot.
    a,b,c,d = rings('FExtA18')[0]
    p,q = gallery()
    hall = Wall(batch,point(*p),point(*q))
    h=sum(cfg['levels'])
    for plan in [[a,b,midway(b,c,.4),midway(a,d,.4)],
                 [midway(a,d,.6),midway(b,c,.6),c,d]]:
        r=drawn(plan)
        for u,v in edges(r):
            row(Wall(batch,u,v),cfg)
        roof(batch,[r],h,cfg['rise'],False)
    for side in (-1,1):
        for j in range(8):
            def pos(x,t):
                return (x,side*3.86*t,h+1.9*(1-t*t))
            pts=[pos(0,j/8),pos(hall.length,j/8),pos(hall.length,(j+1)/8),pos(0,(j+1)/8)]
            hall.plane(pts,GLASS)
            hall.plane(pts[::-1],GLASS)
    for i in range(17):
        x=hall.length*i/16
        hall.block(x-.085,x+.085,-3.86,3.86,h-.21,h+.03,SLATE)
        for side in (-1,1):
            for j in range(8):
                t=j/8
                y=side*3.86*t
                hall.block(x-.07,x+.07,min(y,y+side*.49),max(y,y+side*.49),h+1.9*(1-t*t)-.46,h+1.9*(1-t*t)+.06,SLATE)
    hall.block(0,hall.length,-3.78,3.78,-.083,.022,PAVING)


def raised(w,x,width,z,dh,cfg):
    # A setback upper section, carried down to the roof plane.
    w.block(x-width/2,x+width/2,-7.65,-.27,z-.08,z+dh,PLASTER)
    upper=Wall(w.b,w.at(x-width/2,-.265,0)[:2],w.at(x+width/2,-.265,0)[:2])
    for i in range(max(1,round(width/cfg['spacing']))):
        step=width/max(1,round(width/cfg['spacing']))
        center=(i+.5)*step
        for j in range(round(dh/3.6)):
            bot=z+j*3.6+.56
            upper.panel(center-.89,center+.89,bot,bot+2.42,.02,GLASS)
            upper.block(center-.04,center+.04,.02,.1,bot,bot+2.42)
            upper.block(center-1,center+1,.02,.22,bot-.1,bot+.03)
    w.block(x-width/2-.17,x+width/2+.17,-7.82,.14,z+dh-.18,z+dh+.09,SLATE)


def detail(key,w,i,cfg):
    h=sum(cfg['levels'])
    mid=w.length/2
    if key[4]!='A':
        from continuous_landmarks import facade
        facade(key,w,i,cfg)
        return
    if key=='FExtABank' and i==33:
        portico(w,mid,6,2.52,4.35,h-5.7,2.45,True)
    if key=='FExtAPages' and i==7:
        portico(w,w.length-9.4,6,2.9,.45,h-1.42,1.52,True)
        w.stairs(w.length-9.4,18,4,.119,1.48)
    if (key,i) in [('FExtASenate',10),('FExtASynod',17)]:
        portico(w,mid,8,3.66,4.88,10.94,1.86,False)
    if key=='FExtASenate' and 19<=i<=23:
        w.column(mid,4.9,15.77,.6,1.12)
        w.block(-.23,w.length+.23,.02,2.15,4.54,4.92)
        w.block(-.23,w.length+.23,.02,2.15,15.69,16.58)
    if key=='FExtA01a' and i==6:
        for x in (mid*.21,mid*1.79):
            w.block(x-4.1,x+4.1,-.28,.45,h-.27,h+1.55)
            for j in range(9):
                r=4.3*cos(j*pi/18)
                t=h+1.55+4.94*sin(j*pi/18)
                w.block(x-r,x+r,-5-r,-5+r,t,h+1.55+4.94*sin((j+1)*pi/18),SLATE)
            w.ring(x,-5,h+6.46,h+8.66,.25,.04,STONE)
    if key=='FExtA21' and w.length>23:
        raised(w,mid,10,h,3.6,cfg)
    elif key in ('FExtA11','FExtA09','FExtA24','FExtA40','FExtA41','FExtA20') and i==max(
            range(len(rings(key)[0])),key=lambda j:dist(rings(key)[0][j],rings(key)[0][j-1]))-1:
        width=w.length*dict(FExtA11=.33,FExtA09=.65,FExtA24=.48,FExtA40=.7,FExtA41=.8,FExtA20=.2)[key]
        raised(w,mid if key in ('FExtA11','FExtA20') else w.length-width/2,width,h,
               3.6 if key in ('FExtA11','FExtA24','FExtA09') else 7.2,cfg)


def senate_link():
    batch=Batch()
    b,a=arcade()
    w=Wall(batch,point(*a),point(*b))
    mid=w.length/2
    r=mid-.55
    # Intrados is 12 m above the roadway at the crown. No ground or low collision across the street.
    for i in range(24):
        def p(j,offset):
            angle=pi*j/24
            return (mid-r*cos(angle),offset,12-r+r*sin(angle))
        w.plane([p(i,.42),p(i+1,.42),p(i+1,-9),p(i,-9)],STONE)
        for offset in (.42,-9):
            u,v=p(i,offset),p(i+1,offset)
            pts=[u,(u[0],offset,13.3),(v[0],offset,13.3),v]
            w.plane(pts if offset>0 else pts[::-1])
    w.block(-1.6,w.length+1.6,-9,.42,13.3,18.55,PLASTER,True)
    for z in [13.3,17.92,18.58]:
        w.block(-1.85,w.length+1.85,-9.31,.84,z-.25,z+.11)
    for x in (0,w.length):
        w.block(x-1.03,x+1.03,-9.2,.51,-.14,18.36,PLASTER,True)
        for shift in (-.81,.81):
            w.column(x+shift,4.69,16.4,.57,1.05)
    for i in range(5):
        x=mid+(i-2)*2.21
        w.panel(x-.59,x+.59,14.4,17.03,.44,GLASS)
        w.block(x-.86,x+.86,.41,.83,14.22,14.45)
    w.block(mid-3.54,mid+3.54,-6.5,-1.23,18.57,19.5)
    # Balustrade and grouped allegorical silhouettes, split from the reveal.
    for i in range(-13,14):
        x=mid+i*.65
        w.ring(x,-.1,18.64,19.62,.12,.19)
    w.block(-1.6,w.length+1.6,-.36,.18,19.61,19.77,STONE)
    w.block(mid-1.42,mid+1.42,-3.3,-1.2,19.5,21.32,PLASTER)
    for i in (-2,-1,1,2):
        x=mid+i*1.38
        side=i/abs(i)
        z=19.5 if abs(i)==2 else 20.86
        w.ring(x,-2.28,z,z+1.96,.79,.43,STONE)
        w.ring(x,-2.28,z+1.93,z+3.16,.45,.69,STONE)
        w.ring(x,-2.28,z+3.15,z+3.39,.7,.24,STONE)
        w.ring(x,-2.28,z+3.32,z+3.87,.29,.43,STONE)
        w.ring(x,-2.28,z+3.87,z+4.19,.43,.16,STONE)
        w.block(x-.89,x+.93,-2.58,-2.08,z+2.55,z+2.99)
        w.ring(x+.79*side,-2.2,z+2.64,z+3.66,.19,.15,STONE)
    w.ring(mid,-2.5,21.27,24.12,.8,1.1,SLATE)
    w.ring(mid,-2.5,24.1,25.32,1.1,.48,STONE)
    w.ring(mid,-2.5,25.32,26,.48,.05,STONE)
    return batch


def build_lot(key,roof,slab, *, lots=ADDITIONS, rings=rings, gates=gates, detail=detail, party=()):
    batch=Batch()
    cfg=lots[key]
    if key=='FExtA18':
        passage(batch,cfg,roof)
        return batch
    openings=defaultdict(list)
    for a,b in gates(key):
        vault_between(batch,(a,b))
        for p,q in ((a,b),(b,a)):
            j,i,x=mouth(p,q,rings(key))
            openings[j,i].append(x)
    h=sum(cfg['levels'])
    loops=list(map(drawn,rings(key)))
    for j,r in enumerate(loops):
        if j:
            slab(batch,[r[::-1]],-.08,.012,EARTH,False)
        for i,(a,b) in enumerate(edges(r)):
            w=Wall(batch,a,b)
            if not j and i in party and not openings[j,i]:
                front(w,cfg,False,False,'')
                continue
            lo=0
            for x in sorted(openings[j,i]):
                segment(Wall(batch,w.at(lo,0,0)[:2],w.at(x-1.77,0,0)[:2]),cfg,j)
                arch(w,x,cfg['levels'])
                lo=x+1.77
            segment(Wall(batch,w.at(lo,0,0)[:2],b) if lo else w,cfg,j)
            if not j:
                detail(key,w,i,cfg)
    roof(batch,loops,h,cfg['rise'],False)
    if key=='FExtAPages':
        # Leave the centre of the approach open.
        fence=Wall(batch,point(988,-618),point(1072,-547))
        for j in range(19):
            x=fence.length*j/18
            if j==9:
                continue
            fence.block(x-.51,x+.51,-.47,.47,-.15,3.54,STONE,True)
            fence.block(x-.61,x+.61,-.58,.58,3.54,3.83)
            fence.ring(x,0,3.82,4.4,.31,.16)
            if j not in (8,18):
                end=x+fence.length/18
                fence.block(x,end,-.15,.15,0,.4,SLATE)
                fence.block(x,end,-.08,.08,2.7,2.8,SLATE)
                fence.block(x,end,-.14,.14,.05,2.8,SLATE,True,False)
                for k in range(2,22):
                    t=x+(end-x)*k/23
                    fence.block(t,t+.057,-.04,.04,.32,3.02,SLATE)
    return batch


def segment(w,cfg,court):
    if court:
        front(w,dict(cfg,style='plain'),True,w.length>12,'')
        if w.length>11:
            w.block(.2,w.length-.2,0,.75,-.08,.1,STONE)
            w.stairs(w.length/2,2.44,2,.093,.37)
    elif w.length>3 and cfg['style']=='hall':
        row(w,cfg)
    elif w.length>4 and cfg['style']=='store':
        shop(w,cfg)
    else:
        front(w,cfg,True,w.length>17,'')


def generate(stage,export,roof,slab,xyz,cache):
    out={}
    for key in ADDITIONS:
        if key[4] in stage:
            cfg = {k:v for k,v in ADDITIONS[key].items() if k != 'source'}
            out[key]=cache.asset(key,(cfg,rings(key),gates(key)),lambda: export(key,build_lot(key,roof,slab),point(*rings(key)[0][0])))
    if stage=='A':
        out['FExtAArch']=cache.asset('FExtAArch',arcade(),lambda:export('FExtAArch',senate_link(),point(*arcade()[0])))
    else:
        from continuous_landmarks import landscape
        for code in stage:
            out.update(landscape(code,export,slab,xyz,cache))
    for code in stage:
        out.update(paving(cache.wrap(export),roads(code),'FStreetExt'+code))
    return out
