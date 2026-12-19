"""Offline geographical input for the Petrograd generator. No Unreal imports or writes."""
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
ORIGIN = (30.3122811, 59.9372941)
BBOX = '30.3110,59.9340,30.3237,59.9390'
# Explicit project identities. Addresses and OSM IDs may change independently.
FRONTS = {
    '01':'r1027340', '03':'r1027336', '05':'r1027334', '07-09':'w66233044',
    '11':'r7087430', '13':'r419768', '15':'r7087428',
    '02':'w102253360', '04':'w102253092', '06':'r1453434', '08':'r20269380',
    '10':'r20269374', '12':'r20269375', '14':'r20269372', '16':'r7087429', '18':'w102157005'
}
# Selected source segments, never extruded or interpreted as historic kerbs.
LINES = {
    'nevsky': [145013001,150184631,150362983,143519879,416550446,1391470273,416550447,
               143525641,218481769,583589062,143525635,143519863,372364566,372364568,
               766029014, (766029013,-2,None)],
    'admiralty':[145012991,145012988],
    'malaya':[218513825,850486218,148613749],
    'bolshaya':[321360963,148192861,555386231],
    'kirpichny':[1465673426,143726154],
    'quay':[(109862301,1,None),733958344,(746648368,0,6),(1577261399,1,None)],
    'sidewalk':[364429149,1444373629,(1042548954,7,None),(148644890,0,11),
                (285651946,1,None),1042548955,372364563,372364571,1004507755,146869779,
                1331424700,1331424701,733958334,733958335,353074206,(243836371,0,3),
                (353074205,11,None),(234026869,12,None)]
}


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def earth(point):
    lon, lat = map(math.radians, point)
    e2 = 6.6943799901413165e-3
    r = 6378137 / math.sqrt(1 - e2 * math.sin(lat)**2)
    return (r*math.cos(lat)*math.cos(lon), r*math.cos(lat)*math.sin(lon), r*(1-e2)*math.sin(lat))


def local(point):
    """WGS84 ellipsoid at zero height -> east, north in tangent metres."""
    lon, lat = map(math.radians, ORIGIN)
    x, y, z = (u-v for u,v in zip(earth(point), earth(ORIGIN)))
    return (-x*math.sin(lon) + y*math.cos(lon),
            z*math.cos(lat) - math.sin(lat)*(x*math.cos(lon) + y*math.sin(lon)))


def unreal_cm(point, elevation_m):
    east, north = local(point)
    return tuple(round(100*v, 3) for v in (north, east, elevation_m))


def area(ring):
    pts = list(map(local, ring))
    return sum(a*d-b*c for (a,b),(c,d) in zip(pts,pts[1:]))/2


def assemble(parts):
    """Join OSM member ways in any order/direction. Reject ambiguous topology."""
    pending = [list(p) for p in parts]
    result = []
    while pending:
        chain = pending.pop()
        while chain[-1] != chain[0]:
            candidates = [i for i,p in enumerate(pending) if chain[-1] in (p[0],p[-1])]
            if len(candidates) != 1:
                raise ValueError('Broken or branched ring')
            p = pending.pop(candidates[0])
            if p[-1] == chain[-1]:
                p.reverse()
            chain.extend(p[1:])
        result.append(chain)
    return result


def orient(ring, outer):
    if len(set(ring)) < 3 or ring[0] != ring[-1] or abs(area(ring)) < .001:
        raise ValueError('Invalid polygon')
    return ring if (area(ring)>0) == outer else ring[::-1]


def extract(path):
    tree = ET.parse(path)
    nodes = {n.get('id'):(float(n.get('lon')),float(n.get('lat'))) for n in tree.findall('node')}
    objects = {o.tag[0]+o.get('id'):o for o in tree.getroot() if o.tag in ('way','relation')}
    features = []

    def way(i):
        return [nodes[n.get('ref')] for n in objects['w'+str(i)].findall('nd')]

    def feature(uid, kind, shape, coords, refs):
        props = {'layer':kind, 'osm':refs}
        if kind == 'front':
            tags = {t.get('k'):t.get('v') for t in objects[refs[0]].findall('tag')}
            props.update(modern_levels=tags.get('building:levels'), modern_height=tags.get('height'),
                         modern_address=' '.join(tags.get(k,'') for k in ('addr:street','addr:housenumber')))
        features.append(dict(type='Feature', id=uid, properties=props,
                             geometry=dict(type=shape, coordinates=coords)))

    for code, ref in [*FRONTS.items(),('bridge','r5536932')]:
        if ref.startswith('r'):
            members = objects[ref].findall('member')
            def rings(role):
                return assemble([way(m.get('ref')) for m in members if m.get('role')==role])
            outer, = rings('outer')
            holes = rings('inner')
        else:
            outer, holes = way(ref[1:]), []
        feature('NEV-'+code, 'bridge' if code=='bridge' else 'front', 'Polygon',
                [orient(outer,True)]+[orient(h,False) for h in holes], [ref])
    for layer, segments in LINES.items():
        for segment in segments:
            i,a,b = segment if isinstance(segment,tuple) else (segment,0,None)
            feature(f'{layer}-{i}',layer,'LineString',way(i)[a:b],['w'+str(i)])
    # Keep both surveyed bank polylines. End caps are only the limits of the drawing.
    left_ids = [1165110168,1165110162,1164402340,1164402339]
    left = way(left_ids[0])[1:]
    for i in left_ids[1:]:
        assert left[-1]==way(i)[0]
        left.extend(way(i)[1:])
    east_ids = [1165156949,1165156947,1165156948,244094184]
    right = way(east_ids[0])[1:]
    for i in east_ids[1:]:
        assert right[-1]==way(i)[0]
        right.extend(way(i)[1:])
    right = right[:-1]
    feature('moika','river','Polygon',[orient(left+right+[left[0]],True)],
            ['w'+str(i) for i in left_ids+east_ids])
    return dict(type='FeatureCollection', attribution='© OpenStreetMap contributors, ODbL 1.0',
                source='https://api.openstreetmap.org/api/0.6/map?bbox='+BBOX,
                license='https://opendatacommons.org/licenses/odbl/1-0/', features=features)


def read_features(data):
    if data['type']!='FeatureCollection':
        raise ValueError('GeoJSON FeatureCollection required')
    features = {}
    for f in data['features']:
        uid, g = f['id'], f['geometry']
        if not uid or uid in features or f['type']!='Feature':
            raise ValueError('Duplicate or invalid feature: '+str(uid))
        if g['type'] not in ('LineString','Polygon'):
            raise ValueError('Unsupported geometry: '+g['type'])
        polygon = g['type']=='Polygon'
        rings = g['coordinates'] if polygon else [g['coordinates']]
        if not rings:
            raise ValueError(uid)
        for i,ring in enumerate(rings):
            if len(ring)<2 or any(not (-180<=x<=180 and -90<=y<=90) for x,y in ring):
                raise ValueError(uid)
            if polygon and orient([tuple(p) for p in ring],i==0)!=list(map(tuple,ring)):
                raise ValueError('Wrong winding: '+uid)
        features[uid]=f
    return features


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Extract the selected Nevsky sector to a NEW GeoJSON.')
    parser.add_argument('osm',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    result = extract(args.osm)
    read_features(result)
    with args.output.open('x',encoding='utf-8') as out:
        json.dump(result,out,ensure_ascii=False,indent=1)
        out.write('\n')
