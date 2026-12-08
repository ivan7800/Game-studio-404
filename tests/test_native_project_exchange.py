import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import designer
import world_builder as world
import native_project_exchange as ex

class NativeExchangeTests(unittest.TestCase):
    def setUp(self):
        self.map=world.template(8,8)
    def tile(self,x,y,t):
        r=self.map['tiles'][y];self.map['tiles'][y]=r[:x]+t+r[x+1:]
    def entity(self,k,x,y,ref='',patrol=None):
        self.map['entities'].append({'id':k+'_1','kind':k,'x':x,'y':y,'ref':ref,'patrol':patrol or []})
    def test_project_contract(self):
        p,r=ex.convert(self.map)
        self.assertEqual(set(p),{'schema','active','scenes'})
        s=p['scenes'][0];self.assertEqual(s['demo'],'Explorer')
        self.assertEqual(len([o for o in s['objects'] if o['kind']=='Player']),1)
        self.assertFalse(r['native_verified'])
        self.assertEqual(p,ex.convert(self.map)[0])
    def test_geometry_matches_walls(self):
        self.tile(3,3,'#')
        p,_=ex.convert(self.map)
        walls=[o for o in p['scenes'][0]['objects'] if o['name']=='Wall']
        for y,row in enumerate(self.map['tiles']):
            for x,t in enumerate(row):
                px,pz=(x-3.5)*2,(y-3.5)*2
                n=sum(abs(px-o['position'][0])<o['size'][0]/2 and abs(pz-o['position'][2])<o['size'][2]/2 for o in walls)
                self.assertEqual(n,int(t=='#'))
    def test_doors_and_water_explicit(self):
        self.tile(3,3,'D');self.tile(4,4,'~')
        with self.assertRaises(ValueError):ex.convert(self.map)
        p,r=ex.convert(self.map,allow_adaptation=True)
        self.assertTrue(any(o['name']=='Water barrier' for o in p['scenes'][0]['objects']))
        self.assertTrue(any('Puertas' in s for s in r['warnings']))
    def test_patrol_mapping(self):
        self.entity('enemy',2,2,'vigia',[[3,2],[2,4]])
        p,_=ex.convert(self.map,allow_adaptation=True)
        enemy=next(o for o in p['scenes'][0]['objects'] if o['kind']=='Enemy')
        self.assertEqual(enemy['ai']['patrol'],[[2,0],[0,4]])
    def test_items_require_consent(self):
        self.entity('item',2,2)
        with self.assertRaises(ValueError):ex.convert(self.map)
        p,_=ex.convert(self.map,allow_adaptation=True)
        self.assertIn('Relic',[o['kind'] for o in p['scenes'][0]['objects']])
    def test_boss_and_checkpoint_rejected(self):
        for kind,ref in [('boss','guardian'),('checkpoint','')]:
            with self.subTest(kind=kind):
                self.map=world.template(8,8);self.entity(kind,2,2,ref)
                with self.assertRaises(ValueError):ex.convert(self.map,allow_adaptation=True)
    def test_exit_reference_rejected(self):
        self.map['entities'][1]['ref']='next_level'
        with self.assertRaises(ValueError):ex.convert(self.map)
    def test_gdd_rejected(self):
        self.map['gdd']={'revision':'a'*32,'level':'x','sha256':'b'*64}
        with self.assertRaises(ValueError):ex.convert(self.map)
    def test_dimensions_and_perimeter(self):
        with self.assertRaises(ValueError):ex.convert(world.template(49,8))
        self.tile(0,2,'.')
        with self.assertRaises(ValueError):ex.convert(self.map)
    def test_unreachable_rejected(self):
        for y in range(8):self.tile(3,y,'#')
        with self.assertRaises(ValueError):ex.convert(self.map)
    def test_patrol_limit(self):
        self.entity('enemy',2,2,'vigia',[[3,2]]*5)
        with self.assertRaises(ValueError):ex.convert(self.map,allow_adaptation=True)
    def test_utf8_title(self):
        self.map['title']='ñ'*100
        with self.assertRaises(ValueError):ex.convert(self.map)
    def test_export_exclusive_and_hash(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();src=root/'map.json';dest=root/'project.json'
            wrapped={'schema':ex.SCHEMA,'revision':'a'*32,'sha256':hashlib.sha256(designer.canonical(self.map)).hexdigest(),'map':self.map,'validation':{'status':'FAKE'}}
            src.write_text(json.dumps(wrapped),encoding='utf-8')
            before=src.read_bytes()
            r=ex.export(src,dest)
            self.assertEqual(r['output_sha256'],hashlib.sha256(dest.read_bytes()).hexdigest())
            self.assertEqual(src.read_bytes(),before)
            with self.assertRaises(ValueError):ex.export(src,dest)
            wrapped['map']['title']='changed';src.write_text(json.dumps(wrapped))
            with self.assertRaises(ValueError):ex.export(src,root/'other.json')
            self.assertFalse((root/'other.json').exists())
