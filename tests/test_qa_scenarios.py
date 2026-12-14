import os
import tempfile
import unittest
from pathlib import Path
import qa_scenarios
import playtest
import studio

def plan(*steps):
    return {"schema": 1, "name": "fixture", "steps": list(steps)}

class ScenarioContractTests(unittest.TestCase):
    def test_requires_assertion(self):
        with self.assertRaises(ValueError):
            qa_scenarios.validate(plan({"action": "press", "key": "w"}))

    def test_rejects_script(self):
        with self.assertRaises(ValueError):
            qa_scenarios.validate(plan({"action": "evaluate", "script": "1"}))

    def test_rejects_extra_fields(self):
        with self.assertRaises(ValueError):
            qa_scenarios.validate(plan({"action": "visible", "selector": "#x", "extra": True}))

    def test_rejects_unbounded_hold(self):
        with self.assertRaises(ValueError):
            qa_scenarios.validate(plan({"action": "hold", "key": "w", "ms": 100000},
                                       {"action": "visible", "selector": "#x"}))

    def test_rejects_empty_expected(self):
        with self.assertRaises(ValueError):
            qa_scenarios.validate(plan({"action": "text", "selector": "#x", "expected": ""}))

    def test_normalizes(self):
        data = plan({"action": "hold", "key": "w", "ms": 100},
                    {"action": "text", "selector": "#x", "expected": "moved"})
        self.assertEqual(qa_scenarios.validate(data), data)

class ScenarioBrowserTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        root = self.home / "projects" / "Demo"
        root.mkdir(parents=True)
        (root / "index.html").write_text(
            '<button id="start" onclick="this.hidden=true">Start</button><div id="state">idle</div>'
            '<script>document.addEventListener("keydown", e=>{if(e.key==="w")'
            'document.getElementById("state").textContent="moved"})</script>', encoding="utf-8")
        studio.git(["init"], root)
        studio.git(["add", "index.html"], root)
        studio.git(["-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "commit", "-m", "scenario fixture"], root)

    def run_scenario(self, data):
        return playtest.run("Demo", trusted=True, home=self.home, wait_ms=100,
                            executable=os.environ.get("PLAYTEST_CHROMIUM"), scenario=data)

    def test_browser_actions_and_evidence(self):
        data = plan({"action": "click", "selector": "#start"},
                    {"action": "hidden", "selector": "#start"},
                    {"action": "hold", "key": "w", "ms": 100},
                    {"action": "text", "selector": "#state", "expected": "moved"},
                    {"action": "capture"})
        report, out = self.run_scenario(data)
        self.assertEqual(report["status"], "PASS_SCENARIO", report)
        evidence = report["scenario"]["steps"][-1]["evidence"]
        self.assertTrue((out / evidence["path"]).is_file())

    def test_wrong_assertion_fails_and_stops(self):
        report, _ = self.run_scenario(plan(
            {"action": "text", "selector": "#state", "expected": "wrong"},
            {"action": "press", "key": "w"}))
        self.assertEqual(report["status"], "FAIL", report)
        self.assertEqual(report["scenario"]["steps"][1]["status"], "NOT_RUN")

if __name__ == "__main__":
    unittest.main()
