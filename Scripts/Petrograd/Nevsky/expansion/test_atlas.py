"""Offline geographical checks. These are not NavMesh or game tests."""
import json
import math
import unittest
from xml.etree import ElementTree as ET

from atlas import load, HERE, OUT, VIEWS, sheet
from routes import network
from plan import drawing
from geography import area, local, ORIGIN
from plan_geometry import inside, edges, cross


class SurveyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.refs, cls.data, cls.old, cls.roads = load()
        cls.fs = cls.data['features']
        cls.geo = {f['id']:f['geometry'] for f in cls.fs}
        cls.xy, cls.graph = network(cls.fs)

    def test_register(self):
        self.assertEqual(len(self.rows),59)
        self.assertEqual(len(set(r['osm'] for r in self.rows.values())),len(self.rows))
        self.assertEqual(len(self.geo),len(self.fs))
        self.assertEqual(local(ORIGIN),(0,0))
        for k,r in self.rows.items():
            u,v = drawing(r['reference_wgs84'])
            a = math.radians(13.3)
            x,y = r['reference_ue_xy_cm']
            self.assertAlmostEqual(x,100*(-math.sin(a)*(u-200)-math.cos(a)*(v-26)),delta=.1)
            self.assertAlmostEqual(y,100*( math.cos(a)*(u-200)-math.sin(a)*(v-26)),delta=.1)
            x,y = r['reference_local_ne_cm']
            east,north = local(r['reference_wgs84'])
            self.assertAlmostEqual(x,north*100,delta=.1)
            self.assertAlmostEqual(y,east*100,delta=.1)
            left,bottom,right,top = VIEWS[k[0]][1]
            self.assertTrue(left<east<right and bottom<north<top,k)
            self.assertIn(r['confidence'],['B','C'])
        for key,park in [('D09','D03'),('C16','C04'),('D21','D02')]:
            point=local(self.rows[key]['reference_wgs84'])
            self.assertTrue(inside(point,list(map(local,self.geo[park]['coordinates'][0][:-1]))),key)

    def test_contours(self):
        for k in self.rows:
            g=self.geo[k]
            if g['type']=='Point':
                continue
            for i,ring in enumerate(g['coordinates']):
                self.assertEqual(ring[0],ring[-1],k)
                self.assertEqual(area(ring)>0,i==0,k)
                self.assertGreater(abs(area(ring)),.001,k)
        # Check crossings of the exterior street walls, including those of accepted buildings.
        fronts = {k:self.geo[k] for k,r in self.rows.items() if r['kind'] in ('landmark','building')}
        fixed = {'old-'+f['id']:f['geometry'] for f in self.old if f['geometry']['type']=='Polygon'
                 and f['id'].startswith(('PAdmiralty','PStaff','PMorskaya','NEV-0','NEV-1','E'))}
        rings={k:list(map(local,g['coordinates'][0][:-1])) for k,g in {**fronts,**fixed}.items()}
        for k in fronts:
            for j in rings:
                if j<=k:
                    continue
                a,b=rings[k],rings[j]
                if any(max(u)<min(v) or max(v)<min(u) for u,v in zip(zip(*a),zip(*b))):
                    continue
                for p,q in edges(a):
                    for r,s in edges(b):
                        self.assertFalse(cross(p,q,r)*cross(p,q,s)<-1e-6 and cross(r,s,p)*cross(r,s,q)<-1e-6,(k,j))

    def test_road_connections(self):
        self.assertEqual(len(self.roads),12)
        joined=next(set(r['nodes']) for r in self.roads if r['id']=='LINK')
        for r in self.roads:
            ns=r['nodes']
            self.assertEqual(len(ns),len(set(ns)),r['id'])
            for a,b in zip(ns,ns[1:]):
                self.assertTrue(any(n==b for _,n,_ in self.graph[a]))
            self.assertFalse(set(r['via']) & {'2-й Садовый мост','Итальянский мост'})
            for k in ('D21','C04','D03'):
                park=list(map(local,self.geo[k]['coordinates'][0][:-1]))
                self.assertFalse(any(inside(self.xy[n],park) for n in ns),(r['id'],k))
        for _ in self.roads:
            for r in self.roads:
                if joined.intersection(r['nodes']):
                    joined.update(r['nodes'])
        self.assertTrue(all(set(r['nodes'])<=joined for r in self.roads))

    def test_saved_files(self):
        data=json.loads((OUT/'Expansion_register.json').read_text())
        self.assertEqual(data['sites'],self.rows)
        self.assertEqual(data['corridors'],self.roads)
        self.assertEqual(data['references'],self.refs)
        for k in VIEWS:
            text=(OUT/('Expansion_'+k+'.svg')).read_text().rstrip()
            ET.fromstring(text)
            self.assertEqual(text,sheet(k,self.rows,self.fs,self.old,self.roads))


if __name__=='__main__':
    unittest.main()
