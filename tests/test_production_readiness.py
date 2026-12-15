import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import production_readiness as pr
import studio

class ProductionOverviewTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home=Path(temp.name)
        self.project="Demo"
        self.url="https://github.com/example/Demo"
        studio.write_json(self.home/"catalog.json",{self.project:self.url})
        self.root=self.home/"projects"/self.project
    def checkout(self):
        self.root.mkdir(parents=True)
        studio.git(["init","-b","main"],self.root)
        studio.git(["remote","add","origin",self.url],self.root)
        (self.root/"index.html").write_text("<p>fixture</p>",encoding="utf-8")
        studio.git(["add","index.html"],self.root)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","fixture"],self.root)
        return studio.git(["rev-parse","HEAD"],self.root)
    def inspect(self):
        return pr.inspect(self.project,home=self.home)
    def test_missing_checkout(self):
        r=self.inspect()
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(len(r["protocols"]),12)
        self.assertTrue(all(x["status"]=="PENDIENTE" for x in r["protocols"]))
        self.assertFalse(r["publish_authorized"])
        self.assertFalse(r["gold_certified"])
    def test_unknown_project(self):
        with self.assertRaises(ValueError):pr.inspect("Unknown",home=self.home)
    def test_clean_checkout_and_dirty(self):
        sha=self.checkout()
        r=self.inspect()
        self.assertEqual((r["status"],r["commit"],r["engine_markers"]),("PENDING_EVALUATION",sha,["WEB"]))
        self.assertIsNone(r["build_sha256"])
        self.assertEqual(studio.git(["status","--porcelain"],self.root),"")
        (self.root/"index.html").write_text("dirty",encoding="utf-8")
        self.assertEqual(self.inspect()["status"],"BLOCKED")
    def test_origin_mismatch(self):
        self.checkout()
        studio.git(["remote","set-url","origin","https://github.com/example/Other"],self.root)
        self.assertEqual(self.inspect()["local"],"ORIGIN_MISMATCH")
        self.assertEqual(self.inspect()["status"],"BLOCKED")
    def fixture_preflight(self,sha,status="READY_FOR_HUMAN_REVIEW"):
        return {"project":self.project,"commit":sha,"build_sha256":"a"*64,"version":"1.0.0-rc.1",
                "manifest_sha256":"b"*64,"status":status,"qa_status":"READY_FOR_REVIEW",
                "regression_status":"NO_REGRESSION_OBSERVED","publisher_evidence":{"quality_id":"c"*32,"playtest_id":"d"*32},
                "publish_authorized":False,"gold_certified":False,"blockers":["fixture blocked"] if status=="BLOCKED" else []}
    def review(self):
        return pr.review_web(self.project,".","1.0.0-rc.1","bundle","b"*64,"c"*32,"d"*32,home=self.home)
    def test_delegate_existing_preflight(self):
        sha=self.checkout()
        with patch.object(pr.guard,"preflight",return_value=self.fixture_preflight(sha)) as run:
            r=self.review()
            run.assert_called_once_with(self.project,".","1.0.0-rc.1","bundle","b"*64,"c"*32,"d"*32,home=self.home)
        self.assertEqual(r["status"],"PENDING_EVALUATION")
        self.assertEqual(r["legacy_review"]["status"],"READY_FOR_HUMAN_REVIEW")
        self.assertEqual(r["build_sha256"],"a"*64)
        self.assertTrue(all(x["status"]=="PENDIENTE" for x in r["protocols"]))
        self.assertFalse(r["publish_authorized"])
    def test_blocked_preflight_propagates(self):
        sha=self.checkout()
        with patch.object(pr.guard,"preflight",return_value=self.fixture_preflight(sha,"BLOCKED")):
            r=self.review()
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(r["blockers"],["fixture blocked"])
        self.assertEqual(r["protocols"][-1]["status"],"BLOQUEADO")
    def test_stale_review_rejected(self):
        self.checkout()
        with patch.object(pr.guard,"preflight",return_value=self.fixture_preflight("f"*40)),self.assertRaises(ValueError):
            self.review()
    def test_dirty_blocks_before_preflight(self):
        self.checkout()
        (self.root/"index.html").write_text("dirty",encoding="utf-8")
        with patch.object(pr.guard,"preflight") as run,self.assertRaises(ValueError):
            self.review()
        run.assert_not_called()
    def test_export_three_formats_no_overwrite(self):
        self.checkout()
        r=self.inspect()
        for fmt in ("json","md","html"):
            p=self.home/("report."+fmt)
            self.assertEqual(pr.export_report(r,p,home=self.home),p.resolve())
            self.assertIn("FUNCTIONAL-404",p.read_text(encoding="utf-8"))
            with self.assertRaises(ValueError):pr.export_report(r,p,home=self.home)
        self.assertEqual(json.loads((self.home/"report.json").read_text())["status"],"PENDING_EVALUATION")
        with self.assertRaises(ValueError):pr.export_report(r,self.root/"report.json",home=self.home)
    def test_html_escaped(self):
        r=self.inspect()
        r["blockers"]=["<script>alert(1)</script>"]
        result=pr.render(r,"html")
        self.assertIn("&lt;script&gt;",result)
        self.assertNotIn("<script>",result)
    def test_cli_requires_explicit_trust(self):
        with patch.object(pr,"inspect") as inspect:
            self.assertEqual(pr.main(["inspect","Demo"]),2)
        inspect.assert_not_called()
