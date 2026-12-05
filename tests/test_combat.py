import json
from pathlib import Path
import tempfile
import unittest
import combat as c, designer, studio, world_builder as w

class CombatTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.home=Path(tmp.name);self.project='Demo';studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'});self.d=c.template();self.m=w.template(10,10)
        self.m['entities'].append({'id':'enemy_1','kind':'enemy','ref':'vigia','x':3,'y':1,'patrol':[[4,1],[4,2]]})
    def validate(self):return c.validate(self.d,self.project,self.home)
    def save(self,parent=None):return c.save(self.project,self.d,parent,self.home)
    def tile(self,x,y,t):r=self.m['tiles'][y];self.m['tiles'][y]=r[:x]+t+r[x+1:]
    def actions(self,*points):return [{'x':x,'y':y,'noise':False,'damage':0} for x,y in points]
    def sim(self,actions):r=w.save(self.project,self.m,home=self.home);return c.simulate(self.project,self.d,r['id'],'enemy_1',actions,self.home)
    def test_default(self):self.assertEqual(self.validate()['status'],'REVIEW_REQUIRED')
    def test_invalid_bool(self):self.d['health']=True;self.assertRaises(ValueError,self.validate)
    def test_invalid_melee(self):self.d['phases'][0]['range']=2;self.assertRaises(ValueError,self.validate)
    def test_invalid_phase(self):self.d=c.template('boss');self.d['phases'][1]['threshold']=100;self.assertRaises(ValueError,self.validate)
    def test_phase_boundary(self):d=c.template('boss');self.assertEqual(c.phase(d,49)[0],0);self.assertEqual(c.phase(d,48)[0],1)
    def test_bind(self):r=designer.save(self.project,designer.template(),home=self.home);self.d=c.bind(self.project,self.d,r['id'],self.home);self.assertEqual(self.validate()['status'],'STRUCTURE_OK')
    def test_wrong_gdd_stats(self):r=designer.save(self.project,designer.template(),home=self.home);self.d['health']=41;self.assertRaises(ValueError,c.bind,self.project,self.d,r['id'],self.home)
    def test_boss_gdd(self):r=designer.save(self.project,designer.template(),home=self.home);self.d=c.bind(self.project,c.template('boss'),r['id'],self.home);self.assertEqual(self.validate()['status'],'STRUCTURE_OK')
    def test_vision_wall(self):self.tile(2,1,'#');self.assertFalse(c.visible(self.m['tiles'],(1,1),(3,1)))
    def test_vision_corner(self):self.tile(2,1,'#');self.assertFalse(c.visible(self.m['tiles'],(1,1),(2,2)))
    def test_chase_and_attack(self):r=self.sim(self.actions(*[(1,1)]*8));states=[v['state'] for v in r['trace']];self.assertIn('CHASE',states);self.assertIn('WINDUP',states);self.assertIn('ATTACK',states);self.assertIn('RECOVER',states);self.assertEqual(r['damage_to_player'],10)
    def test_patrol(self):self.d['vision']=1;r=self.sim(self.actions(*[(1,1)]*3));self.assertEqual(r['trace'][0]['state'],'PATROL');self.assertEqual(r['trace'][0]['enemy'],[4,1])
    def test_noise(self):self.tile(2,1,'#');a=self.actions((1,1));a[0]['noise']=True;r=self.sim(a);self.assertEqual(r['trace'][0]['state'],'INVESTIGATE');self.assertNotEqual(r['trace'][0]['enemy'],[2,1])
    def test_dodge(self):r=self.sim(self.actions((1,1),(1,1),(1,2),(1,3)));self.assertEqual(r['damage_to_player'],0);self.assertEqual(r['trace'][-1]['event'],'miss')
    def test_death(self):a=self.actions((1,1));a[0]['damage']=40;r=self.sim(a);self.assertEqual(r['trace'][0]['state'],'DEAD');self.assertEqual(r['remaining_health'],0)
    def test_invalid_move(self):self.assertRaises(ValueError,self.sim,self.actions((3,3)))
    def test_closed_door(self):self.tile(1,2,'D');self.assertRaises(ValueError,self.sim,self.actions((1,2)))
    def test_leash_patrol(self):self.d['leash']=1;self.assertRaises(ValueError,self.sim,self.actions((1,1)))
    def test_path_avoid(self):self.assertNotEqual(c.next_step(self.m['tiles'],(1,1),(3,1),(2,1)),(2,1))
    def test_duel_win(self):r=c.duel(self.d,100,40,1);self.assertEqual(r['status'],'PLAYER_WINS');self.assertEqual(r['turns'],1)
    def test_duel_loss(self):r=c.duel(self.d,10,1,60);self.assertEqual(r['status'],'ENEMY_WINS');self.assertEqual(r['turns'],3)
    def test_duel_phase(self):r=c.duel(c.template('boss'),100000,10,1);self.assertEqual(r['status'],'PLAYER_WINS');self.assertEqual(r['phase_changes'],[{'turn':8,'phase':2}])
    def test_revision(self):a=self.save();self.d['vision']=3;b=self.save(a['id']);self.assertEqual(b['parent'],a['id']);self.assertNotEqual(a['sha256'],b['sha256']);self.assertEqual(c.load(self.project,a['id'],self.home)['profile']['vision'],6)
    def test_export(self):a=self.save();p=c.export(self.project,a['id'],self.home);self.assertEqual(json.loads(p.read_text())['sha256'],a['sha256']);self.assertRaises(FileExistsError,c.export,self.project,a['id'],self.home)
    def test_tamper(self):a=self.save();p=c.area(self.project,self.home)/a['id']/'combat.json';r=json.loads(p.read_text());r['profile']['vision']=4;studio.write_json(p,r);self.assertRaises(ValueError,c.load,self.project,a['id'],self.home)
    def test_bad_revision(self):self.assertRaises(ValueError,c.load,self.project,'../other',self.home)
    def test_gdd_map_mismatch(self):r=designer.save(self.project,designer.template(),home=self.home);self.d=c.bind(self.project,self.d,r['id'],self.home);self.assertRaises(ValueError,self.sim,self.actions((1,1)))
    def test_gdd_map_match(self):r=designer.save(self.project,designer.template(),home=self.home);self.d=c.bind(self.project,self.d,r['id'],self.home);self.m=w.bind(self.project,self.m,r['id'],'anden',self.home);self.m['entities'] += [{'id':'boss_1','kind':'boss','ref':'guardian','x':5,'y':5,'patrol':[]},{'id':'cp','kind':'checkpoint','ref':'','x':4,'y':4,'patrol':[]}];self.assertEqual(self.sim(self.actions((1,1)))['status'],'SIMULATED')
    def test_script_cap(self):self.assertRaises(ValueError,self.sim,self.actions(*[(1,1)]*301))
