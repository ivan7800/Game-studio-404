import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import agents, build_identity, creative, factory, publisher, studio

class FactoryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name); self.root=self.home/'projects'/'Demo'; self.root.mkdir(parents=True)
        self.url='https://github.com/example/Demo'
        studio.write_json(self.home/'catalog.json',{'Demo':self.url})
        studio.git(['init','-b','main'],self.root); studio.git(['remote','add','origin',self.url],self.root)
        self.base=self.commit('base')
        self.r=factory.create('Demo','Mejorar menú','Menú navegable; sin regresiones',home=self.home); self.id=self.r['id']
    def commit(self,msg):
        (self.root/'index.html').write_text('<html>'+msg+'</html>'); studio.git(['add','index.html'],self.root)
        studio.git(['-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m',msg],self.root); return publisher.head(self.root)
    def action(self,a,**kw): return factory.advance('Demo',self.id,a,home=self.home,**kw)
    def approved(self): return self.action('approve',note='Apruebo objetivo y criterios')
    def candidate(self):
        self.approved(); self.sha=self.commit('candidate'); return self.action('candidate',note='Revisión manual de diff')
    def quality(self): self.candidate(); return self.action('quality')
    def smoke(self,*args,**kwargs):
        identity,_=build_identity.snapshot(self.root)
        r={'project':'Demo','commit':self.sha,'end_commit':self.sha,'timestamp':publisher.now().isoformat(),'status':'PASS_SMOKE','dirty':False,'end_dirty':False,'errors':[],'blocked_external':[],'build_identity':identity,'end_build_identity':identity}
        p=self.home/'playtests'/'Demo'/('a'*32)
        studio.write_json(p/'report.json',r); return r,p
    def ready(self):
        self.quality()
        with patch.object(factory.playtest,'run',side_effect=self.smoke): self.action('playtest',trusted=True)
        # Factory delegates the gate; Publisher tests exercise real local bundles.
        ref={'bundle':str(self.home),'manifest_sha256':'a'*64,'version':'1.0.0-rc.1'}
        with patch.object(publisher,'remote_head',return_value=self.base),patch.object(publisher,'checked_acceptance',return_value=ref):
            return self.action('prepare',note='Revisión completa manual',bundle=self.home,manifest_sha='a'*64,version='1.0.0-rc.1')
    def test_create_and_list(self):
        self.assertEqual(self.r['state'],'DRAFT'); self.assertEqual(factory.listing('Demo',self.home)[0]['base'],self.base)
        self.assertFalse(studio.git(['status','--porcelain'],self.root))
    def test_cannot_skip_stages(self):
        with self.assertRaises(ValueError):self.action('quality')
        with self.assertRaises(ValueError):self.action('publish',confirmation=self.base)
    def test_approval_creates_linked_task(self):
        r=self.approved(); t=agents.load('Demo',r['task_id'],self.home)
        self.assertEqual(t['state'],'approved'); self.assertEqual(t['base_commit'],self.base); self.assertIn('Menú navegable',t['goal'])
    def test_base_changed(self):
        self.commit('changed')
        with self.assertRaises(ValueError):self.approved()
        self.assertEqual(factory.load('Demo',self.id,self.home)['state'],'DRAFT')
    def test_brief_linked_no_repo_mutation(self):
        r=self.action('brief',note='Sprite protagonista',kind=next(iter(creative.KINDS)))
        self.assertEqual(len(r['briefs']),1); self.assertFalse(studio.git(['status','--porcelain'],self.root))
    def test_run_requires_authorization(self):
        self.approved()
        with patch.object(factory.agent_runner,'run') as f:
            with self.assertRaises(ValueError):self.action('run-agent')
            f.assert_not_called()
    def test_run_review_even_failed(self):
        self.approved()
        with patch.object(factory.agent_runner,'run',return_value={'status':'FAILED'}): r=self.action('run-agent',trusted=True)
        self.assertEqual(r['state'],'REVIEW'); self.assertEqual(r['agent_result']['status'],'FAILED')
    def test_candidate_requires_new_commit(self):
        self.approved()
        with self.assertRaises(ValueError):self.action('candidate',note='review')
    def test_quality_real_and_rework(self):
        r=self.quality(); self.assertEqual(r['state'],'QUALITY_OK')
        self.commit('fix'); r=self.action('candidate',note='Revisión segunda versión')
        self.assertEqual(r['state'],'CANDIDATE'); self.assertNotIn('quality_id',r)
    def test_missing_required_scripts_blocks(self):
        self.approved(); (self.root/'package.json').write_text('{"scripts":{"test":"node test.js"}}'); self.sha=self.commit('candidate')
        studio.git(['add','package.json'],self.root); studio.git(['-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','package'],self.root)
        self.action('candidate',note='review'); r=self.action('quality'); self.assertEqual(r['state'],'CANDIDATE')
    def test_missing_acceptance_blocks_before_pending(self):
        self.quality()
        with patch.object(factory.playtest,'run',side_effect=self.smoke):self.action('playtest',trusted=True)
        with self.assertRaisesRegex(ValueError,'RELEASE-GUARD'):
            self.action('prepare',note='review')
        r=factory.load('Demo',self.id,self.home)
        self.assertEqual(r['state'],'PLAYTEST_OK')
        self.assertIsNone(r['pending'])
    def test_failed_playtest_stops(self):
        self.quality()
        with patch.object(factory.playtest,'run',return_value=({'status':'FAIL'},self.home/'failed')): r=self.action('playtest',trusted=True)
        self.assertEqual(r['state'],'QUALITY_OK'); self.assertEqual(r['playtest_status'],'FAIL')
    def test_end_to_end_plan_and_publish_simulated(self):
        r=self.ready(); self.assertEqual(r['state'],'RELEASE_READY')
        with self.assertRaises(ValueError):self.action('publish',confirmation=self.base)
        with patch.object(publisher,'publish',return_value=({'status':'PUSH_CONFIRMED'},self.home/'receipt')) as f:
            r=self.action('publish',confirmation=self.sha); self.assertEqual(r['state'],'PUBLISHED'); f.assert_called_once()
        with self.assertRaises(ValueError):self.action('publish',confirmation=self.sha)
    def test_uncertain_push_no_retry(self):
        self.ready()
        with patch.object(publisher,'publish',side_effect=RuntimeError('lost response')):
            with self.assertRaises(RuntimeError): self.action('publish',confirmation=self.sha)
        with self.assertRaises(ValueError): self.action('publish',confirmation=self.sha)
        r=self.action('recover',note='Comprobar remoto antes de cualquier nuevo intento'); self.assertEqual(r['state'],'PUBLICATION_UNKNOWN')
        with patch.object(publisher,'remote_head',return_value=self.base): r=self.action('check-publication')
        self.assertEqual(r['state'],'PUBLICATION_UNKNOWN')
        with patch.object(publisher,'remote_head',return_value=self.sha): r=self.action('check-publication')
        self.assertEqual(r['state'],'PUBLISHED')
    def test_interrupted_quality_invalidates_old_report(self):
        self.quality()
        with patch.object(factory.quality_gate,'run',side_effect=RuntimeError('interrupted')):
            with self.assertRaises(RuntimeError):self.action('quality')
        r=self.action('recover',note='Revisado; repetir auditoría'); self.assertEqual(r['state'],'CANDIDATE'); self.assertNotIn('quality_id',r)
    def test_lock(self):
        with factory.locked(factory.folder('Demo',self.id,self.home)):
            with self.assertRaises(ValueError):self.approved()
    def test_dirty_and_new_commit_invalidate_candidate(self):
        self.quality(); self.commit('unreviewed')
        with self.assertRaises(ValueError):self.action('playtest',trusted=True)
        (self.root/'untracked').write_text('x')
        with self.assertRaises(ValueError):self.action('candidate',note='review')
