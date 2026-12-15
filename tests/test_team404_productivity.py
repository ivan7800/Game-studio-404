from pathlib import Path
import tempfile
import unittest
import agents
import studio
import team404 as team
import team404_handoff as handoff
import team404_memory as memory
import team404_productivity as prod

class ProductivityTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name).resolve();project="Demo";url="https://github.com/example/Demo"
        studio.write_json(self.home/"catalog.json",{project:url})
        repo=studio.project_path(project,self.home);repo.mkdir(parents=True)
        studio.git(["init","-b","main"],repo);studio.git(["remote","add","origin",url],repo)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","--allow-empty","-m","fixture"],repo)
        team.init(project,home=self.home,confirmed=True)
        self.values={"manual_minutes":60,"assisted_minutes":40,"manual_rework":10,"assisted_rework":15,"tool_minutes":20}
    def result(self,goal,assisted=False):
        d=handoff.prepare("Demo","director",goal,home=self.home,confirmed=True)
        ref=d["handoff_sha256"];task=handoff.stage("Demo",ref,home=self.home,confirmed=True)
        ident=task["task_id"]
        for s in ("approved","in_progress"):agents.transition("Demo",ident,s,"Fixture",self.home)
        kwargs={};note="Fixture declaration"
        if assisted:
            run=ident;folder=self.home/"agent_runs"/run;folder.mkdir(parents=True)
            p=folder/"report.json"
            studio.write_json(p,{"project":"Demo","task":ident,"base_commit":d["base_commit"],"status":"REVIEW_REQUIRED","exit_code":0})
            kwargs={"run_id":run,"report_sha":team.sha(p.read_bytes())}
            note="Resultado REVIEW_REQUIRED; revisión humana obligatoria. "+run
        agents.transition("Demo",ident,"review",note,self.home)
        agents.transition("Demo",ident,"completed","Fixture",self.home)
        event=memory.task_snapshot("Demo",ref,"Synthetic test fixture",home=self.home,confirmed=True,**kwargs)
        return memory.decision("Demo",event["event_ref"],"ACCEPT_DRAFT","Fixture",home=self.home,confirmed=True)["event_ref"]
    def pair(self):return self.result("Manual fixture"),self.result("Assisted fixture",True)
    def save(self,a,b,values=None,confirmed=True):
        return prod.record("Demo",a,b,self.values if values is None else values,"Synthetic comparable test fixture",home=self.home,confirmed=confirmed)
    def snap(self):return prod.snapshot("Demo",home=self.home)
    def test_empty_not_measured(self):
        s=self.snap();self.assertEqual(s["status"],"NOT_MEASURED")
        self.assertIsNone(s["human_minutes_difference"])
        self.assertIsNone(s["human_percent_difference"])
    def test_pair_and_dedup(self):
        a,b=self.pair();r=self.save(a,b)
        self.assertEqual(self.save(a,b),r)
        s=self.snap();self.assertEqual(s["pairs"],1)
        self.assertEqual(s["human_minutes_difference"],20)
        self.assertEqual(s["human_percent_difference"],33.33)
        self.assertEqual(s["totals"]["tool_minutes"],20)
        self.assertFalse(s["execution_authenticated"])
    def test_negative_savings(self):
        a,b=self.pair();self.values["assisted_minutes"]=80
        self.save(a,b);self.assertEqual(self.snap()["human_minutes_difference"],-20)
    def test_reused_tasks_and_consent(self):
        a,b=self.pair()
        with self.assertRaises(ValueError):self.save(a,b,confirmed=False)
        self.save(a,b);self.values["manual_minutes"]=90
        with self.assertRaises(ValueError):self.save(a,b)
    def test_invalid_times_and_wrong_mode(self):
        a,b=self.pair()
        with self.assertRaises(ValueError):self.save(b,a)
        for invalid in (-1,True,10081):
            v=dict(self.values,manual_minutes=invalid)
            with self.assertRaises(ValueError):self.save(a,b,v)
        with self.assertRaises(ValueError):self.save(a,b,dict(self.values,manual_rework=61))
    def test_tamper_and_choices(self):
        a,b=self.pair()
        self.assertEqual([x["ref"] for x in prod.choices("Demo","manual",self.home)],[a])
        self.assertEqual([x["ref"] for x in prod.choices("Demo","assisted",self.home)],[b])
        row=self.save(a,b);p=self.home/"team404"/"Demo"/"productivity"/(row["ref"]+".json")
        p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(ValueError):self.snap()
