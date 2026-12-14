import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import omega_evidence
import omega_qa
import omega_release_guard as guard
from test_omega_regression import report, fail

class ReleaseGuardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.src = self.root / "source"
        self.src.mkdir()
        self.store = self.root / "store"
        self.old = report("a", "b")
        self.new = report("c", "d")
        self.commit = self.new["commit"]
        self.build = self.new["build_identity"]["sha256"]
        self.q = {"schema": 1, "project": "Demo", "commit": self.commit,
                  "build_sha256": self.build, "known_issues": [],
                  "review": {"developer": "dev", "tester": "qa", "acceptor": "owner", "independent": True},
                  "checks": [{"id": k, "status": "VERIFICADO",
                              "evidence": [{"path": "log.txt", "sha256": hashlib.sha256(b"fixture").hexdigest()}]}
                             for k in omega_qa.CHECKS]}

    def bundle(self, kind="acceptance"):
        (self.src / "log.txt").write_bytes(b"fixture")
        for name, obj in (("qa.json", self.q), ("baseline.json", self.old), ("candidate.json", self.new)):
            (self.src / name).write_text(json.dumps(obj), encoding="utf-8")
        return omega_evidence.capture(self.store, self.src, "Demo", self.commit, self.build, kind,
                                      ["qa.json", "baseline.json", "candidate.json", "log.txt"])

    def evaluate(self, version="1.0.0-rc.1", bundle=None):
        b = bundle or self.bundle()
        return guard.evaluate(b["path"], b["manifest_sha256"], "Demo", self.commit, self.build, version)

    def test_stages(self):
        for v, stage in (("0.1.0-alpha.1","ALPHA"),("0.2.0-beta.2","BETA"),
                         ("1.0.0-rc.1","RC"),("1.0.0","GOLD")):
            self.assertEqual(guard.version_stage(v), stage)

    def test_bad_version(self):
        for v in ("v1.0", "01.0.0", "1.0.0-rc.0", "1.0.0-gold"):
            with self.assertRaises(ValueError):
                guard.version_stage(v)

    def test_ready_never_authorizes(self):
        r = self.evaluate("1.0.0")
        self.assertEqual(r["status"], "READY_FOR_HUMAN_REVIEW")
        self.assertFalse(r["gold_certified"])
        self.assertFalse(r["publish_authorized"])

    def test_missing_check_blocks_even_alpha(self):
        self.q["checks"].pop()
        self.assertEqual(self.evaluate("0.1.0-alpha.1")["status"], "BLOCKED")

    def test_high_issue_blocks(self):
        self.q["known_issues"] = [{"id":"BUG-1","severity":"high","open":True}]
        self.assertEqual(self.evaluate()["status"], "BLOCKED")

    def test_regression_blocks(self):
        fail(self.new)
        self.assertEqual(self.evaluate()["status"], "BLOCKED")

    def test_same_candidate_blocks(self):
        self.old = self.new
        self.assertEqual(self.evaluate()["status"], "BLOCKED")

    def test_wrong_project_rejected(self):
        self.q["project"] = "Other"
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_wrong_bundle_kind(self):
        with self.assertRaises(ValueError):
            self.evaluate(bundle=self.bundle("manual"))

    def test_tampering_rejected(self):
        b = self.bundle()
        (Path(b["path"])/"log.txt").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.evaluate(bundle=b)

    def test_external_reference_required(self):
        b = self.bundle()
        with self.assertRaises(ValueError):
            guard.evaluate(b["path"], None, "Demo", self.commit, self.build, "1.0.0")

    def test_preflight_preserves_publisher_checks(self):
        b = self.bundle()
        with patch("publisher.context", return_value=(self.root, "url")), \
             patch("publisher.clean_main", return_value=self.commit), \
             patch("build_identity.snapshot", return_value=({"folder":".","sha256":self.build},set())), \
             patch("publisher.evidence", side_effect=ValueError("old gate blocked")):
            with self.assertRaisesRegex(ValueError, "old gate blocked"):
                guard.preflight("Demo",".","1.0.0",b["path"],b["manifest_sha256"],"q","p",home=self.root)

    def test_preflight_wrong_smoke_build(self):
        b = self.bundle()
        with patch("publisher.context", return_value=(self.root, "url")), \
             patch("publisher.clean_main", return_value=self.commit), \
             patch("build_identity.snapshot", return_value=({"folder":".","sha256":self.build},set())), \
             patch("publisher.evidence", return_value={"playtest_sha256":"a"*64}), \
             patch("publisher.load_record", return_value=({"build_identity":{"folder":"other","sha256":self.build}},"a"*64)):
            with self.assertRaisesRegex(ValueError, "no corresponde"):
                guard.preflight("Demo",".","1.0.0",b["path"],b["manifest_sha256"],"q","p",home=self.root)

if __name__ == "__main__":
    unittest.main()
