import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import godot_adapter as g
import studio

class GodotAdapterTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "game"

    def test_2d(self):
        r = g.create(self.project, "Demo 2D", "2d")
        self.assertEqual(r["status"], "CREATED")
        self.assertIn("Node2D", (self.project/"main.gd").read_text())

    def test_3d(self):
        g.create(self.project, "Demo 3D", "3d")
        self.assertIn("Camera3D", (self.project/"main.tscn").read_text())

    def test_preserve_existing(self):
        self.project.mkdir()
        (self.project/"keep.txt").write_text("keep")
        with self.assertRaises(ValueError):
            g.create(self.project,"Demo","2d")
        self.assertEqual((self.project/"keep.txt").read_text(),"keep")

    def test_invalid_name(self):
        with self.assertRaises(ValueError):
            g.create(self.project,'a"b',"2d")

    def test_consent(self):
        with self.assertRaises(ValueError):
            g.smoke(self.project)

    def test_detect_missing(self):
        with patch("shutil.which",return_value=None):
            self.assertEqual(g.detect()["status"],"NOT_FOUND")

    def mock_smoke(self, run, imported=None):
        g.create(self.project,"Demo","2d")
        output = lambda log, code=0: {"exit_code":code,"truncated":False,"log":log}
        with patch.object(g,"detect",return_value={"status":"DETECTED","executable":"fake"}), \
             patch.object(g,"run_command",side_effect=[output("4.6.1.stable.official"),imported or output(""),run]):
            return g.smoke(self.project,trusted=True)

    def test_success_fixture(self):
        self.assertEqual(self.mock_smoke({"exit_code":0,"truncated":False,"log":g.MARKER})["status"],"PASS_STARTER_SMOKE")

    def test_exit_zero_without_marker_fails(self):
        self.assertEqual(self.mock_smoke({"exit_code":0,"truncated":False,"log":""})["status"],"FAIL")

    def test_script_error_fails(self):
        self.assertEqual(self.mock_smoke({"exit_code":0,"truncated":False,"log":"SCRIPT ERROR:\n"+g.MARKER})["status"],"FAIL")

    def test_timeout_fails(self):
        self.assertEqual(self.mock_smoke({"exit_code":None,"truncated":False,"log":""})["status"],"FAIL")

    def test_import_error_stops(self):
        r = self.mock_smoke({}, {"exit_code":0,"truncated":False,"log":"ERROR: import failure"})
        self.assertIsNone(r["run"])
        self.assertEqual(r["status"],"FAIL")

    def test_cli_dispatch(self):
        with patch.object(g,"main",return_value=1) as run:
            self.assertEqual(studio.main(["godot","detect"]),1)
            run.assert_called_once_with(["detect"])

if __name__ == "__main__":
    unittest.main()
