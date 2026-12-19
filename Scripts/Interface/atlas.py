"""North-up map in metres. Only standard library modules, including when run by Blender."""
from pathlib import Path
import math, json, struct, sys, zlib
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Scripts/Petrograd/Nevsky'))
from geography import load
from plan import drawing
from mikhail_data import survey as central
from isaac_data import survey as south

size=4096
span=2560
origin=(200,0)
angle=math.radians(13.3)
c,s=math.cos(angle),math.sin(angle)
def project(point):
    x,y=point[0]-200,point[1]-26
    return (round(c*x-s*y,3),round(s*x+c*y,3))

def pixel(p):
    return [round((v-o)*size/span+size/2) for v,o in zip(project(p),origin)]

def chunk(t,data):
    return struct.pack('>I',len(data))+t+data+struct.pack('>I',zlib.crc32(t+data))

def build():
    paper,water,park,block,court,street,edge,bridge,monument=range(9)
    palette=['e1d6b8','799a9d','9aab87','857d6b','c3b699','f8efd9','545346','c39762','a74b37']
    image=[bytearray(size) for _ in range(size)]
    def poly(points,color):
        line=list(map(pixel,points))
        es=[(a,b) if a[1]<b[1] else (b,a) for a,b in zip(line,line[1:]+line[:1]) if a[1]!=b[1]]
        if not es:return
        for y in range(max(0,min(a[1] for a,b in es)),min(size,max(b[1] for a,b in es))):
            cuts=sorted(round(x+(y+.5-j)*(u-x)/(k-j)) for (x,j),(u,k) in es if j<=y<k)
            for x1,x2 in zip(cuts[::2],cuts[1::2]):
                x1,x2=max(0,x1),min(size,x2)
                if x1<x2: image[y][x1:x2]=bytes([color])*(x2-x1)
    def stroke(points,width,color):
        for (x,y),(u,v) in zip(points,points[1:]):
            n=max(.01,math.hypot(u-x,v-y))
            dx,dy=(v-y)*width/n,(x-u)*width/n
            poly([(x+dx,y+dy),(u+dx,v+dy),(u-dx,v-dy),(x-dx,y-dy)],color)
    def geo(file):
        return {f['id']:[list(map(drawing,r)) for r in f['geometry']['coordinates']] if f['geometry']['type']=='Polygon'
                else list(map(drawing,f['geometry']['coordinates'])) for f in load(file+'.geojson')['features']}
    w,e,p=map(geo,['modern','east','palace'])
    i,m=south(),central()
    features=load('expansion/survey.geojson')['features']
    atlas=load('../../../Docs/Historical/Expansion_register.json')
    sites=atlas['sites']
    roads=[]
    nodes={n:drawing(q) for f in features if f['properties']['layer']=='road' for n,q in zip(f['properties']['nodes'],f['geometry']['coordinates'])}
    for path in atlas['corridors']:
        if not path['id'].startswith(('I','C')):continue
        pts=[nodes[n] for n in path['nodes']]
        for a,b in zip(pts,pts[1:]):
            x,y=a
            # The register names routes, not necessarily every street along them.
            name={'I-A':'Улица Гоголя' if y<392 else 'Исаакиевская площадь' if y<627 else 'Синий мост' if y<680 else 'Мариинская площадь',
                  'I-B':'Гороховая улица', 'I-C':'Большая Морская улица',
                  'I-D':'Вознесенский проспект', 'I-E':'Адмиралтейский проспект'}.get(path['id'],path['title'].split(' → ')[0])
            if path['id']=='C-B':name='Набережная Екатерининского канала'
            if path['id']=='C-A':name='Михайловская улица' if y>-169 else 'Михайловская площадь' if x<1160 else 'Инженерная улица'
            if math.dist(a,b)>0.2:roads.append([name,*project(a),*project(b)])
        stroke(pts,6,street)
    for name,pts,width in [('Невский проспект',[(-52,26),(1340,26)],16),('Адмиралтейский проспект',[(-55,-27),(-52,150)],10),
                           ('Михайловская улица',[(1052,15),(1054,-178)],9),('Миллионная улица',[(82,-364),(313,-542)],7)]:
        stroke(pts,width,street)
        roads.append([name,*project(pts[0]),*project(pts[-1])])
    for ring in [p['Garden'][0],e['Park'][0],i['I06'][0],m['C03'][0],m['C04'][0]]:poly(ring,park)
    for ring in [p['Neva']+[(250,-1090),(-1100,-1090),(-1100,125)],p['Canal'][0],w['moika'][0],
                 i['west']+i['east'][::-1],e['left']+e['right'][::-1],m['left']+m['mouth'][1:-1]+m['right'][::-1],
                 m['west'][::-1]+m['mouth'][1:-1]+m['east']+m['far'][::-1],m['CPond'][0]]: poly(ring,water)
    for ring in [w['NEV-bridge'][0],p['Bridge'][0],p['First'][0],e['Bridge'][0],i['I04'][0],i['I12'][0],
                 [m['deck'][0]]+m['left'][2:6]+m['right'][19:2:-1]+[m['deck'][1]],*[m[k][0] for k in ('C12','C13','C14')]]:
        poly(ring,bridge)
    stroke(m['footbridge'],2,bridge)
    points=[]
    def label(pos,title,note=''):
        points.append([*project(pos),title,note])
    famous={'NEV-07-09':'Банк Вавельберга','NEV-18':'Дом Котомина','PAdmiralty':'Адмиралтейство','PWinter':'Зимний дворец',
            'PNew':'Новый Эрмитаж','PArch':'Арка Главного штаба','PAlexander':'Александровская колонна',
            'EKazan':'Казанский собор','E28':'Дом Зингера','E35':'Гостиный двор','I01':'Исаакиевский собор',
            'I02':'Мариинский дворец','I05':'Гороховая, 2','I08':'Астория','C01':'Спас на Крови',
            'C02':'Михайловский дворец','C05':'Павильон Росси','C08':'Михайловский театр'}
    notes={'I05':'Здание ВЧК на Гороховой улице.','C02':'Русский музей. Главный вход со стороны площади.','C01':'Храм Воскресения Христова у Екатерининского канала.',
           'PAdmiralty':'Отсюда начинается Невский проспект.','PWinter':'Дворцовая площадь, со стороны Невы.','I01':'Собор с четырьмя портиками у Исаакиевской площади.'}
    for group,prefix,title in [(w,'NEV-','Западная часть Невского'),(e,'E','Невский проспект'),(p,'P','Дворцовая часть'),(i,'I','Исаакиевская часть'),(m,'C','Михайловская часть')]:
        for k,rings in group.items():
            if not k.startswith(prefix) or k in ('NEV-bridge','NEV-17','NEV-15a','I03','I04','I06','I12','C03','C04','C07','C11','C12','C13','C14','C15','C16','CPond','Pool','Passage','Path') or k.startswith('Path'):continue
            if k.startswith('NEV-') and k[4:] not in load('profiles.json'):continue
            if not isinstance(rings[0],list):continue
            outer=rings[0]
            poly(outer,monument if k in famous else block)
            stroke(outer+[outer[0]],.54,edge)
            for r in rings[1:]:poly(r,court)
            if k in famous:
                xy=tuple((min(v)+max(v))/2 for v in zip(*outer))
                label(xy,famous[k],notes.get(k,title+' · Петроград, 1917 год.'))
    label(i['I03'],'Памятник Николаю I','На оси собора и Мариинского дворца.')
    for x,y,t in [(91,-190,'Дворцовая площадь'),(-270,85,'Александровский сад'),(430,26,'Полицейский мост'),(850,26,'Казанский мост'),
                  (0,-510,'Нева'),(520,-85,'Мойка'),(180,26,'Невский проспект'),(980,26,'Невский проспект'),(1054,-120,'Михайловская улица'),
                  (1054,-245,'Михайловская площадь'),(1030,-570,'Михайловский сад'),(805,-303,'Екатерининский канал'),(792,-672,'Театральный мост'),
                  (790,-698,'Мало-Конюшенный мост'),(810,-185,'Итальянский мост'),(1195,-312,'Инженерная улица'),(-104,610,'Исаакиевская площадь'),
                  (-48,668,'Мариинская площадь'),(88,267,'Гороховая улица')]:label((x,y),t)
    for k in ('I04','I12'):
        label(tuple((min(v)+max(v))/2 for v in zip(*i[k][0])),sites[k]['title'])
    out=root/'Saved/Interface'
    out.mkdir(exist_ok=True,parents=True)
    data=b''.join(b'\0'+row for row in image)
    (out/'T_CityPlan.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,3,0,0,0))+
        chunk(b'PLTE',bytes.fromhex(''.join(palette)))+chunk(b'IDAT',zlib.compress(data))+chunk(b'IEND',b''))
    (out/'Atlas.json').write_text(json.dumps(dict(origin=origin,span=span,points=points,roads=roads,attribution='© OpenStreetMap contributors · ODbL 1.0'),ensure_ascii=False,indent=1)+'\n')
    print('CITY_ATLAS',len(points),len(roads))
if __name__=='__main__':build()
