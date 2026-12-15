import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import production_compliance as compliance
import production_readiness as pr
import studio

def profile():
    return {"schema":1,"platforms":["windows","web"],"channels":["github-pages"],"distribution":"free",
            "features":{key:"no" for key in compliance.FEATURES}}

class CompliancePlanTests(unittest.TestCase):
    def test_baseline_and_exclusions_never_pass(self):
        r=compliance.plan(profile())
        self.assertEqual(r["status"],"REVIEW_PENDING")
        self.assertTrue(all(x["status"]=="PENDIENTE" for x in r["checks"]))
        self.assertFalse(r["publish_authorized"])
        self.assertFalse(r["gold_certified"])
        self.assertEqual(next(x for x in r["checks"] if x["id"]=="ads_review")["applicability"],"EXCLUSION_PROPOSED")
    def test_features_drive_tasks(self):
        p=profile();p["features"]["purchases"]="yes";p["features"]["analytics"]="unknown"
        r=compliance.plan(p)
        self.assertEqual(r["status"],"SCOPE_UNRESOLVED")
        self.assertEqual(r["unknown_features"],["analytics"])
        self.assertEqual(next(x for x in r["checks"] if x["id"]=="purchase_review")["applicability"],"REVIEW_REQUIRED")
    def test_invalid_profiles(self):
        for changes in ({"schema":True},{"platforms":[]},{"platforms":["web","web"]},{"channels":["unknown"]},{"distribution":"other"},{"features":{}},{"extra":True}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):compliance.plan(dict(profile(),**changes))
    def test_canonical_profile(self):
        p=profile();q=profile();q["platforms"].reverse()
        self.assertEqual(compliance.plan(p)["profile_sha256"],compliance.plan(q)["profile_sha256"])
    def test_invalid_plan_does_not_audit(self):
        with patch.object(pr,"audit_source") as audit,self.assertRaises(ValueError):
            pr.plan_compliance("Demo",{})
        audit.assert_not_called()

class ConsolidatedReviewTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name);self.root=self.home/"projects"/"Demo";self.root.mkdir(parents=True)
        url="https://github.com/example/Demo"
        studio.write_json(self.home/"catalog.json",{"Demo":url})
        studio.git(["init","-b","main"],self.root);studio.git(["remote","add","origin",url],self.root)
        (self.root/"index.html").write_text("<p>fixture</p>",encoding="utf-8")
        self.commit()
    def commit(self):
        studio.git(["add","-A"],self.root)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","fixture"],self.root)
    def test_real_source_and_plan(self):
        r=pr.plan_compliance("Demo",profile(),home=self.home)
        self.assertEqual(r["status"],"PENDING_EVALUATION")
        self.assertEqual(r["source_review"]["security"]["status"],"STATIC_SCOPE_CLEAR")
        self.assertEqual(r["compliance_review"]["status"],"REVIEW_PENDING")
        self.assertIn("Plan de cumplimiento",pr.render(r,"html"))
        self.assertIn("EXCLUSION_PROPOSED",pr.render(r,"md"))
        self.assertFalse(r["publish_authorized"])
    def test_source_blockers_preserved(self):
        (self.root/"unknown.png").write_bytes(b"synthetic asset")
        self.commit()
        r=pr.plan_compliance("Demo",profile(),home=self.home)
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(r["source_review"]["licenses"]["unresolved"],1)
        self.assertTrue(any("Licencias" in x for x in r["blockers"]))
    def test_unknown_scope_blocks(self):
        p=profile();p["distribution"]="unknown";p["features"]["personal_data"]="unknown"
        r=pr.plan_compliance("Demo",p,home=self.home)
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(set(r["compliance_review"]["unknown_features"]),{"distribution","personal_data"})
        self.assertFalse(r["gold_certified"])
    def test_dirty_checkout(self):
        (self.root/"index.html").write_text("dirty",encoding="utf-8")
        with self.assertRaises(ValueError):pr.plan_compliance("Demo",profile(),home=self.home)
