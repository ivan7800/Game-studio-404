import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import agents
import build_identity
import omega_evidence
import omega_qa
import studio
import team404
import team404_handoff as handoff
import team404_candidate as candidate
from test_omega_regression import report,fail

class CandidateTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name).resolve();self.project="Demo"
        url="https://github.com/example/Demo"
        studio.write_json(self.home/"catalog.json",{"Demo":url})
        self.repo=studio.project_path("Demo",self.home);self.repo.mkdir(parents=True)
        studio.git(["init","-b","main"],self.repo);studio.git(["remote","add","origin",url],self.repo)
        (self.repo/"index.html").write_bytes(b"<p>old</p>")
        self.commit();self.base=studio.git(["rev-parse","HEAD"],self.repo)
        self.old_build=build_identity.snapshot(self.repo)[0]
        team404.init("Demo",home=self.home,confirmed=True)
        self.note={"done":"Fixture declaration","resources":["index.html"],"pending":"QA","check_first":"Check candidate"}
        source=None
        for role in ("director","architect","developer"):
            d=handoff.prepare("Demo",role,"Fixture",source=source,note=self.note if source else None,home=self.home,confirmed=True)
            task=handoff.stage("Demo",d["handoff_sha256"],home=self.home,confirmed=True)
            for s in ("approved","in_progress","review","completed"):
                agents.transition("Demo",task["task_id"],s,"Fixture declaration",self.home)
            source={"handoff_sha256":d["handoff_sha256"],"task_id":task["task_id"]}
        self.source=source
    def commit(self):
        studio.git(["add","-A"],self.repo)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","fixture"],self.repo)
    def integrate(self):
        (self.repo/"index.html").write_bytes(b"<p>new</p>");self.commit()
    def prepare(self):
        return candidate.prepare("Demo",self.source["handoff_sha256"],self.source["task_id"],self.note,home=self.home,confirmed=True)
    def bundle(self,r,*,blocked=False,wrong_base=False,wrong_build=False):
        old=report();new=report()
        for row,commit,build in ((old,self.base,self.old_build),(new,r["candidate_commit"],r["build_identity"])):
            row.update(commit=commit,end_commit=commit,build_identity=copy.deepcopy(build),end_build_identity=copy.deepcopy(build))
        if wrong_base:old.update(commit="a"*40,end_commit="a"*40)
        if wrong_build:
            new["build_identity"]["bytes"]+=1;new["end_build_identity"]=copy.deepcopy(new["build_identity"])
        if blocked:fail(new)
        q={"schema":1,"project":"Demo","commit":r["candidate_commit"],"build_sha256":r["build_identity"]["sha256"],
           "known_issues":[],"review":{"developer":"dev","tester":"qa","acceptor":"owner","independent":True},
           "checks":[{"id":k,"status":"VERIFICADO","evidence":[{"path":"log.txt","sha256":hashlib.sha256(b"synthetic fixture").hexdigest()}]} for k in omega_qa.CHECKS]}
        src=self.home/"evidence-source";src.mkdir(exist_ok=True)
        (src/"log.txt").write_bytes(b"synthetic fixture")
        for name,obj in (("qa.json",q),("baseline.json",old),("candidate.json",new)):
            (src/name).write_text(json.dumps(obj),encoding="utf-8")
        return omega_evidence.capture(self.home/"store",src,"Demo",r["candidate_commit"],r["build_identity"]["sha256"],
                                      "acceptance",["qa.json","baseline.json","candidate.json","log.txt"])
    def review(self,r,b):
        return candidate.review("Demo",r["candidate_ref"],b["path"],b["manifest_sha256"],"0.1.0-alpha.1",home=self.home,confirmed=True)
    def test_requires_new_integrated_commit(self):
        with self.assertRaises(ValueError):self.prepare()
    def test_real_candidate_fingerprint_and_draft(self):
        self.integrate();r=self.prepare()
        self.assertEqual(r["status"],"QA_DRAFT_READY")
        self.assertEqual(r["build_identity"],build_identity.snapshot(self.repo)[0])
        self.assertEqual(r["candidate_ref"],self.prepare()["candidate_ref"])
        self.assertEqual(len(agents.listing("Demo",self.home)),3)
        self.assertFalse(r["queue_staging_available"])
    def test_review_uses_existing_guard_and_never_approves(self):
        self.integrate();r=self.prepare();out=self.review(r,self.bundle(r))
        self.assertEqual(out["status"],"RELEASE_DRAFT_READY")
        self.assertIn("RELEASE-404",out["release_prompt"])
        self.assertFalse(out["publish_authorized"]);self.assertFalse(out["independent_acceptance"])
        self.assertFalse(out["gold_certified"])
    def test_regression_returns_to_qa(self):
        self.integrate();r=self.prepare();out=self.review(r,self.bundle(r,blocked=True))
        self.assertEqual(out["status"],"RETURN_TO_QA")
        self.assertIsNone(out["release_prompt"])
    def test_wrong_baseline_and_inventory(self):
        self.integrate();r=self.prepare()
        for kwargs in ({"wrong_base":True},{"wrong_build":True}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):self.review(r,self.bundle(r,**kwargs))
    def test_changed_candidate_or_context_blocks(self):
        self.integrate();r=self.prepare();b=self.bundle(r)
        p=self.home/"team404"/"Demo"/"lessons.md"
        original=p.read_bytes();p.write_bytes(b"new context")
        with self.assertRaises(ValueError):self.review(r,b)
        p.write_bytes(original);(self.repo/"index.html").write_bytes(b"third");self.commit()
        with self.assertRaises(ValueError):self.review(r,b)
    def test_tampered_bundle(self):
        self.integrate();r=self.prepare();b=self.bundle(r)
        (Path(b["path"])/"log.txt").write_bytes(b"tampered")
        with self.assertRaises(ValueError):self.review(r,b)
    def test_bad_source_and_tampered_record(self):
        self.integrate()
        with self.assertRaises(ValueError):candidate.prepare("Demo",self.source["handoff_sha256"],"f"*32,self.note,home=self.home,confirmed=True)
        r=self.prepare();b=self.bundle(r)
        p=self.home/"team404"/"Demo"/"candidates"/(r["candidate_ref"]+".json")
        p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(ValueError):self.review(r,b)
    def test_explicit_consent(self):
        self.integrate()
        with self.assertRaises(ValueError):candidate.prepare("Demo",self.source["handoff_sha256"],self.source["task_id"],self.note,home=self.home)
        r=self.prepare();b=self.bundle(r)
        with self.assertRaises(ValueError):candidate.review("Demo",r["candidate_ref"],b["path"],b["manifest_sha256"],"0.1.0-alpha.1",home=self.home)
