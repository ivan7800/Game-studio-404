import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import agents
import studio
import team404
import team404_handoff as handoff

class HandoffTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name);self.catalog={"Demo":"https://github.com/example/Demo","Other":"https://github.com/example/Other"}
        studio.write_json(self.home/"catalog.json",self.catalog)
        self.repo=self.setup_project("Demo")
    def setup_project(self,name):
        repo=studio.project_path(name,self.home);repo.mkdir(parents=True)
        studio.git(["init","-b","main"],repo);studio.git(["remote","add","origin",self.catalog[name]],repo)
        self.commit(repo)
        team404.init(name,home=self.home,confirmed=True)
        return repo
    def commit(self,repo):
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","--allow-empty","-m","fixture"],repo)
    def prepare(self,role="director",source=None,note=None,project="Demo"):
        return handoff.prepare(project,role,"Revisar el juego",source=source,note=note,home=self.home,confirmed=True)
    def stage(self,d,project="Demo"):
        return handoff.stage(project,d["handoff_sha256"],home=self.home,confirmed=True)
    def finish(self,d):
        t=self.stage(d)
        for state in ("approved","in_progress","review","completed"):
            agents.transition("Demo",t["task_id"],state,"Fixture: local declared state",self.home)
        return {"handoff_sha256":d["handoff_sha256"],"task_id":t["task_id"]}
    def note(self):
        return {"done":"Alcance revisado (fixture)","resources":["design.md"],"pending":"Comprobar restricciones","check_first":"Verificar el commit"}
    def test_prepare_no_queue_and_confirmation(self):
        with self.assertRaises(ValueError):handoff.prepare("Demo","director","fixture",home=self.home)
        d=self.prepare();self.assertEqual(d["status"],"DRAFT_READY")
        self.assertEqual(agents.listing("Demo",self.home),[])
        self.assertEqual(self.prepare()["handoff_sha256"],d["handoff_sha256"])
    def test_stage_pending_idempotent(self):
        d=self.prepare()
        with self.assertRaises(ValueError):handoff.stage("Demo",d["handoff_sha256"],home=self.home)
        with patch.object(agents,"transition") as transition:
            t=self.stage(d);again=self.stage(d);transition.assert_not_called()
        self.assertEqual(t["status"],"PENDING_TASK_CREATED")
        self.assertEqual(t["task_state"],"pending")
        self.assertEqual(t["task_id"],again["task_id"])
        self.assertEqual(len(agents.listing("Demo",self.home)),1)
        self.assertFalse(t["provider_invoked"])
    def test_real_chain_through_developer(self):
        first=self.finish(self.prepare())
        arch=self.prepare("architect",first,self.note())
        second=self.finish(arch)
        dev=self.prepare("developer",second,self.note())
        t=self.stage(dev)
        self.assertEqual(agents.load("Demo",t["task_id"],self.home)["role"],"codigo")
        self.assertIn("DECLARATION_ONLY",t["prompt"])
        self.assertEqual(len(agents.listing("Demo",self.home)),3)
    def test_source_must_be_completed_and_correct_role(self):
        d=self.prepare();t=self.stage(d)
        source={"handoff_sha256":d["handoff_sha256"],"task_id":t["task_id"]}
        with self.assertRaises(ValueError):self.prepare("architect",source,self.note())
        source=self.finish(d)
        with self.assertRaises(ValueError):self.prepare("developer",source,self.note())
    def test_qa_can_draft_but_not_stage(self):
        a=self.finish(self.prepare())
        b=self.finish(self.prepare("architect",a,self.note()))
        c=self.finish(self.prepare("developer",b,self.note()))
        qa=self.prepare("qa",c,self.note())
        self.assertFalse(qa["queue_staging_available"])
        self.assertIn("candidata integrada exacta",qa["prompt"])
        with self.assertRaises(ValueError):self.stage(qa)
        self.assertEqual(len(agents.listing("Demo",self.home)),3)
    def test_bad_note_and_cross_project(self):
        source=self.finish(self.prepare())
        with self.assertRaises(ValueError):self.prepare("architect",source,{"done":"only"})
        self.setup_project("Other")
        with self.assertRaises(ValueError):self.prepare("architect",source,self.note(),"Other")
        self.assertEqual(agents.listing("Other",self.home),[])
    def test_modified_record_and_stale_commit(self):
        d=self.prepare()
        path=self.home/"team404"/"Demo"/"handoffs"/(d["handoff_sha256"]+".json")
        raw=path.read_bytes();path.write_bytes(raw+b" ")
        with self.assertRaises(ValueError):self.stage(d)
        path.write_bytes(raw);self.commit(self.repo)
        with self.assertRaises(ValueError):self.stage(d)
        self.assertEqual(agents.listing("Demo",self.home),[])
    def test_context_change_requires_new_review(self):
        d=self.prepare()
        (self.home/"team404"/"Demo"/"lessons.md").write_text("New reviewed lesson",encoding="utf-8")
        with self.assertRaises(ValueError):self.stage(d)
        self.assertEqual(agents.listing("Demo",self.home),[])
        self.assertNotEqual(d["handoff_sha256"],self.prepare()["handoff_sha256"])
    def test_wrong_task_id_rejected(self):
        source=self.finish(self.prepare());source["task_id"]="a"*32
        with self.assertRaises(ValueError):self.prepare("architect",source,self.note())
    def test_duplicate_queue_entries_blocked(self):
        d=self.prepare();self.stage(d)
        record=handoff.load("Demo",d["handoff_sha256"],home=self.home)
        agents.create("Demo","director",handoff.queue_goal(record,d["handoff_sha256"]),self.home)
        with self.assertRaises(ValueError):self.stage(d)
    def test_resource_references_are_not_opened(self):
        source=self.finish(self.prepare());note=self.note();note["resources"]=["../../not-opened.txt"]
        d=self.prepare("architect",source,note)
        self.assertIn("REFERENCES_ONLY_NOT_READ_OR_VERIFIED",d["prompt"])
        self.assertIn("../../not-opened.txt",d["prompt"])
