import datetime as dt
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import publisher as p
import studio
import quality_gate
import build_identity

class PublisherTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name); self.root=self.home/'projects'/'Demo'; self.root.mkdir(parents=True)
        self.url='https://github.com/example/Demo'
        studio.write_json(self.home/'catalog.json',{'Demo':self.url})
        studio.git(['init','-b','main'],self.root)
        studio.git(['remote','add','origin',self.url],self.root)
        self.base=self.commit('base'); self.sha=self.commit('candidate')
        q,qpath=quality_gate.run('Demo',home=self.home); self.qid=qpath.parent.name
        self.pid='a'*32; self.ppath=self.home/'playtests'/'Demo'/self.pid/'report.json'
        self.smoke={'project':'Demo','commit':self.sha,'end_commit':self.sha,'timestamp':p.now().isoformat(),'status':'PASS_SMOKE','dirty':False,'end_dirty':False,'errors':[],'blocked_external':[]}
        identity,_=build_identity.snapshot(self.root)
        self.smoke.update(build_identity=identity,end_build_identity=identity)
        studio.write_json(self.ppath,self.smoke)
    def commit(self,msg):
        (self.root/'index.html').write_text('<html>'+msg+'</html>'); studio.git(['add','index.html'],self.root)
        studio.git(['-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m',msg],self.root)
        return p.head(self.root)
    def prepare(self):
        with patch.object(p,'remote_head',return_value=self.base): return p.prepare('Demo',self.qid,self.pid,manual_review=True,home=self.home)
    def test_prepare_no_mutation(self):
        plan,path=self.prepare(); self.assertEqual(plan['commit'],self.sha); self.assertEqual(plan['base'],self.base); self.assertTrue(path.exists()); self.assertFalse(studio.git(['status','--porcelain'],self.root))
    def test_manual_required(self):
        with self.assertRaises(ValueError): p.prepare('Demo',self.qid,self.pid,home=self.home)
    def test_dirty(self):
        (self.root/'extra').write_text('x')
        with self.assertRaises(ValueError): self.prepare()
    def test_other_branch(self):
        studio.git(['checkout','-b','feature'],self.root)
        with self.assertRaises(ValueError): self.prepare()
    def test_wrong_remote(self):
        studio.git(['remote','set-url','--push','origin','https://github.com/example/Other'],self.root)
        with self.assertRaises(ValueError): self.prepare()
    def test_stale_evidence(self):
        self.smoke['timestamp']=(p.now()-dt.timedelta(days=2)).isoformat(); studio.write_json(self.ppath,self.smoke)
        with self.assertRaises(ValueError): self.prepare()
    def test_failed_playtest(self):
        self.smoke['status']='ERROR'; studio.write_json(self.ppath,self.smoke)
        with self.assertRaises(ValueError): self.prepare()
    def test_changed_report(self):
        _,path=self.prepare(); self.smoke['title']='changed'; studio.write_json(self.ppath,self.smoke)
        with self.assertRaises(ValueError): p.publish('Demo',path.parent.name,self.sha,home=self.home)
    def test_wrong_confirmation(self):
        _,path=self.prepare()
        with self.assertRaises(ValueError): p.publish('Demo',path.parent.name,self.base,home=self.home)
    def test_remote_moved(self):
        _,path=self.prepare()
        with patch.object(p,'remote_head',return_value=self.sha),self.assertRaises(ValueError): p.publish('Demo',path.parent.name,self.sha,home=self.home)
    def test_publish_real_local_bare(self):
        bare=self.home/'remote.git'; studio.git(['init','--bare',str(bare)])
        studio.git(['push',str(bare),self.base+':refs/heads/main'],self.root)
        original=studio.command; pushes=[]
        def local_command(args,*a,**kw):
            if 'push' in args:
                pushes.append(args[:]); args=[str(bare) if x=='origin' else x for x in args]
            return original(args,*a,**kw)
        def local_head(root,url): return studio.git(['--git-dir',str(bare),'rev-parse','refs/heads/main'])
        with patch.object(p,'remote_head',side_effect=local_head),patch.object(studio,'command',side_effect=local_command):
            _,path=p.prepare('Demo',self.qid,self.pid,manual_review=True,home=self.home)
            receipt,_=p.publish('Demo',path.parent.name,self.sha,home=self.home)
        self.assertEqual(receipt['status'],'PUSH_CONFIRMED'); self.assertEqual(local_head(None,None),self.sha); self.assertEqual(len(pushes),1); self.assertIn('--no-force',pushes[0]); self.assertEqual(pushes[0][-1],self.sha+':refs/heads/main')
    def test_status_unknown(self):
        with patch.object(p,'remote_head',return_value=self.sha),patch.object(p,'gh_get',return_value=None): r=p.remote_status('Demo',home=self.home)
        self.assertEqual(r['actions'],'UNKNOWN'); self.assertEqual(r['pages'],'UNKNOWN')
    def test_status_filters_commit(self):
        with patch.object(p,'remote_head',return_value=self.sha),patch.object(p,'gh_get',side_effect=[{'workflow_runs':[{'head_sha':self.sha,'conclusion':'failure'},{'head_sha':self.base,'conclusion':'success'}],'total_count':2},{'html_url':'https://example.github.io/Demo/','build_type':'workflow'},None]): r=p.remote_status('Demo',home=self.home)
        self.assertEqual(len(r['actions']),1); self.assertEqual(r['actions'][0]['conclusion'],'failure'); self.assertNotIn('latest_build',r['pages'])
    def test_missing_required_test(self):
        path=self.home/'quality'/'Demo'/self.qid/'report.json'; q=json.loads(path.read_text()); q['npm']['scripts']=['test']; studio.write_json(path,q)
        with self.assertRaises(ValueError): self.prepare()
    def test_legacy_playtest_rejected(self):
        self.smoke.pop('build_identity'); studio.write_json(self.ppath,self.smoke)
        with self.assertRaises(ValueError): self.prepare()
    def test_ignored_build_changed_after_plan(self):
        (self.root/'.git/info/exclude').write_text('dist/\n'); d=self.root/'dist';d.mkdir();(d/'index.html').write_text('first')
        identity,_=build_identity.snapshot(self.root,'dist');self.smoke.update(build_identity=identity,end_build_identity=identity);studio.write_json(self.ppath,self.smoke)
        _,path=self.prepare(); (d/'index.html').write_text('changed')
        self.assertFalse(studio.git(['status','--porcelain'],self.root))
        with self.assertRaisesRegex(ValueError,'build ha cambiado'): p.publish('Demo',path.parent.name,self.sha,home=self.home)
