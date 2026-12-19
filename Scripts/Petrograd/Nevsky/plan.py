"""Build a read-only approval sheet, address register and source catalogue."""
from html import escape
import json
import math
from geography import ROOT, area, load, local, read_features, unreal_cm

DOCS = ROOT.parents[2] / 'Docs' / 'Historical'
ANGLE = math.radians(13.3)
SCALE = 3.05
PAPER = '#f9f6ec'
INK = '#173945'
RUST = '#a13f25'


def drawing(point):
    east, north = local(point)
    c, s = math.cos(ANGLE), math.sin(ANGLE)
    return c*east-s*north, -s*east-c*north


def screen(point):
    x, y = drawing(point)
    return round(218+SCALE*x, 2), round(444+SCALE*y, 2)


def register(features, history, architecture, sources):
    fronts = {k for k,f in features.items() if f['properties']['layer']=='front'}
    if fronts != history.keys() or fronts != architecture.keys():
        raise ValueError('Address catalogues and geometry disagree')
    rows = []
    for key in sorted(fronts):
        address, name, note, grade, refs = history[key]
        levels, roof, character = architecture[key]
        if not set(refs) <= sources.keys():
            raise ValueError(key)
        feature = features[key]
        rings = feature['geometry']['coordinates']
        # A reproducible drawing anchor, not a doorway or a cadastral measurement.
        even = int(key[4:6]) % 2 == 0
        baseline = 13 if even else 39
        edge = [p for p in rings[0] if abs(drawing(p)[1]-baseline)<1.5]
        start, end = min(edge,key=drawing), max(edge,key=drawing)
        if start==end:
            raise ValueError('Check front interval for '+key)
        mid = [round((a+b)/2,8) for a,b in zip(start,end)]
        properties = feature['properties']
        osm = properties['osm'][0]
        rows.append(dict(id=key,address='Невский проспект, '+address, name=name,
            anchor_lon_lat=mid, ue_reference_cm=unreal_cm(mid,0),
            modern=dict(osm_url='https://www.openstreetmap.org/'+('way/' if osm[0]=='w' else 'relation/')+osm[1:],
                        address=properties['modern_address'], levels=properties['modern_levels'],
                        area_m2=round(sum(map(area,rings)),1), holes=len(rings)-1,
                        frontage_chord_m=round(math.dist(local(start),local(end)),1)),
            historical=dict(confidence=grade, note=note, sources=refs,
                            status='vacant_candidate' if key=='NEV-14' else 'front_candidate'),
            architecture=dict(floors=levels,height_m=None,storey_heights_m=None,
                              roof=roof,features=character,window_axes=None,door_locations=None)))
    return rows


def svg(features, rows):
    out = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1720" height="1000" viewBox="0 0 1720 1000" lang="ru">
<title>Невский проспект. Географическая основа и исторические поправки к 1917 году</title>
<defs>
<pattern id="grid" width="76.25" height="76.25" x="218" y="444" patternUnits="userSpaceOnUse">
<path d="M76.25 0H0V76.25" fill="none" stroke="#dfddcf" stroke-width="1"/></pattern>
<pattern id="gap" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
<rect width="10" height="10" fill="#fff5df"/><path d="M0 0V10" stroke="#cb845d" stroke-width="3"/></pattern>
<clipPath id="frame"><rect x="46" y="150" width="1628" height="731"/></clipPath>
</defs>
<style>text{font-family:Helvetica,Arial,sans-serif;fill:#173945}.display{font-family:Georgia,serif}.house:hover .mass,.house:focus .mass,.house.selected .mass{fill:#dfb478;stroke:#9b471c}#NEV-14.selected .mass{fill:url(#gap)}.house{cursor:pointer;outline:none}.house:hover circle,.house.selected circle{fill:#9d3e25}</style>
<rect width="1720" height="1000" fill="#f9f6ec"/>
<rect x="46" y="150" width="1628" height="731" fill="url(#grid)"/>
<g clip-path="url(#frame)">''']
    add = out.append

    def label(x,y,t,size=17,anchor='start',color=INK,extra=''):
        add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" style="fill:{color}" {extra}>{escape(t)}</text>')

    def path(g):
        poly = g['type']=='Polygon'
        rings = g['coordinates'] if poly else [g['coordinates']]
        return ' '.join('M'+' L'.join('%s,%s'%screen(p) for p in ring)+(' Z' if poly else '') for ring in rings)

    def layer(kinds,attrs):
        for f in features.values():
            if f['properties']['layer'] in kinds:
                add(f'<path d="{path(f["geometry"])}" {attrs}/>')

    layer(['river'],'fill="#afd3d6" stroke="#4e858e" stroke-width="2"')
    layer(['bridge'],'fill="#e1dfcb" stroke="#385561" stroke-width="3"')
    roads = ['nevsky','bolshaya','malaya','admiralty','kirpichny','quay']
    layer(roads,'fill="none" stroke="#e5deca" stroke-width="10" stroke-linejoin="round"')
    layer(roads,'fill="none" stroke="#918675" stroke-width="1.5" stroke-dasharray="7 5"')
    layer(['sidewalk'],'fill="none" stroke="#3b8a80" stroke-linejoin="round" stroke-width="2.4"')
    for row in rows:
        key = row['id']
        n = row['address'].split(', ')[1].split('/')[0]
        color = 'url(#gap)' if n=='14' else ('#e5c4a4' if row['historical']['confidence']=='C' else '#bccac5')
        edge = RUST if row['historical']['confidence']=='C' else INK
        x,y = screen(row['anchor_lon_lat'])
        y += 24 if int(key[4:6])%2 else -24
        add(f'<g class="house" id="{key}" tabindex="0" role="button" aria-label="{escape(row["address"])}"><title>{escape(row["address"]+" · "+row["name"])}</title>')
        add(f'<path class="mass" d="{path(features[key]["geometry"])}" fill="{color}" stroke="{edge}" fill-rule="evenodd" stroke-width="1.65" stroke-linejoin="round"/>')
        add(f'<circle cx="{x}" cy="{y}" r="{21 if n=="7–9" else 16}" fill="{edge}"/>')
        label(x,round(y+6,1),n,16 if n=='7–9' else 17,'middle',PAPER,'font-weight="bold"')
        add('</g>')
    add('</g><rect x="46" y="150" width="1628" height="731" fill="none" stroke="#bdbbab"/>')
    label(46,45,'IRONFELIX    /    ПЕТРОГРАД     •     1917',17,'start',RUST,'letter-spacing="3" font-weight="bold"')
    label(44,110,'Невский проспект',57,extra='class="display"')
    label(1674,62,'ЛИСТ  01     /     ПЛАН  B',17,'end',RUST,'letter-spacing="2"')
    label(1674,108,'От Адмиралтейского проспекта до Мойки',27,'end')
    add('<rect x="578" y="512" width="448" height="25" fill="#f9f6ec"/>')
    label(802,531,'Н  Е  В  С  К  И  Й       П  Р  О  С  П  Е  К  Т',19,'middle',INK,'font-weight="bold"')
    label(612,284,'Ч Ё Т Н А Я    С Т О Р О Н А',15,'middle','#506c6e')
    label(199,259,'Дворцовая площадь',17,'middle')
    label(155,377,'Адмиралтейский пр.',17,'middle',INK,'transform="rotate(-50 155 377)"')
    label(647,809,'ул. Гоголя',19,'middle')
    label(647,832,'ныне Малая Морская',15,'middle')
    label(820,862,'Кирпичный пер.',16,'middle','#5c655c')
    label(966,800,'Морская ул.',19,'middle')
    label(966,821,'ныне Большая Морская',15,'middle')
    label(1255,238,'К арке Главного штаба',16,'middle')
    label(1513,350,'М О Й К А',19,'middle',INK,'transform="rotate(-102 1513 350)"')
    label(1515,674,'ПОЛИЦЕЙСКИЙ',12,'middle',INK,'font-weight="bold"')
    label(1515,695,'МОСТ',15,'middle',INK,'font-weight="bold"')
    label(1515,718,'ныне Зелёный',14,'middle')
    label(1610,794,'наб. Мойки',16,'middle',INK,'transform="rotate(-78 1610 794)"')
    add('<g fill="none" stroke="#455d62" stroke-width="1.4"><path d="M1523 651L1531 581"/><path d="M665 787L724 631"/><path d="M992 779L1124 727"/><path d="M1202 252L1176 302"/></g>')
    label(947,216,'№14   /   Пустырь',21,'middle',RUST,'font-weight="bold"')
    label(947,242,'Границы требуют сверки',16,'middle',RUST)
    add('<path d="M947 255L881 312" fill="none" stroke="#a13f25" stroke-width="1.8"/>')
    add('<g transform="translate(113 772) rotate(-13.3)"><path d="M0 -42L-12 11 0 2 12 11Z" fill="#173945"/><path d="M0 -32V0L9 7Z" fill="#f9f6ec"/></g>')
    label(99,711,'С',20,'middle',INK,'font-weight="bold"')
    add('<path d="M90 834H395" stroke="#173945" stroke-width="8"/><path d="M166.25 834H242.5M318.75 834H395" stroke="#f9f6ec" stroke-width="5"/>')
    for x,s in [(90,'0'),(166.25,'25'),(242.5,'50'),(395,'100 м')]:
        label(x,863,s,15,'middle')
    for x,c,t in [(48,'#bccac5','Современный контур'),(337,'#e5c4a4','Спорная реконструкция'),(658,'url(#gap)','Без здания в 1917 г. — гипотеза')]:
        add(f'<rect x="{x}" y="908" width="24" height="17" stroke="#455d62" fill="{c}"/>')
        label(x+35,923,t,17)
    for x,c,t in [(1050,'#3b8a80','Ось тротуара'),(1290,'#918675','Ось пути или проезжей части')]:
        add(f'<path d="M{x} 917h31" stroke="{c}" stroke-width="3"/>')
        label(x+43,923,t,17)
    label(46,972,'Метрическая основа 1:1   /   Сетка 25 м   /   Поворот листа 13,3°   /   Границы дворов и кромки улиц 1917 года не установлены.',16)
    label(1674,972,'© OpenStreetMap contributors  ·  ODbL 1.0',16,'end')
    return '\n'.join(out+['</svg>'])


def build():
    features = read_features(load('modern.geojson'))
    sources = load('sources.json')
    rows = register(features,load('history.json'),load('architecture.json'),sources)
    sheet = svg(features,rows)
    (DOCS / 'Nevsky_plan.svg').write_text(sheet,encoding='utf-8')
    (DOCS / 'buildings.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

    template = (ROOT / 'review.html').read_text(encoding='utf-8')
    for key, data in [('ROWS',rows),('SOURCES',sources)]:
        template = template.replace('@@'+key+'@@',json.dumps(data,ensure_ascii=False).replace('<',r'\u003c'))
    (DOCS / 'Nevsky_1917.html').write_text(template.replace('@@SVG@@',sheet),encoding='utf-8')
    catalogue = ['# Источники Невского', '',
                 'Дата обращения ко всем записям — 19.12.2026. Дата в строке относится к документу или указанному событию. Прочерк означает, что дата не установлена. Для источников без открытой лицензии приведены ссылки и наблюдения. Права на изображения не передаются.', '',
                 '| Код | Источник | Дата | Лицензия | Что можно проверить |',
                 '|---|---|---|---|---|']
    for code,(title,date,url,license_name,scope) in sources.items():
        catalogue.append(f'| {code} | [{title}]({url}) | {date or "—"} | {license_name or "Не установлена"} | {scope} |')
    (DOCS / 'sources.md').write_text('\n'.join(catalogue)+'\n',encoding='utf-8')


if __name__ == '__main__':
    build()
