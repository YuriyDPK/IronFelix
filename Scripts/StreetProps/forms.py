"""Metres in Blender, X along frontage, -Y towards viewer. Logical collision in same space."""
from math import sin, cos, pi, tau, dist, hypot, atan2
import random

IRON,BRASS,OAK,PINE,COACH,CREAM,GREEN,GLASS,ZINC,STONE,RED,SETTS=range(12)
PRESS,MUSIC,BREAD,NEV,NOTES,PHARM,NEWS,SAD,PRAVDA,POSTER,N54,N10,BOOK,TEA=range(12,26)
S=(-1,1)
models={}

def begin(name,title,kind,ref,join=(),policy='solid'):
    global m,rng
    assert name not in models
    rng=random.Random(name)
    m=models[name]=dict(id=name,title=title,group=kind,source=ref,join=join,
                         policy=policy,v=[],f=[],uv=[],smooth=[],ucx=[])
def verts(v):
    start=len(m['v'])
    m['v'].extend(v)
    return list(range(start,len(m['v'])))
def face(idx,t,uv=None,smooth=False):
    if uv is None:
        p=[m['v'][j] for j in idx]
        w,h=dist(p[0],p[1]),dist(p[0],p[-1])
        a,b=(min(.92,max(.055,l/.95)) for l in (w,h))
        x,y=rng.uniform(0,1-a),rng.uniform(0,1-b)
        uv=[(x,y),(x+a,y),(x+a,y+b),(x,y+b)]
        if h>w: uv=[(v,u) for u,v in uv]
    if t<12: x,y,w,h=(t%4)*512,(t//4)*512,512,512
    elif t<20: x,y,w,h=(t-12)//4*512,1536+(t%4)*128,512,128
    elif t<22: x,y,w,h=1024+(t-20)*256,1536,256,512
    else: x,y,w,h=1536+(t%2)*256,1536+(t-22)//2*256,256,256
    pad=7 if t>=12 else 10
    m['f'].append(idx)
    m['uv'].append([((x+pad+a*(w-2*pad))/2048,1-(y+h-pad-b*(h-2*pad))/2048) for a,b in uv])
    m['smooth'].append(smooth)
def hull(x,y,z,w,d,h,n=4):
    m['ucx'].append([x,y,z,w,d,h,n])
def box(x,y,z,w,d,h,t=IRON,angle=0,bevel=0,front=None):
    """Prism. For long boards bevel the four longitudinal edges."""
    a,b,c=w/2,d/2,h/2
    r=min(bevel,b*.8,c*.8)
    cross=[(-b,-c),(b,-c),(b,c),(-b,c)] if not r else [
        (-b+r,-c),(b-r,-c),(b,-c+r),(b,c-r),(b-r,c),(-b+r,c),(-b,c-r),(-b,-c+r)]
    l,u=[verts([(x+i*cos(angle)-j*sin(angle),y+i*sin(angle)+j*cos(angle),z+k) for j,k in cross]) for i in (-a,a)]
    end=[(.5+j/d,.5+k/h) for j,k in cross]
    face(l[::-1],t,end[::-1])
    face(u,t,end)
    for i in range(len(cross)):
        j=(i+1)%len(cross)
        if front is not None and j==0:
            face([l[i],l[j],u[j],u[i]],front,[(0,1),(0,0),(1,0),(1,1)])
        else: face([l[i],l[j],u[j],u[i]],t)
def rod(p,q,r,t=IRON,n=8,r2=None,caps=True):
    dx,dy,dz=[(j-i)/dist(p,q) for i,j in zip(p,q)]
    a=atan2(dy,dx)
    sa,ca=sin(a),cos(a)
    circle=[(cos(tau*i/n),sin(tau*i/n)) for i in range(n)]
    def ring(o,s):
        return verts([(o[0]-s*(c*sa+v*dz*ca),o[1]+s*(c*ca-v*dz*sa),o[2]+s*v*hypot(dx,dy)) for c,v in circle])
    lo,hi=ring(p,r),ring(q,r2 or r)
    for i in range(n):
        j=(i+1)%n
        face([lo[i],lo[j],hi[j],hi[i]],t,smooth=n>=8)
    if caps:
        uv=[(.5+.48*c,.5+.48*s) for c,s in circle]
        face(lo[::-1],t,uv[::-1])
        face(hi,t,uv)
def spin(x,y,profile,t=IRON,n=16,closed=True,phase=0,ratio=1):
    a=[phase+tau*j/n for j in range(n)]
    rings=[verts([(x+r*cos(k),y+r*sin(k)*ratio,z) for k in a]) for z,r in profile]
    for lo,hi in zip(rings,rings[1:]):
        for i in range(n):
            j=(i+1)%n
            face([lo[i],lo[j],hi[j],hi[i]],t,smooth=n>=12 and t not in (PINE,OAK))
    if closed:
        uv=[(.5+.48*cos(k),.5+.48*sin(k)) for k in a]
        face(rings[0][::-1],t,uv[::-1])
        face(rings[-1],t,uv)
def post(x,y,z,h,r,t=IRON,n=12,r2=None):
    spin(x,y,[(z,r),(z+h,r2 or r)],t,n)
def pipe(points,r,t=IRON,n=6):
    # Transport a normal along the centreline. Weld adjacent rings at bends.
    def unit(v):
        d=hypot(*v)
        return tuple(x/d for x in v)
    def cross(a,b):
        return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    loop=dist(points[0],points[-1])<1e-6
    tangent=[unit([b-a for a,b in zip(p,q)]) for p,q in zip(points,points[1:])]
    axis=min(range(3),key=lambda j:max(abs(v[j]) for v in tangent))
    normal=tuple(float(i==axis) for i in range(3))
    rings=[]
    for i,p in enumerate(points[:-1] if loop else points):
        prev=tangent[i-1] if i or loop else tangent[0]
        along=unit([x+y for x,y in zip(prev,tangent[min(i,len(tangent)-1)])])
        side=unit(cross(along,normal))
        normal=cross(side,along)
        rings.append(verts([tuple(o+r*(u*cos(tau*j/n)+v*sin(tau*j/n)) for o,u,v in zip(p,normal,side)) for j in range(n)]))
    for lo,hi in zip(rings,rings[1:]+([rings[0]] if loop else [])):
        for j in range(n):
            k=(j+1)%n
            face([lo[j],lo[k],hi[k],hi[j]],t,smooth=True)
    if not loop:
        uv=[(.5+.48*cos(tau*j/n),.5+.48*sin(tau*j/n)) for j in range(n)]
        face(rings[0][::-1],t,uv[::-1])
        face(rings[-1],t,uv)
def arc(x,y,z,r,s,t=IRON,plane='xz',a=0,length=tau,count=20,ratio=1):
    pts=[]
    for j in range(count+1):
        angle=a+j*length/count
        u,v=r*cos(angle),r*sin(angle)*ratio
        pts.append((x+(u if plane!='yz' else 0),y+(v if plane=='xy' else u if plane=='yz' else 0),z+(v if plane!='xy' else 0)))
    pipe(pts,s,t)
def stud(x,y,z,r,t=BRASS):
    spin(x,y,[(z+r*sin(i*pi/6),r*max(.12,cos(i*pi/6))) for i in range(-3,4)],t,10)
def board(x,y,z,w,h,sign,t=COACH,d=.055):
    box(x,y,z,w,d,h,t,front=sign)
    for k in S:
        box(x,y-d*.5,z+k*h*.49,w+.02,.02,.018,BRASS,bevel=.004)
        for j in S: rod((x+k*(w*.5-.026),y-d*.5,z+j*(h*.5-.02)),(x+k*(w*.5-.026),y-d*.5-.013,z+j*(h*.5-.02)),.009,BRASS)
def finial(x,y,z,s=1):
    spin(x,y,[(z+h*s,r*s) for h,r in [(0,.048),(.026,.05),(.04,.03),(.083,.047),(.17,.004)]],BRASS,8)
def mast(h,x=0,y=0):
    spin(x,y,[(0,.255),(.09,.255),(.13,.21),(.18,.21),(.22,.18),(.73,.15),(.8,.19),(.84,.19),(.89,.128),(1.05,.108),(1.09,.135),(1.12,.135),(1.18,.086),(h-.19,.058),(h-.15,.106),(h-.11,.104),(h-.08,.078),(h,.13)])
    for i in range(12):
        a=tau*i/12
        rod((x+.18*cos(a),y+.18*sin(a),.22),(x+.15*cos(a),y+.15*sin(a),.73),.016,IRON,6)
    for z,r in [(.14,.213),(.83,.194),(1.09,.14),(h-.14,.109)]: post(x,y,z,.023,r,BRASS)
    hull(x,y,.55,.44,.44,1.1,10)
    hull(x,y,(1.1+h)/2,.155,.155,h-1.1,8)
def lantern(x,y,h):
    spin(x,y,[(h,.08),(h+.07,.175),(h+.105,.165),(h+.153,.12)])
    post(x,y,h+.15,.475,.128,CREAM,6,.228)
    for i in range(6):
        a=tau*i/6
        rod((x+.13*cos(a),y+.13*sin(a),h+.125),(x+.232*cos(a),y+.232*sin(a),h+.63),.016,IRON,6)
    spin(x,y,[(h+.61,.234),(h+.65,.251),(h+.68,.294),(h+.82,.087),(h+.89,.076),(h+.92,.113),(h+.97,.047)],IRON,6)
    post(x,y,h+.66,.014,.283,BRASS,6)
    finial(x,y,h+.97,.78)
def lights():
    begin('Gas','Гранёный уличный фонарь','light','B')
    mast(3.48)
    lantern(0,0,3.48)
    rod((-.46,0,3.19),(.46,0,3.19),.021)
    for s in S: stud(.46*s,0,3.19,.037)
    begin('Candelabra','Трёхрожковый канделябр','light','A')
    mast(3.72)
    lantern(0,0,3.72)
    for s in S:
        pipe([(0,0,2.77),(.24*s,0,2.82),(.61*s,0,3.14),(.73*s,0,3.46)],.042,IRON,10)
        rod((0,0,3.38),(.73*s,0,3.38),.044)
        arc(.34*s,0,3.155,.202,.021)
        arc(.55*s,0,3.28,.092,.012,BRASS)
        lantern(.73*s,0,3.43)
    begin('ArcLight','Дуговая лампа на выносе','light','E')
    mast(5.42)
    finial(0,0,5.42)
    pipe([(0,0,4.78),(.48,0,5.22),(1.09,0,5.44),(1.48,0,5.42),(1.68,0,5.26),(1.68,0,5.04)],.036)
    rod((0,0,5.24),(1.68,0,5.24),.03)
    arc(.34,0,4.85,.29,.02)
    spin(1.68,0,[(4.26,.04),(4.33,.16),(4.51,.23),(4.63,.19)],CREAM)
    spin(1.68,0,[(4.62,.12),(4.66,.35),(4.72,.15),(4.98,.12),(5.05,.057)])
    begin('Sconce','Фонарь на стеновом кронштейне','wall','B',policy='mounted')
    box(0,-.035,.33,.15,.07,.66)
    rod((0,0,.54),(0,-.64,.54),.033)
    rod((0,0,.06),(0,-.56,.54),.026)
    arc(0,-.216,.37,.143,.015,BRASS,'yz')
    lantern(0,-.62,.54)
def seating():
    for idx,(key,title) in enumerate([('Garden','Садовая скамья'),('Backless','Скамья на козлах'),('Promenade','Скамья с подлокотниками')]):
        begin(key,title,'seat','A')
        L=[1.86,1.48,2.18][idx]
        t=[OAK,PINE,GREEN][idx]
        for j in range(5): box(0,(j-2)*.103,.438,L,.095,.049,t,bevel=.008)
        hull(0,0,.235,L,.51,.47)
        for s in S:
            x=(L/2-.17)*s
            box(x,0,.389,.072,.57,.058,IRON if idx!=1 else OAK)
            for k in S:
                rod((x,k*.239,.027),(x,k*.137,.39),.045,OAK if idx==1 else IRON,6,.031)
                box(x,k*.239,.022,.15,.098,.044)
            if idx!=1:
                arc(x,0,.2,.13,.021,IRON,'yz')
                rod((x,.177,.31),(x,.341,.947),.032)
                stud(x,.341,.947,.044)
                if idx==2:
                    arc(x,0,.498,.237,.03,IRON,'yz',0,pi)
                    box(x,0,.734,.099,.36,.038,OAK,bevel=.009)
                    hull(x,0,.57,.09,.43,.28)
        rod((-L*.42,0,.233),(L*.42,0,.233),.028,OAK)
        if idx!=1:
            for j in range(3):
                z=.585+j*.129
                y=.203+j*.034
                box(0,y,z,L,.048,.118,t,bevel=.007)
                for k in S: stud((L/2-.17)*k,y-.024,z,.012)
            hull(0,.247,.7,L,.13,.48)
def ironwork():
    for i,(key,title) in enumerate([('Railing','Решётка с кольцами'),('Gate','Двустворчатые ворота'),('QuayFence','Набережная · секция перил')]):
        w=[2.4,3.36,2.6][i]
        h=[1.31,2.14,.94][i]
        begin(key,title,'fence','A',[[-w/2,0,0],[w/2,0,0]])
        for s in S:
            x=s*(w/2-.068)
            box(x,0,h*.5,.13,.15,h)
            for z in [.07,.19,h-.12,h]: box(x,0,z,.18,.18,.058,BRASS if z==h-.12 else IRON)
            finial(x,0,h,1.37)
        for z in [.17,h-.29,h-.054]: box(0,0,z,w-.19,.057,.056)
        n=[12,18,10][i]
        for j in range(n+1):
            x=(j/n-.5)*(w-.28)
            top=h+(.37*cos(x/w*pi) if i==1 else 0)
            post(x,0,.15,top-.15,.017,IRON,6)
            if i!=2: finial(x,0,top,.69)
            if j<n: arc(x+(w-.28)/n*.5,0,h-.172,.077,.011,BRASS if i==1 else IRON,count=12)
        if i==1:
            for s in S:
                box(.035*s,0,1.32,.058,.081,2.44)
                rod((.07*s,0,.18),(1.55*s,0,1.82),.024)
                arc(s*.221,-.066,1.23,.145,.022,BRASS)
            pipe([(1.56*j/12,0,h+.356*cos(1.56*j/12/w*pi)) for j in range(-12,13)],.024)
        if i==2:
            for j in range(5): arc((j-2)*.464,0,.411,.197,.016)
        hull(0,0,h*.5,w,.135,h)
    begin('GuardPost','Чугунная колесоотбойная тумба','fence','A')
    spin(0,0,[(0,.16),(.07,.16),(.12,.124),(.59,.092),(.63,.128),(.69,.128),(.72,.084)])
    stud(0,0,.755,.093)
    hull(0,0,.4,.26,.26,.8,10)
    begin('Chain','Цепь на гранитных столбиках','fence','Q',[[-1,0,0],[1,0,0]])
    for s in S:
        spin(s,0,[(0,.18),(.09,.18),(.15,.14),(.69,.128),(.76,.165),(.81,.133),(.86,.06)],STONE,8)
        hull(s,0,.42,.3,.3,.84,8)
    for j in range(25):
        x=(j-12)*.074
        arc(x,0,.43+.315*x*x,.06,.012,IRON,'xz' if j%2 else 'xy',count=10,ratio=.61)
    hull(0,0,.52,1.73,.052,.25)

def trade():
    begin('BillColumn','Цилиндрическая афишная тумба','press','N')
    spin(0,0,[(0,.632),(.11,.632),(.15,.59),(.29,.57),(.35,.601),(.39,.542),(2.41,.542),(2.45,.64),(2.56,.64),(2.62,.73),(2.72,.71),(2.86,.49),(2.91,.24),(3.04,.117)],GREEN,32)
    for z,r in [(.33,.605),(2.5,.649),(2.67,.73)]: post(0,0,z,.026,r,BRASS,32)
    finial(0,0,3.04,1.56)
    for j in range(7):
        for row in range(2):
            a=tau*j/7-pi/2+.065*row
            z=.44+row*.953+rng.uniform(-.031,.031)
            for k in range(6):
                b=a+(k-3)*.143
                idx=verts([(.553*cos(t),.553*sin(t),f) for f,t in [(z,b),(z,b+.143),(z+.92,b+.143),(z+.92,b)]])
                face(idx,POSTER if (j+row)%3 else PRAVDA,[(k/6,0),((k+1)/6,0),((k+1)/6,1),(k/6,1)])
    hull(0,0,1.3,1.16,1.16,2.6,16)
    begin('Playbill','Доска объявлений под козырьком','press','N')
    for s in S:
        post(s*.723,0,0,2.36,.059)
        finial(s*.723,0,2.37)
    box(0,0,1.441,1.41,.09,1.44,GREEN)
    box(0,0,2.2,1.7,.35,.095,IRON,bevel=.022)
    for j in range(3): box((j-1)*.428,-.059,1.45,.408,.022,1.09,PINE,front=POSTER if j!=1 else PRAVDA)
    hull(0,0,1.12,1.54,.12,2.24)
    begin('Kiosk','Газетный киоск с витринами','press','K')
    for z,w,d,h,t in [(.085,2.26,1.84,.17,IRON),(.58,2.09,1.66,.84,GREEN),(1.6,2,1.57,1.25,GLASS),(2.25,2.21,1.79,.15,GREEN),(2.53,2.16,1.76,.49,COACH),(2.82,2.44,2,.14,GREEN),(2.91,2.54,2.12,.06,BRASS)]:
        box(0,0,z,w,d,h,t,bevel=.018)
    for s in S:
        for i in range(-4,5): box(i*.236,s*.839,.58,.035,.038,.82,OAK)
        for k in S:
            x,y=1.008*s,.787*k
            box(x,y,1.3,.114,.129,2.51,GREEN)
            for z in [.21,.92,1.96,2.17]: box(x,y,z,.144,.151,.062,BRASS)
        for j in range(-2,3): box(1.007*s,j*.296,1.51,.055,.033,1.17,OAK)
        for z in [.34,.87,1.85,2.05]: box(s*1.04,0,z,.073,1.59,.046,GREEN)
        for j in range(3):
            box(s*(.55+j*.157),-.81,1.59,.023,.1,1.18,BRASS)
        for j in range(2): box(s*(.597+j*.232),-.823,1.39,.222,.017,.43,OAK,front=PRAVDA if j==0 else POSTER)
    for z in [1.01,1.69,1.98,2.159]: box(0,-.83,z,2.16,.093,.069,GREEN)
    # Recessed serving hatch, sliding pane rail and stock behind the glass.
    box(0,-.789,1.362,1.043,.044,.593,IRON)
    for i in range(5): box((i-2)*.185,-.815,1.413,.167,.018,.325,CREAM,front=POSTER if i%2 else PRAVDA)
    box(0,-.844,1.179,1.013,.079,.049,BRASS)
    box(0,-.944,1.046,1.32,.414,.075,OAK,bevel=.012)
    for j in range(5): box((j-2)*.2,-.889,1.09,.185,.255,.042,CREAM)
    board(0,-.903,2.534,2.05,.378,PRESS)
    for i in range(7):
        box(0,0,2.96+i*.061,2.46-i*.245,2.023-i*.199,.085,IRON,bevel=.022)
    box(0,0,3.423,.84,.69,.129,GREEN)
    finial(0,0,3.48,2)
    hull(0,0,1.46,2.168,1.76,2.92)
    hull(0,-1.01,1,.13+1.23,.29,.135)
    begin('NewsStand','Открытая газетная стойка','press','K')
    for k in S:
        box(k*.692,0,.91,.081,.082,1.82,GREEN)
        box(k*.692,0,.041,.14,.76,.082,OAK)
    for j in range(3):
        z=.495+j*.343
        box(0,0,z,1.39,.079,.36,OAK)
        for i in range(6): box((i-2.5)*.212,-.057,z+.024,.199,.025,.32,CREAM,front=POSTER if i%4==0 else PRAVDA)
        box(0,-.073,z-.124,1.37,.103,.059,GREEN)
    board(0,-.027,1.553,1.39,.304,NEWS)
    hull(0,0,.91,1.46,.21,1.82)
    for i,(name,title,sign,w,h) in enumerate([('Music','Нотная торговля',MUSIC,3.08,.44),('Bakery','Булочная',BREAD,1.78,.51),('Pharmacy','Аптечный щит',PHARM,1.52,.484),('Nevsky','Указатель Невского',NEV,1.14,.29),('Number','Эмалевый номер 10',N10,.31,.267),('HouseLight','Номерной фонарь 54',N54,.38,.35)]):
        begin(name,title,'sign','B' if i<3 else 'D',policy='mounted')
        y=-.034
        if i==5:
            box(0,-.12,.195,.38,.24,.384,CREAM)
            box(0,-.12,.401,.458,.304,.055)
            box(0,-.12,.452,.316,.231,.05)
            y=-.256
        board(0,y,h*.5+.013,w,h,sign)
        if i==2:
            for j in range(5): box(0,-.036,h+.04+j*.04,w*(1-.18*j),.063,.041,GREEN)
            stud(0,-.084,h+.126,.062)
    begin('Hanging','Подвесная вывеска чайной','sign','B',policy='mounted')
    box(0,-.028,.585,.15,.056,1.17)
    rod((0,0,1.14),(0,-1.143,1.14),.027)
    arc(0,-.268,.867,.24,.02,IRON,'yz')
    for k in [.47,.953]:
        rod((0,-k,.734),(0,-k,1.14),.013,BRASS)
    for s in S:
        box(.03*s,-.69,.418,.696,.049,.696,GREEN,angle=pi/2*s,front=TEA)
    for i,(name,title) in enumerate([('Counter','Лоток под навесом'),('Trestle','Разборный прилавок')]):
        begin(name,title,'market','M')
        for s in S:
            for k in S:
                box(s*.851,k*.33,.434,.085,.084,.868,OAK)
                if i==0: post(s*.914,k*.394,0,2.29,.041,OAK,8)
            box(s*.851,0,.376,.071,.781,.077,PINE)
        for j in range(6): box(0,(j-2.5)*.146,.896,1.978,.139,.062,PINE,bevel=.006)
        box(0,0,.368,1.79,.12,.08)
        if i==0:
            for j in range(13): box((j-6)*.126,-.359,.453,.118,.049,.779,GREEN)
            for j in range(14):
                x=(j-6.5)*.155
                t=CREAM if j%2 else RED
                box(x,0,2.323,.155,1.35,.061,t)
                box(x,-.643,2.241,.155,.05,.143,t)
                rod((x,-.674,2.18),(x,-.622,2.18),.077,t,10)
            for s in S: hull(.914*s,0,1.556,.082,.86,1.332)
        else:
            for s in S: rod((s*.832,-.32,.102),(0,-.32,.86),.026,OAK)
        hull(0,0,.466,1.956,.863,.932)
def cargo():
    for k,(name,title) in enumerate([('Cask','Дубовая бочка'),('Tub','Открытая кадка'),('Pail','Ведро с дужкой')]):
        begin(name,title,'cargo','M')
        r,h=[(.318,.94),(.35,.48),(.164,.338)][k]
        prof=[(0,r*.86),(.16*h,r*.925),(.5*h,r),(.84*h,r*.925),(h,r*.86)] if not k else [(0,r*.86),(h,r),(h,r-.023),(.056,r*.86-.023)]
        spin(0,0,prof,OAK if k!=2 else ZINC,20)
        if k==0:
            post(0,0,h-.006,.009,r*.842,PINE,20)
            post(.103,0,h,.02,.044,OAK)
        for i in range(20 if k!=2 else 1):
            a=tau*i/20
            pipe([(l*cos(a),l*sin(a),z) for z,l in prof[:5 if k==0 else 2]],.0036,COACH,4)
        for z in ([.052,.247,.75,.938] if k==0 else [.07,.91]):
            rad=r*(.86+.14*z if k else 1-.27*abs(.5-z))+.007
            post(0,0,h*z-.019,.038,rad,IRON,20)
        if k==2: arc(0,0,h*.84,r,.009,IRON,'xz',0,pi)
        hull(0,0,h/2,r*1.965,r*1.965,h,12)
    for i,(name,title) in enumerate([('Crate','Заколоченный ящик'),('Slats','Решётчатая тара'),('Chest','Сундук с оковкой')]):
        begin(name,title,'cargo','M')
        w,d,h=[(.834,.614,.607),(.73,.449,.365),(1.013,.557,.533)][i]
        box(0,0,.025,w,d,.05,OAK)
        for s in S:
            for k in S: box(s*(w/2-.055),k*(d/2-.055),h/2,.055,.055,h,OAK)
            for j in range(4):
                z=(j+.5)*h/4
                t=PINE if i<2 else COACH
                a=h/4*(.68 if i==1 else .955)
                box(0,s*(d/2-.015),z,w,.03,a,t,bevel=.003)
                box(s*(w/2-.015),0,z,d-.064,.03,a,t,pi/2,.003)
            if i==0: rod((-.36,s*.32,.088),(.36,s*.32,.545),.043,OAK,4)
        if i!=1:
            for j in range(6): box(0,(j-2.5)*d/6,h,w,d/6-.004,.039,PINE if i==0 else OAK,bevel=.005)
            for s in S:
                box(.358*w*s,0,h+.021,.059,d+.058,.027)
                for k in S:
                    box(.358*w*s,k*(d/2+.01),h/2,.059,.022,h)
                    for z in [.075,h-.075]: stud(.358*w*s,k*(d/2+.021),z,.011)
            if i==2:
                box(0,-d/2-.013,h-.074,.128,.03,.146,BRASS)
                arc(0,-d/2-.041,h-.105,.044,.009)
        hull(0,0,h/2,w,d,h+.02)
    for k,(name,title) in enumerate([('Basket','Корзина с ручкой'),('Hamper','Плетёный короб')]):
        begin(name,title,'cargo','M')
        r,h=[(.256,.277),(.37,.507)][k]
        ratio=[.86,.71][k]
        spin(0,0,[(0,r*.69),(h,r),(h,r-.02),(.022,r*.69-.02)],OAK,20,ratio=ratio)
        for j in range(12):
            z=(j+.5)*h/12
            arc(0,0,z,r*(.69+.31*z/h),.013,PINE if j%3 else OAK,'xy',count=20,ratio=ratio)
        for j in range(20):
            a=tau*j/20
            rod((.69*r*cos(a),.69*r*sin(a)*ratio,0),(r*cos(a),r*sin(a)*ratio,h),.009,PINE,4)
        if not k: arc(0,0,h,r,.018,OAK,'xz',0,pi)
        else:
            for s in S: arc(.355*s,0,h,.095,.017,OAK,'yz',0,pi)
        hull(0,0,h/2,r*1.91,r*ratio*1.91,h,12)

def wheel(x,y,r):
    arc(x,y,r,r-.04,.035,OAK,count=28)
    arc(x,y,r,r-.014,.014,IRON,count=28)
    for i in range(12):
        a=tau*i/12
        rod((x,y,r),(x+(r-.037)*cos(a),y,r+(r-.037)*sin(a)),.021,OAK,6,.014)
    rod((x,y-.091,r),(x,y+.091,r),.076,COACH,12)
    rod((x,y-.097,r),(x,y+.097,r),.041,BRASS,10)
def wagons():
    for i,(name,title) in enumerate([('Handcart','Двухколёсная ручная тележка'),('Wagon','Ломовая телега'),('Brougham','Закрытая городская карета')]):
        begin(name,title,'transport','E' if i==2 else 'V')
        L,W=[(1.37,.82),(2.72,1.12),(2.91,1.24)][i]
        Z=[.622,.808,.964][i]
        wheels=[(0,.39)] if not i else [(-.878,.553),(.929,.417)]
        for x,r in wheels:
            rod((x,-W*.5-.16,r),(x,W*.5+.16,r),.051)
            for s in S:
                y=(W/2+.102)*s
                wheel(x,y,r)
                box(x,.34*s,(Z+r)/2,.182,.113,Z-r,COACH)
                for k in range(3): arc(x,.412*s,Z-.081+k*.027,.364,.017,IRON,'xz',pi,pi,9,.42)
                hull(x,y,r,1.67*r,.094,1.73*r)
        for k in range(8): box(0,(k-3.5)*W/8,Z,L,W/8-.005,.087,OAK,bevel=.007)
        for s in S:
            end=L*.5+[1.12,1.84,1.73][i]
            rod((-L*.5,.373*s,Z-.085),(end,.373*s,Z-.085),.051,OAK,8,.029)
            hull((L*.5+end)/2,.373*s,Z-.085,end-L*.5,.079,.081)
        if i!=2:
            for s in S:
                for j in range(3):
                    box(0,s*W/2,Z+.142+j*.14,L,.046,.123,PINE,bevel=.007)
                    box(s*(L/2-.022),0,Z+.142+j*.14,W-.04,.045,.123,OAK,pi/2,.006)
                for k in [-1,0,1]:
                    box(k*(L*.5-.068),s*(W/2+.017),Z+.253,.056,.055,.576)
                    for h in [.127,.401]: stud(k*(L*.5-.068),s*(W/2+.045),Z+h,.016)
            if not i:
                for s in S: box(.631,s*.329,.3,.06,.067,.6,OAK)
            hull(0,0,(Z+.49)/2,L,W,Z+.49)
        else:
            box(-.328,0,1.27,1.953,1.135,.638,COACH,bevel=.114)
            box(-.329,0,1.861,1.816,1.089,.585,GLASS)
            for s in S:
                for x in [-1.219,-.839,.035,.561]:
                    box(x,s*.539,1.864,.077,.086,.695,COACH)
                for h in [1.052,1.548,2.139]: box(-.33,.569*s,h,1.939,.043,.039,BRASS)
                for x in [-.829,.035]: box(x,.578*s,1.289,.022,.032,.537,BRASS)
                # Coachwork, door panel, mudguards, roof rails and driver's hand grips.
                box(-.407,s*.581,1.302,.768,.024,.432,RED,bevel=.024)
                box(-.407,s*.601,1.302,.706,.027,.378,COACH,bevel=.024)
                box(-.064,s*.632,1.474,.136,.04,.027,BRASS)
                for k in S:
                    rod((-.404,s*.622,1.211),(-.404+.092*k,s*.622,1.31),.009,BRASS)
                    rod((-.404,s*.622,1.409),(-.404+.092*k,s*.622,1.31),.009,BRASS)
                for x,r in wheels:
                    for offs in [-.058,.058]:
                        arc(x,s*(W*.5+.102+offs),r,r+.088,.018,IRON,'xz',.51,pi-1.02,16)
                    for a in [.55,1.57,2.59]:
                        px=x+(r+.088)*cos(a)
                        rod((px,s*.55,r+(r+.088)*sin(a)),(px,s*.80,r+(r+.088)*sin(a)),.016)
                pipe([(.874,s*.481,1.47),(.874,s*.481,1.662),(1.275,s*.481,1.662),(1.351,s*.481,1.453)],.024,IRON,8)
                for x in [-1.041,-.42,.202]: post(x,s*.48,2.284,.155,.018,BRASS)
                rod((-1.064,s*.48,2.428),(.222,s*.48,2.428),.019,IRON)
                for z in [1.617,2.065]: box(-.335,s*.549,z,1.75,.026,.032,BRASS)
                box(-.273,s*.765,.604,.753,.295,.056,IRON,bevel=.016)
                for x in [-.586,.052]: rod((x,s*.49,.972),(x,s*.745,.609),.025)
                post(.709,s*.52,1.318,.354,.065,BRASS,6)
                post(.709,s*.52,1.662,.185,.092,CREAM,6)
                post(.709,s*.52,1.847,.097,.119,IRON,6,.03)
                hull(-.273,s*.763,.661,.744,.289,.148)
            for j in range(5): box(-.328,0,2.143+.044*j,2.14-.108*j,1.39-.1*j,.058,IRON,bevel=.018)
            box(1.066,0,1.232,.451,1.022,.443,COACH,bevel=.081)
            box(.881,0,1.525,.119,1.08,.396,IRON,bevel=.028)
            box(1.122,0,1.478,.439,1.069,.129,RED,bevel=.043)
            hull(0,0,.721,L,W,1.442)
            hull(-.328,0,1.846,1.977,1.181,.836)
    for i,(key,title) in enumerate([('Sled','Ручные санки'),('Sleigh','Розвальни')]):
        begin(key,title,'winter','V')
        L,W,H=[(1.04,.444,.25),(2.34,1.04,.535)][i]
        for s in S:
            y=W*.444*s
            rod((-L/2,y,.035),(L/2,y,.035),.035,OAK,8)
            rod((-L/2,y,.009),(L/2,y,.009),.01)
            arc(L*.5,y,H,.96*H,.032,OAK,'xz',-pi/2,pi*.65,10)
            for k in [-1,0,1]: box(L*k*.401,y,H/2,.073,.059,H,OAK)
            if i:
                rod((-L*.55,y*1.374,.87),(L/2,y*1.374,.87),.042,OAK)
                for k in range(6): rod(((k-2.5)*.436,y,H),((k-2.5)*.436,y*1.374,.87),.028,OAK)
        for k in range(7): box(0,(k-3)*W/7,H,L,W/7-.005,.049,PINE,bevel=.008)
        rod((L*.5+H*.925,-W*.45,H),(L*.5+H*.925,W*.45,H),.027)
        hull(H*.47,0,(H+.02)/2,L+.96*H,W,H+.02)
        if i:
            for s in S: hull(0,.555*s,.702,L,.141,.327)
def engineering():
    begin('TramMast','Опора контактной сети','tram','T',[[0,0,5.88]])
    mast(6.32)
    post(0,0,6.32,.161,.078,IRON,12,.017)
    for s in S:
        rod((0,0,5.88),(0,.369*s,5.88),.035)
        for j in range(4): rod((0,s*(.168+.046*j),5.88),(0,s*(.187+.046*j),5.88),.078,CREAM)
    begin('Track','Пара желобчатых рельсов','tram','T',[[-2,0,0],[2,0,0]],'flush')
    for s in S:
        box(0,s*.799,.005,4,.074,.026,ZINC,bevel=.004)
        box(0,s*.739,.002,4,.046,.006,IRON)
        box(0,s*.704,.004,4,.024,.016,ZINC,bevel=.003)
        for x in [-1.974,1.974]: box(x,s*.812,.006,.026,.13,.021,IRON)
    begin('Span','Поперечина с изоляторами','tram','T',[[0,-5,0],[0,5,0]],'overhead')
    for s in S:
        rod((0,s*5,0),(0,0,-.243),.011)
        for j in range(5):
            y=(3.812+.039*j)*s
            rod((0,y,-.052),(0,y+s*.017,-.052),.069,CREAM)
    post(0,0,-.38,.14,.037,BRASS)
    rod((-.185,0,-.38),(.185,0,-.38),.019,BRASS)
    begin('Contact','Контактный провод между опорами','tram','T',[[-11,0,0],[11,0,0]],'overhead')
    pipe([(x,0,-.078*(1-(x/11)**2)) for x in range(-11,12)],.009,COACH,6)
    begin('Bitts','Парный причальный кнехт','pier','Q')
    box(0,0,.064,.981,.413,.128,bevel=.02)
    for s in S:
        spin(.282*s,0,[(.118,.184),(.201,.13),(.627,.115),(.656,.175),(.73,.175),(.759,.131)])
        hull(.282*s,0,.421,.295,.295,.687,10)
        for k in S: post(.418*s,.142*k,.127,.039,.037,ZINC,6)
    hull(0,0,.064,.981,.413,.128)
    begin('Ring','Швартовный рым','pier','Q',policy='flush')
    post(0,0,0,.053,.164)
    arc(0,0,.094,.084,.032)
    arc(0,.188,.107,.194,.028,IRON,'xy')
    begin('Hawser','Бухта пенькового каната','pier','Q',policy='flush')
    for i in range(5): arc(0,0,.028,.122+.055*i,.029,PINE,'xy',count=24)
    pipe([(.346,0,.029),(.36,.25,.033),(.628,.405,.031),(.753,.412,.028)],.028,PINE)
    begin('Landing','Модуль пристанного настила','pier','Q',[[-1.2,0,.197],[1.2,0,.197]])
    for i in range(15): box((i-7)*.16,0,.163,1.636,.153,.068,OAK,pi/2,.009)
    for s in S:
        box(0,.62*s,.064,2.4,.131,.128,OAK)
        for i in range(15): post((i-7)*.16,.62*s,.196,.006,.011,IRON,6)
    hull(0,0,.0985,2.4,1.636,.197)
    begin('Downpipe','Фальцевая труба','drain','B',[[0,.114,0],[0,.114,3]],'mounted')
    post(0,-.114,0,3,.079,ZINC,16)
    for z in [.14,1.51,2.84]:
        post(0,-.114,z,.037,.089,IRON)
        box(0,-.026,z,.172,.052,.04)
    begin('Spout','Колено водостока','drain','B',[[0,.114,.85]],'mounted')
    post(0,-.114,.394,.456,.079,ZINC,16)
    rod((0,-.114,.417),(0,-.32,.193),.083,ZINC,16,.092)
    rod((0,-.301,.21),(0,-.542,.137),.096,ZINC,16,.109)
    rod((0,-.531,.141),(0,-.545,.136),.094,IRON,16)
    begin('Hatch','Смотровой люк водостока','drain','W',policy='flush')
    post(0,0,-.029,.041,.378,IRON,32)
    for r in [.092,.178,.268,.341]:
        arc(0,0,.011,r,.009,ZINC,'xy',count=32)
    for j in range(16):
        a=j*pi/8
        rod((.095*cos(a),.095*sin(a),.013),(.341*cos(a),.341*sin(a),.013),.009,IRON,6)
    begin('Grate','Щелевая решётка стока','drain','W',policy='flush')
    box(0,0,.003,.713,.446,.016)
    for j in range(11): box((j-5)*.065,0,.015,.029,.432,.019,ZINC,bevel=.005)
    for s in S: box(0,s*.21,.014,.731,.033,.021)
    begin('Shovel','Деревянная снеговая лопата','winter','V',policy='mounted')
    box(0,0,.216,.474,.033,.432,PINE,bevel=.009)
    post(0,0,.233,1.376,.026,OAK)
    for s in S: box(s*.218,0,.203,.037,.121,.406,OAK)
    box(0,0,.022,.487,.061,.044,ZINC)
    begin('Broom','Дворницкая метла','winter','V',policy='mounted')
    post(0,0,.22,1.53,.022,PINE)
    for i in range(56):
        rod((rng.uniform(-.164,.164),rng.uniform(-.062,.062),rng.uniform(0,.034)),(rng.uniform(-.033,.033),0,rng.uniform(.39,.54)),.007,OAK,4)
    for z in [.293,.355]: post(0,0,z,.026,.078 if z<.3 else .061,PINE)
    begin('Grit','Ящик с песком и откидной крышкой','winter','V')
    for s in S:
        for i in range(5):
            box(0,s*.31,.076+i*.146,1.24,.043,.141,OAK,bevel=.006)
            box(s*.602,0,.076+i*.146,.047,.622,.14,OAK)
        for k in S: box(s*.529,k*.333,.36,.065,.028,.721)
    box(0,0,.76,1.3,.713,.061,PINE,bevel=.008)
    for s in S: box(s*.466,.145,.795,.061,.451,.017)
    box(0,-.349,.676,.141,.048,.155,BRASS)
    hull(0,0,.398,1.29,.699,.796)
def generate():
    models.clear()
    for f in [lights,seating,ironwork,trade,cargo,wagons,engineering]: f()
    return models

def scenery():
    """Only for the showroom. No city buildings or dependencies."""
    begin('Road','Мостовая','set','-',policy='support')
    for j in range(4):
        for k in range(4):
            box(j-1.5,k-1.5,-.106,1,1,.212,SETTS)
            # A full square of the paving atlas on the upper surface.
            m['uv'][-2]=[(.755,.26),(.755,.49),(.995,.49),(.995,.26)]
    hull(0,0,-.106,4.016,4.016,.212)
    begin('Walk','Тротуар','set','-',policy='support')
    for j in range(4):
        for k in range(5): box(j-1.5,(k-2)*.8,-.091,.995,.796,.182,STONE,bevel=.009)
    hull(0,0,-.091,4.016,4.016,.182)
    begin('Front','Витринный стенд','set','-',policy='support')
    box(0,.614,3.795,4,.754,7.59,CREAM)
    for s in S:
        box(s*1.795,.131,1.9,.39,.255,3.8,STONE)
        box(s*1.795,.128,.294,.418,.294,.588,STONE)
        for j in range(7): box(s*1.795,.018,.812+j*.437,.396,.061,.419,CREAM,bevel=.008)
        for j in range(4): box(s*.4+j*.4*s,.174,1.769,.376,.129,2.38,GLASS)
    box(0,.168,1.762,.416,.129,2.33,GLASS)
    for j in range(-4,5): box(j*.397,.098,1.78,.049,.097,2.48,COACH)
    for z in [.54,2.308,2.44,2.95]: box(0,.091,z,3.19,.112,.063,OAK)
    for j in range(7):
        x=(j-3)*.455
        box(x,.133,.281,.449,.163,.527,COACH)
        box(x,.057,.277,.388,.058,.396,OAK)
    box(0,.127,3.417,3.213,.199,.831,GREEN)
    for z in [3.022,3.811,4.14,7.231,7.49]: box(0,.093,z,4,.358,.142,STONE,bevel=.024)
    for s in S:
        x=.936*s
        box(x,.201,5.627,1.251,.163,2.239,GLASS)
        for j in [-1,0,1]: box(x+.606*j,.107,5.627,.061,.072,2.27,OAK)
        for z in [4.52,6.12,6.722]: box(x,.109,z,1.255,.093,.074,OAK)
        for j in S: box(x+.702*j,.117,5.627,.118,.209,2.389,CREAM)
        for z in [4.44,6.858]: box(x,.109,z,1.722,.338,.163,CREAM,bevel=.026)
    hull(0,.493,3.796,4,.985,7.592)
    return models
