import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import agents, multi_agent as ma, studio

class MultiAgentTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.home=Path(temp.name);self.project='Demo'
        studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'})
        self.repo=studio.project_path(self.project,self.home);self.repo.mkdir(parents=True)
        studio.git(['init','-b','main'],self.repo)
        self.commit()
    def commit(self):
        studio.git(['-c','user.name=Test','-c','user.email=test@example.com','commit','--allow-empty','-m','base'],self.repo)
    def create(self):return ma.create(self.project,'Mejorar el juego',self.home)
    def dispatch(self,p,role='director'):return ma.dispatch(self.project,p['id'],role,approved=True,home=self.home)
    def submit(self,p,role='director',**kw):return ma.submit(self.project,p['id'],role,'Evidencia declarada',home=self.home,**kw)
    def review(self,p,role='director',accept=True):return ma.review(self.project,p['id'],role,ma.REVIEWER[role],'Revisado manualmente',accept=accept,home=self.home)
    def complete(self,p,role):
        self.dispatch(p,role);self.submit(p,role);return self.review(p,role)
    def test_create(self):
        p=self.create();self.assertEqual(ma.summary(p)['ready'],['director']);self.assertEqual(len(p['tasks']),11);self.assertEqual(ma.load(self.project,p['id'],self.home),p)
    def test_clean_baseline(self):
        (self.repo/'dirty').write_text('x');self.assertRaises(ValueError,self.create)
    def test_unapproved(self):
        p=self.create();self.assertRaises(ValueError,ma.dispatch,self.project,p['id'],'director',home=self.home);self.assertEqual(agents.listing(self.project,self.home),[])
    def test_dependencies(self):
        p=self.create();self.assertRaises(ValueError,self.dispatch,p,'qa');self.complete(p,'director');self.assertEqual(ma.listing(self.project,self.home)[0]['ready'],['arquitectura','narrativa'])
    def test_dispatch_links_real_queue(self):
        p=self.create();d=self.dispatch(p);a=agents.load(self.project,d['agent_id'],self.home);self.assertEqual(a['state'],'approved');self.assertEqual(a['base_commit'],p['base_commit']);self.assertIn('OMEGA-404',d['prompt']);self.assertIn('REA es opcional',d['prompt']);self.assertEqual(studio.git(['status','--porcelain'],self.repo),'')
    def test_dispatch_resume_no_duplicates(self):
        p=self.create();a=self.dispatch(p);b=self.dispatch(p);self.assertEqual(a['agent_id'],b['agent_id']);self.assertEqual(len(agents.listing(self.project,self.home)),1)
    def test_interrupted_approval_recovers(self):
        p=self.create()
        with patch.object(agents,'transition',side_effect=RuntimeError('interrupted')):self.assertRaises(RuntimeError,self.dispatch,p)
        a=self.dispatch(p);self.assertEqual(len(agents.listing(self.project,self.home)),1);self.assertEqual(agents.load(self.project,a['agent_id'],self.home)['state'],'approved')
    def test_head_changes(self):
        p=self.create();self.commit();self.assertRaises(ValueError,self.dispatch,p)
    def test_review_head_changes(self):
        p=self.create();self.dispatch(p);self.submit(p);self.commit();self.assertRaises(ValueError,self.review,p)
    def test_review_requires_evidence(self):
        p=self.create();self.dispatch(p);self.assertRaises(ValueError,self.review,p)
    def test_wrong_reviewer(self):
        p=self.create();self.dispatch(p);self.submit(p);self.assertRaises(ValueError,ma.review,self.project,p['id'],'director','director','x',accept=True,home=self.home)
    def test_rejection_retry(self):
        p=self.create();first=self.dispatch(p);self.submit(p);self.review(p,accept=False);self.assertEqual(ma.listing(self.project,self.home)[0]['ready'],['director']);self.assertEqual(agents.load(self.project,first['agent_id'],self.home)['state'],'cancelled');self.assertNotEqual(first['agent_id'],self.dispatch(p)['agent_id'])
    def test_context_and_review(self):
        p=self.create();self.complete(p,'director');d=self.dispatch(p,'arquitectura');self.assertIn('Evidencia declarada',d['prompt']);self.assertIn('Revisado manualmente',d['prompt'])
    def test_entire_cycle(self):
        p=self.create()
        for role in ma.STEPS: p=self.complete(p,role)
        result=ma.summary(p);self.assertEqual(result['accepted'],11);self.assertEqual(result['status'],'REVIEW_CYCLE_COMPLETE');self.assertFalse(result['publication_authorized']);self.assertEqual(result['ready'],[])
    def test_report_identity(self):
        p=self.create();a=self.dispatch(p);ident=a['agent_id'];run='a'*32;f=self.home/'agent_runs'/run/'report.json'
        for state in ('in_progress','review'):agents.transition(self.project,ident,state,'fixture',self.home)
        r={'project':self.project,'task':ident,'base_commit':p['base_commit'],'status':'REVIEW_REQUIRED','exit_code':0};studio.write_json(f,{**r,'task':'b'*32});self.assertRaises(ValueError,self.submit,p,run_id=run);studio.write_json(f,r);self.assertEqual(self.submit(p,run_id=run)['tasks']['director']['source'],'codex report '+run)
    def test_failed_report(self):
        p=self.create();a=self.dispatch(p);run='a'*32;studio.write_json(self.home/'agent_runs'/run/'report.json',{'project':self.project,'task':a['agent_id'],'base_commit':p['base_commit'],'status':'FAILED','exit_code':1});self.assertRaises(ValueError,self.submit,p,run_id=run)
    def test_lock(self):
        p=self.create();(ma.folder(self.project,self.home)/'write.lock').mkdir();self.assertRaises(ValueError,self.dispatch,p)
    def test_path_escape(self):self.assertRaises(ValueError,ma.load,self.project,'../outside',self.home)
    def test_bounds(self):
        self.assertRaises(ValueError,ma.create,self.project,'x'*2001,self.home);p=self.create();self.dispatch(p);self.assertRaises(ValueError,ma.submit,self.project,p['id'],'director','x'*1201,home=self.home)
    def test_tampered_dependencies(self):
        p=self.create();p['tasks']['qa'].update(state='dispatched',agent_id='a'*32);studio.write_json(ma.path(self.project,p['id'],self.home),p);self.assertRaises(ValueError,ma.load,self.project,p['id'],self.home)
    def test_doctor_truthful(self):self.assertIn('No se invoca REA',ma.doctor()['rea'])
