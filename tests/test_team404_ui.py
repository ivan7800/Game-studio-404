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
        self.assertEqual(len(ui.SPECS),21)
        with patch("team404.init") as init:
            with self.assertRaises(ValueError):ui.execute("Demo","init",{"provider":"manual"})
            with self.assertRaises(ValueError):ui.execute("Demo","init",{"provider":"invalid"},confirmed=True)
            init.assert_not_called()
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
        self.assertEqual(studio.VERSION,"3.2.0-alpha.1")
