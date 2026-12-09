import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import native_components as c
from native_engine import Engine,COMMANDS,PROTOCOL

def archive(extra=None):
    b=io.BytesIO()
    entries={'Cargo.toml':'[package]\nversion="1.0.0-rc.1"\n',
             'integration/capabilities.json':json.dumps({'protocol':PROTOCOL,'protocol_version':1,'engine_version':c.PINNED_VERSION,'commands':sorted(COMMANDS)}),
             'src/lib.rs':'pub fn test() {}','assets/textures/example.png':'fixture'}
    entries.update(extra or {})
    with zipfile.ZipFile(b,'w') as z:
        for name,data in entries.items():z.writestr('RUST-ENGINE-404/'+name,data)
    return b.getvalue()

class NativeComponentTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name).resolve();self.home=self.root/'home'
        self.parent=self.root/'engines';self.parent.mkdir()
        self.zip=self.root/'source.zip'
    def install(self,raw=None):
        data=archive() if raw is None else raw;self.zip.write_bytes(data)
        with patch.object(c,'PINNED_ZIP',hashlib.sha256(data).hexdigest()):
            return c.install_local(self.zip,self.parent,self.home,approved=True)
    def test_require_approval(self):
        with self.assertRaises(ValueError):c.install_local(self.zip,self.parent,self.home)
        self.assertEqual(list(self.parent.iterdir()),[])
    def test_wrong_digest(self):
        self.zip.write_bytes(archive())
        with self.assertRaises(ValueError):c.stage_zip(self.zip,self.parent)
        self.assertEqual(list(self.parent.iterdir()),[])
    def test_zip_install_and_select(self):
        r=self.install();e=c.select_profile(r['id'],self.home)
        self.assertEqual(e.manifest['engine_version'],c.PINNED_VERSION)
        self.assertEqual(Path(r['root']),e.root);self.assertEqual(len(c.list_profiles(self.home)),1)
        self.assertFalse(r['native_verified']);self.assertFalse((e.root/'target').exists())
    def test_no_overwrite_rollback(self):
        a=self.install();b=self.install()
        self.assertNotEqual(a['root'],b['root'])
        self.assertEqual(c.select_profile(a['id'],self.home).root,Path(a['root']))
        self.assertEqual(len(c.list_profiles(self.home)),2)
    def test_changed_source_blocked(self):
        a=self.install();p=Path(a['root'])/'src'/'lib.rs';p.write_text('changed')
        with self.assertRaises(ValueError):c.select_profile(a['id'],self.home)
        b=c.register(Engine(a['root']),self.home)
        self.assertNotEqual(a['source_sha256'],b['source_sha256'])
        self.assertEqual(c.select_profile(b['id'],self.home).root,Path(a['root']))
    def test_changed_lock_blocked(self):
        a=self.install();(Path(a['root'])/'Cargo.lock').write_text('reviewed')
        with self.assertRaises(ValueError):c.select_profile(a['id'],self.home)
    def test_zip_unsafe_names(self):
        for name in ('../escape','C:/bad','foo/CON.txt','foo/thing:ads','target/game.exe','src/LIB.rs','src/lib.rs/child'):
            with self.subTest(name=name),self.assertRaises(ValueError):self.install(archive({name:'bad'}))
        self.assertEqual(list(self.parent.iterdir()),[])
    def test_corrupt_record(self):
        a=self.install();p=self.home/'native-components'/(a['id']+'.json');p.write_text('{')
        self.assertEqual(c.list_profiles(self.home)[0]['status'],'INVALID_RECORD')
        with self.assertRaises(ValueError):c.select_profile(a['id'],self.home)
    def test_no_auto_execution(self):
        with patch('subprocess.run') as run,patch('subprocess.Popen') as popen:
            a=self.install();c.select_profile(a['id'],self.home);c.requirements()
            run.assert_not_called();popen.assert_not_called()
    def test_windows_static_requirements(self):
        with patch('sys.platform','win32'),patch('shutil.which',return_value=None),patch('subprocess.run') as run,patch('subprocess.Popen') as popen:
            r=c.requirements()
            self.assertEqual(r['platform'],'Windows');self.assertFalse(r['cargo_present'])
            run.assert_not_called();popen.assert_not_called()
    def test_invalid_id(self):
        with self.assertRaises(ValueError):c.select_profile('../other',self.home)
    def test_source_registration_preserves_prior(self):
        a=self.install();b=c.register(Engine(a['root']),self.home)
        self.assertNotEqual(a['id'],b['id'])
        self.assertEqual(a['source_sha256'],b['source_sha256'])
        self.assertEqual(len(c.list_profiles(self.home)),2)
