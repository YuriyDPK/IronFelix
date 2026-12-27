"""Survey metres. Gallery occupies a copy of the origin plane only in its own UWorld."""
from math import sin,cos,radians,atan2,degrees,hypot

BASE='/Game/Environment/StreetProps'
DEMO=BASE+'/Demo/L_SP17_Collection'
ANGLE=103.3
def ue(x,y,z):
    # Identical to palace_kit.ue, factored here so UE doesn't import bpy.
    a=radians(13.3)
    x,y=x-200,y-26
    return [round(100*t,4) for t in (-sin(a)*x-cos(a)*y,cos(a)*x-sin(a)*y,z)]
def point(x,y,z=0): return ue(200+x,26+y,z)
def rows():
    rows=[]
    def put(k,x,y,z=0,angle=0,state='Worn'):
        rows.append(dict(id=k,state=state,at=point(x,y,z),yaw=ANGLE+angle,survey_m=[200+x,26+y,z]))
    for x in range(-14,15,4):
        for y in [-10,-6,6,10]: put('Walk',x,y,state='Dirty' if y==-6 else 'Worn')
        for y in [-2,2]: put('Road',x,y,-.12,state='Dirty')
        put('Front',x,-11.55)
        put('Track',x,0,-.12)
    # The rear and side wings close the studio horizon in pedestrian shots.
    for x in range(-14,15,4): put('Front',x,11.98,-.04,angle=180)
    for y in range(-10,11,4):
        for s in (-1,1): put('Front',s*15.98,y,-.12,angle=s*90)
    put('Contact',-1,0,5.50)
    for x in [-12,10]:
        for y in [-5,5]: put('TramMast',x,y)
        put('Span',x,0,5.88)
    for k,x,z in [('Music',-6,3.18),('Bakery',2,3.16),('Pharmacy',10,3.05),
                  ('HouseLight',-4.19,1.67),('Hanging',3.76,2.38),('Nevsky',-14,3.23),
                  ('Number',11.77,1.62),('Sconce',-.19,2.16)]:
        put(k,x,-11.50,z,state='New' if k in ['Music','Nevsky'] else 'Worn')
    for x in [-8.15,8.17]:
        put('Spout',x,-11.49)
        for z in [.85,3.85]: put('Downpipe',x,-11.49,z)
    put('Kiosk',-2.37,-8.58,state='Snow')
    put('NewsStand',-.48,-8.12,angle=-13)
    put('BillColumn',1.72,-7.41)
    put('Garden',-5.18,-8.13,state='Snow')
    put('Gas',-6.78,-7.42)
    put('Candelabra',3.43,-7.78)
    put('ArcLight',13,-7.42)
    put('Playbill',-10.18,-8.88)
    put('Sled',-3.86,-7.52,angle=23,state='Dirty')
    put('Grit',-13.28,-8.48,state='Snow')
    put('Broom',-13.84,-11.33)
    put('Shovel',-13.19,-11.36)
    put('Counter',6.26,-8.99)
    put('Trestle',9.21,-8.87,state='New')
    put('Basket',6.15,-8.91,.928)
    put('Slats',8.87,-8.87,.928)
    put('Pail',9.62,-8.82,.928)
    put('Cask',4.756,-8.23,state='Dirty')
    put('Cask',4.991,-9.053)
    put('Crate',7.86,-7.94,angle=-14)
    put('Chest',11.415,-8.82)
    put('Hamper',6.87,-7.77)
    put('Tub',5.51,-7.86,state='Dirty')
    put('Handcart',12.799,-9.52,angle=7)
    put('Hatch',1.28,-2.83,-.12)
    put('Grate',-7.33,-3.56,-.12)
    put('Wagon',-9.75,2.465,-.12,0,'Dirty')
    put('Brougham',-1.11,2.52,-.12,-4,'New')
    put('Sleigh',6.975,2.67,-.12,0,'Snow')
    for x in [-4.08,1.68]: put('Railing',x+1.2,10.8)
    put('Gate',0,10.8)
    for x in [-1.242,1.242]: put('GuardPost',x,9.96)
    for x in [5.82,8.42,11.02]: put('QuayFence',x,10.8)
    put('Chain',-5.68,10.61)
    put('Backless',-9.84,8.41,angle=180)
    put('Promenade',-3.84,8.43,angle=180,state='Snow')
    put('Gas',-7.31,8.62,state='Snow')
    for j,key in enumerate(['New','Worn','Dirty','Snow']): put('Cask',2.673-j*.951,8.46,state=key)
    for x in [6.82,9.22,11.62]: put('Landing',x,8.87)
    put('Hawser',7.31,8.83,.197)
    put('Bitts',8.87,8.97,.197)
    put('Ring',10.61,8.88,.197)
    return rows

def views():
    # Position and aim in gallery plan metres, horizontal FOV in degrees.
    result={}
    for name,p,q,fov in [
        ('Press',(2.78,-2.61,1.51),(-1.083,-8.38,1.563),70),
        ('Market',(8.348,-4.55,1.63),(7.268,-8.93,1.397),74),
        ('Carriage',(2.56,6.21,1.63),(-.774,2.44,1.17),71),
        ('States',(1.35,5.097,1.63),(1.24,8.49,.674),62),
        ('Top',(0,.001,43.8),(0,0,0),68)]:
        x,y,z=[a-b for a,b in zip(q,p)]
        result[name]=[point(*p),ANGLE+degrees(atan2(y,x)),degrees(atan2(z,hypot(x,y))),fov]
    return result
