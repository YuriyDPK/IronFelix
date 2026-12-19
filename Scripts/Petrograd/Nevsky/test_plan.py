"""Small offline regression checks for the approval sheet. No Editor needed."""
import math
import unittest
from xml.etree import ElementTree
from geography import ORIGIN, area, assemble, load, local, read_features, unreal_cm
from plan import drawing, register, screen, svg, SCALE


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.features = read_features(load('modern.geojson'))
        self.rows = register(self.features,load('history.json'),load('architecture.json'),load('sources.json'))

    def test_scale_and_axes(self):
        self.assertEqual(unreal_cm(ORIGIN,0),(0,0,0))
        lon, lat = ORIGIN
        self.assertAlmostEqual(unreal_cm((lon,lat+.001),2)[0],11141.1,delta=.5)
        self.assertAlmostEqual(unreal_cm((lon+.001,lat),2)[1],5590.6,delta=1)
        self.assertEqual(unreal_cm(ORIGIN,2)[2],200)
        for r in self.rows:
            p = r['anchor_lon_lat']
            self.assertAlmostEqual(math.dist(screen(ORIGIN),screen(p))/SCALE,math.hypot(*local(p)),delta=.005)

    def test_rings_and_courtyards(self):
        def cross(p,q,r):
            return (q[0]-p[0])*(r[1]-p[1])-(r[0]-p[0])*(q[1]-p[1])
        self.assertEqual(sum(r['modern']['holes'] for r in self.rows),8)
        for f in self.features.values():
            if f['geometry']['type']!='Polygon':
                continue
            rings=f['geometry']['coordinates']
            self.assertGreater(sum(map(area,rings)),0)
            for ring in rings:
                self.assertEqual(len(set(map(tuple,ring))),len(ring)-1, f['id'])
                for a,b in zip(ring,ring[1:]):
                    for c,d in zip(ring,ring[1:]):
                        self.assertFalse(cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0, f['id'])
            for hole in rings[1:]:
                for x,y in hole[:-1]:
                    count=sum(1 for (a,b),(c,d) in zip(rings[0],rings[0][1:])
                              if (b>y)!=(d>y) and x<a+(c-a)*(y-b)/(d-b))
                    self.assertTrue(count%2,f['id'])

    def test_input_guards(self):
        self.assertEqual(len(assemble([[1,2],[3,2],[3,1]])),1)
        with self.assertRaises(ValueError):
            assemble([[1,2],[2,3]])
        data=load('modern.geojson')
        data['features'].append(data['features'][0])
        with self.assertRaises(ValueError):
            read_features(data)

    def test_fronts(self):
        self.assertEqual(len(self.rows),16)
        for parity in (0,1):
            rows=[r for r in self.rows if int(r['id'][4:6])%2==parity]
            xs=[drawing(r['anchor_lon_lat'])[0] for r in rows]
            self.assertEqual(xs,sorted(xs))
        r={v['id']:v for v in self.rows}
        self.assertEqual(r['NEV-14']['historical']['status'],'vacant_candidate')
        self.assertIsNone(r['NEV-14']['architecture']['floors'])
        self.assertEqual(r['NEV-06']['architecture']['floors'],4)
        self.assertEqual(r['NEV-06']['modern']['levels'],'5')
        self.assertEqual(r['NEV-11']['modern']['holes'],2)
        sheet=ElementTree.fromstring(svg(self.features,self.rows))
        self.assertEqual({e.get('id') for e in sheet.iter() if e.get('class')=='house'},set(r))


if __name__ == '__main__':
    unittest.main()
