import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import production_ui as ui
import studio
from installer.build import payload_paths

class ProductionUITests(unittest.TestCase):
    def test_explicit_consent(self):
        with patch.object(ui.pr,"inspect") as inspect:
            with self.assertRaises(ValueError):ui.execute("Demo","inspect",{})
            inspect.assert_not_called()
    def test_game_consent(self):
        with patch.object(ui.pr,"measure_web") as run:
            with self.assertRaises(ValueError):ui.execute("Demo","measure_web",{"profile":"missing.json"},trusted=True)
            run.assert_not_called()
    def test_dispatch_and_export(self):
        with patch.object(ui.pr,"inspect",return_value={"fixture":True}) as inspect,patch.object(ui.pr,"render",return_value="fixture"),patch.object(ui.pr,"export_report",return_value="report.html") as export:
            self.assertIn("report.html",ui.execute("Demo","inspect",{},"report.html",trusted=True))
            inspect.assert_called_once_with("Demo");export.assert_called_once_with({"fixture":True},"report.html")
    def test_profile_bounds(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"large.json";p.write_bytes(b"x"*65537)
            with self.assertRaises(ValueError):ui.execute("Demo","plan_compliance",{"profile":str(p)},trusted=True)
    def test_cli_and_payload(self):
        with patch("production_readiness.main",return_value=0) as main:
            self.assertEqual(studio.main(["production","inspect","Demo","--trust-checkout"]),0)
            main.assert_called_once_with(["inspect","Demo","--trust-checkout"])
        names={n for n,_ in payload_paths(Path(__file__).resolve().parents[1])}
        self.assertTrue({"production_ui.py","production_readiness.py","production_recovery.py","production_compliance.py","production_chaos.py","chaos_controls.py","production_security.py","production_performance.py","production_evidence.py","INTEGRATION-404.md"}<=names)
