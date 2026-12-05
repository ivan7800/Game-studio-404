"""RC29 adversarial regressions; no network, no live registry mutations."""
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch, Mock

import studio, creative, world_builder, designer, combat, atmosphere, director, build_identity, verify_export
from installer import windows_setup as setup

class AuditTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name).resolve();self.name=studio.REPOS[0]

    def test_reparse_attribute(self):
        with patch.object(Path,'is_symlink',return_value=False),patch.object(Path,'lstat',return_value=types.SimpleNamespace(st_file_attributes=0x400)):
            self.assertTrue(studio.linked(self.home/'junction'))

    def test_section_traversal(self):
        for section in ('../escape','/absolute','nested/dir','..'):
            with self.subTest(section=section),self.assertRaises(ValueError):creative.area(self.home,self.name,section)
        self.assertFalse((self.home/'creative').exists())

    def test_creative_reparse(self):
        real=studio.linked; bad=self.home/'creative'/self.name
        with patch.object(studio,'linked',side_effect=lambda p:p==bad or real(p)):
            with self.assertRaises(ValueError):creative.area(self.home,self.name,'assets')
        self.assertFalse((bad/'assets').exists())

    def asset(self):
        p=self.home/'fixture.png';p.write_bytes(b'\x89PNG\r\n\x1a\nfixture')
        return creative.stage(self.name,p,'fixture','fixture',self.home)

    def test_metadata_size_limit(self):
        p=self.asset();(p/'metadata.json').write_bytes(b' '*65537)
        self.assertEqual(creative.inventory(self.name,self.home)[0]['integrity'],'ERROR')

    def test_asset_size_limit(self):
        p=self.asset();(p/'asset.png').write_bytes(b'x'*64)
        with patch.object(creative,'MAX_BYTES',32):
            self.assertEqual(creative.inventory(self.name,self.home)[0]['integrity'],'ERROR')

    def test_invalid_metadata_count(self):
        p=self.asset();f=p/'metadata.json';d=json.loads(f.read_text(encoding='utf-8'));d['bytes']=True;studio.write_json(f,d)
        self.assertEqual(creative.inventory(self.name,self.home)[0]['integrity'],'ERROR')

    def test_linked_asset_metadata(self):
        p=self.asset();real=studio.linked
        with patch.object(studio,'linked',side_effect=lambda q:q==p/'metadata.json' or real(q)):
            self.assertEqual(creative.inventory(self.name,self.home)[0]['integrity'],'ERROR')

    def test_revision_link(self):
        a=world_builder.save(self.name,world_builder.template(),home=self.home);p=world_builder.area(self.name,self.home)/a['id'];real=studio.linked
        with patch.object(studio,'linked',side_effect=lambda q:q==p or real(q)):
            with self.assertRaises(ValueError):world_builder.load(self.name,a['id'],self.home)

    def test_export_ancestor_link(self):
        folder=self.home/'a'/'b';folder.mkdir(parents=True);real=studio.linked
        with patch.object(studio,'linked',side_effect=lambda q:q==folder.parent or real(q)):
            with self.assertRaisesRegex(ValueError,'enlazada'):verify_export.verify(folder)

    def test_build_reparse(self):
        root=self.home/'project';root.mkdir();build=root/'dist';build.mkdir();(build/'index.html').write_text('game');real=studio.linked
        with patch.object(studio,'linked',side_effect=lambda q:q==build or real(q)):
            with self.assertRaisesRegex(ValueError,'enlazada'):build_identity.snapshot(root,'dist')

    def test_build_file_reparse(self):
        root=self.home/'build';root.mkdir();f=root/'index.html';f.write_text('game');real=studio.linked
        with patch.object(studio,'linked',side_effect=lambda q:q==f or real(q)):
            self.assertFalse(build_identity.eligible(root,f))

    def test_registry_failure_rollback_no_shortcuts(self):
        old={'DisplayVersion':('1.0.0-rc.28',1)}
        with patch.object(setup,'registry_snapshot',return_value=old),patch.object(setup,'register',side_effect=OSError('failure')),patch.object(setup,'shortcuts') as links,patch.object(setup,'restore_registry') as restore:
            with self.assertRaises(OSError):setup.activate(self.home,self.home/'new',self.home/'new.exe')
            restore.assert_called_once_with(old);links.assert_not_called()

    def test_shortcut_failure_restores_registry(self):
        with patch.object(setup,'registry_snapshot',return_value=None),patch.object(setup,'register'),patch.object(setup,'shortcuts',side_effect=OSError('failure')),patch.object(setup,'restore_registry') as restore:
            with self.assertRaises(OSError):setup.activate(self.home,self.home/'new',self.home/'new.exe')
            restore.assert_called_once_with(None)

    def test_rollback_failure_explicit(self):
        with patch.object(setup,'registry_snapshot',return_value=None),patch.object(setup,'register',side_effect=OSError('failure')),patch.object(setup,'restore_registry',side_effect=OSError('denied')):
            with self.assertRaisesRegex(RuntimeError,'restaurar'):setup.activate(self.home,self.home/'new',self.home/'new.exe')

    def test_uninstall_preflight_all_releases(self):
        base=self.home/'program';data=self.home/'data';source=self.home/'source';source.mkdir();data.mkdir();(source/'studio.py').write_text('keep')
        first=setup.stage_release(base,source);second=setup.stage_release(base,source)
        f=second/setup.MARKER;d=json.loads(f.read_text(encoding='utf-8'));d['files']['../outside']='0'*64;studio.write_json(f,d)
        with patch.dict(sys.modules,{'winreg':Mock()}),patch.object(setup,'shortcuts') as shortcuts:
            with self.assertRaises(ValueError):setup.uninstall(base,data)
            shortcuts.assert_not_called()
        self.assertTrue((first/'studio.py').is_file());self.assertTrue((second/'studio.py').is_file())
