import tempfile
from pathlib import Path
import unittest
import agents
import studio
import team404
import team404_handoff as handoff
import team404_memory as memory
import team404_activity as activity

class ActivityTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name).resolve()
        catalog={p:"https://github.com/example/"+p for p in ("Demo","Other")}
        studio.write_json(self.home/"catalog.json",catalog)
        for project,url in catalog.items():
            repo=studio.project_path(project,self.home);repo.mkdir(parents=True)
            studio.git(["init","-b","main"],repo);studio.git(["remote","add","origin",url],repo)
            studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","--allow-empty","-m","fixture"],repo)
            team404.init(project,home=self.home,confirmed=True)
        d=handoff.prepare("Demo","director","Pilot",home=self.home,confirmed=True)
        self.ref=d["handoff_sha256"];self.task=handoff.stage("Demo",self.ref,home=self.home,confirmed=True)["task_id"]
        agents.transition("Demo",self.task,"approved","Fixture",self.home)
        agents.transition("Demo",self.task,"in_progress","Fixture",self.home)
    def snap(self,project="Demo"):return activity.snapshot(project,home=self.home)
    def manual(self):
        agents.transition("Demo",self.task,"review","Fixture",self.home)
        return memory.task_snapshot("Demo",self.ref,"Manual fixture",home=self.home,confirmed=True)
    def failed(self):
        run="b"*32;folder=self.home/"agent_runs"/run;folder.mkdir(parents=True)
        task=agents.load("Demo",self.task,self.home)
        p=folder/"report.json"
        studio.write_json(p,{"project":"Demo","task":self.task,"base_commit":task["base_commit"],"status":"FAILED","exit_code":1})
        agents.transition("Demo",self.task,"review","Resultado FAILED; revisión humana obligatoria. "+run,self.home)
        return memory.task_snapshot("Demo",self.ref,"Failed fixture",run_id=run,report_sha=team404.sha(p.read_bytes()),home=self.home,confirmed=True)
    def test_empty_and_project_isolation(self):
        self.assertEqual(self.snap()["events"],0)
        self.manual()
        self.assertEqual(self.snap("Other")["events"],0)
    def test_manual_snapshot_not_run(self):
        self.manual();s=self.snap()
        self.assertEqual(s["events"],1);self.assertEqual(s["distinct_run_refs"],0)
        self.assertFalse(s["execution_authenticated"]);self.assertEqual(s["human_time_savings"],"NOT_MEASURED")
    def test_failed_run_dedup_and_attention(self):
        r=self.failed();run=r["payload"]["run_report"]
        memory.task_snapshot("Demo",self.ref,"Second summary",run_id=run["run_id"],report_sha=run["report_sha256"],home=self.home,confirmed=True)
        s=self.snap()
        self.assertEqual(s["events"],2);self.assertEqual(s["distinct_run_refs"],1);self.assertEqual(s["failed_run_refs"],1)
        self.assertEqual(s["attention_events"],2)
        self.assertEqual(len(activity.filtered(s["rows"],"Requieren atención")),2)
    def test_decision_lesson_navigation(self):
        r=self.manual()
        d=memory.decision("Demo",r["event_ref"],"REQUEST_CORRECTION","Fix fixture",home=self.home,confirmed=True)
        p=memory.propose_lesson("Demo",d["event_ref"],"Check exact commit",home=self.home,confirmed=True)
        s=self.snap();by={x["ref"]:x for x in s["rows"]}
        self.assertEqual(activity.action_for(by[r["event_ref"]]),"decision")
        self.assertEqual(activity.action_for(by[d["event_ref"]]),"lesson")
        self.assertEqual(activity.action_for(by[p["event_ref"]]),"apply")
        self.assertEqual(len(activity.filtered(s["rows"],"Decisiones","fix")),1)
        memory.apply_lesson("Demo",p["event_ref"],p["payload"]["before_sha256"],home=self.home,confirmed=True)
        self.assertIsNone(activity.action_for(next(x for x in self.snap()["rows"] if x["ref"]==p["event_ref"])))
    def test_tampering_blocks_snapshot(self):
        r=self.manual()
        p=self.home/"team404"/"Demo"/"history"/(r["event_ref"]+".json")
        p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(ValueError):self.snap()
    def test_qa_and_swarm_projection_fixture(self):
        qa=activity.project_event({"event_ref":"a"*64,"kind":"QA_REVIEW","recorded_utc":"2026-01-01T00:00:00+00:00",
            "payload":{"status":"RETURN_TO_QA","guard_status":"BLOCKED","blockers":["Independent acceptance pending"]}})
        self.assertTrue(qa["attention"])
        swarm=activity.project_event({"event_ref":"b"*64,"kind":"SWARM_REVIEW","recorded_utc":"2026-01-01T00:00:00+00:00",
            "payload":{"candidate_count":0,"coverage":{"read":1,"eligible":2}}})
        self.assertTrue(swarm["attention"]);self.assertIn("NO VERIFICADOS",swarm["state"])
