import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import desktop, studio, install

class DesktopTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.home=Path(t.name)
    def test_default(self): self.assertEqual(desktop.preferences(self.home),{'mcp_config':''})
    def test_roundtrip(self):
        p=self.home/'launcher.json'; p.write_text('{"env":{"SECRET":"fake-secret"}}')
        desktop.set_mcp_config(str(p),self.home)
        self.assertEqual(desktop.preferences(self.home)['mcp_config'],str(p.resolve()))
        self.assertNotIn('fake-secret',(self.home/'desktop.json').read_text())
        desktop.set_mcp_config('',self.home); self.assertEqual(desktop.preferences(self.home)['mcp_config'],'')
    def test_missing_config(self):
        with self.assertRaises(ValueError):desktop.set_mcp_config(str(self.home/'missing.json'),self.home)
    def test_corrupt_config(self):
        p=self.home/'desktop.json'; p.write_text('{"secret":"untouched"}')
        with self.assertRaises(ValueError):desktop.set_mcp_config('',self.home)
        self.assertIn('untouched',p.read_text())
    def test_backup_allowlist(self):
        p=self.home/'launcher.json'; p.write_text('{"env":{"SECRET":"fake-secret"}}'); desktop.set_mcp_config(str(p),self.home)
        (self.home/'.env').write_text('TOKEN=other-fake-secret')
        result=desktop.backup(self.home); data=json.loads(result.read_text()); self.assertEqual(set(data),{'schema','created','catalog','desktop'})
        self.assertNotIn('fake-secret',result.read_text()); self.assertNotEqual(result,desktop.backup(self.home))
    def test_dashboard(self):
        studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/demo/demo','Other':'https://github.com/demo/other'})
        (self.home/'projects'/'Demo'/'.git').mkdir(parents=True)
        r=desktop.dashboard(self.home); self.assertEqual((r['registered'],r['local']),(2,1))
    def test_diagnostics(self):
        d=desktop.diagnostics(self.home); self.assertIn('codex',d['executables']); self.assertIn('Pillow',d['packages']); self.assertFalse(d['mcp_config_exists'])
    def test_install_existing(self):
        exe=install.venv_python(self.home); exe.parent.mkdir(parents=True); exe.touch()
        with patch('install.subprocess.run') as run:
            self.assertEqual(install.install(self.home,browser=False),exe)
            self.assertEqual(run.call_count,3)
            for call in run.call_args_list: self.assertEqual(call.args[0][0],str(exe)); self.assertTrue(call.kwargs['check'])
    def test_install_browser(self):
        exe=install.venv_python(self.home); exe.parent.mkdir(parents=True); exe.touch()
        with patch('install.subprocess.run') as run:
            install.install(self.home); self.assertEqual(run.call_args.args[0][-3:],['playwright','install','chromium'])
    def test_install_incomplete(self):
        (self.home/'.venv').mkdir()
        with self.assertRaises(RuntimeError):install.install(self.home)
