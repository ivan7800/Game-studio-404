"""3.0 candidate packaging contract; no certification implied."""
import re
import unittest
from pathlib import Path
import studio
import godot_framework
from installer.build import payload_paths

ROOT=Path(__file__).resolve().parents[1]

class CandidateTests(unittest.TestCase):
    def test_version_consistency(self):
        source=(ROOT/"installer/windows_setup.py").read_text(encoding="utf-8")
        self.assertIn("VERSION = '"+studio.VERSION+"'",source)
        self.assertEqual(studio.VERSION,"3.1.0-alpha.2")

    def test_framework_payload(self):
        names={n for n,_ in payload_paths(ROOT)}
        expected={"godot_adapter.py","godot_framework.py","godot_build.py","godot_center.py",
                  "ecosystem404.py","omega_qa.py","omega_evidence.py","omega_regression.py",
                  "omega_release_guard.py","RC3-ACCEPTANCE.md","tests/test_rc3_candidate.py"}
        expected.update("framework404/"+n for n in godot_framework.FILES)
        self.assertTrue(expected<=names,expected-names)

    def test_acceptance_never_gold(self):
        import final_acceptance
        self.assertIn("godot_windows_export_runtime",final_acceptance.MANUAL)
        self.assertIn("mandatory_release_guard_integration",final_acceptance.MANUAL)
