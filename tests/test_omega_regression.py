import copy
import hashlib
import json
import unittest
import omega_regression

def report(commit="a", build="b"):
    plan = {"schema": 1, "name": "fixture", "steps": [
        {"action": "press", "key": "w"}, {"action": "visible", "selector": "#state"}]}
    identity = {"folder": ".", "sha256": build * 64}
    return {"project": "Demo", "entry": "index.html", "commit": commit * 40,
            "end_commit": commit * 40, "dirty": False, "end_dirty": False,
            "build_identity": identity, "end_build_identity": copy.deepcopy(identity),
            "status": "PASS_SCENARIO", "errors": [], "blocked_external": [],
            "scenario": {"name": plan["name"], "plan": plan,
                         "scenario_sha256": hashlib.sha256(json.dumps(plan, sort_keys=True,
                         ensure_ascii=True, separators=(",", ":")).encode()).hexdigest(),
                         "status": "PASS", "steps": [
                             {"step": 1, "action": "press", "status": "PASS"},
                             {"step": 2, "action": "visible", "status": "PASS"}]}}

def fail(r):
    r["status"] = "FAIL"
    r["scenario"]["status"] = "FAIL"
    r["scenario"]["steps"][1]["status"] = "FAIL"
    return r

class RegressionTests(unittest.TestCase):
    def setUp(self):
        self.old = report()
        self.new = report("c", "d")

    def compare(self):
        return omega_regression.compare(self.old, self.new)

    def test_equivalent_passes(self):
        self.assertEqual(self.compare()["status"], "NO_REGRESSION_OBSERVED")

    def test_regression_suspected(self):
        fail(self.new)
        r = self.compare()
        self.assertEqual(r["status"], "REGRESSION_SUSPECTED")
        self.assertEqual(r["changes"][0]["step"], 2)

    def test_repeatability_failure(self):
        self.new = fail(report())
        self.assertEqual(self.compare()["status"], "REPEATABILITY_FAILURE")

    def test_improvement(self):
        fail(self.old)
        self.assertEqual(self.compare()["status"], "IMPROVEMENT_OBSERVED")

    def test_bad_baseline(self):
        fail(self.old)
        fail(self.new)
        self.assertEqual(self.compare()["status"], "BASELINE_NOT_PASSING")

    def test_dirty_candidate(self):
        self.new["end_dirty"] = True
        self.assertEqual(self.compare()["status"], "INCONCLUSIVE")

    def test_external_block(self):
        self.new["blocked_external"] = ["external"]
        self.new["status"] = "INCONCLUSIVE"
        self.assertEqual(self.compare()["status"], "INCONCLUSIVE")

    def test_same_commit_changed_build(self):
        self.new = report("a", "d")
        self.assertEqual(self.compare()["status"], "INCONCLUSIVE")

    def test_different_project(self):
        self.new["project"] = "Other"
        with self.assertRaises(ValueError):
            self.compare()

    def test_tampered_plan(self):
        self.new["scenario"]["plan"]["steps"][0]["key"] = "s"
        with self.assertRaises(ValueError):
            self.compare()

    def test_false_pass(self):
        self.new["scenario"]["steps"][1]["status"] = "NOT_RUN"
        with self.assertRaises(ValueError):
            self.compare()

    def test_mismatched_step(self):
        self.new["scenario"]["steps"][1]["action"] = "hidden"
        with self.assertRaises(ValueError):
            self.compare()

if __name__ == "__main__":
    unittest.main()
