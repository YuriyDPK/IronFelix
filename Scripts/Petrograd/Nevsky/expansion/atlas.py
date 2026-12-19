"""Generate read-only review sheets and a supplementary register. Python 3.9+."""
import csv
from html import escape
import json
import math

from survey import HERE, sites, ATTR
from geography import local, unreal_cm, ORIGIN, area
from routes import network, routes

OUT = HERE.parents[3]/'Docs'/'Historical'
VIEWS = {
    'A': ('Центр Петрограда', (-745,-930,1810,1280)),
    'I': ('Исаакиевский сектор', (-720,-890,485,210)),
    'C': ('Михайловская площадь и сад', (635,-370,1580,555)),
    'D': ('Инженерный замок и Летний сад', (615,-50,1825,1290))}
KEYS = 'I01 I02 I03 I04 I05 I12 C01 C02 C03 C04 D01 D02 D03 D05'.split()
COLORS = {'landmark':'#ad4126','park':'#9db391','monument':'#704231','bridge':'#c59150',
          'water':'#7eb4c9','building':'#d99b76','hold':'#ead7ae','exclude':'#eee1c9'}
INK, PAPER, RED = '#17383f','#faf7ee','#a9422b'


def game_cm(anchor):
    # build.xyz(x - 200, y - 26, 0), with the same Y reflection as the FBX importer.
    a = math.radians(13.3)
    east, north = local(anchor)
    return [round(100 * v, 3) for v in (
        north + math.sin(a)*200 + math.cos(a)*26,
        east - math.cos(a)*200 + math.sin(a)*26)]


def load():
    with (HERE/'sources.tsv').open(encoding='utf-8') as f:
        refs = {r['id']:r for r in csv.DictReader(f,delimiter='\t')}
    data = json.loads((HERE/'survey.geojson').read_text())
    fs = data['features']
    old = [f for file in ('modern','east','palace')
           for f in json.loads((HERE.parent/(file+'.geojson')).read_text())['features']]
    protected = {k for f in old for k in f['properties']['osm']}
    rows = {}
    objects = {f['id']:f for f in fs if f['properties']['layer']=='site'}
    for s in sites():
        key = s['id']
        f = objects[key]
        g,p = f['geometry'],f['properties']
        if key in rows or s['osm']!=p['osm'] or s['osm'] in protected:
            raise ValueError('Key mismatch or protected site '+key)
        if set(s['sources'].split()) - set(refs):
            raise ValueError('Missing source '+key)
        ring = [g['coordinates']] if g['type']=='Point' else g['coordinates'][0]
        anchor = [(min(a)+max(a))/2 for a in zip(*ring)]
        extent = [round(max(a)-min(a),1) for a in zip(*map(local,ring))]
        rows[key] = dict(s,reference_wgs84=[round(x,8) for x in anchor],
                         reference_local_ne_cm=list(unreal_cm(anchor,0)[:2]),
                         reference_ue_xy_cm=game_cm(anchor),
                         modern_bbox_en_m=extent if len(ring)>1 else None,
                         modern_area_m2=round(sum(map(area,g['coordinates'])),1) if len(ring)>1 else None,
                         modern_levels=p['modern_levels'], modern_height=p['modern_height'],
                         modern_address=p['address'], historical_height_m=101.5 if key=='I01' else None,
                         historical_levels=None, elevation_m=None)
    return rows,refs,data,old,list(routes(fs))


def sheet(code,rows,fs,old,roads):
    title,(x0,y0,x1,y1) = VIEWS[code]
    scale = min(926/(x1-x0),776/(y1-y0))
    def xy(p):
        return 503+(p[0]-(x0+x1)/2)*scale,500-(p[1]-(y0+y1)/2)*scale
    def line(points):
        return 'M'+' '.join('%.1f,%.1f'%xy(p) for p in points)
    def shape(f):
        g=f['geometry']
        if g['type']=='Polygon':
            return ''.join(line(map(local,r))+'Z' for r in g['coordinates'])
        if g['type']=='Point':
            return line([local(g['coordinates'])])+'h.1'
        return line(map(local,g['coordinates']))
    out = []
    add = out.append
    def label(x,y,t,size=15,color=INK,bold=400,extra=''):
        add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" font-weight="{bold}" {extra}>{escape(str(t))}</text>')
    add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 980" width="1440" height="980" font-family="Arial,sans-serif"><title>{title}</title>')
    add('<defs><clipPath id="frame"><rect x="30" y="106" width="948" height="790"/></clipPath></defs>')
    add(f'<rect width="1440" height="980" fill="{PAPER}"/><rect x="30" y="106" width="948" height="790" fill="#efeade"/>')
    label(32,34,'IRONFELIX    /    ПЕТРОГРАД    +    1917                                     ПЛАН РАСШИРЕНИЯ    •    '+code,14,RED,700)
    label(30,81,title,38,INK,700)
    label(1410,53,'ДЕКАБРЬ   /   1917',18,INK,700,'text-anchor="end"')
    label(1410,78,'Согласование географии   •   1:1 в координатах UE',15,INK,400,'text-anchor="end"')
    add('<g clip-path="url(#frame)" stroke-linejoin="round" fill-rule="evenodd">')
    step = 250 if code=='A' else 100
    grid = ''.join(line([(x,y0-500),(x,y1+500)]) for x in range(-1000,2250,step))
    grid += ''.join(line([(x0-500,y),(x1+500,y)]) for y in range(-1000,1550,step))
    add(f'<path d="{grid}" fill="none" stroke="#ded8ca" stroke-width=".8"/>')
    context=''.join(shape(f) for f in fs if f['properties']['layer']=='context')
    add(f'<path class="today" d="{context}" fill="none" stroke="#cbc4b4" stroke-width=".85"/>')
    for f in old:
        g=f['geometry']
        if g['type']=='Polygon':
            add(f'<path d="{shape(f)}" fill="#98a5a6" stroke="#697f85" stroke-width=".7"/>')
    for layer,color,w in [('road','#fffdf9',3.3),('bank','#5594ab',1.8)]:
        path=''.join(shape(f) for f in fs if f['properties']['layer']==layer)
        add(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{w}"/>')
    present = {f['id']:f for f in fs if f['id'] in rows}
    for key in sorted(rows,key=lambda k: rows[k]['kind']!='park'):
        r=rows[key]
        kind=r['kind']
        style='stroke-dasharray="3 3"' if kind in ('hold','exclude') else ''
        edge='#98724a' if kind in ('hold','exclude') else '#506758'
        add(f'<path data-key="{key}" d="{shape(present[key])}" fill="{COLORS[kind]}" stroke="{edge}" {style} stroke-width="1"><title>{escape(r["title"])}</title></path>')
    if code in ('C','D'):
        for layer,color in [('path','#f2efdd'),('fence','#3e6855')]:
            path=''.join(shape(f) for f in fs if f['properties']['layer']==layer)
            add(f'<path class="today" d="{path}" stroke="{color}" stroke-width="1.25" stroke-dasharray="3 3" fill="none"/>')
    coords,_ = network(fs)
    for r in roads:
        color = '#3e5a67' if r['id']=='LINK' else '#006d71'
        add(f'<path data-route="{r["id"]}" d="{line(coords[n] for n in r["nodes"])}" stroke="{color}" fill="none" stroke-width="3.3" stroke-linecap="round"><title>{r["title"]}</title></path>')
    # Label positions are editorial, independent of geometry.
    captions = {
        'I':[(-110,-268,-36,'ул. Гоголя'),(159,-242,-42,'Морская ул.'),(41,-275,53,'Гороховая ул.'),
             (-231,-273,-89,'Вознесенский пр.'),(178,-451,-61,'Мойка'),(-368,-251,-35,'Адмиралтейство'),
             (-502,-481,0,'Исаакиевская пл.'),(-61,-613,0,'Мариинская пл.'),(200,-27,13,'Невский пр.')],
        'C':[(1022,-177,76,'Михайловская ул.'),(1224,55,14,'Инженерная ул.'),(1343,193,-83,'Садовая ул.'),
             (813,207,-78,'Екатерининский канал'),(1112,480,12,'Мойка'),(1178,-280,13,'Невский пр.')],
        'D':[(1496,802,69,'Фонтанка'),(1104,785,-72,'Лебяжья канавка'),(1050,424,13,'Мойка'),
             (1432,1215,0,'Нева'),(1345,197,-83,'Садовая ул.')],
        'A':[(608,-102,13,'Невский пр.'),(-431,-130,-35,'Адмиралтейство'),(388,336,-30,'Дворцовая пл.'),
             (491,619,-28,'Нева'),(1523,802,69,'Фонтанка'),(269,-430,-50,'Мойка')]}
    for e,n,angle,text in captions[code]:
        x,y=xy((e,n))
        label(x,y,text,15,'#354e53',600,f'transform="rotate({angle} {x} {y})" paint-order="stroke" stroke="#faf7ee" stroke-width="4" text-anchor="middle"')
    # Displace callouts, never the source geometry.
    keys = KEYS if code=='A' else [k for k in rows if k.startswith(code)]
    used=[]
    for k in keys:
        sx,sy=xy(local(rows[k]['reference_wgs84']))
        options=[(sx+d*math.cos(t*math.pi/8),sy+d*math.sin(t*math.pi/8)) for d in range(0,125,8) for t in range(16)]
        x,y=next((x,y) for x,y in options if 51<x<955 and 123<y<877 and
                 all(abs(x-a)>40 or abs(y-b)>25 for a,b in used))
        used.append((x,y))
        color = RED if rows[k]['kind']=='landmark' else INK
        if rows[k]['kind'] in ('hold','exclude'):
            color='#906633'
        add(f'<g data-key="{k}"><path stroke="{color}" stroke-width="1.4" d="M{sx:.1f} {sy:.1f}L{x:.1f} {y:.1f}"/><rect x="{x-18:.1f}" y="{y-11:.1f}" width="36" height="22" rx="4" fill="{color}" stroke="#fff"/>')
        label(x,y+4.5,k,13,'white',700,'text-anchor="middle"')
        add('</g>')
    add('</g><path d="M58 138l-8 22 8-4 8 4Z" fill="#17383f"/>')
    label(58,132,'С',14,INK,700,'text-anchor="middle"')
    length = 500 if code=='A' else 200
    add(f'<path d="M55 873v-8h{scale*length:.1f}v8" stroke="{INK}" stroke-width="3" fill="none"/>')
    label(56,854,f'{length} м    /    сетка {step} м',14,INK,700)
    label(1003,126,'ОПОРНЫЕ ОБЪЕКТЫ' if code=='A' else 'РЕЕСТР    /    '+str(len(keys)),15,RED,700)
    for i,k in enumerate(keys):
        y=160+i*(34 if code=='A' else 29)
        r=rows[k]
        c = '#906633' if r['kind'] in ('hold','exclude') else RED if r['kind']=='landmark' else INK
        add(f'<g data-key="{k}"><rect x="998" y="{y-17}" width="429" height="24" fill="transparent"/>')
        label(1003,y,k,15,c,700)
        label(1051,y,r['title'],14 if len(r['title'])>36 else 16,c,700 if r['kind']=='landmark' else 400)
        add('</g>')
    if code=='A':
        label(1003,688,f'ЛИСТЫ    /    {len(rows)} ПОЗИЦИЙ',15,RED,700)
        for i,k in enumerate('ICD'):
            label(1003,727+i*34,k+'    '+VIEWS[k][0],18,INK,700)
    label(1003,854,'Коричневые номера — отложить или исключить.',15)
    label(1003,880,'Тонкие контуры и пунктир — современный фон.',15)
    for x,c,t in [(32,'#98a5a6','Принято'),(191,RED,'Доминанты'),(368,'#9db391','Сады и поле'),(565,'#5594ab','Берега'),(722,'#006d71','Коридоры проверки')]:
        add(f'<rect x="{x}" y="918" width="25" height="12" fill="{c}"/>')
        label(x+35,930,t,16)
    label(32,961,'Подоснова © OpenStreetMap contributors · ODbL 1.0   /   Суворин и «Маяк», 1917   /   Покрытие выборочное. Привязка современной геометрии, исторические размеры требуют сверки.',14)
    add('</svg>')
    return ''.join(out)


def build():
    rows,refs,data,old,roads=load()
    index=dict(epoch='Конец декабря 1917 года по старому стилю',origin_lon_lat=ORIGIN, origin_ue_xy_cm=game_cm(ORIGIN),
               attribution=ATTR, sources=data['sources'], references=refs, sites=rows, corridors=roads)
    def save(name,text):
        (OUT/name).write_text(text.rstrip()+'\n',encoding='utf-8')
    save('Expansion_register.json',json.dumps(index,ensure_ascii=False,indent=2))
    sheets={code:sheet(code,rows,data['features'],old,roads) for code in VIEWS}
    for code,svg in sheets.items():
        save('Expansion_'+code+'.svg',svg)
    template=(HERE/'review.html').read_text(encoding='utf-8')
    save('Expansion_1917.html',template.replace('/*DATA*/',json.dumps([index,sheets],ensure_ascii=False).replace('</','<\\/')))


if __name__=='__main__':
    build()
