"""Rebuild the modern survey from two OSM map exports. Never writes to Content."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from geography import assemble, orient, local
from plan_geometry import inside

BBOX = {'isaac': '30.2940,59.9265,30.3215,59.9378', 'mikhail': '30.3200,59.9330,30.3460,59.9480'}
WATER = {'1201708': 'Мойка', '1201709': 'Фонтанка', '3298111': 'Екатерининский канал'}
NAMES = {'Большая Морская улица': 'Морская улица', 'Малая Морская улица': 'улица Гоголя',
         'площадь Искусств': 'Михайловская площадь', 'набережная канала Грибоедова': 'наб. Екатерининского канала',
         'Ново-Конюшенный мост': 'мост Храма Воскресения Господня',
         'Зелёный мост': 'Полицейский мост'}
# Limits of the two survey sheets, metres east and north of the project anchor.
SHEETS = {'isaac': (-690, -880, 480, 320), 'mikhail': (645, -420, 1790, 1250)}
ATTR = '© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright'


def sites():
    with (HERE/'sites.tsv').open(encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def survey(folder):
    features, sources, seen = [], {}, set()

    def add(key, kind, geom, coords, **meta):
        if key in seen:
            return
        seen.add(key)
        features.append(dict(type='Feature', id=key, properties=dict(layer=kind, **meta),
                             geometry=dict(type=geom, coordinates=coords)))

    for sheet, bbox in BBOX.items():
        path = folder / (sheet + '.osm')
        root = ET.parse(path)
        bounds = root.find('bounds')
        if list(map(float,bbox.split(','))) != [float(bounds.get(k)) for k in ('minlon','minlat','maxlon','maxlat')]:
            raise ValueError('Wrong extract: '+sheet)
        sources[sheet] = dict(url='https://api.openstreetmap.org/api/0.6/map?bbox='+bbox,
                              sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        obj = {e.tag[0]+e.get('id'): e for e in root.getroot() if e.get('id')}
        nodes = {k[1:]: (float(o.get('lon')), float(o.get('lat'))) for k,o in obj.items() if k[0]=='n'}
        def way(key):
            return [nodes[n.get('ref')] for n in obj[key].findall('nd')]

        def rings(key, role):
            if key[0]=='w':
                return [way(key)] if role=='outer' else []
            return assemble([way('w'+m.get('ref')) for m in obj[key].findall('member') if m.get('role')==role])

        def tags(key):
            return {t.get('k'): t.get('v') for t in obj[key].findall('tag')}

        gardens = []
        for row in sites():
            ref = row['osm']
            if (row['id'][0]=='I') != (sheet=='isaac'):
                continue
            t = tags(ref)
            meta = dict(osm=ref, modern_levels=t.get('building:levels'), modern_height=t.get('height'),
                        address=' '.join(filter(None,[t.get('addr:street'),t.get('addr:housenumber')])))
            if ref.startswith('n'):
                add(row['id'],'site','Point',nodes[ref[1:]],**meta)
            else:
                outer, = rings(ref,'outer')
                holes = rings(ref,'inner')
                if any(not inside(local(h[0]),list(map(local,outer[:-1]))) for h in holes):
                    raise ValueError(ref)
                add(row['id'],'site','Polygon',[orient(outer,True)]+[orient(h,False) for h in holes],**meta)
                if row['id'] in ('C03','D03'):
                    gardens.append((row['id'],list(map(local,outer[:-1]))))
        left,bottom,right,top = SHEETS[sheet]
        def on_sheet(p):
            x,y = local(p)
            return left-50<x<right+50 and bottom-50<y<top+50
        for rid, name in WATER.items():
            if 'r'+rid not in obj:
                continue
            for m in obj['r'+rid].findall('member'):
                wid = 'w'+m.get('ref')
                if wid in obj and any(map(on_sheet,way(wid))):
                    add('bank-'+wid,'bank','LineString',way(wid),name=name,osm=wid,relation='r'+rid)
        # Modern block context is disabled for modelling. Never publish owners or raw API metadata.
        protected = {r['osm'] for r in sites()}
        for name in ('east','modern','palace'):
            for f in json.loads((HERE.parent/(name+'.geojson')).read_text())['features']:
                protected.update(f['properties']['osm'])
        for k,o in obj.items():
            if k.startswith('n') or k in protected or not tags(k).get('building'):
                continue
            if k.startswith('r') and (tags(k).get('type')!='multipolygon' or
                any('w'+m.get('ref') not in obj for m in o.findall('member'))):
                continue
            for i,ring in enumerate(rings(k,'outer')):
                if ring[0]!=ring[-1] or not on_sheet(ring[0]):
                    continue
                add(f'context-{k}-{i}','context','LineString',ring,osm=k)
        for k,o in obj.items():
            if not k.startswith('w'):
                continue
            t = tags(k)
            h = t.get('highway')
            if not h and t.get('barrier')!='fence':
                continue
            points = way(k)
            if not any(map(on_sheet,points)):
                continue
            name = t.get('name','')
            if h in ('primary','secondary','tertiary','primary_link','secondary_link','tertiary_link',
                     'residential','unclassified','living_street','pedestrian') and t.get('area')!='yes':
                if name == '2-й Садовый мост':
                    continue
                add('road-'+k,'road','LineString',points,name=NAMES.get(name,name),osm=k,
                    nodes=[int(n.get('ref')) for n in o.findall('nd')])
            elif h in ('footway','path','steps') or t.get('barrier')=='fence':
                for garden, ring in gardens:
                    if inside(local(points[len(points)//2]),ring) or local(points[0]) in ring:
                        add('detail-'+k,'fence' if not h else 'path','LineString',points,osm=k,garden=garden)
    return dict(type='FeatureCollection', attribution=ATTR, sources=sources, features=features)


if __name__ == '__main__':
    target = Path(sys.argv[2])
    data = survey(Path(sys.argv[1]))
    with target.open('x',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,separators=(',',':'))
        f.write('\n')
