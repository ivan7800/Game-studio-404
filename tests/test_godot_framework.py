import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import godot_framework as f
import studio

class FrameworkTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        self.project=self.root/"demo"

    def test_create(self):
        r=f.create(self.project,"Demo","2d")
        self.assertEqual(r["status"],"CREATED")
        self.assertEqual(len(r["components"]),15)
        self.assertEqual(f.fingerprint(self.project/"framework"),r["framework_sha256"])

    def test_manifest(self):
        f.create(self.project,"Demo","3d")
        meta=json.loads((self.project/"framework-version.json").read_text())
        self.assertEqual(meta["version"],f.VERSION)

    def test_no_overwrite(self):
        self.project.mkdir()
        with self.assertRaises(ValueError):
            f.create(self.project,"Demo","2d")

    def test_consent(self):
        with self.assertRaises(ValueError):
            f.smoke(self.project)

    def test_changed_component_rejected(self):
        f.create(self.project,"Demo","2d")
        (self.project/"framework"/"health.gd").write_text("changed")
        with self.assertRaisesRegex(ValueError,"Biblioteca distinta"):
            f.smoke(self.project,trusted=True)

    def test_starter_failure(self):
        f.create(self.project,"Demo","2d")
        with patch("godot_adapter.smoke",return_value={"status":"FAIL"}):
            self.assertEqual(f.smoke(self.project,trusted=True)["status"],"FAIL")

    def test_marker_required(self):
        f.create(self.project,"Demo","2d")
        with patch("godot_adapter.smoke",return_value={"status":"PASS_STARTER_SMOKE"}), \
             patch("godot_adapter.detect",return_value={"executable":"fake"}), \
             patch("godot_adapter.run_command",return_value={"exit_code":0,"truncated":False,"log":"404_FRAMEWORK_OK"}):
            self.assertEqual(f.smoke(self.project,trusted=True)["status"],"FAIL")

    def test_cli_dispatch(self):
        with patch.object(f,"main",return_value=1) as run:
            self.assertEqual(studio.main(["framework","create","demo","Demo","2d"]),1)
            run.assert_called_once_with(["create","demo","Demo","2d"])

if __name__=="__main__":
    unittest.main()
