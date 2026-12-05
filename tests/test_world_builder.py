import json
from pathlib import Path
import tempfile
import unittest
import world_builder as world
import designer, studio

class WorldTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.home=Path(tmp.name);self.project='Demo';studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'});self.d=world.template(8,8)
    def check(self):return world.validate(self.d,self.project,self.home)
    def save(self,parent=None):return world.save(self.project,self.d,parent,self.home)
    def tile(self,x,y,t):r=self.d['tiles'][y];self.d['tiles'][y]=r[:x]+t+r[x+1:]
    def entity(self,k,x,y,ref='',patrol=None):self.d['entities'].append({'id':k+'_1','kind':k,'x':x,'y':y,'ref':ref,'patrol':patrol or []})
    def bind(self,level):
        r=designer.save(self.project,designer.template(),home=self.home);self.d=world.bind(self.project,self.d,r['id'],level,self.home)
    def test_template(self):self.assertEqual(self.check()['reachable_tiles'],36);self.assertEqual(self.check()['status'],'REVIEW_REQUIRED')
    def test_bounds(self):self.assertRaises(ValueError,world.template,81,8)
    def test_invalid_tile(self):self.tile(1,2,'?');self.assertRaises(ValueError,self.check)
    def test_invalid_coordinate(self):self.d['entities'][0]['x']=True;self.assertRaises(ValueError,self.check)
    def test_collision(self):self.entity('item',1,1);self.assertRaises(ValueError,self.check)
    def test_unreachable(self):
        for y in range(8):self.tile(3,y,'#')
        self.assertEqual(self.check()['status'],'BLOCKED');self.assertIn('salida: inaccesible desde inicio.',self.check()['errors'])
    def test_door(self):
        for y in range(8):self.tile(3,y,'#')
        self.tile(3,3,'D');self.assertFalse(self.check()['errors']);self.assertTrue(any('puertas' in x for x in self.check()['warnings']))
    def test_water(self):self.tile(6,6,'~');self.assertEqual(self.check()['status'],'BLOCKED')
    def test_patrol(self):self.entity('enemy',2,2,'vigia',[[4,4],[5,4]]);self.assertFalse(self.check()['errors'])
    def test_patrol_disconnected(self):
        self.entity('enemy',2,2,'vigia',[[4,4]])
        for y in range(8):self.tile(3,y,'#')
        self.assertIn('enemy_1: ruta de patrulla desconectada.',self.check()['errors'])
    def test_patrol_on_boss(self):self.entity('boss',2,2,'guardian',[[4,4]]);self.assertRaises(ValueError,self.check)
    def test_missing_spawn(self):self.d['entities'].pop(0);self.assertEqual(self.check()['status'],'BLOCKED')
    def test_gdd_entry(self):
        self.bind('entrada');self.d['entities'][1]['ref']='anden';self.entity('checkpoint',2,2);self.assertEqual(self.check()['status'],'TOPOLOGY_OK')
    def test_gdd_final(self):
        self.bind('anden');self.entity('enemy',2,2,'vigia');self.entity('boss',3,2,'guardian');self.entity('checkpoint',4,2);self.assertEqual(self.check()['status'],'TOPOLOGY_OK')
    def test_gdd_wrong(self):self.bind('anden');self.assertEqual(self.check()['status'],'BLOCKED');self.assertTrue(any('referencias' in x for x in self.check()['errors']))
    def test_gdd_hash(self):self.bind('entrada');self.d['gdd']['sha256']='bad';self.assertRaises(ValueError,self.check)
    def test_revision(self):
        a=self.save();self.tile(2,2,'#');b=self.save(a['id']);self.assertNotEqual(a['sha256'],b['sha256']);self.assertEqual(b['parent'],a['id']);self.assertEqual(world.load(self.project,a['id'],self.home)['map']['tiles'][2][2],'.');self.assertEqual(len(world.listing(self.project,self.home)),2)
    def test_export(self):
        a=self.save();p=world.export(self.project,a['id'],self.home);self.assertEqual(json.loads(p.read_text(encoding='utf-8'))['sha256'],a['sha256']);self.assertRaises(FileExistsError,world.export,self.project,a['id'],self.home)
    def test_block_export(self):self.tile(6,6,'#');a=self.save();self.assertRaises(ValueError,world.export,self.project,a['id'],self.home)
    def test_tamper(self):
        a=self.save();p=world.area(self.project,self.home)/a['id']/'map.json';r=json.loads(p.read_text(encoding='utf-8'));r['map']['title']='Alterado';studio.write_json(p,r);self.assertRaises(ValueError,world.load,self.project,a['id'],self.home)
    def test_traversal(self):self.assertRaises(ValueError,world.load,self.project,'../other',self.home)
