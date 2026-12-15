import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import team404_ui as ui
import studio
from installer.build import payload_paths

class TeamUITests(unittest.TestCase):
    def test_exact_actions_and_consent(self):
        self.assertEqual(len(ui.GROUPS),5)
        self.assertEqual(len(ui.SPECS),23)
        with patch("team404.init") as init:
            with self.assertRaises(ValueError):ui.execute("Demo","init",{"provider":"manual"})
            with self.assertRaises(ValueError):ui.execute("Demo","init",{"provider":"invalid"},confirmed=True)
            init.assert_not_called()
    def test_provider_diagnostics_read_only(self):
        import json
        with patch("team404_providers.codex_executable",return_value="/fake/codex"), patch("swarm_bridge.context",return_value=("owner/repo","a"*40)), patch("team404_providers.run_codex") as run:
            result=json.loads(ui.execute("Demo","provider-diagnostics",{},confirmed=True))
            self.assertEqual(result["codex"],"DIRECT_EXECUTABLE_DETECTED")
            self.assertEqual(result["project_context"],"LOCAL_CONTEXT_VALID")
            self.assertEqual(result["authentication"],"NOT_CHECKED")
            self.assertFalse(result["provider_invoked"])
            self.assertFalse(result["publish_authorized"])
            run.assert_not_called()
    def test_provider_diagnostics_missing(self):
        import json
        with patch("team404_providers.codex_executable",side_effect=ValueError("missing")), patch("swarm_bridge.context",side_effect=ValueError("dirty")):
            result=json.loads(ui.execute("Demo","provider-diagnostics",{},confirmed=True))
            self.assertEqual(result["codex"],"MANUAL_PROMPT_REQUIRED")
            self.assertEqual(result["project_context"],"BLOCKED")
    def test_version_probe_consent(self):
        with patch("subprocess.run") as run:
            with self.assertRaises(ValueError):
                ui.execute("Demo","provider-version",{},confirmed=True)
            run.assert_not_called()
    def test_version_probe_fixed_command(self):
        import subprocess
        with patch("team404_providers.codex_executable",return_value="/fake/codex"), patch("subprocess.run",return_value=subprocess.CompletedProcess([],0,b"codex-cli 0.99.1\n")) as run:
            r=ui.provider_version_probe(confirmed=True,trust_config=True)
            self.assertEqual(r["version"],"0.99.1")
            self.assertEqual(r["authentication"],"NOT_CHECKED")
            self.assertEqual(run.call_args.args[0],["/fake/codex","--version"])
            self.assertFalse(run.call_args.kwargs["shell"])
    def test_version_probe_timeout_and_redaction(self):
        import subprocess
        with patch("team404_providers.codex_executable",return_value="/fake/codex"), patch("subprocess.run",side_effect=subprocess.TimeoutExpired("codex",5)):
            self.assertEqual(ui.provider_version_probe(confirmed=True,trust_config=True)["status"],"VERSION_TIMEOUT")
        with patch("team404_providers.codex_executable",return_value="/fake/codex"), patch("subprocess.run",return_value=subprocess.CompletedProcess([],0,b"unexpected secret")):
            r=ui.provider_version_probe(confirmed=True,trust_config=True)
            self.assertEqual(r["status"],"VERSION_OUTPUT_UNRECOGNIZED")
            self.assertNotIn("secret",str(r))
    def test_provider_double_consent(self):
        with patch("team404_providers.run_codex") as run:
            v={"ref":"a"*64,"plan_ref":"b"*64,"timeout":"600"}
            with self.assertRaises(ValueError):ui.execute("Demo","codex-run",v,confirmed=True)
            run.assert_not_called()
            run.return_value={"status":"fixture"}
            self.assertIn("fixture",ui.execute("Demo","codex-run",v,confirmed=True,trust_config=True))
            self.assertTrue(run.call_args.kwargs["trust_config"])
    def test_review_dispatch(self):
        with patch("team404_candidate.review",return_value={"status":"RETURN_TO_QA"}) as review:
            v={"candidate_ref":"a"*64,"bundle":"bundle","manifest_sha":"b"*64,"version":"0.1.0-alpha.1"}
            self.assertIn("RETURN_TO_QA",ui.execute("Demo","review",v,confirmed=True))
            review.assert_called_once()
    def test_note_bounds(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"large.json";p.write_bytes(b"x"*8193)
            with self.assertRaises(ValueError):ui.read_note(p)
    def test_payload_and_version(self):
        names={n for n,_ in payload_paths(Path(__file__).resolve().parents[1])}
        self.assertTrue({"team404.py","team404-library.json","team404_handoff.py","team404_candidate.py","team404_memory.py","team404_providers.py","team404_ui.py","TEAM-404.md","examples/team404-handoff.json"}<=names)
        self.assertEqual(studio.VERSION,"3.2.0-alpha.2")
