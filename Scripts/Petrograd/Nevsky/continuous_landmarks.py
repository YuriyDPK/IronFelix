"""Specific facades and public spaces on the eastward extension of the infill layer."""
from math import sin,cos,pi,dist
from collections import defaultdict
from modules import Wall,Batch,PLASTER,SLATE,GLASS,STONE,RIVER,ROAD
from north import portico,winter_tree,fence
from north_plan import point,tiles,divide,drawing_rings
from north_surfaces import bridge,quay,PAVING,EARTH
from palace_forms import solid,rod
from isaac_landmarks import order,dome
from instances import repeat_mesh
from continuous_plan import DECKS,GARDENS,MONUMENT,shore,surveyed,rings,midway
from plan_geometry import inside


def horse(w,x,y,z,scale,turn=0,rear=.0):
    """Sculptural massing. Stockier bases at the bridge, lighter quadriga on the attic."""
    def p(i,j,k):
        return x+scale*(i*cos(turn)-j*sin(turn)),y+scale*(j*cos(turn)+i*sin(turn)),z+scale*k
    def bone(a,b,r):
        rod(w,p(*a),p(*b),scale*r)
    def mass(a,b,c,d,e,f):
        solid(w,*p(a,b,c),scale*(e if turn else d),scale*(d if turn else e),scale*f)
    mass(0,-.32,1.12,.34,.49,.43)
    mass(0,.33,1.16+rear*.44,.34,.58,.47)
    bone((0,.38,1.29+rear*.3),(0,.72,1.95+rear*.46),.28)
    mass(0,.76,1.94+rear*.46,.2,.29,.26)
    bone((0,.79,1.98+rear*.46),(0,1.18,1.76+rear*.46),.146)
    for side in (-1,1):
        bone((.11*side,.7,2.1+rear*.46),(.15*side,.73,2.36+rear*.46),.065)
        h=.27 if side<0 else .03
        knee=(.21*side,.61+h,.67+rear*.62)
        bone((.2*side,.36,1.23+rear*.44),knee,.123)
        bone(knee,(.21*side,.61+h*1.9-rear*.41,h+rear*.87),.078)
        ankle=(.21*side,-.72+.1*side,.54)
        bone((.17*side,-.4,1.23),ankle,.169)
        bone(ankle,(.23*side,-.81+.22*side,0),.089)
    bone((0,-.66,1.36),(0,-1.07,.42),.13)


def statue(w,x,y,z,s):
    w.ring(x,y,z,z+1.24*s,.5*s,.29*s,SLATE)
    w.ring(x,y,z+1.23*s,z+1.84*s,.29*s,.39*s,SLATE)
    solid(w,x,y,z+2.09*s,.21*s,.23*s,.28*s)
    for sign in (-1,1):
        rod(w,(x+.31*s*sign,y,z+s*1.75),(x+.61*s*sign,y+.2*s,z+(1.45+.32*sign)*s),.11*s)


def facade(key,w,i,cfg):
    x=w.length/2
    h=sum(cfg['levels'])
    if key=='FExtBTheatre':
        if i==9:
            portico(w,x,6,4.52,5.25,12.25,3.8,False)
            w.block(x-13,x+13,-.87,4.51,18.42,20.36,PLASTER)
            w.block(x-13.35,x+13.35,-1,4.76,20.27,20.56)
            w.block(x-5.3,x+5.3,-1.4,4.6,20.46,21.14)
            for j in (-3,-1,1,3):horse(w,x+j*1.09,2.46,21.12,1.64,0,.68)
            w.block(x-1.42,x+1.42,-.45,1.48,21.11,22.94,SLATE)
            statue(w,x,.22,22.39,1.6)
            for dx in (-15.3,15.3):
                w.panel(x+dx-1.68,x+dx+1.68,6.12,12.77,.68,GLASS)
                statue(w,x+dx,1.1,6.15,2.37)
            w.block(x-13.4,x+13.4,-55,-28,h-.4,h+5.18,PLASTER)
            w.block(x-13.65,x+13.65,-55.2,-27.8,h+5.1,h+5.52,SLATE)
        elif i in (0,6):portico(w,x,8,3.75,.48,16.75,2.22,True)
    elif key=='FExtBLibrary' and i==11:
        portico(w,x,18,4.64,5.32,10.72,1.88,False)
        for j in range(-4,5):
            statue(w,x+j*4.64,1.03,5.38,1.15)
        w.block(x-7.9,x+7.9,-1.5,2.19,h-.14,h+1.65)
        statue(w,x,1,h+1.63,1.67)
    elif key=='FExtBAnichkov':
        if i==11:
            portico(w,x,6,3.84,4.82,9.56,1.98,True)
            w.ring(x,-5.7,h,h+2.6,5.33,5.14,PLASTER,24)
            dome(w,x,-5.7,h+2.57,5.22,3.75,12)
            w.ring(x,-5.7,h+6.27,h+8.76,.18,.04,SLATE)
        if i==14:portico(w,x,8,3.95,.41,13.87,2.6,True)
    elif key=='FExtBCabinet' and i==1:
        portico(w,x,8,3.87,.52,h-1.63,2.52,False)
    elif (key,i) in [('FExtBWest',0),('FExtBEast',1)]:
        for j in range(6):
            a=pi*(j/5-.5)
            order(w,x+6.6*sin(a),.84+3.22*cos(a),.6,5.99,.41)
        for z,r,dh,mat in [(.02,7.3,.58,STONE),(6.51,7.6,1.22,PLASTER),(7.7,7.86,.24,STONE)]:
            for j in range(16):
                l=7.92*(j-8)/8
                d=1.15+.43*(max(0,r*r-(l+.495)**2))**.5
                w.block(x+l,x+l+.99,-.1,d,z,z+dh,mat,z<1)
        for j in (-1,1):statue(w,x+6.23*j,.72,7.92,.98)
    elif key=='FExtBEliseev' and i==4:
        # Continuous glazed arch with radial tracery and blade-like corner pylons.
        for j in range(-12,13):
            y=j*1.14
            top=9.16+8.38*(1-(j/12.6)**2)**.5
            w.block(x+y-.57,x+y+.57,.45,.82,.39,top,GLASS)
            w.block(x+y-.054,x+y+.054,.82,1,.42,top,SLATE)
            w.block(x+y-.57,x+y+.57,.8,1.15,top-.12,top+.24)
        for z in (4.11,5.32,8.2,9.16):
            w.block(x-14.28,x+14.28,.8,1.13,z,z+.16,SLATE)
        for j in range(13):
            a=pi*j/12
            rod(w,(x,.94,9.2),(x+14*cos(a),.94,9.2+8.31*sin(a)),.067)
        for side in (-1,1):
            t=x+side*15.3
            w.block(t-1.1,t+1.1,-.28,1.45,.12,h+2.31)
            w.block(t-1.24,t+1.24,-3,1.72,h+2.23,h+2.6,SLATE)
            statue(w,t,1.67,6.24,2.08)
        w.block(x-10.4,x+10.4,-1,1.23,h-.36,h+1.05)
    elif key=='FExtBUshakov' and i==6:
        for j in (-1,1):
            y=x+j*16.5
            for z in (4.93,9.62,13.88):
                w.block(y-2.5,y+2.5,0,1.82,z,z+.24)
                w.block(y-2.21,y+2.21,0,1.62,z+.24,z+3.77,GLASS)
                for off in (-2.19,-.74,.74,2.19):
                    w.block(y+off-.12,y+off+.12,1.61,1.83,z+.24,z+3.84)
        w.block(x-8.28,x+8.28,-7,-.3,h,h+3.45,GLASS)
        for j in range(-5,6):
            w.block(x+j*1.6-.08,x+j*1.6+.08,-.32,-.06,h,h+3.56)
        w.block(x-8.51,x+8.51,-7.2,.26,h+3.44,h+3.74,SLATE)
    elif key=='FExtBBeloselsky' and i in (2,4):
        for t in (x*.28,x,x*1.72):
            w.block(t-5.22,t+5.22,-.13,1.38,5.04,5.37)
            for j in (-4.65,-3.66,3.66,4.65):
                order(w,t+j,.77,5.34,9.61,.39)
                statue(w,t+j,.78,1.19,1.64)
            for j in range(-6,7):
                w.block(t+.77*j-.084,t+.77*j+.084,1.11,1.33,5.35,6.27)
            w.block(t-5.08,t+5.08,1.06,1.4,6.23,6.42)
            w.block(t-5.11,t+5.11,-.26,1.49,h-.2,h+.66)
            for j in range(-2,3):w.ring(t+2.12*j,.76,h+.62,h+1.76,.32,.54)
    elif (key,i) in [('FExtBRossiE',12),('FExtBRossiE',13),('FExtBRossiW',15)]:
        count=round(w.length/4.83)
        for j in range(count):
            for dx in (-.58,.58):
                order(w,(j+.5)*w.length/count+dx,.43,5.48,9.73,.34)
    elif key=='FExtBManezh' and i in (15,21):
        portico(w,x,8,4.33,.47,10.13,2.32,True)
    elif key=='FExtCSheremetev' and i==41:
        portico(w,x,6,3.1,.42,9.28,1.46,True)
        w.stairs(x,18.1,4,.098,2.42)
        for t in (x-17.56,x+17.56):
            w.block(t-4.34,t+4.34,-5.68,.64,h-.38,h+1.2)
            w.ring(t,-3.72,h+1.19,h+4.9,4.1,.62,SLATE,8)
    elif key=='FExtCShuvalov' and i==2:
        for t in (x*.47,x*1.53):portico(w,t,4,3.59,.48,9.26,1.87,True)
    elif key=='FExtCPashkov' and i==10:
        portico(w,x,4,4.33,4.61,8.97,1.93,True)
    elif key=='FExtCGolitsyn' and i==8:
        portico(w,x,6,3.11,.42,12.54,1.66,False)


    elif key=='FExtCInstitute' and i==4:
        # Projecting pediment over the arcaded base of the central bay.
        portico(w,x,8,2.52,4.18,9.25,2.48,True)
        for t in range(-3,4):
            w.panel(x+t*2.52-.82,x+t*2.52+.82,.42,3.38,3.12,GLASS)
        w.stairs(x,6.35,5,.091,3.69)
    elif key=='FExtCLopatin' and i in (6,9,11):
        for t in (x*.47,x*1.53):
            w.balcony(t,4.93,3.86,.92)
        w.block(x-4.4,x+4.4,-1.23,.54,h-.19,h+.78,PLASTER)
    elif key=='FExtCStarov' and i in (0,3):
        for j in (-1,1):
            t=x+j*(x-5.8)
            w.balcony(t,4.72,5.02,1.03)
            for dx in (-2.53,2.53):
                w.column(t+dx,4.59,7.99,.26,.26,True)
    elif key=='FExtCStepanov' and i==18:
        w.balcony(x,4.73,7.26,1.04)
        for j in (-1,1):
            w.column(x+j*3.65,4.59,7.35,.27,.25,True)


def crossing(stage, slab):
    ref,a,b,title,_=DECKS[stage]
    ring=[point(*p) for p in surveyed(ref)]
    batch=bridge(ring,slab,'FExt'+stage+'Bridge',(a,b,title))
    if stage=='B':
        for start,end in (a,b):
            w=Wall(batch,ring[start],ring[end])
            for x,sign in ((1.85,1),(w.length-1.85,-1)):
                w.block(x-1.81,x+1.81,-1.03,1.03,-.39,.51,STONE,True)
                w.block(x-1.6,x+1.6,-.91,.91,.5,2.52,PLASTER,True)
                w.block(x-1.76,x+1.76,-1,1,2.51,2.78,STONE)
                horse(w,x,0,2.78,1.58,sign*pi/2,.83)
                statue(w,x-sign*.89,.58,2.78,1.04)
    return batch


def gardens(slab):
    from continuous_plan import PATHS
    from north_plan import strip
    batch=Batch()
    trees=[]
    for ref,paths in PATHS.items():
        contour=surveyed(ref)
        slab(batch,drawing_rings([contour]),-.067,-.012,EARTH,False)
        for j,(line,width) in enumerate(paths):
            slab(batch,drawing_rings([strip(line,width)]),-.055,.003+j*.002,PAVING,False)
        clear=[strip(line,width+4) for line,width in paths]
        for east in range(1333,1530,10):
            for north in range(-577,-380,10):
                p=east,north+(east%20)*.4
                if not inside(p,contour) or dist(p,MONUMENT)<14 or any(inside(p,r) for r in clear):continue
                if any(not inside((east+dx,p[1]+dy),contour) for dx in (-3,3) for dy in (-3,3)):continue
                trees.append((*point(*p),0,(east+north*3)%360,.83+(north%7)*.047))
    e,n=MONUMENT
    w=Wall(batch,point(e,n),point(e+1,n))
    for z,h,r,t,m in [(-.07,.06,13,13,PAVING),(.05,.45,4.6,4.3,STONE),(.44,.8,4,3.8,STONE),
          (.79,1.65,3.55,3.3,SLATE),(1.64,1.92,3.61,3.57,STONE),(1.91,4.68,2.18,1.75,SLATE),
          (4.67,5.13,2.1,2.08,STONE),(5.12,6.03,1.76,1.54,SLATE),(6.02,6.36,1.81,1.71,STONE)]:
        w.ring(0,0,z,h,r,t,m,32)
    w.block(-2.51,2.51,-2.51,2.51,-.08,3.2,STONE,True,False)
    for i in range(9):statue(w,2.64*cos(i*2*pi/9),2.64*sin(i*2*pi/9),1.92,.94)
    statue(w,0,0,6.35,1.78)
    return batch,trees


def landscape(stage,export,slab,xyz,cache):
    from north_surfaces import surfaces
    from north_plan import TILE
    groups=defaultdict(Batch)
    result={}
    land,water,banks=shore(stage)
    pad='FPadExt'+stage
    wet='FStreetExt'+stage+'Water'
    for prefix,polys in [(pad,land),(wet,water)]:
        z=-.035 if prefix==pad else -3.50
        for r in polys:
            for xy,rs in tiles([r]):
                slab(groups[prefix,xy],drawing_rings(rs),z-.45,z,ROAD if prefix==pad else RIVER,prefix==pad)
    for line in banks:
        for xy,a,b in divide(line):
            quay(Wall(groups[pad,xy],point(*a),point(*b)))
    cached=cache.wrap(export)
    for (prefix,(x,y)),batch in sorted(groups.items()):
        key=f'{prefix}{x}_{y}'.replace('-','N')
        result[key]=cached(key,batch,point(x*TILE,y*TILE))
    key='FExt'+stage+'Bridge'
    result[key]=cached(key,crossing(stage,slab),point(*surveyed(DECKS[stage][0])[0]))
    if stage=='B':
        batch,trees=gardens(slab)
        result['FExtBGardens']=cached('FExtBGardens',batch,point(*MONUMENT))
        key='FExtBTrees'
        result[key]=cache.asset(key,trees,lambda:repeat_mesh(export,xyz,key,winter_tree(),trees))
    if stage=='C':
        result.update(surfaces(cached,slab,open_simeon=True))
    return result
