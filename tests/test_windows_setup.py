import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from installer import windows_setup as setup

class InstallerTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name).resolve();self.base=self.root/'program';self.home=self.root/'data';self.home.mkdir()
        self.source=self.root/'source';self.source.mkdir();(self.source/'studio.py').write_text('source');(self.source/'runtime_web').mkdir();(self.source/'runtime_web'/'index.html').write_text('game')
    def stage(self):return setup.stage_release(self.base,self.source)
    def test_separate_data(self):self.assertEqual(setup.safe_root(self.base,self.home),self.base)
    def test_overlap_data_parent(self):
        with self.assertRaises(ValueError):setup.safe_root(self.base,self.root)
    def test_overlap_data_child(self):
        with self.assertRaises(ValueError):setup.safe_root(self.base,self.base/'data')
    def test_stage_manifest(self):
        f=self.stage();m=setup.marker(f);self.assertEqual(m['version'],setup.VERSION);self.assertEqual(set(m['files']),{'studio.py','runtime_web/index.html'});self.assertEqual(m['files']['studio.py'],setup.digest(f/'studio.py'))
    def test_versions_side_by_side(self):
        a=self.stage();b=self.stage();self.assertNotEqual(a,b);self.assertTrue((a/'studio.py').is_file())
    def test_data_preserved(self):
        f=self.stage();(self.home/'catalog.json').write_text('data');self.assertTrue(setup.remove_release(f));self.assertEqual((self.home/'catalog.json').read_text(),'data');self.assertFalse(f.exists())
    def test_modified_preserved(self):
        f=self.stage();(f/'studio.py').write_text('custom');setup.remove_release(f);self.assertEqual((f/'studio.py').read_text(),'custom')
    def test_unknown_preserved(self):
        f=self.stage();(f/'custom.txt').write_text('user');setup.remove_release(f);self.assertTrue((f/'custom.txt').exists());self.assertFalse((f/'runtime_web'/'index.html').exists())
    def test_unmanaged_preserved(self):
        f=self.base/'unknown';f.mkdir(parents=True);(f/'stuff').write_text('user');self.assertFalse(setup.remove_release(f));self.assertTrue((f/'stuff').exists())
    def test_wrong_owner(self):
        f=self.stage();p=f/setup.MARKER;obj=json.loads(p.read_text());obj['owner']='other';p.write_text(json.dumps(obj));self.assertFalse(setup.remove_release(f))
    def test_traversal_rejected(self):
        f=self.stage();p=f/setup.MARKER;obj=json.loads(p.read_text());obj['files']['../outside']='0'*64;p.write_text(json.dumps(obj));
        with self.assertRaises(ValueError):setup.remove_release(f)
        self.assertTrue((f/'studio.py').exists())
    def test_venv_removed(self):
        f=self.stage();(f/'.venv').mkdir();(f/'.venv'/'fixture').write_text('venv');setup.remove_release(f);self.assertFalse(f.exists())
    def test_source_cache_excluded(self):
        (self.source/'__pycache__').mkdir();(self.source/'__pycache__'/'test.pyc').write_text('cache');self.assertFalse((self.stage()/'__pycache__').exists())
    def test_linked_path_rejected(self):
        try:self.base.symlink_to(self.home,target_is_directory=True)
        except OSError:self.skipTest('Symlink unavailable')
        with self.assertRaises(ValueError):setup.safe_root(self.base,self.home)
    def test_shortcut_paths_not_interpolated(self):
        folder=self.base/"release's path"
        with patch.object(setup,'powershell') as call:setup.shortcuts(folder,self.base)
        script,env=call.call_args.args;self.assertNotIn(str(folder),script);self.assertEqual(env['GS_FOLDER'],str(folder));self.assertEqual(env['GS_REMOVE'],'0');self.assertTrue(env['GS_ICON'].endswith('studio.ico'))
    def test_remove_shortcut_flag(self):
        with patch.object(setup,'powershell') as call:setup.shortcuts(self.base,self.base,remove=True)
        self.assertEqual(call.call_args.args[1]['GS_REMOVE'],'1')
    def test_failed_install_keeps_previous(self):
        previous=self.stage();new=self.stage();bootstrap=self.root/'setup.exe';bootstrap.write_bytes(b'fake')
        with patch.object(setup,'stage_release',return_value=new),patch.object(setup.subprocess,'Popen') as proc,patch.object(setup,'shortcuts') as links,patch.object(setup,'register') as reg:
            proc.return_value.stdout=['fixture failure\n'];proc.return_value.wait.return_value=1
            with self.assertRaises(RuntimeError):setup.install(self.base,self.home,bootstrap,False)
            links.assert_not_called();reg.assert_not_called();self.assertTrue((previous/'studio.py').exists())
    def test_success_installs_links_after_dependencies(self):
        new=self.stage();bootstrap=self.root/'setup.exe';bootstrap.write_bytes(b'fake');pyw=new/'.venv'/'Scripts'/'pythonw.exe';pyw.parent.mkdir(parents=True);pyw.write_bytes(b'fake')
        with patch.object(setup,'stage_release',return_value=new),patch.object(setup.subprocess,'Popen') as proc,patch.object(setup,'shortcuts') as links,patch.object(setup,'register') as reg,patch.object(setup,'registry_snapshot',return_value=None):
            proc.return_value.stdout=[];proc.return_value.wait.return_value=0
            setup.install(self.base,self.home,bootstrap,False)
            links.assert_called_once_with(new,self.base);reg.assert_called_once();self.assertIn('--no-browser',proc.call_args.args[0]);self.assertEqual(reg.call_args.args[2].read_bytes(),b'fake')
