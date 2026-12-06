import json
import tempfile
import unittest
from pathlib import Path
import studio, agents, swarm_bridge as bridge

class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.home=Path(self.tmp.name).resolve();self.name='AFTERLIGHT-404'
        self.root=studio.project_path(self.name,self.home);self.root.mkdir(parents=True)
        studio.git(['init','-b','main'],self.root)
        studio.git(['remote','add','origin','https://github.com/ivan7800/AFTERLIGHT-404.git'],self.root)
        studio.git(['-c','user.name=Test','-c','user.email=test@example.com','commit','--allow-empty','-m','base'],self.root)
        self.commit=studio.git(['rev-parse','HEAD'],self.root)
        self.fixture=bridge.load_handoff(Path(__file__).resolve().parents[1]/'examples'/'swarm-bridge-handoff.json')
        self.packet={**self.fixture,'commit':self.commit}
    def test_request(self):
        r=bridge.make_request(self.name,'Revisar arquitectura',self.home)
        self.assertEqual(r['repository'],'ivan7800/AFTERLIGHT-404');self.assertEqual(r['commit'],self.commit)
        path=self.home/'request.json';bridge.save_request(path,r);self.assertEqual(json.loads(path.read_text(encoding='utf-8')),r)
        with self.assertRaises(FileExistsError):bridge.save_request(path,r)
    def test_import_pending(self):
        p=bridge.preview(self.name,self.packet,self.home);self.assertEqual(p['state'],'pending');self.assertEqual(agents.listing(self.name,self.home),[])
        t=bridge.import_task(self.name,self.packet,self.home);self.assertEqual(t['state'],'pending');self.assertEqual(t['base_commit'],self.commit)
        self.assertIn('SEC-002',t['goal']);self.assertIn('no verificados',t['goal'])
        with self.assertRaises(ValueError):agents.handoff(self.name,t['id'],self.home)
        agents.transition(self.name,t['id'],'approved','Revisión humana',self.home)
        self.assertIn('SEC-002',agents.handoff(self.name,t['id'],self.home))
        self.assertEqual(studio.git(['status','--porcelain'],self.root),'')
    def test_wrong_commit_and_repo(self):
        for packet in ({**self.packet,'commit':'0'*40},{**self.packet,'repository':'other/repo'}):
            with self.assertRaises(ValueError):bridge.import_task(self.name,packet,self.home)
        self.assertEqual(agents.listing(self.name,self.home),[])
    def test_dirty_and_mismatched_origin(self):
        p=self.root/'dirty.txt';p.write_text('fixture')
        with self.assertRaises(ValueError):bridge.import_task(self.name,self.packet,self.home)
        p.unlink();studio.git(['remote','set-url','origin','https://github.com/other/repo'],self.root)
        with self.assertRaises(ValueError):bridge.import_task(self.name,self.packet,self.home)
    def test_malformed(self):
        for patch in ({'kind':'review-request'},{'commit':'main'},{'coverage':{**self.packet['coverage'],'read':True}},{'candidates':[{'rule':'x'}]},{'conclusion':'a'*3001}):
            with self.assertRaises(ValueError):bridge.normalize_handoff({**self.packet,**patch})
        path=self.home/'large.json';path.write_bytes(b'x'*(bridge.MAX_PACKET+1))
        with self.assertRaises(ValueError):bridge.load_handoff(path)
    def test_commit_changed_after_preview(self):
        bridge.preview(self.name,self.packet,self.home)
        studio.git(['-c','user.name=Test','-c','user.email=test@example.com','commit','--allow-empty','-m','new'],self.root)
        with self.assertRaises(ValueError):bridge.import_task(self.name,self.packet,self.home)
        self.assertEqual(agents.listing(self.name,self.home),[])
