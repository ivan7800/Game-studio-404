import hashlib
from pathlib import Path
import tempfile
import unittest
import omega_qa

class EvidenceGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "log.txt").write_bytes(b"fixture only")
        self.commit = "a" * 40
        self.build = "b" * 64
        self.report = {
            "schema": 1, "commit": self.commit, "build_sha256": self.build,
            "checks": [{"id": key, "status": "VERIFICADO",
                        "evidence": [{"path": "log.txt", "sha256": hashlib.sha256(b"fixture only").hexdigest()}]}
                       for key in omega_qa.CHECKS],
            "known_issues": [],
            "review": {"developer": "dev", "tester": "qa", "acceptor": "owner", "independent": True}
        }

    def assess(self):
        return omega_qa.assess(self.report, self.root, self.commit, self.build)

    def test_complete_fixture_is_only_ready_for_review(self):
        self.assertEqual(self.assess()["status"], "READY_FOR_REVIEW")

    def test_missing_check_blocks(self):
        self.report["checks"].pop()
        self.assertEqual(self.assess()["status"], "BLOCKED")

    def test_implemented_is_not_verified(self):
        self.report["checks"][0]["status"] = "IMPLEMENTADO"
        self.assertEqual(self.assess()["status"], "BLOCKED")

    def test_na_cannot_bypass_mandatory(self):
        self.report["checks"][0]["status"] = "NO APLICABLE"
        self.assertEqual(self.assess()["status"], "BLOCKED")

    def test_tampering_invalid(self):
        (self.root / "log.txt").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.assess()

    def test_wrong_commit_invalid(self):
        self.report["commit"] = "c" * 40
        with self.assertRaises(ValueError):
            self.assess()

    def test_wrong_build_invalid(self):
        self.report["build_sha256"] = "d" * 64
        with self.assertRaises(ValueError):
            self.assess()

    def test_path_escape_invalid(self):
        self.report["checks"][0]["evidence"][0]["path"] = "../log.txt"
        with self.assertRaises(ValueError):
            self.assess()

    def test_duplicate_invalid(self):
        self.report["checks"].append(self.report["checks"][0])
        with self.assertRaises(ValueError):
            self.assess()

    def test_high_issue_blocks(self):
        self.report["known_issues"] = [{"id": "BUG-1", "severity": "high", "open": True}]
        self.assertEqual(self.assess()["status"], "BLOCKED")

    def test_same_roles_block(self):
        self.report["review"]["tester"] = " DEV "
        self.assertEqual(self.assess()["status"], "BLOCKED")

    def test_independence_pending_blocks(self):
        self.report["review"]["independent"] = False
        self.assertEqual(self.assess()["status"], "BLOCKED")

    def test_no_evidence_invalid(self):
        self.report["checks"][0]["evidence"] = []
        with self.assertRaises(ValueError):
            self.assess()

if __name__ == "__main__":
    unittest.main()
