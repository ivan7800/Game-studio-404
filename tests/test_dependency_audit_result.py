import unittest
from dependency_audit_result import evaluate

class AuditResultTests(unittest.TestCase):
    def setUp(self):
        self.resolved="Pillow==13.0.0\nsetuptools==84.2.1\n"
        self.report={"dependencies":[{"name":"pillow","version":"13.0.0","vulns":[]},
                    {"name":"setuptools","version":"84.2.1","vulns":[]}]}
    def test_complete(self):
        self.assertEqual(evaluate(self.resolved,self.report)["status"],"NO_KNOWN_ADVISORIES_REPORTED")
    def test_advisory_blocks(self):
        self.report["dependencies"][0]["vulns"]=[{"id":"FIXTURE","fix_versions":[]}]
        self.assertEqual(evaluate(self.resolved,self.report)["status"],"BLOCKED")
    def test_missing_package(self):
        self.report["dependencies"].pop()
        with self.assertRaises(ValueError):evaluate(self.resolved,self.report)
    def test_skipped(self):
        self.report["dependencies"][0]["skip_reason"]="fixture"
        with self.assertRaises(ValueError):evaluate(self.resolved,self.report)
    def test_wrong_version(self):
        self.report["dependencies"][0]["version"]="12.3.0"
        with self.assertRaises(ValueError):evaluate(self.resolved,self.report)
    def test_duplicate(self):
        self.report["dependencies"].append(self.report["dependencies"][0])
        with self.assertRaises(ValueError):evaluate(self.resolved,self.report)
    def test_invalid_empty(self):
        with self.assertRaises(ValueError):evaluate("",{"dependencies":[]})
