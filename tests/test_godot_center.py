import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import godot_center as c
import desktop_shell

class CenterTests(unittest.TestCase):
    def setUp(self):
        self.task=Mock()
        self.center=c.Center(None,self.task)

    def test_module_registered(self):
        self.assertIn("Godot Center",desktop_shell.MODULES)
        self.assertTrue(any("Godot Center" in members for _,members in desktop_shell.GROUPS))

    def test_invalid_name(self):
        for name in ("../escape","a/b","CON","name ",""):
            with self.assertRaises(ValueError):
                c.new_path(".",name)

    def test_create_dispatch(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch("desktop_views.choose",return_value="2d"), \
                 patch.object(self.center,"choose_dir",return_value=temp), \
                 patch("tkinter.simpledialog.askstring",return_value="Demo"):
                self.center.create()
            fn=self.task.call_args.args[1]
            self.assertIn("CREATED",fn())
            self.assertTrue((Path(temp)/"Demo"/"project.godot").is_file())

    def test_cancel_create(self):
        with patch("desktop_views.choose",return_value=None):
            self.center.create()
        self.task.assert_not_called()

    def test_smoke_denied(self):
        with patch.object(self.center,"choose_dir",return_value="demo"), \
             patch.object(self.center,"executable",return_value=(True,None)), \
             patch.object(self.center,"consent",return_value=False):
            self.center.smoke()
        self.task.assert_not_called()

    def test_export_denied(self):
        with patch.object(self.center,"choose_dir",side_effect=["demo","out"]), \
             patch("desktop_views.choose",return_value="windows"), \
             patch("tkinter.simpledialog.askstring",return_value="build"), \
             patch.object(self.center,"executable",return_value=(True,None)), \
             patch.object(self.center,"consent",return_value=False):
            self.center.export()
        self.task.assert_not_called()

    def test_export_dispatch(self):
        with patch.object(self.center,"choose_dir",side_effect=["demo","out"]), \
             patch("desktop_views.choose",return_value="windows"), \
             patch("tkinter.simpledialog.askstring",return_value="build"), \
             patch.object(self.center,"executable",return_value=(True,"Godot.exe")), \
             patch.object(self.center,"consent",return_value=True), \
             patch("godot_build.export",return_value={"status":"EXPORTED"}) as export:
            self.center.export()
            self.assertIn("EXPORTED",self.task.call_args.args[1]())
            export.assert_called_once_with("demo",Path("out")/"build","windows","Godot.exe",trusted=True)

    def test_evidence_cancel(self):
        with patch.object(self.center,"choose_dir",return_value="bundle"), \
             patch("tkinter.simpledialog.askstring",return_value=None):
            self.center.verify_evidence()
        self.task.assert_not_called()

if __name__=="__main__":
    unittest.main()
