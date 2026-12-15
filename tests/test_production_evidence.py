import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import omega_evidence
import production_readiness as pr
import studio

class EvidenceReviewTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home=Path(temp.name)
        self.root=self.home/"projects"/"Demo"
        self.root.mkdir(parents=True)
        url="https://github.com/example/Demo"
        studio.write_json(self.home/"catalog.json",{"Demo":url})
        studio.git(["init","-b","main"],self.root)
        studio.git(["remote","add","origin",url],self.root)
        (self.root/"index.html").write_text("<p>fixture</p>",encoding="utf-8")
        studio.git(["add","index.html"],self.root)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","fixture"],self.root)
        self.sha=studio.git(["rev-parse","HEAD"],self.root)
        self.build="a"*64
        self.version="1.0.0-rc.1"
        self.source=self.home/"incoming";self.source.mkdir()
        (self.source/"play.log").write_text("synthetic fixture only",encoding="utf-8")
        self.rec={"id":"FUNCTIONAL-404","status":"VERIFICADO","source":"automated","environment":"virtual",
                  "reviewer":"fixture runner","date":"2026-12-15T07:00:00+00:00","scope":"fixture",
                  "os":"Linux","device":"CI runner","tool":"test","command":"test --fixture",
                  "duration_ms":10,"reason":"synthetic example","artifacts":["play.log"]}
    def capture(self,records=None,issues=None,**overrides):
        data={"schema":1,"project":"Demo","commit":self.sha,"build_sha256":self.build,"version":self.version,
              "records":[self.rec] if records is None else records,"issues":[] if issues is None else issues}
        data.update(overrides)
        studio.write_json(self.source/"production-review.json",data)
        return omega_evidence.capture(self.home/"evidence",self.source,"Demo",self.sha,self.build,"manual",["production-review.json","play.log"])
    def review(self,packet,**overrides):
        args={"project":"Demo","version":self.version,"build":self.build,"bundle":packet["path"],"manifest_sha":packet["manifest_sha256"],"home":self.home}
        args.update(overrides)
        return pr.review_evidence(**args)
    def test_real_bundle_declaration_not_verified(self):
        packet=self.capture();r=self.review(packet)
        self.assertEqual(r["status"],"PENDING_EVALUATION")
        self.assertIsNone(r["build_sha256"])
        self.assertEqual(r["evidence_review"]["build_identity"],"SUPPLIED_NOT_MEASURED")
        self.assertEqual(r["protocols"][0]["declared_status"],"VERIFICADO")
        self.assertEqual(r["protocols"][0]["status"],"PENDIENTE")
        self.assertEqual(r["evidence_review"]["records"]["FUNCTIONAL-404"]["artifacts"][0]["path"],"play.log")
        self.assertFalse(r["publish_authorized"])
        self.assertFalse(r["gold_certified"])
    def test_tamper(self):
        p=self.capture()
        (Path(p["path"])/"play.log").write_text("changed")
        with self.assertRaises(ValueError):self.review(p)
    def test_wrong_reference(self):
        p=self.capture()
        with self.assertRaises(ValueError):self.review(p,manifest_sha="b"*64)
    def test_candidate_and_version(self):
        p=self.capture()
        for overrides in ({"build":"b"*64},{"version":"1.0.0-rc.2"}):
            with self.subTest(overrides=overrides),self.assertRaises(ValueError):self.review(p,**overrides)
        with self.assertRaises(ValueError):self.review(self.capture(commit="f"*40))
    def test_missing_and_self_evidence(self):
        for names in ([],["absent.log"],["production-review.json"],["play.log","play.log"]):
            with self.subTest(names=names),self.assertRaises(ValueError):
                self.review(self.capture(records=[dict(self.rec,artifacts=names)]))
    def test_duplicate_and_unknown_protocol(self):
        for records in ([self.rec,self.rec],[dict(self.rec,id="UNKNOWN")]):
            with self.subTest(records=records),self.assertRaises(ValueError):self.review(self.capture(records=records))
    def test_simulation_not_physical(self):
        with self.assertRaises(ValueError):self.review(self.capture(records=[dict(self.rec,source="simulated",environment="physical")]))
    def test_invalid_metadata(self):
        for updates in ({"date":"2026-12-15T07:00:00"},{"duration_ms":True},{"command":""},{"reviewer":""}):
            with self.subTest(updates=updates),self.assertRaises(ValueError):self.review(self.capture(records=[dict(self.rec,**updates)]))
    def test_exclusion_requires_reason_and_never_waives(self):
        row=dict(self.rec,id="MONETIZATION-404",status="NO APLICABLE",artifacts=[])
        r=self.review(self.capture(records=[row]))
        p=next(x for x in r["protocols"] if x["id"]=="MONETIZATION-404")
        self.assertEqual((p["status"],p["declared_status"]),("PENDIENTE","NO APLICABLE"))
        with self.assertRaises(ValueError):self.review(self.capture(records=[dict(row,reason=" ")]))
    def test_adverse_results_and_issues_block(self):
        issue={"id":"BUG-1","severity":"critical","state":"open","summary":"fixture defect","artifacts":[]}
        r=self.review(self.capture(records=[dict(self.rec,status="FALLIDO")],issues=[issue]))
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(r["protocols"][0]["status"],"BLOQUEADO")
        self.assertIn("Incidencia abierta declarada: BUG-1",r["blockers"])
        self.assertFalse(r["publish_authorized"])
    def test_resolved_issue_requires_evidence(self):
        issue={"id":"BUG-1","severity":"high","state":"resolved","summary":"fixture","artifacts":[]}
        with self.assertRaises(ValueError):self.review(self.capture(issues=[issue]))
    def test_dirty_checkout(self):
        p=self.capture()
        (self.root/"index.html").write_text("dirty")
        with patch.object(pr.production_evidence,"load") as load,self.assertRaises(ValueError):self.review(p)
        load.assert_not_called()
    def test_reports_escape_declarations(self):
        r=self.review(self.capture(records=[dict(self.rec,reason="<script>alert(1)</script>")]))
        html=pr.render(r,"html");md=pr.render(r,"md")
        self.assertIn("&lt;script&gt;",html)
        self.assertNotIn("<script>",html)
        self.assertIn("DECLARATION_ONLY",md)
        self.assertIn("Evidencias e incidencias declaradas",html)
