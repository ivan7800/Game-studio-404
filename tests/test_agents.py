import tempfile, unittest
from pathlib import Path
import agents, studio
class AgentsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.home=Path(self.tmp.name); self.p='AFTERLIGHT-404'
    def tearDown(self): self.tmp.cleanup()
    def create(self): return agents.create(self.p,'qa','Probar controles',self.home)
    def test_create(self):
        t=self.create(); self.assertEqual(t['state'],'pending'); self.assertEqual(agents.listing(self.p,self.home),[t])
    def test_invalid_role(self):
        with self.assertRaises(ValueError): agents.create(self.p,'bad','x',self.home)
    def test_invalid_project(self):
        with self.assertRaises(ValueError): agents.create('../x','qa','x',self.home)
    def test_skip(self):
        with self.assertRaises(ValueError): agents.transition(self.p,self.create()['id'],'completed','x',self.home)
    def test_lifecycle(self):
        t=self.create()
        for state in ('approved','in_progress','review','completed'): t=agents.transition(self.p,t['id'],state,'evidence',self.home)
        self.assertEqual(len(t['history']),5)
    def test_pending_handoff(self):
        with self.assertRaises(ValueError): agents.handoff(self.p,self.create()['id'],self.home)
    def test_invalid_id(self):
        with self.assertRaises(ValueError): agents.load(self.p,'../x',self.home)
    def test_real_git(self):
        p=studio.project_path(self.p,self.home); p.mkdir(parents=True); studio.git(['init'],p); studio.git(['-c','user.name=Test','-c','user.email=test@example.com','commit','--allow-empty','-m','base'],p)
        t=self.create(); agents.transition(self.p,t['id'],'approved','ok',self.home); self.assertIn(t['base_commit'],agents.handoff(self.p,t['id'],self.home)); self.assertEqual(studio.git(['status','--porcelain'],p),''); (p/'dirty').write_text('x')
        with self.assertRaises(ValueError): agents.handoff(self.p,t['id'],self.home)
