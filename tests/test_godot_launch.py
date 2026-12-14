import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch,Mock
import godot_adapter as g
import godot_center

class LaunchTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        self.project=self.root/"demo"
        g.create(self.project,"Demo","3d")

    def test_denied(self):
        with patch("subprocess.Popen") as popen:
            with self.assertRaises(ValueError):g.launch(self.project)
            popen.assert_not_called()

    def test_missing_project(self):
        with self.assertRaises(ValueError):g.launch(self.root,trusted=True)

    def test_editor_dispatch(self):
        with patch.object(g,"detect",return_value={"status":"DETECTED","executable":"fake"}), \
             patch.object(g,"run_command",return_value={"exit_code":0,"truncated":False,"log":"4.6.1.stable.official"}), \
             patch("subprocess.Popen",return_value=Mock(pid=123)) as popen:
            result=g.launch(self.project,mode="editor",trusted=True)
            self.assertEqual(result["status"],"PROCESS_STARTED")
            self.assertEqual(popen.call_args.args[0],["fake","--path",str(self.project),"--editor"])
            self.assertFalse(popen.call_args.kwargs["shell"])

    def test_gui_denied(self):
        task=Mock()
        center=godot_center.Center(None,task)
        with patch.object(center,"choose_dir",return_value="demo"), \
             patch.object(center,"executable",return_value=(True,None)), \
             patch.object(center,"consent",return_value=False):
            center.launch("game")
        task.assert_not_called()
