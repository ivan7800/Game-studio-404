from pathlib import Path
import tempfile
import unittest
import agents
import studio
import team404
import team404_handoff as handoff
import team404_kanban as board

class KanbanTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name).resolve();project="Demo";url="https://github.com/example/Demo"
        studio.write_json(self.home/"catalog.json",{project:url})
        repo=studio.project_path(project,self.home);repo.mkdir(parents=True)
        studio.git(["init","-b","main"],repo);studio.git(["remote","add","origin",url],repo)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","--allow-empty","-m","fixture"],repo)
        team404.init(project,home=self.home,confirmed=True)
        self.ref=handoff.prepare(project,"director","Review save",home=self.home,confirmed=True)["handoff_sha256"]
    def snap(self):return board.snapshot("Demo",home=self.home)
    def test_draft_is_read_only(self):
        s=self.snap()
        self.assertEqual(s["counts"]["draft"],1)
        self.assertFalse(s["acceptance_verified"])
        self.assertEqual(board.actions(s["rows"][0]),["show","stage"])
        self.assertEqual(agents.listing("Demo",self.home),[])
    def test_actual_queue_states(self):
        task=handoff.stage("Demo",self.ref,home=self.home,confirmed=True)
        for state,lane in (("pending","Pendientes"),("approved","Trabajo"),("in_progress","Trabajo"),("review","Revisión"),("completed","Cerradas")):
            if state!="pending":agents.transition("Demo",task["task_id"],state,"Fixture",self.home)
            s=self.snap();self.assertEqual(s["counts"][state],1)
            self.assertEqual(board.lanes(s["rows"])[lane][0]["ref"],self.ref)
        self.assertIn("transfer",board.actions(self.snap()["rows"][0]))
    def test_filter_and_cancelled(self):
        task=handoff.stage("Demo",self.ref,home=self.home,confirmed=True)
        agents.transition("Demo",task["task_id"],"cancelled","Fixture",self.home)
        rows=self.snap()["rows"]
        self.assertEqual(board.lanes(rows,"DIRECTOR","save")["Cerradas"][0]["state"],"cancelled")
        self.assertFalse(any(board.lanes(rows,"QA").values()))
        self.assertNotIn("transfer",board.actions(rows[0]))
    def test_qa_release_not_dispatched(self):
        for role in ("QA","RELEASE"):
            self.assertEqual(board.actions({"category":role,"state":"draft","task_id":""}),["show"])
    def test_tampering_blocks_snapshot(self):
        p=self.home/"team404"/"Demo"/"handoffs"/(self.ref+".json")
        p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(ValueError):self.snap()
