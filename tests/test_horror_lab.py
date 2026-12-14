import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import godot_framework as f
import godot_center

class HorrorLabTests(unittest.TestCase):
    def test_create(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp).resolve()/"lab"
            result=f.create_lab(path,"Demo Lab")
            self.assertEqual(result["profile"],"horror-lab")
            self.assertIn('run/main_scene="res://framework/horror_lab.tscn"',(path/"project.godot").read_text())
            self.assertTrue((path/"framework"/"horror_lab.gd").is_file())
            with self.assertRaises(ValueError):
                f.create_lab(path,"Demo Lab")

    def test_consent(self):
        with self.assertRaises(ValueError): f.lab_smoke("missing")

    def test_missing_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp).resolve()/"lab"
            f.create_lab(path,"Demo Lab")
            ok={"exit_code":0,"truncated":False,"log":""}
            with patch("godot_adapter.detect",return_value={"status":"DETECTED","executable":"fake"}),patch("godot_adapter.run_command",return_value=ok):
                self.assertEqual(f.lab_smoke(path,trusted=True)["status"],"FAIL")

    def test_gui_routes(self):
        self.assertIn("Crear HORROR LAB",godot_center.ACTIONS)
        self.assertIn("Probar HORROR LAB",godot_center.ACTIONS)
