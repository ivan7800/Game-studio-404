import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import omega_evidence as e

class EvidenceBundleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.src = self.root / "source"
        self.src.mkdir()
        self.store = self.root / "store"
        (self.src / "report.json").write_text('{"status":"fixture"}', encoding="utf-8")
        (self.src / "capture.png").write_bytes(b"fixture bytes")
        self.commit = "a"*40
        self.build = "b"*64

    def capture(self, names=None):
        return e.capture(self.store, self.src, "Demo", self.commit, self.build,
                         "playtest", names if names is not None else ["report.json","capture.png"])

    def test_roundtrip(self):
        r = self.capture()
        v = e.verify(r["path"], r["manifest_sha256"])
        self.assertEqual(v["status"], "REFERENCE_MATCH")
        self.assertEqual(len(v["manifest"]["files"]), 2)

    def test_no_reference_not_authenticated(self):
        self.assertEqual(e.verify(self.capture()["path"])["status"], "SELF_CONSISTENT")

    def test_tamper(self):
        p = Path(self.capture()["path"])
        (p/"report.json").write_text("changed")
        with self.assertRaises(ValueError):
            e.verify(p)

    def test_missing(self):
        p = Path(self.capture()["path"])
        (p/"capture.png").unlink()
        with self.assertRaises(ValueError):
            e.verify(p)

    def test_extra_file(self):
        p = Path(self.capture()["path"])
        (p/"extra.txt").write_text("extra")
        with self.assertRaises(ValueError):
            e.verify(p)

    def test_manifest_rewritten(self):
        r = self.capture()
        p = Path(r["path"])
        m = json.loads((p/"manifest.json").read_bytes())
        m["kind"] = "manual"
        (p/"manifest.json").write_bytes(e.canonical(m))
        with self.assertRaises(ValueError):
            e.verify(p, r["manifest_sha256"])

    def test_history_preserves_runs(self):
        self.capture()
        self.capture()
        self.assertEqual(len(e.history(self.store,"Demo",self.commit,self.build)["bundles"]),2)

    def test_history_flags_invalid(self):
        p = Path(self.capture()["path"])
        (p/"report.json").write_text("bad")
        self.assertEqual(e.history(self.store,"Demo",self.commit,self.build)["status"],"REVIEW_REQUIRED")

    def test_traversal(self):
        with self.assertRaises(ValueError):
            self.capture(["../report.json"])

    def test_duplicate_case(self):
        with self.assertRaises(ValueError):
            self.capture(["report.json","REPORT.JSON"])

    def test_link_rejected(self):
        real = e.linked
        with patch.object(e,"linked",side_effect=lambda p:p==self.src/"report.json" or real(p)):
            with self.assertRaises(ValueError):
                self.capture()

    def test_empty_file(self):
        (self.src/"report.json").write_bytes(b"")
        with self.assertRaises(ValueError):
            self.capture()

    def test_failed_capture_no_published_bundle(self):
        with self.assertRaises(ValueError):
            self.capture(["report.json","missing.txt"])
        self.assertEqual(e.history(self.store,"Demo",self.commit,self.build)["bundles"],[])

    def test_wrong_identity(self):
        with self.assertRaises(ValueError):
            e.capture(self.store,self.src,"Demo","bad",self.build,"playtest",["report.json"])

if __name__ == "__main__":
    unittest.main()
