"""Major silhouettes. Dimensions above the measured footprints are model estimates."""
from math import cos, sin, pi
from modules import Wall, STONE, SLATE, GLASS, PLASTER
from north import portico
from north_plan import point
from density_forms import detail as dwelling
from liteiny import aligned, belfry
from isaac_landmarks import dome, cross
from taurida_landmarks import drum, onion
from palace_forms import solid, rod


def detail(key,w,i,cfg):
    name=key[5:]
    L=w.length
    h=sum(cfg['levels'])
    if name in ('Saviour','Nicholas','Belfry','Pokrov'):
        if L>4.5:
            n=max(1,round(L/5))
            for j in range(n):
                x=(j+.5)*L/n
                w.arcade_band(x,min(3.4,L/n-.45),.65,h-1,1.3)
                for side in (-1,1):
                    w.column(x+side*(L/n*.41),.54,h-.64,.24,.31)
            w.block(-.15,L+.15,-.06,.53,h-.95,h-.48)
            if L>17:
                w.pediment(L/2,h,L*.65,2.52,.68)
        return
    if name.startswith('Sennoy'):
        if L>20:
            for j in range(7):
                x=j*L/6
                w.block(x-.105,x+.105,.05,.33,.06,h+.42,SLATE)
        else:
            w.pediment(L/2,h,L+.58,2.8,.34)
        w.block(-.21,L+.21,-.3,.51,h,h+.26,SLATE)
        return
    if name=='Guard' and L>12:
        portico(w,L/2,6,2.05,.34,h,1.44,True)
    elif name in ('Yusupov','Fontanka'):
        if name=='Yusupov' and i==12:
            portico(w,L*.74,6,3.54,.56,10.05,1.65,False)
            w.block(L*.74-10,L*.74+10,-.62,.49,h,h+1.08)
        if name=='Fontanka' and i in (0,10,60):
            portico(w,L/2,6,3.49,.41,h-.43,2.36,True)
            w.stairs(L/2,20,5,.11,.44)
        if L>10:
            w.block(0,L,-.18,.37,4.48,4.75)
            w.block(0,L,-.2,.35,9.76,10.05)
    elif name=='Conservatory' and L>31:
        for j in range(1,round(L/4)):
            w.column(j*L/round(L/4),4.6,h-.32,.38,.42)
        w.balcony(L/2,4.55,min(22,L*.6),1.25)
        w.pediment(L/2,h,22,3.18,.76)
    elif name=='Rows' and L>14:
        for j in range(round(L/4.2)):
            w.arcade_band((j+.5)*L/round(L/4.2),3.7,.06,4.56,1.55)
    elif name=='Mariinsky' and L>7:
        w.block(0,L,-.12,.54,4.86,5.25)
        w.block(0,L,-.14,.42,11.67,12.12)
        for j in range(round(L/4.5)):
            w.column((j+.5)*L/round(L/4.5),5.28,h-.43,.31,.15,True)
    elif name=='Synagogue' and L>7:
        for j in range(round(L/5)):
            w.arcade_band((j+.5)*L/round(L/5),4,.87,h-.62,1.93)
    else:
        dwelling(key,w,i,cfg)


def lantern(w,x,y,z,r,h):
    drum(w,x,y,z,r,h,8,False)
    dome(w,x,y,z+h,r*1.12,r*1.31,24)
    z+=h+r*1.22
    w.ring(x,y,z,z+.51*r,r*.23,r*.22,STONE,16)
    onion(w,x,y,z+.48*r,r*.31,.51*r)


def theatre(b):
    # The projecting loggia faces Theatre Square. Separate stage tower and auditorium.
    w=Wall(b,point(-872,-1299),point(-886,-1268))
    w.block(0,34,-8.4,.11,.04,17.19,PLASTER,True)
    w.block(-.75,34.75,-1.7,3.8,5.17,5.59)
    for i in range(8):
        x=1.25+4.5*i
        w.block(x-.54,x+.54,.11,3.56,.02,5.18,STONE,True)
        w.column(x,5.57,14.18,.49,3.0)
        if i<7:
            w.opening(x+2.25,2.77,.16,4.93,5.18,.96,True)
            w.arcade_band(x+2.25,3.58,.22,5.08,1.35)
            w.opening(x+2.25,2.89,6.12,13.55,14.18,1.31)
            w.balcony(x+2.25,5.65,3.61,3.39)
    w.block(-.31,34.31,-.34,3.75,14.12,14.95)
    w.block(-.55,34.55,-.77,3.99,14.89,15.26)
    w.block(.23,33.77,2.17,3.24,15.22,16.75,PLASTER)
    for i in range(19):
        w.ring(1+1.77*i,3.36,16.68,17.52,.21,.18,STONE)
    w.pediment(17,16.72,17.03,2.81,3.74)
    # Ribbed roof over the auditorium.
    w.block(-4,38,-48,-4,16.65,20.44,PLASTER)
    w.block(-4.46,38.46,-48.4,-3.6,20.27,20.91)
    dome(w,17,-26,20.77,20.96,9.4,32)
    w.ring(17,-26,29.89,31.52,3.7,3.33,STONE,20)
    dome(w,17,-26,31.46,3.8,1.6,20)
    stage=aligned(b,-925,-1319,.44)
    stage.block(-19,19,-13,15,16.88,29,PLASTER)
    stage.block(-19.62,19.62,-13.6,15.6,28.8,29.55)
    for s in (-1,1):
        stage.plane([(-19.62,1,33.65),(19.62,1,33.65),(19.62,1+s*14.64,29.54),(-19.62,1+s*14.64,29.54)],SLATE)
        stage.plane([(19*s,-13.64,29.54),(19*s,15.64,29.54),(19*s,1,33.65)])


def finish(b,name):
    if name=='Saviour':
        w=aligned(b,422,-1131,-.03)
        lantern(w,0,0,13.49,8.27,10.24)
        for x in (-9.8,9.8):
            for y in (-10.9,10.9):
                lantern(w,x,y,13.51,3.77,7.53)
        belfry(aligned(b,392.6,-1130.12,-.03),13.58,5.65,13.3)
    elif name=='Nicholas':
        w=aligned(b,-681,-1647.8,.44)
        lantern(w,0,0,15,8.12,11.66)
        for x in (-13,13):
            for y in (-13,13):
                lantern(w,x,y,15,4.78,10)
    elif name=='Belfry':
        w=aligned(b,-778.6,-1689.43,.44)
        drum(w,0,0,7.78,5.7,8.3,8,False)
        belfry(w,16.11,4.87,15.4)
    elif name=='Pokrov':
        w=aligned(b,-1290,-2100,-.14)
        lantern(w,0,0,12,7.21,7.82)
        belfry(aligned(b,-1315,-2096.5,-.14),12.12,4.66,8.1)
    elif name=='Mariinsky':
        theatre(b)
    elif name=='Synagogue':
        w=aligned(b,-1152,-1399,.43)
        drum(w,0,0,11.6,9,8.7,12,False)
        dome(w,0,0,20.25,9.3,11.75,24)
        w.ring(0,0,31.85,35.65,.53,.06,SLATE)
    elif name.startswith('Sennoy'):
        i=int(name[-1])
        x,y,L=[(289,-1140,25),(302,-1114,26),(244,-1174,27),(216,-1194,25)][i]
        w=aligned(b,x,y,.8187)
        w.block(-L*.47,L*.47,-1.51,1.51,6,8.06,GLASS)
        w.block(-L*.49,L*.49,-1.74,1.74,7.98,8.29,SLATE)
