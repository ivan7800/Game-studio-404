import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import production_readiness as pr
import production_security as security
import studio

class SourceAuditTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name);self.root=self.home/"projects"/"Demo";self.root.mkdir(parents=True)
        url="https://github.com/example/Demo"
        studio.write_json(self.home/"catalog.json",{"Demo":url})
        studio.git(["init","-b","main"],self.root);studio.git(["remote","add","origin",url],self.root)
        (self.root/"sprite.png").write_bytes(b"fixture asset")
        (self.root/"RIGHTS.md").write_text("Fixture documentation, not real authorization",encoding="utf-8")
        self.commit()
    def commit(self):
        studio.git(["add","-A"],self.root)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","fixture"],self.root)
    def hash(self,name):return hashlib.sha256((self.root/name).read_bytes()).hexdigest()
    def declaration(self,**kwargs):
        row={"path":"sprite.png","sha256":self.hash("sprite.png"),"source":"fixture","author":"fixture",
             "license":"fixture only","redistribution":"allowed","commercial":"allowed","attribution":"fixture",
             "proof":[{"path":"RIGHTS.md","sha256":self.hash("RIGHTS.md")}]}
        row.update(kwargs);return row
    def write_ledger(self,rows):
        studio.write_json(self.root/security.LEDGER,{"schema":1,"project":"Demo","assets":rows})
        self.commit()
    def review(self):return pr.audit_source("Demo",home=self.home)
    def test_unknown_asset_blocks(self):
        r=self.review()
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(r["source_review"]["licenses"]["unresolved"],1)
        self.assertEqual(r["source_review"]["licenses"]["assets"][0]["status"],"UNKNOWN_RIGHTS")
    def test_documented_not_authorized(self):
        self.write_ledger([self.declaration()])
        r=self.review()
        self.assertEqual(r["status"],"PENDING_EVALUATION")
        self.assertEqual(r["source_review"]["licenses"]["status"],"DOCUMENTED_SCOPE_ONLY")
        self.assertEqual(r["source_review"]["licenses"]["commercial_distribution"],"NOT_AUTHORIZED")
        self.assertFalse(r["publish_authorized"])
        self.assertIn("Seguridad y licencias",pr.render(r,"html"))
    def test_denial_blocks(self):
        self.write_ledger([self.declaration(commercial="denied")])
        r=self.review()
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(r["source_review"]["licenses"]["assets"][0]["status"],"DENIED_DECLARED")
    def test_changed_asset_blocks(self):
        self.write_ledger([self.declaration()])
        (self.root/"sprite.png").write_bytes(b"changed")
        self.commit()
        self.assertIn("ASSET_HASH_CHANGED",self.review()["source_review"]["licenses"]["assets"][0]["reasons"])
    def test_changed_document_blocks(self):
        self.write_ledger([self.declaration()])
        (self.root/"RIGHTS.md").write_text("changed",encoding="utf-8")
        self.commit()
        self.assertIn("RIGHTS_DOCUMENT_HASH_CHANGED",self.review()["source_review"]["licenses"]["assets"][0]["reasons"])
    def test_no_proof_blocks(self):
        self.write_ledger([self.declaration(proof=[])])
        self.assertIn("NO_RIGHTS_DOCUMENT",self.review()["source_review"]["licenses"]["assets"][0]["reasons"])
    def test_stale_entries_block(self):
        self.write_ledger([self.declaration(),self.declaration(path="old.png")])
        self.assertEqual(self.review()["source_review"]["licenses"]["stale_entries"],["old.png"])
    def test_invalid_paths_and_duplicate_records(self):
        for rows in ([self.declaration(path="../outside.png")],[self.declaration(),self.declaration()]):
            self.write_ledger(rows)
            with self.assertRaises(ValueError):self.review()
    def test_secret_redacted_and_no_execution(self):
        secret="ghp_"+"x"*36
        (self.root/"script.js").write_text('const token="'+secret+'";',encoding="utf-8")
        self.commit()
        with patch.object(security.quality_gate,"npm_check") as npm:
            r=self.review();npm.assert_not_called()
        self.assertEqual(r["source_review"]["security"]["status"],"BLOCKED")
        self.assertIn("GITHUB_TOKEN",str(r["source_review"]["security"]["findings"]))
        self.assertNotIn(secret,pr.render(r,"json"))
    def test_dirty_checkout(self):
        (self.root/"sprite.png").write_bytes(b"dirty")
        with patch.object(security.quality_gate,"static_scan") as scan,self.assertRaises(ValueError):self.review()
        scan.assert_not_called()
    def test_inventory_bound(self):
        with patch.object(security,"MAX_ASSETS",0),self.assertRaises(ValueError):self.review()
