import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import godot_adapter
import godot_build as b
import studio

class BuildTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name).resolve()
        self.project=self.root/"project"
        godot_adapter.create(self.project,"Demo","2d")

    def test_presets(self):
        b.configure(self.project)
        raw=(self.project/"export_presets.cfg").read_text()
        self.assertIn('platform="Linux"',raw)
        self.assertIn('variant/thread_support=false',raw)

    def test_no_overwrite(self):
        b.configure(self.project)
        with self.assertRaises(ValueError):
            b.configure(self.project)

    def test_consent(self):
        with self.assertRaises(ValueError):
            b.export(self.project,self.root/"out","linux")

    def test_output_inside_project(self):
        with self.assertRaises(ValueError):
            b.export(self.project,self.project/"out","linux",trusted=True)

    def test_missing_presets(self):
        with self.assertRaises(ValueError):
            b.export(self.project,self.root/"out","linux",trusted=True)

    def test_source_digest_changes(self):
        first=b.source_digest(self.project)
        (self.project/"main.gd").write_text("changed")
        self.assertNotEqual(first,b.source_digest(self.project))

    def test_missing_output(self):
        with self.assertRaises(ValueError):
            b.validate_output(self.project,"windows",[])

    def fixture(self):
        out=self.root/"out"
        out.mkdir()
        (out/"Game.exe").write_bytes(b"MZfixture")
        (out/"Game.pck").write_bytes(b"fixture")
        (out/"build-report.json").write_text(json.dumps({"status":"EXPORTED","target":"windows","files":b.inventory(out)}))
        return out

    def test_verify(self):
        self.assertEqual(b.verify(self.fixture())["status"],"SELF_CONSISTENT")

    def test_tamper(self):
        out=self.fixture()
        (out/"Game.exe").write_bytes(b"MZchanged")
        with self.assertRaises(ValueError):
            b.verify(out)

    def test_bad_magic(self):
        out=self.root/"out"
        out.mkdir()
        (out/"Game.exe").write_bytes(b"invalid")
        (out/"Game.pck").write_bytes(b"data")
        with self.assertRaises(ValueError):
            b.validate_output(out,"windows",b.inventory(out))

    def test_cli(self):
        with patch.object(b,"main",return_value=1) as run:
            self.assertEqual(studio.main(["build404","configure","demo"]),1)
            run.assert_called_once_with(["configure","demo"])

if __name__=="__main__":
    unittest.main()
