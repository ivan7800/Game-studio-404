import json
from pathlib import Path
import tempfile
import unittest
import agents
import studio
import team404
import team404_handoff as handoff
import team404_picker as picker
import team404_memory as memory
import team404_ui as ui

class PickerTests(unittest.TestCase):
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
        self.d=handoff.prepare("Demo","director","Pilot scope",home=self.home,confirmed=True)
    def rows(self,action,role="",project="Demo"):
        return picker.rows(project,"handoff",action,role,home=self.home)
    def finish(self):
        t=handoff.stage("Demo",self.d["handoff_sha256"],home=self.home,confirmed=True)
        for state in ("approved","in_progress","review","completed"):
            agents.transition("Demo",t["task_id"],state,"Fixture",self.home)
        return t
    def test_draft_selection_and_isolation(self):
        row=self.rows("stage")[0]
        self.assertEqual(row["ref"],self.d["handoff_sha256"])
        self.assertEqual(row["state"],"draft")
        self.assertEqual(self.rows("stage",project="Other"),[])
        self.assertEqual(agents.listing("Demo",self.home),[])
    def test_completed_source_selection(self):
        self.assertEqual(self.rows("transfer","architect"),[])
        task=self.finish()
        row=self.rows("transfer","architect")[0]
        self.assertEqual(row["task_id"],task["task_id"])
        self.assertEqual(self.rows("transfer","developer"),[])
        self.assertEqual(self.rows("codex-run"),[])
    def test_tampered_reference_blocked(self):
        p=self.home/"team404"/"Demo"/"handoffs"/(self.d["handoff_sha256"]+".json")
        p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(ValueError):self.rows("stage")
    def test_history_selection_and_lesson(self):
        self.finish()
        r=memory.task_snapshot("Demo",self.d["handoff_sha256"],"Fixture",home=self.home,confirmed=True)
        self.assertEqual(picker.rows("Demo","event","decision",home=self.home)[0]["ref"],r["event_ref"])
        decision=memory.decision("Demo",r["event_ref"],"DEFER","Fixture",home=self.home,confirmed=True)
        p=memory.propose_lesson("Demo",decision["event_ref"],"Check exact commit",home=self.home,confirmed=True)
        row=picker.rows("Demo","event","apply",home=self.home)[0]
        self.assertEqual(row["before"],p["payload"]["before_sha256"])
        self.assertEqual(memory.history("Demo",home=self.home)["counts"]["LESSON_APPLIED"],0)
    def test_inline_note(self):
        note={"done":"Design","resources":["a.md"],"pending":"QA","check_first":"Commit"}
        self.assertEqual(ui.read_note(json.dumps(note)),note)
        with self.assertRaises(ValueError):ui.read_note('{"done":"only"}')
        with self.assertRaises(ValueError):ui.read_note('{"done":"'+("x"*8192)+'"}')
