"""Production gate contract checks, using the existing Node test dependency."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]

class TestGamedevGate(unittest.TestCase):
    def test_self_tests(self):
        run = subprocess.run(["node", str(ROOT / "omega/gamedev/gate.mjs"), "--self-test"], capture_output=True, text=True, timeout=30, check=True)
        cases = json.loads(run.stdout)
        self.assertEqual(len(cases), 16)
        self.assertTrue(all(case["pass"] for case in cases))

    def test_template_not_accepted(self):
        run = subprocess.run(["node", str(ROOT / "omega/gamedev/gate.mjs"), str(ROOT / "omega/gamedev/example.json")], capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(json.loads(run.stdout)["status"], "INVALID")
