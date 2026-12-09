import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import native_horror as m

class HorrorStudioTests(unittest.TestCase):
    def test_presets(self):
        for name in m.PRESETS:
            p=m.preset(name);m.validate_settings(p['horror']);m.validate_environment(p['environment'])
            self.assertFalse(p['horror']['instability'])
        with self.assertRaises(ValueError):m.preset('invalid')
    def test_invalid_settings(self):
        for k,v in [('battery_seconds',4),('dark_drain',float('nan')),('safe_radius',True),('instability',1),('light_drain',5)]:
            p=m.preset('cosmic')['horror'];p[k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):m.validate_settings(p)
    def test_invalid_environment(self):
        for k,v in [('fog_end',1),('sun',100001),('fog',1),('background',[1,1,2]),('sun_angles',[0,181])]:
            e=m.preset('cosmic')['environment'];e[k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):m.validate_environment(e)
    def test_budget(self):
        h=m.preset('cosmic')['horror'];r=m.budget(h)
        self.assertEqual(r['sanity_dark_seconds'],25)
        self.assertEqual(r['sanity_light_then_dark_seconds'],54.75)
        self.assertEqual(r['battery_full_seconds'],35)
        h.update(dark_drain=0,light_drain=0,recovery=0,threat_drain=0)
        r=m.budget(h);self.assertIsNone(r['sanity_light_then_dark_seconds']);self.assertIsNone(r['recover_empty_seconds'])
    def test_all_scenarios(self):
        for name in m.PRESETS:
            for n in (2,3,4):
                for threat in (False,True):
                    with self.subTest(name=name,n=n,threat=threat):
                        p,r=m.generate(name,n,threats=threat)
                        s=p['scenes'][0];o=s['objects']
                        self.assertEqual(s['demo'],'Horror')
                        self.assertEqual(r['reachable_tiles'],r['walkable_tiles'])
                        self.assertEqual(r['relics'],n);self.assertEqual(len(r['potential_beacons']),n)
                        self.assertEqual(sum(x['kind']=='Enemy' for x in o),int(threat))
                        self.assertEqual(len({x['id'] for x in o}),len(o))
                        self.assertEqual(sum(x['kind']=='Player' for x in o),1)
                        self.assertEqual(sum(x['kind']=='Exit' for x in o),1)
                        self.assertLessEqual(len(o),512)
                        for x in o:
                            self.assertTrue(all(.05<=v<=100 for v in x['size']))
                            self.assertTrue(all(abs(v)<=500 for v in x['position']))
                        self.assertEqual(p,m.generate(name,n,threats=threat)[0])
    def test_generated_beacons_and_relics_clear(self):
        p,r=m.generate('survival',4,threats=True);s=p['scenes'][0]
        walls=[o for o in s['objects'] if o['name']=='Wall']
        for o in s['objects']:
            if o['kind'] not in ('Light','Player','Relic','Enemy','Exit'):continue
            for w in walls:
                self.assertFalse(all(abs(a-b)<(u+v)/2 for a,b,u,v in zip(o['position'],w['position'],o['size'],w['size'])))
    def test_messages_reference_relics(self):
        p,r=m.generate('cosmic',3);s=p['scenes'][0]
        self.assertEqual({q['event']['Collect'] for q in s['logic']['rules']},{o['id'] for o in s['objects'] if o['kind']=='Relic'})
    def test_variant_non_destructive(self):
        p,r=m.generate('cosmic',2);before=copy.deepcopy(p);cfg=m.preset('survival')
        out,q=m.configure(p,0,cfg['horror'],cfg['environment'])
        self.assertEqual(p,before);self.assertEqual(out['scenes'][0]['objects'],p['scenes'][0]['objects'])
        self.assertEqual(out['scenes'][0]['logic'],p['scenes'][0]['logic'])
        self.assertFalse(q['native_verified'])
    def test_light_updates(self):
        p,r=m.generate('cosmic',2);cfg=m.preset('cosmic')
        changes={str(i):{'intensity':0,'range':6} for i in r['potential_beacons']}
        out,q=m.configure(p,0,cfg['horror'],cfg['environment'],changes)
        self.assertEqual(q['potential_beacons'],[]);self.assertTrue(any('No hay' in x for x in q['warnings']))
        for bad in ({'1':{'intensity':1,'range':6}},{'01':{'intensity':1,'range':6}},{str(r['potential_beacons'][0]):{'intensity':-1,'range':6}}):
            with self.assertRaises(ValueError):m.configure(p,0,cfg['horror'],cfg['environment'],bad)
    def test_only_horror(self):
        p,_=m.generate('cosmic',2);p['scenes'][0]['demo']='Explorer';cfg=m.preset('cosmic')
        with self.assertRaises(ValueError):m.configure(p,0,cfg['horror'],cfg['environment'])
    def test_scenario_export(self):
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t).resolve()/'new.json';r=m.export_scenario(dest,'cosmic',2)
            self.assertEqual(hashlib.sha256(dest.read_bytes()).hexdigest(),r['sha256'])
            with self.assertRaises(ValueError):m.export_scenario(dest,'cosmic',2)
    def test_stale_source(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();src=root/'original.json';r=m.export_scenario(src,'cosmic',2)
            original=src.read_bytes();cfg=m.preset('survival')
            m.export_variant(src,root/'variant.json',0,cfg['horror'],cfg['environment'],{},expected_sha256=r['sha256'])
            self.assertEqual(src.read_bytes(),original);src.write_bytes(original+b' ')
            with self.assertRaises(ValueError):m.export_variant(src,root/'stale.json',0,cfg['horror'],cfg['environment'],{},expected_sha256=r['sha256'])
            self.assertFalse((root/'stale.json').exists())
