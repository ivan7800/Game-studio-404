import json
import tempfile
import unittest
from pathlib import Path
import designer, studio, factory, creative, agents

class DesignerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.home=Path(self.tmp.name)
        self.project='Demo'; studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'})
        self.data=designer.template()
    def save(self,parent=None): return designer.save(self.project,self.data,parent,self.home)
    def test_template(self): self.assertEqual(designer.validate(self.data)['status'],'STRUCTURE_OK')
    def test_invalid_ref(self):
        self.data['levels'][0]['exits']=['noexiste']; self.assertRaises(ValueError,designer.validate,self.data)
    def test_unreachable(self):
        self.data['levels'][0]['exits']=[]; self.assertRaises(ValueError,designer.validate,self.data)
    def test_no_finish(self):
        self.data['levels'][1]['exits']=['entrada']; self.assertRaises(ValueError,designer.validate,self.data)
    def test_wrong_chapter(self):
        self.data['chapters'][0]['levels']=['entrada']; self.assertRaises(ValueError,designer.validate,self.data)
    def test_duplicate(self):
        self.data['enemies']*=2; self.assertRaises(ValueError,designer.validate,self.data)
    def test_threshold(self):
        self.data['bosses'][0]['phases'][1]['threshold']=100; self.assertRaises(ValueError,designer.validate,self.data)
    def test_boolean_number(self):
        self.data['enemies'][0]['health']=True; self.assertRaises(ValueError,designer.validate,self.data)
    def test_difficulty_warning(self):
        self.data['levels'][1]['difficulty']=5; self.assertEqual(designer.validate(self.data)['status'],'REVIEW_REQUIRED')
    def test_unused_enemy(self):
        self.data['levels'][1]['enemies']=[]; self.assertIn('enemies: vigia sin asignar a nivel.',designer.validate(self.data)['warnings'])
    def test_revisions(self):
        a=self.save(); self.data['title']='Nueva versión'; b=self.save(a['id']); self.assertNotEqual(a['sha256'],b['sha256']); self.assertEqual(b['parent'],a['id']); self.assertEqual(designer.load('Demo',a['id'],self.home)['design']['title'],a['design']['title']); self.assertEqual(len(designer.listing('Demo',self.home)),2)
    def test_corruption(self):
        a=self.save(); p=designer.area('Demo',self.home)/a['id']/'design.json'; d=json.loads(p.read_text()); d['design']['title']='Alterado'; studio.write_json(p,d); self.assertRaises(ValueError,designer.load,'Demo',a['id'],self.home)
    def test_traversal(self): self.assertRaises(ValueError,designer.load,'Demo','../other',self.home)
    def test_export(self):
        r=self.save(); p=designer.export('Demo',r['id'],self.home); self.assertIn(r['sha256'],p.read_text(encoding='utf-8')); self.assertRaises(FileExistsError,designer.export,'Demo',r['id'],self.home)
    def test_brief(self):
        r=self.save(); p=designer.brief('Demo',r['id'],'bosses','guardian',self.home); b=json.loads((p/'brief.json').read_text(encoding='utf-8')); self.assertEqual(b['kind'],'creature'); self.assertIn(r['sha256'],b['description'])
    def test_factory_handoff(self):
        root=studio.project_path('Demo',self.home); root.mkdir(parents=True); studio.git(['init','-b','main'],root); studio.git(['-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-m','fixture'],root)
        r=self.save(); c=designer.campaign('Demo',r['id'],'Implementar nivel','Prueba manual',self.home); self.assertEqual(c['state'],'DRAFT'); self.assertIn(r['sha256'],c['goal']); a=factory.advance('Demo',c['id'],'approve',note='Revisión',home=self.home); self.assertIn(r['id'],agents.handoff('Demo',a['task_id'],self.home)); self.assertEqual(studio.git(['status','--porcelain'],root),'')
