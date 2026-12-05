import json
from pathlib import Path
import tempfile
import unittest
from installer import build, windows_setup
import studio

class RC19Hardening(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        (self.root/'installer').mkdir()
        (self.root/'studio.py').write_text('app')
        self.manifest=self.root/'installer'/'payload-files.txt'
        self.manifest.write_text('studio.py\n')
    def test_explicit_payload_excludes_unlisted_local_data(self):
        (self.root/'private-notes.txt').write_text('private')
        self.assertEqual([n for n,_ in build.payload_paths(self.root)],['studio.py'])
    def test_duplicate_payload(self):
        self.manifest.write_text('studio.py\nstudio.py\n')
        with self.assertRaises(ValueError):list(build.payload_paths(self.root))
    def test_missing_payload(self):
        self.manifest.write_text('missing.py\n')
        with self.assertRaises(ValueError):list(build.payload_paths(self.root))
    def test_payload_traversal(self):
        self.manifest.write_text('../studio.py\n')
        with self.assertRaises(ValueError):list(build.payload_paths(self.root))
    def test_payload_link(self):
        try:(self.root/'link.py').symlink_to(self.root/'studio.py')
        except OSError:self.skipTest('Symlink no disponible')
        self.manifest.write_text('link.py\n')
        with self.assertRaises(ValueError):list(build.payload_paths(self.root))
    def test_project_base_link(self):
        (self.root/'other').mkdir()
        try:(self.root/'projects').symlink_to(self.root/'other',target_is_directory=True)
        except OSError:self.skipTest('Symlink no disponible')
        with self.assertRaises(ValueError):studio.project_path('Demo',self.root)
    def test_invalid_uninstall_digest_no_deletion(self):
        source=self.root/'source';source.mkdir();(source/'studio.py').write_text('keep')
        release=windows_setup.stage_release(self.root/'program',source)
        p=release/windows_setup.MARKER; data=json.loads(p.read_text());data['files']['studio.py']='not-a-hash';p.write_text(json.dumps(data))
        with self.assertRaises(ValueError):windows_setup.remove_release(release)
        self.assertTrue((release/'studio.py').exists())
    def test_venv_link_no_deletion(self):
        source=self.root/'source';source.mkdir();(source/'studio.py').write_text('keep')
        release=windows_setup.stage_release(self.root/'program',source)
        env=release/'.venv';env.mkdir()
        try:(env/'external').symlink_to(source,target_is_directory=True)
        except OSError:self.skipTest('Symlink no disponible')
        with self.assertRaises(ValueError):windows_setup.remove_release(release)
        self.assertTrue((source/'studio.py').exists());self.assertTrue((release/'studio.py').exists())
