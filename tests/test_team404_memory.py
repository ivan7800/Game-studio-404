import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import agents
import studio
import team404
import team404_handoff as handoff
import team404_memory as memory

class MemoryTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name).resolve()
        self.catalog={"Demo":"https://github.com/example/Demo","Other":"https://github.com/example/Other"}
        studio.write_json(self.home/"catalog.json",self.catalog)
        self.repo=self.setup_project("Demo")
        d=handoff.prepare("Demo","director","Fixture",home=self.home,confirmed=True)
        self.ref=d["handoff_sha256"]
        self.task=handoff.stage("Demo",self.ref,home=self.home,confirmed=True)["task_id"]
        self.path=self.home/"team404"/"Demo"/"lessons.md"
    def setup_project(self,name):
        root=studio.project_path(name,self.home);root.mkdir(parents=True)
        studio.git(["init","-b","main"],root);studio.git(["remote","add","origin",self.catalog[name]],root)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","--allow-empty","-m","fixture"],root)
        team404.init(name,home=self.home,confirmed=True)
        return root
    def transition(self,s,note="Fixture declaration"):
        agents.transition("Demo",self.task,s,note,self.home)
    def finish(self,note="Fixture declaration"):
        self.transition("approved");self.transition("in_progress");self.transition("review",note)
    def record(self,**kwargs):
        return memory.task_snapshot("Demo",self.ref,"Fixture result",home=self.home,confirmed=True,**kwargs)
    def proposal(self):
        self.finish()
        r=self.record()
        d=memory.decision("Demo",r["event_ref"],"REQUEST_CORRECTION","Fixture decision",home=self.home,confirmed=True)
        return memory.propose_lesson("Demo",d["event_ref"],"Check exact commit before testing.",home=self.home,confirmed=True)
    def report(self,run_id="a"*32,status="REVIEW_REQUIRED",code=0):
        root=self.home/"agent_runs"/run_id;root.mkdir(parents=True)
        task=agents.load("Demo",self.task,self.home)
        studio.write_json(root/"report.json",{"project":"Demo","task":self.task,"base_commit":task["base_commit"],
            "status":status,"exit_code":code,"workspace":"private/path","note":"Fixture only"})
        return team404.sha((root/"report.json").read_bytes()),root
    def test_manual_snapshot_is_not_execution(self):
        self.finish()
        r=self.record();self.assertEqual(r,self.record())
        self.assertEqual(r["payload"]["assessment"],"MANUAL_DECLARATION_ONLY")
        h=memory.history("Demo",home=self.home)
        self.assertEqual(h["counts"]["TASK_SNAPSHOT"],1)
        self.assertEqual(h["distinct_local_run_references"],0)
        self.assertFalse(h["execution_authenticated"])
    def test_pending_and_unconfirmed_blocked(self):
        with self.assertRaises(ValueError):self.record()
        self.finish()
        with self.assertRaises(ValueError):memory.task_snapshot("Demo",self.ref,"Fixture",home=self.home)
    def test_import_existing_report_reference(self):
        run="a"*32;digest,_=self.report()
        self.finish("Resultado REVIEW_REQUIRED; revisión humana obligatoria. "+run)
        r=self.record(run_id=run,report_sha=digest)
        self.assertEqual(r["payload"]["run_report"]["status"],"REVIEW_REQUIRED")
        self.assertEqual(r["payload"]["assessment"],"LOCAL_REPORT_REFERENCE_MATCH")
        self.assertNotIn("private/path",json.dumps(r))
        self.assertEqual(memory.history("Demo",home=self.home)["distinct_local_run_references"],1)
    def test_failed_report_is_preserved(self):
        run="b"*32;digest,_=self.report(run,"FAILED",1)
        self.finish("Resultado FAILED; revisión humana obligatoria. "+run)
        self.assertEqual(self.record(run_id=run,report_sha=digest)["payload"]["run_report"]["status"],"FAILED")
    def test_unlinked_or_wrong_hash_report_rejected(self):
        run="a"*32;digest,_=self.report()
        self.finish()
        with self.assertRaises(ValueError):self.record(run_id=run,report_sha=digest)
        with self.assertRaises(ValueError):self.record(run_id=run,report_sha="0"*64)
    def test_lesson_requires_separate_approval(self):
        old=self.path.read_bytes();p=self.proposal()
        self.assertEqual(self.path.read_bytes(),old)
        with self.assertRaises(ValueError):memory.apply_lesson("Demo",p["event_ref"],p["payload"]["before_sha256"],home=self.home)
        result=memory.apply_lesson("Demo",p["event_ref"],p["payload"]["before_sha256"],home=self.home,confirmed=True)
        self.assertEqual(result["kind"],"LESSON_APPLIED")
        self.assertIn(b"Check exact commit",self.path.read_bytes())
        backup=self.path.parent/"lesson-snapshots"/(team404.sha(old)+".txt")
        self.assertEqual(backup.read_bytes(),old)
        self.assertEqual(memory.history("Demo",home=self.home)["counts"]["LESSON_APPLIED"],1)
        self.assertIn("Check exact commit",team404.prompt("Demo","director","Fixture",home=self.home,confirmed=True)["prompt"])
        with self.assertRaises(ValueError):memory.apply_lesson("Demo",p["event_ref"],p["payload"]["before_sha256"],home=self.home,confirmed=True)
    def test_stale_lesson_proposal(self):
        p=self.proposal();self.path.write_bytes(b"Changed reviewed context")
        with self.assertRaises(ValueError):memory.apply_lesson("Demo",p["event_ref"],p["payload"]["before_sha256"],home=self.home,confirmed=True)
        self.assertEqual(self.path.read_bytes(),b"Changed reviewed context")
    def test_tampering_and_cross_project(self):
        self.finish();r=self.record();self.setup_project("Other")
        with self.assertRaises(ValueError):memory.decision("Other",r["event_ref"],"DEFER","Fixture",home=self.home,confirmed=True)
        path=self.path.parent/"history"/(r["event_ref"]+".json")
        path.write_bytes(path.read_bytes()+b" ")
        with self.assertRaises(ValueError):memory.history("Demo",home=self.home)
    def test_correction_does_not_change_queue(self):
        self.finish();r=self.record()
        with patch.object(agents,"transition") as transition:
            memory.decision("Demo",r["event_ref"],"REQUEST_CORRECTION","Fixture",home=self.home,confirmed=True)
            transition.assert_not_called()
        self.assertEqual(agents.load("Demo",self.task,self.home)["state"],"review")
    def test_history_after_head_change(self):
        self.finish();r=self.record()
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","--allow-empty","-m","new"],self.repo)
        self.assertEqual(memory.history("Demo",home=self.home)["records"][0],r)
    def test_qa_record_uses_verified_review_adapter(self):
        row={"candidate_commit":"a"*40,"build_identity":{"sha256":"b"*64}}
        review={**row,"status":"RETURN_TO_QA","qa_review":{"status":"BLOCKED","qa_status":"BLOCKED",
                "regression_status":"REGRESSION_SUSPECTED","blockers":["fixture"]},"release_prompt_sha256":None}
        with patch("team404_candidate.review",return_value=review) as check, \
             patch("team404_candidate.load",return_value=row), \
             patch("omega_evidence.verify",return_value={"manifest_sha256":"c"*64}):
            r=memory.qa_review("Demo","d"*64,"fixture","c"*64,"0.1.0-alpha.1",home=self.home,confirmed=True)
            check.assert_called_once()
        self.assertEqual(r["payload"]["status"],"RETURN_TO_QA")
        self.assertFalse(r["payload"]["execution_authenticated"])
