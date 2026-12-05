import json, tempfile, unittest, hashlib, subprocess, shutil
from pathlib import Path
from PIL import Image
import studio, designer, director, world_builder as world, combat, atmosphere, creative, runtime

class DirectorTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name);self.project='Demo';studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'});self.gdd=designer.save('Demo',designer.template(),home=self.home)['id']
    def setup_revisions(self):
        for k in ('entrada','anden'):
            m=world.template(12,10);m['id']=k;m['entities'][1]['ref']='anden' if k=='entrada' else '';m['entities'].append({'id':'cp','kind':'checkpoint','x':2,'y':2,'ref':'','patrol':[]})
            if k=='anden':
                m['entities'] += [{'id':'e','kind':'enemy','ref':'vigia','x':4,'y':3,'patrol':[[4,2],[4,4]]},{'id':'b','kind':'boss','ref':'guardian','x':8,'y':6,'patrol':[]}]
            world.save('Demo',world.bind('Demo',m,self.gdd,k,self.home),home=self.home)
        for k in ('enemy','boss'):combat.save('Demo',combat.bind('Demo',combat.template(k),self.gdd,self.home),home=self.home)
    def inspect(self,choices=None):return director.inspect('Demo',self.gdd,choices,self.home)
    def plan(self,choices=None):return director.create('Demo',self.gdd,choices,self.home)
    def export(self,plan,rights=False):return director.export('Demo',plan['id'],rights_reviewed=rights,home=self.home)
    def test_missing(self):
        r=self.inspect();self.assertEqual(r['status'],'BLOCKED');self.assertEqual(len(r['blockers']),4);self.assertEqual(r['external_calls'],0);self.assertRaises(ValueError,self.plan)
    def test_ready(self):
        self.setup_revisions();r=self.inspect();self.assertEqual(r['status'],'READY_FOR_PROTOTYPE');self.assertEqual(len(r['spec']['maps']),2);self.assertEqual(len(r['spec']['combat']),2);self.assertEqual(r['external_calls'],0)
    def test_ambiguity_and_explicit(self):
        self.setup_revisions();r=self.inspect();m=world.load('Demo',r['choices']['maps']['entrada'],self.home);world.save('Demo',m['map'],home=self.home);self.assertEqual(self.inspect()['status'],'BLOCKED');self.assertEqual(self.inspect(r['choices'])['status'],'READY_FOR_PROTOTYPE')
    def test_wrong_gdd(self):
        self.setup_revisions();r=self.inspect();other=designer.save('Demo',designer.template(),home=self.home)['id'];self.assertEqual(director.inspect('Demo',other,r['choices'],self.home)['status'],'BLOCKED')
    def test_frozen_plan(self):
        self.setup_revisions();p=self.plan();rev=p['snapshot']['choices']['maps']['entrada'];m=world.load('Demo',rev,self.home);world.save('Demo',m['map'],home=self.home);out=self.export(p);self.assertTrue((out/'index.html').is_file());self.assertEqual(json.loads((out/'manifest.json').read_text())['revisions']['maps']['entrada']['id'],rev)
    def test_export_provenance(self):
        self.setup_revisions();p=self.plan();out=self.export(p);r=json.loads((out/'manifest.json').read_text());self.assertEqual(r['director']['sha256'],p['sha256']);self.assertEqual(r['revisions']['gdd']['id'],self.gdd);self.assertEqual(r['status'],'EXPORTED_NOT_PLAYTESTED');self.assertTrue(all(hashlib.sha256((out/k).read_bytes()).hexdigest()==v for k,v in r['files'].items()));self.assertFalse((self.home/'projects').exists())
    def test_tampered_plan(self):
        self.setup_revisions();p=self.plan();f=director.area('Demo',self.home)/p['id']/'plan.json';r=json.loads(f.read_text());r['snapshot']['spec']['player']['health']=999;studio.write_json(f,r);self.assertRaises(ValueError,self.export,p)
    def test_tampered_source(self):
        self.setup_revisions();p=self.plan();rev=p['snapshot']['choices']['maps']['entrada'];f=world.area('Demo',self.home)/rev/'map.json';r=json.loads(f.read_text());r['map']['title']='alterado';studio.write_json(f,r);self.assertRaises(ValueError,self.export,p)
    def test_wrong_choices(self):
        c=director.defaults();c['maps']['unknown']='a'*32;self.assertRaises(ValueError,self.inspect,c)
    def test_partial_runtime(self):
        self.setup_revisions();spec=self.inspect()['spec'];spec['maps']=spec['maps'][:1];self.assertRaisesRegex(ValueError,'GDD completo',lambda:runtime.export('Demo',spec,home=self.home))
    def test_missing_audio(self):
        self.setup_revisions();r=self.inspect();d=atmosphere.bind('Demo',atmosphere.template(),r['choices']['maps']['entrada'],self.home);r['choices']['atmosphere']['entrada']=atmosphere.save('Demo',d,home=self.home)['id'];self.assertEqual(self.inspect(r['choices'])['status'],'BLOCKED')
    def test_rights(self):
        self.setup_revisions();f=self.home/'image.png';Image.new('RGBA',(16,16),(15,30,40,255)).save(f);i=creative.stage('Demo',f,'fixture','Own test image',self.home).name;c=director.defaults();c['sprites']={'player':i};p=self.plan(c);self.assertRaises(ValueError,self.export,p);self.assertTrue((self.export(p,True)/'media'/f'{i}.png').is_file())
    def test_handoff(self):
        self.setup_revisions();p=self.plan();root=studio.project_path('Demo',self.home);root.mkdir(parents=True);studio.git(['init','-b','main'],root);studio.git(['-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-m','fixture'],root);r=director.handoff('Demo',p['id'],'Implementar','Pruebas',self.home);self.assertEqual(r['state'],'DRAFT');self.assertIn(p['sha256'],r['goal']);self.assertEqual(studio.git(['status','--porcelain'],root),'')
