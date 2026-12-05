import json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import ai_creator as a,designer,studio,world_builder as w

class CreatorTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name).resolve();studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'})
    def create(self,preset=None):return a.create('Demo','El umbral','Terror cósmico en ruinas',preset=preset,approved=True,home=self.home)
    def test_keywords(self):
        for desc,preset in [('Terror cósmico','terror'),('Fantasía medieval','fantasia'),('Nave espacial','ciencia-ficcion'),('Viaje','aventura')]:self.assertEqual(a.suggest('Demo',desc)['preset'],preset)
    def test_stable_draft(self):self.assertEqual(a.suggest('Título','Terror'),a.suggest('Título','Terror'))
    def test_draft_does_not_write(self):a.suggest('Demo','Terror');self.assertFalse((self.home/'creative').exists())
    def test_invalid_input(self):
        for title,desc in [('', 'a'),('a',''),('a','x'*1601),('a','x\0')]:
            with self.subTest(title=title),self.assertRaises(ValueError):a.suggest(title,desc)
    def test_unknown_preset(self):
        with self.assertRaises(ValueError):a.suggest('a','b','3D')
    def test_no_consent(self):
        with self.assertRaises(ValueError):a.create('Demo','A','B',home=self.home)
        self.assertFalse((self.home/'creative').exists())
    def test_stale_preview(self):
        with self.assertRaises(ValueError):a.create('Demo','A','B',approved=True,expected='0'*64,home=self.home)
    def test_all_presets(self):
        for preset in a.PRESETS:
            r=self.create(preset);self.assertEqual(r['integrity']['status'],'INTEGRITY_OK');self.assertEqual(len(r['revisions']['maps']),3);self.assertFalse(r['publication_authorized'])
            for id in r['revisions']['maps']:self.assertEqual(w.load('Demo',id,self.home)['validation']['errors'],[])
            self.assertTrue(a.prototype_path('Demo',r['id'],self.home).is_file())
        self.assertFalse((self.home/'projects').exists())
    def test_repeated_generation(self):self.assertNotEqual(self.create()['runtime_id'],self.create()['runtime_id'])
    def test_partial_report(self):
        with patch('ai_creator.runtime.export',side_effect=RuntimeError('fixture')):
            with self.assertRaises(RuntimeError):self.create()
        r=json.loads(next((self.home/'creative'/'Demo'/'creator').glob('*/report.json')).read_text(encoding='utf-8'));self.assertEqual(r['status'],'FAILED_PARTIAL_REVISIONS');self.assertEqual(len(r['revisions']['maps']),3)
    def test_bad_id(self):
        with self.assertRaises(ValueError):a.prototype_path('Demo','../escape',self.home)
    def test_corrupt_export(self):
        r=self.create();a.prototype_path('Demo',r['id'],self.home).write_text('tampered',encoding='utf-8')
        with self.assertRaises(ValueError):a.prototype_path('Demo',r['id'],self.home)
    def test_agents_no_consent(self):
        with patch('ai_creator.multi_agent.create') as f:
            with self.assertRaises(ValueError):a.prepare_agents('Demo','x',home=self.home)
            f.assert_not_called()
    def test_real_agent_plan(self):
        r=self.create();p=studio.project_path('Demo',self.home);p.mkdir(parents=True);studio.git(['init','-b','main'],p);(p/'README.md').write_text('base',encoding='utf-8');studio.git(['add','README.md'],p);studio.git(['-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','base'],p)
        plan=a.prepare_agents('Demo',r['id'],approved=True,home=self.home);self.assertEqual(len(plan['tasks']),11);self.assertTrue(all(x['state']=='pending' for x in plan['tasks'].values()));self.assertFalse(studio.git(['status','--porcelain'],p))
    @unittest.skipUnless(shutil.which('node'),'Node necesario')
    def test_actual_campaigns(self):
        for preset in a.PRESETS:
            r=self.create(preset);folder=a.prototype_path('Demo',r['id'],self.home).parent
            p=subprocess.run(['node',str(Path(__file__).with_name('creator_engine.cjs')),str(folder)],capture_output=True,text=True,timeout=20);self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertIn('CREATOR_CAMPAIGN_OK',p.stdout)
