"""North-up map in metres. Only standard library modules, including when run by Blender."""
from pathlib import Path
import base64, math, json, struct, sys, zlib, os
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Scripts/Petrograd/Nevsky'))
from geography import load
from plan import drawing
from mikhail_data import survey as central
from isaac_data import survey as south
from castle_terrain import point as en_point
from castle import circus_footprints, peter_footprint, survey as castle_survey

latest=os.environ.get('NEV_ADDITION','X')
# Keep the world origin fixed. Fit the island within the existing 8K texture budget.
size,span,origin=(5632,4048,(982,-90)) if latest in ('Z','L') else (4096,2944,(322,-90))
if latest in ('T','P','V','W','S','X'):size,span,origin=8192,5888,(1840,-455)
if latest in ('V','W','S','X'):size,span,origin=8192,7296,(1090,-455)
if latest=="X":size,span,origin=8192,12800,(-320,1270)
angle=math.radians(13.3)
c,s=math.cos(angle),math.sin(angle)
def project(point):
    x,y=point[0]-200,point[1]-26
    return (round(c*x-s*y,3),round(s*x+c*y,3))

def pixel(p):
    return [round((v-o)*size/span+size/2) for v,o in zip(project(p),origin)]

def chunk(t,data):
    return struct.pack('>I',len(data))+t+data+struct.pack('>I',zlib.crc32(t+data))

def build(include_castle=True, collect=None):
    paper,water,park,block,court,street,edge,bridge,monument=range(9)
    palette=['e1d6b8','799a9d','9aab87','857d6b','c3b699','f8efd9','545346','c39762','a74b37']
    image=[bytearray(size) for _ in range(size)] if collect is None else None
    def poly(points,color):
        if collect is not None:
            collect(points, color)
            return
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
    if latest in ('V','W','S','X'):
        import vasilyevsky_plan as island
        # The Neva behind both banks. Older quarters are painted on top.
        gulf = [(-1530,-164.7),(-1276.6988,-470.6146), *reversed(island.BANKS[1]),
                (-546.61,1.54),(-140,343),(-316,1130),(-950,1300),(-1655,1244)]
        poly([en_point(*v) for v in gulf], water)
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
    if include_castle:
        from north_plan import BRIDGES, HOUSES, PASSAGES, axis, outline, survey, geography, road_axes, walks, drawing_rings
        north=survey()
        for rings in geography()[1]:
            poly(drawing_rings(rings)[0],water)
        from infill_plan import palace_seam
        _, river_joint, (west, east, width) = palace_seam()
        poly([en_point(*v) for v in river_joint], water)
        stroke([en_point(*west), en_point(*east)], width / 2, street)
        for ref in ('D02','D03'):
            poly(drawing_rings(north[ref])[0],park)
        poly(drawing_rings(north['D04'])[0],water)
        for a,b,width in walks():
            stroke([en_point(*a),en_point(*b)],width/2,street)
        for title,path,width in road_axes():
            line=[en_point(*p) for p in path]
            stroke(line,width/2,street)
            for a,b0 in zip(line,line[1:]):
                roads.append([title,*project(a),*project(b0)])
        for k,r,title,*_ in HOUSES:
            outer,*holes=drawing_rings(outline(r))
            poly(outer,block)
            stroke(outer+[outer[0]],.54,edge)
            for hole in holes:poly(hole,court)
            if k in ('D06','D07','D08','D13','D14','DMarble','DMarket','DChurch','DNewMichael','DStieglitz','DCourtStables'):
                label(tuple((min(v)+max(v))/2 for v in zip(*outer)),title)
        for paths in PASSAGES.values():
            for way in paths:
                stroke([en_point(*p) for p in axis(way)],1.75,street)
        for ref,at in [('D02',(1094,700)),('D03',(1288,867)),('D04',(1349,556)),('D05',(1226,749)),
                       ('D09',north['D09']),('D23',north['D23'])]:
            label(en_point(*at),sites[ref]['title'])
        b=castle_survey()
        register=load('../../../Docs/Historical/Castle_B_register.json')['objects']
        ids={'r1502550':'DEngineer6','w28691689':'DKlenovaya2','w28691685':'DCircus',
             'w105218767':'DStables','r1025845':'DFokin'}
        for item in register:
            if item['id'] not in ids:continue
            b[ids[item['id']]]=[list(map(drawing,r[:-1])) for r in item['geometry']['coordinates']]
        for key,title in [('D01','Инженерный замок'),('D11','Западный павильон'),('D12','Восточный павильон'),
                          ('DEngineer6','Инженерная улица, 6'),('DKlenovaya2','Кленовая улица, 2'),
                          ('DStables','Михайловские конюшни'),('DFokin','Дом Фокина'),('DCircus','Цирк Чинизелли')]:
            outer=b[key][0]
            if key=='DCircus':
                _,circle,facade=circus_footprints(outer)
                for part in (circle,facade):
                    poly(part,monument)
                    stroke(part+[part[0]],.54,edge)
            else:
                poly(outer,monument if key=='D01' else block)
                stroke(outer+[outer[0]],.54,edge)
                for hole in b[key][1:]:poly(hole,court)
            if key in ('D01','DCircus','DStables','DFokin'):
                label(tuple((min(v)+max(v))/2 for v in zip(*outer)),title,'Объём для исторической сверки.')
        r=b["D01"]
        stroke([tuple((x+y)/2 for x,y in zip(r[j][a],r[j][d])) for j,a,d in ((0,36,40),(3,18,20))],2.2,street)
        for item in features:
            if item['id'] in BRIDGES:
                ring=list(map(drawing,item['geometry']['coordinates'][0][:-1]))
                poly(ring,bridge)
                label(tuple((min(v)+max(v))/2 for v in zip(*ring)),
                      BRIDGES[item['id']][2])
            if item['id']=='D10':
                pos=drawing(item['geometry']['coordinates'])
                poly(peter_footprint(pos),monument)
                label(pos,'Памятник Петру I','Площадь перед Инженерным замком.')
    if include_castle:
        from infill_plan import LOTS, LABELS, streets, quarter_roads, walls, gate_axis, tunnels
        for title,path,width in streets() + quarter_roads():
            if title=='Малая Садовая улица':title='Екатерининская улица'
            line=[en_point(*v) for v in path]
            stroke(line,width/2,street)
            for a,b0 in zip(line,line[1:]):
                roads.append([title,*project(a),*project(b0)])
        for key in LOTS:
            outer,*holes=[[en_point(*v) for v in r] for r in walls(key)]
            poly(outer,monument if key in LABELS else block)
            stroke(outer+[outer[0]],.54,edge)
            for hole in holes:
                poly(hole,court)
            if key in LABELS:
                label(tuple((min(v)+max(v))/2 for v in zip(*outer)),LABELS[key],
                      'Архитектурный макет. Детали фасада предварительные.')
            for way in tunnels(key):
                path=gate_axis(way)
                stroke([en_point(*p) for p in (path[0],path[-1])],1.77,street)
        from continuous_plan import ADDITIONS, TITLES, STAGES, rings, gates, roads as extensions, gallery, arcade
        from continuous_plan import DECKS, GARDENS, MONUMENT, PATHS, surveyed, shore
        upto=STAGES[-1] if latest in ('Z','L','T','P','V','W','S','X') else latest[-1]
        assert upto in tuple(STAGES)
        for stage in STAGES[:STAGES.index(upto)+1]:
            for ring in shore(stage)[1]:poly([en_point(*v) for v in ring],water)
            if stage=='B':
                for ref,title in GARDENS.items():
                    poly([en_point(*v) for v in surveyed(ref)],park)
                    for path,width in PATHS[ref]:stroke([en_point(*v) for v in path],width/2,street)
                label(en_point(*MONUMENT),'Памятник Екатерине II')
            if stage in DECKS:
                ref,_,_,title,_=DECKS[stage]
                deck=[en_point(*v) for v in surveyed(ref)]
                poly(deck,bridge)
                label(tuple((min(v)+max(v))/2 for v in zip(*deck)),title)
            for title,path,width in extensions(stage):
                line=[en_point(*v) for v in path]
                stroke(line,width/2,street)
                for a,b0 in zip(line,line[1:]):
                    roads.append([title,*project(a),*project(b0)])
            for key in ADDITIONS:
                if key[4]!=stage:continue
                outer,*holes=[[en_point(*v) for v in r] for r in rings(key)]
                poly(outer,monument if key in TITLES else block)
                stroke(outer+[outer[0]],.54,edge)
                for hole in holes:poly(hole,court)
                for path in gates(key):stroke([en_point(*v) for v in path],1.77,street)
                if key in TITLES:
                    label(tuple((min(v)+max(v))/2 for v in zip(*outer)),TITLES[key],
                          'Конец 1917 года. Геометрия и высоты предварительные.')
            if stage=='A':
                stroke([en_point(*v) for v in gallery()],3.75,street)
                stroke([en_point(*v) for v in arcade()],1.3,monument)
        if latest in ('Z','L','T','P','V','W','S','X'):
            from znamenskaya_plan import LOTS as parcels, rings as outlines, gates as portals
            from znamenskaya_plan import CHURCH, MONUMENT as rider, ROADS, SQUARE
            from north_plan import strip
            def line_en(path):
                return [en_point(*p) for p in path]
            poly(line_en(SQUARE),street)
            for title,path,width in ROADS:
                line=line_en(path)
                stroke(line,width/2,street)
                for a,b0 in zip(line,line[1:]):
                    roads.append([title,*project(a),*project(b0)])
            for key in parcels:
                outer,*holes=[line_en(r) for r in outlines(key)]
                poly(outer,monument if key in ('FExtZStation','FExtZHotel','FExtZYusupova') else block)
                stroke(outer+[outer[0]],.54,edge)
                for hole in holes:poly(hole,court)
                for path in portals(key):stroke(line_en(path),1.77,street)
            for pos,length,width in [(CHURCH,20,31),(rider,5,7)]:
                e,n=pos
                poly(line_en(strip([(e-length,n+length*.25),(e+length,n-length*.25)],width)),monument)
            for pos,title in [(CHURCH,'Знаменская церковь'),(rider,'Памятник Александру III'),
                              ((2783,-795),'Николаевский вокзал'),((2810,-646),'Большая Северная гостиница'),
                              ((2131,-511),'Дом Юсуповой'),((1991,-513),'Литейный проспект'),
                              ((2754,-747),'Знаменская площадь')]:
                label(en_point(*pos),title,'Декабрь 1917 года. Реконструкция, размеры уточняются.')
        if latest in ('L','T','P','V','W','S','X'):
            import liteiny_plan as district
            poly(line_en(district.WATER), water)
            for title,path,width in district.ROADS:
                line=line_en(path)
                stroke(line,width/2,street)
                for a,b0 in zip(line,line[1:]):
                    roads.append([title,*project(a),*project(b0)])
            for key in district.LOTS:
                outer,*holes=[line_en(r) for r in district.rings(key)]
                poly(outer,monument if key in district.TITLES else block)
                stroke(outer+[outer[0]],.54,edge)
                for hole in holes:poly(hole,court)
                for path in district.gates(key):stroke(line_en(path),1.77,street)
            for title,pos in district.TITLES.values():
                label(en_point(*pos),title,'Литейная часть, декабрь 1917 года. Реконструкция.')
        if latest in ('T','P','V','W','S','X'):
            import taurida_plan as t
            poly(line_en(t.WATER),water)
            poly(line_en(t.GARDEN),park)
            for x,y,width,height in t.BEDS:
                poly(line_en([(x,y),(x+width,y),(x+width,y+height),(x,y+height)]),edge)
            for p in t.SQUARES:poly(line_en(p),court)
            for p in t.PATHS+t.ALLEYS:stroke(line_en(p),1.6,street)
            for outer,*holes in t.PONDS:
                poly(line_en(outer),water)
                for hole in holes:poly(line_en(hole),park)
            stroke(line_en([(3557,1040),(3557,1087)]),1.59,bridge)
            for title,path,width in t.ROADS:
                line=line_en(path)
                stroke(line,width/2,street)
                for a,b0 in zip(line,line[1:]):roads.append([title,*project(a),*project(b0)])
            for key in t.LOTS:
                outer,*holes=[line_en(r) for r in t.rings(key)]
                poly(outer,monument if key in t.TITLES else block)
                stroke(outer+[outer[0]],.54,edge)
                for hole in holes:poly(hole,court)
                for path in t.gates(key):stroke(line_en(path),1.77,street)
            for title,pos in [*t.TITLES.values(),*t.PLACES]:
                label(en_point(*pos),title,'Декабрь 1917 года. Реконструкция, размеры уточняются.')
        if latest in ('P', 'V', 'W', 'S', 'X'):
            import peterside_plan as side
            poly(line_en(side.WET[2]), water)
            poly(line_en(side.LAND[0]), paper)
            for loop in side.WET[:2]:
                poly(line_en(loop), water)
            for loop, colour in zip(side.LAND[1:], (park, court)):
                poly(line_en(loop), colour)
            for shell, *holes in side.FORT.values():
                poly(line_en(shell), edge)
                for hole in holes:
                    poly(line_en(hole), court)
            for path in side.PATHS:
                stroke(line_en(path), 1.39, street)
            for title, a, b, width in side.BRIDGES.values():
                line = line_en([a, b])
                stroke(line, width/2, bridge)
                roads.append([title, *project(line[0]), *project(line[1])])
            for title, path, width in side.ROADS:
                line = line_en(path)
                stroke(line, width/2, street)
                for a, b in zip(line, line[1:]):
                    roads.append([title, *project(a), *project(b)])
            for group in side.GATES.values():
                for a, b, title in group:
                    stroke(line_en([a, b]), 2.82, street)
            for key in side.LOTS:
                outer, *holes = [line_en(r) for r in side.rings(key)]
                poly(outer, monument if key[5:] in side.TITLES else block)
                stroke(outer+[outer[0]], .54, edge)
                for hole in holes:
                    poly(hole, court)
                for path in side.gates(key):
                    stroke(line_en(path), 1.77, street)
            for title, pos in [*side.TITLES.values(), *side.PLACES]:
                label(en_point(*pos), title, 'Петроградская сторона, декабрь 1917 года. Реконструкция.')
        if latest in ('V','W','S','X'):
            for loop in island.LAND:
                poly(line_en(loop), paper)
            for loop in island.GREEN:
                poly(line_en(loop), park)
            for path in island.PATHS:
                stroke(line_en(path), 1.4, street)
            for title, path, width in island.ROADS:
                line = line_en(path)
                stroke(line, width/2, street)
                for a, b in zip(line, line[1:]):
                    roads.append([title, *project(a), *project(b)])
            for title, a, b, width in island.BRIDGES.values():
                line = line_en([a, b])
                stroke(line, width/2, bridge)
                roads.append([title, *project(line[0]), *project(line[1])])
            for key in island.LOTS:
                outer, *holes = [line_en(r) for r in island.rings(key)]
                poly(outer, monument if key[5:] in island.TITLES else block)
                stroke(outer+[outer[0]], .54, edge)
                for hole in holes:
                    poly(hole, court)
                for path in island.gates(key):
                    stroke(line_en(path), 1.77, street)
            for ring in island.SOURCE['rostral'].values():
                poly(line_en(ring), monument)
            for title, pos in island.PLACES:
                label(en_point(*pos), title, 'Васильевская часть и мосты. Реконструкция на декабрь 1917 года.')
        if latest in ('W','S','X'):
            import density_plan as infill_w
            # Support sheets overlap older streets. Do not paint over their parcels.
            for loop in infill_w.GREEN:
                poly(line_en(loop), park)
            for path in infill_w.PATHS:
                stroke(line_en(path), 1.4, street)
            for title, path, width in infill_w.ROADS:
                line = line_en(path)
                stroke(line, width/2, street)
                for a, b in zip(line, line[1:]):
                    roads.append([title, *project(a), *project(b)])
            for key in infill_w.LOTS:
                outer, *holes = [line_en(r) for r in infill_w.rings(key)]
                poly(outer, monument if key[5:] in infill_w.TITLES else block)
                stroke(outer+[outer[0]], .54, edge)
                for hole in holes:
                    poly(hole, court)
                for path in infill_w.gates(key):
                    stroke(line_en(path), 1.77, street)
            for title, pos in infill_w.PLACES:
                label(en_point(*pos), title, 'Петроград, декабрь 1917 года. Реконструкция, размеры ориентировочные.')
    if include_castle:
        roads.append(['Дворцовая набережная', *project(en_point(*west)), *project(en_point(*east))])
        if latest in ('S','X'):
            import southwest_plan as sw
            for ring in sw.GREEN:
                poly(line_en(ring),park)
            for ring in sw.WATER + [sw.POND[0]]:
                poly(line_en(ring),water)
            for ring in sw.POND[1:]:
                poly(line_en(ring),park)
            for path in sw.PATHS:
                stroke(line_en(path),1.2,street)
            for title,path,width in sw.ROADS:
                line=line_en(path)
                stroke(line,width/2,street)
                for a,b in zip(line,line[1:]):
                    roads.append([title,*project(a),*project(b)])
            for title,a,b,width,_ in sw.BRIDGES.values():
                line=line_en([a,b])
                stroke(line,width/2,bridge)
                if width>4:
                    roads.append([title,*project(line[0]),*project(line[1])])
            for key in sw.LOTS:
                outer,*holes=[line_en(r) for r in sw.rings(key)]
                poly(outer,monument if key[5:] in sw.TITLES else block)
                stroke(outer+[outer[0]],.54,edge)
                for hole in holes:
                    poly(hole,court)
                for path in sw.gates(key):
                    stroke(line_en(path),1.77,street)
            for title,pos in sw.PLACES:
                label(en_point(*pos),title,'Юго-запад Петрограда, декабрь 1917 года. Размеры реконструкции ориентировочные.')
        if latest == 'X':
            import industrial_plan as extension
            for ring in extension.GREEN:
                poly(line_en(ring),park)
            for ring in extension.WATER:
                poly(line_en(ring),water)
            for path in extension.PATHS:
                stroke(line_en(path),1.25,street)
            for path in extension.RAILS:
                stroke(line_en(path),.75,edge)
            for title,path,width in extension.ROADS:
                line=line_en(path)
                stroke(line,width/2,street)
                for a,b in zip(line,line[1:]):
                    roads.append([title,*project(a),*project(b)])
            for title,a,b,width,_ in extension.BRIDGES.values():
                line=line_en([a,b])
                stroke(line,width/2,bridge)
                roads.append([title,*project(line[0]),*project(line[1])])
            import runpy
            districts=runpy.run_path(str(root/'Scripts/Interface/district_layers.py'))
            old_district_lots=districts['replaced']()
            for key in extension.LOTS:
                if key in old_district_lots:continue
                outer,*holes=[line_en(r) for r in extension.rings(key)]
                poly(outer,monument if key in extension.TITLES else block)
                stroke(outer+[outer[0]],.54,edge)
                for hole in holes:poly(hole,court)
                for path in extension.gates(key):stroke(line_en(path),1.77,street)
            if old_district_lots:
                districts['district_plan'](en_point,poly,stroke,block,monument,edge,water,bridge)
            for pier in extension.piers():
                poly(line_en(pier),monument)
            for title,pos in extension.PLACES:
                label(en_point(*pos),title,'Декабрь 1917 года. Реконструкция, размеры ориентировочные.')
            if old_district_lots:
                districts['station_marker'](points)
    if latest=='X':
        # The boulevard joins Senate at its bend. Keep all previously issued street IDs.
        city = root / 'Docs/Historical/FullCity'
        if (city / 'Streets.json').exists():
            sheets = json.loads((city / 'Streets.json').read_text())
            district = json.loads((city / 'SD17.json').read_text())
            vector = lambda coords: [en_point(*p) for p in coords]
            boulevard = sheets['roads']['Guards']
            line = vector(boulevard['axis'])
            stroke(line, boulevard['width']/2, street)
            for a,b in zip(line,line[1:]):
                roads.append([boulevard['name'],*project(a),*project(b)])
            for key in district['new_lots']:
                lot = district['lots'][key]
                if key=='SD17Peter':
                    x,y=lot['center_en']
                    poly(vector([(x-5,y-3),(x+5,y-3),(x+5,y+3),(x-5,y+3)]),monument)
                    label(en_point(x,y),'Медный всадник','Памятник Петру I на Сенатской площади.')
                    continue
                outer,*holes=map(vector,lot['rings_en'])
                poly(outer,block)
                stroke(outer+[outer[0]],.54,edge)
                for hole in holes:poly(hole,court)
                for passage in lot['passages']:stroke(vector(passage['en']),passage['width']/2,street)
    if collect is not None:
        return points, roads
    out=root/'Saved/Interface'
    out.mkdir(exist_ok=True,parents=True)
    data=b''.join(b'\0'+row for row in image)
    (out/'T_CityPlan.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,3,0,0,0))+
        chunk(b'PLTE',bytes.fromhex(''.join(palette)))+chunk(b'IDAT',zlib.compress(data))+chunk(b'IEND',b''))
    atlas_data=dict(origin=origin,span=span,points=points,roads=roads,attribution='© OpenStreetMap contributors · ODbL 1.0')
    if latest in ('W','S','X'):
        # Label anchors only, not administrative boundaries. Map metres east/south.
        atlas_data['districts']=[
            [-1130,-780,'Васильевский остров'],[390,-1990,'Петроградская сторона'],
            [-570,350,'Адмиралтейская часть'],[480,390,'Казанская часть'],
            [1930,-420,'Литейная часть'],[3250,100,'Пески'],[4050,-1190,'Смольный']]
    if latest in ('S','X'):
        atlas_data['districts'].append([-1460,1460,'Коломна'])
    if latest=='X':
        atlas_data['districts'].extend([list(project(en_point(x,y)))+[name] for name,x,y in (
            ('Выборгская сторона',1790,3410),('Нарвская часть',-1880,-3720),
            ('Петергофский участок',-3050,-5720),('Торговый порт',-3850,-3400))])
    # One bit per printed pixel. Blank paper still requires a real, loaded support in UE.
    # Never infer water or building interiors from the compressed display texture.
    table=bytes(49 if i in (water,block,edge,monument) else 48 for i in range(256))
    assert size%8 == 0
    mask=b''.join(int(row.translate(table),2).to_bytes(size//8,'big') for row in image)
    atlas_data.update(maskSize=size,blocked=base64.b64encode(zlib.compress(mask)).decode('ascii'))
    (out/'Atlas.json').write_text(json.dumps(atlas_data,ensure_ascii=False,indent=1)+'\n')
    print('CITY_ATLAS',len(points),len(roads))
if __name__=='__main__':build('--legacy' not in sys.argv)
