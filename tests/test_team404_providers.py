import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import agents
import studio
import team404
import team404_handoff as handoff
import team404_candidate as candidate
import team404_providers as providers
import team404_memory as memory

class ProviderTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name).resolve();self.name="Demo"
        url="https://github.com/example/Demo"
        studio.write_json(self.home/"catalog.json",{"Demo":url})
        self.repo=studio.project_path("Demo",self.home);self.repo.mkdir(parents=True)
        studio.git(["init","-b","main"],self.repo);studio.git(["remote","add","origin",url],self.repo)
        (self.repo/"index.html").write_bytes(b"<p>old</p>")
        self.commit();team404.init("Demo",home=self.home,confirmed=True)
        self.note={"done":"Fixture declaration","resources":["index.html"],"pending":"QA","check_first":"Check commit"}
        source=None
        for role in ("director","architect","developer"):
            d=handoff.prepare("Demo",role,"Fixture",source=source,note=self.note if source else None,home=self.home,confirmed=True)
            task=handoff.stage("Demo",d["handoff_sha256"],home=self.home,confirmed=True)
            if role!="developer":
                for state in ("approved","in_progress","review","completed"):
                    agents.transition("Demo",task["task_id"],state,"Fixture declaration",self.home)
            source={"handoff_sha256":d["handoff_sha256"],"task_id":task["task_id"]}
        self.ref=source["handoff_sha256"];self.task=source["task_id"]
    def commit(self):
        studio.git(["add","-A"],self.repo)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","fixture"],self.repo)
    def approve(self):
        agents.transition("Demo",self.task,"approved","Fixture approval",self.home)
    def plan(self):
        return providers.codex_plan("Demo",self.ref,home=self.home)
    def integrate(self):
        self.approve()
        for state in ("in_progress","review","completed"):
            agents.transition("Demo",self.task,state,"Fixture declaration",self.home)
        (self.repo/"index.html").write_bytes(b"<p>new</p>");self.commit()
        return candidate.prepare("Demo",self.ref,self.task,self.note,home=self.home,confirmed=True)["candidate_ref"]
    def request(self):
        ref=self.integrate()
        return providers.swarm_request("Demo",ref,"Review web security",home=self.home,confirmed=True)
    def packet(self,request):
        p={"format":"404-ecosystem-v1","kind":"audit-handoff","source":"SWARM-404",
           "repository":request["packet"]["repository"],"commit":request["packet"]["commit"],"ruleset":"swarm-static-1",
           "coverage":{"read":1,"eligible":1,"visible":1,"errors":0,"retained":1,"omitted":0,
                       "treePartial":False,"stopped":False,"capped":False},
           "candidates":[{"rule":"SEC-002","level":"high","path":"index.html","line":1,"title":"Fixture candidate","fix":"Review context"}],
           "conclusion":"Fixture only; not a real SWARM execution"}
        path=self.home/"response.json";studio.write_json(path,p)
        return path,team404.sha(path.read_bytes())
    def receive(self,request,path,digest):
        return providers.swarm_receive("Demo",request["request_ref"],path,digest,home=self.home,confirmed=True)
    def test_codex_requires_existing_approval(self):
        with patch.object(providers,"codex_executable",return_value="fixture/codex"):
            with self.assertRaises(ValueError):self.plan()
            self.approve();p=self.plan()
        self.assertEqual(p["status"],"CODEX_PLAN_READY")
        self.assertFalse(p["provider_invoked"])
        self.assertIn("workspace-write",p["sandbox"])
    def test_codex_consent_and_stale_plan(self):
        self.approve()
        with patch.object(providers,"codex_executable",return_value="fixture/codex"),patch("agent_runner.run") as run:
            p=self.plan()
            with self.assertRaises(ValueError):providers.run_codex("Demo",self.ref,p["plan_ref"],home=self.home,confirmed=True)
            with self.assertRaises(ValueError):providers.run_codex("Demo",self.ref,"a"*64,home=self.home,confirmed=True,trust_config=True)
            run.assert_not_called()
    def test_codex_runner_contract_mocked_not_real_execution(self):
        self.approve()
        def fake(project,ident,*,trusted,timeout,home):
            self.assertTrue(trusted);self.assertEqual(ident,self.task)
            agents.transition(project,ident,"in_progress","Fixture",home)
            run="b"*32;folder=home/"agent_runs"/run;folder.mkdir(parents=True)
            task=agents.load(project,ident,home)
            report={"project":project,"task":ident,"base_commit":task["base_commit"],"status":"REVIEW_REQUIRED",
                    "exit_code":0,"workspace":"fixture","note":"Fixture only"}
            studio.write_json(folder/"report.json",report)
            agents.transition(project,ident,"review","Resultado REVIEW_REQUIRED; revisión humana obligatoria. "+run,home)
            return report
        with patch.object(providers,"codex_executable",return_value="fixture/codex"),patch("agent_runner.run",side_effect=fake) as run:
            p=self.plan()
            out=providers.run_codex("Demo",self.ref,p["plan_ref"],home=self.home,confirmed=True,trust_config=True)
            run.assert_called_once()
            with self.assertRaises(ValueError):providers.run_codex("Demo",self.ref,p["plan_ref"],home=self.home,confirmed=True,trust_config=True)
        recorded=memory.task_snapshot("Demo",self.ref,"Fixture",run_id=out["run_id"],report_sha=out["report_sha256"],home=self.home,confirmed=True)
        self.assertEqual(recorded["payload"]["assessment"],"LOCAL_REPORT_REFERENCE_MATCH")
        self.assertFalse(out["publish_authorized"])
    def test_codex_context_change_blocks(self):
        self.approve()
        with patch.object(providers,"codex_executable",return_value="fixture/codex"):
            self.plan()
            (self.home/"team404"/"Demo"/"lessons.md").write_text("new lesson",encoding="utf-8")
            with self.assertRaises(ValueError):self.plan()
    def test_swarm_local_packet_no_memory_and_idempotent(self):
        req=self.request()
        raw=json.loads(Path(req["request_path"]).read_bytes())
        self.assertEqual(raw,req["packet"])
        self.assertEqual(set(raw),{"format","kind","source","repository","commit","project","goal"})
        again=providers.swarm_request("Demo",req["candidate_ref"],"Review web security",home=self.home,confirmed=True)
        self.assertEqual(req["request_ref"],again["request_ref"])
        self.assertFalse(req["transmitted"])
    def test_swarm_response_records_candidates_not_acceptance(self):
        req=self.request();path,digest=self.packet(req)
        out=self.receive(req,path,digest);again=self.receive(req,path,digest)
        self.assertEqual(out["event_ref"],again["event_ref"])
        self.assertEqual(out["findings"][0]["level"],"high")
        self.assertFalse(out["task_created"]);self.assertFalse(out["independent_acceptance"])
        self.assertEqual(len(agents.listing("Demo",self.home)),3)
        self.assertEqual(memory.history("Demo",home=self.home)["counts"]["SWARM_REVIEW"],1)
    def test_swarm_wrong_hash_or_commit(self):
        req=self.request();path,digest=self.packet(req)
        with self.assertRaises(ValueError):self.receive(req,path,"a"*64)
        packet=json.loads(path.read_bytes());packet["commit"]="a"*40;studio.write_json(path,packet)
        with self.assertRaises(ValueError):self.receive(req,path,team404.sha(path.read_bytes()))
    def test_swarm_modified_request_blocks(self):
        req=self.request();path,digest=self.packet(req)
        p=Path(req["request_path"]);p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(ValueError):self.receive(req,path,digest)
    def test_swarm_requires_explicit_consent(self):
        ref=self.integrate()
        with self.assertRaises(ValueError):providers.swarm_request("Demo",ref,"Fixture",home=self.home)
        req=providers.swarm_request("Demo",ref,"Fixture",home=self.home,confirmed=True)
        path,digest=self.packet(req)
        with self.assertRaises(ValueError):providers.swarm_receive("Demo",req["request_ref"],path,digest,home=self.home)
