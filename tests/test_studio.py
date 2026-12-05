import json, tempfile, unittest, subprocess
from pathlib import Path
from unittest.mock import patch
import studio

class StudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.home=Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()
    def test_bad_names(self):
        for n in ['../bad','a/b','a\\b','..','-x','a b','a\n','CON','Lpt1']:
            with self.subTest(n=n), self.assertRaises(ValueError):studio.valid_name(n)
    def test_bad_urls(self):
        for u in ['https://evil.com/x/y','https://user@github.com/x/y','https://github.com/x/y?token=1','file:///a','https://github.com/x/..','https://github.com/x/y/']:
            with self.subTest(u=u), self.assertRaises(ValueError):studio.repo_url(u)
    def test_good_url(self):self.assertEqual(studio.repo_url('https://github.com/ivan7800/game.git'),'https://github.com/ivan7800/game.git')
    def test_catalog(self):self.assertIn('AFTERLIGHT-404',studio.catalog(self.home))
    def test_catalog_invalid(self):
        studio.write_json(self.home/'catalog.json',{'bad':'file:///abc'})
        with self.assertRaises(ValueError):studio.catalog(self.home)
    def test_json(self):
        p=self.home/'folder'/'x.json'; studio.write_json(p,{'x':'á'}); studio.write_json(p,{'x':2}); self.assertEqual(json.loads(p.read_text()),{'x':2})
    def test_versions(self):
        self.assertTrue(studio.version_at_least('v22.19.0',(22,19,0)))
        self.assertFalse(studio.version_at_least('22.16.0',(22,19,0)))
        self.assertFalse(studio.version_at_least('ERROR',(1,0,0)))
    def test_clone_no_overwrite(self):
        studio.project_path('AFTERLIGHT-404',self.home).mkdir(parents=True)
        with patch('studio.git') as g:
            with self.assertRaises(ValueError):studio.clone('AFTERLIGHT-404',self.home)
            g.assert_not_called()
    def test_manifest(self):
        p=self.home; (p/'a.png').write_bytes(b'123'); (p/'node_modules').mkdir(); (p/'node_modules'/'b.png').write_bytes(b'456'); (p/'readme.txt').write_text('x')
        a=studio.manifest(p); self.assertEqual(len(a),1); self.assertEqual(a[0]['bytes'],3); self.assertEqual(a[0]['sha256'],'a665a45920422f9d417e4867efdc4fb8a04a1f3fff1fa07e998e86f7f7a27ae3')
    def test_audit_missing(self):
        with self.assertRaises(ValueError):studio.audit('AFTERLIGHT-404',self.home)
    def test_audit_real_git(self):
        p=studio.project_path('demo',self.home); p.mkdir(parents=True)
        studio.git(['init'],p); studio.git(['config','user.name','Test'],p); studio.git(['config','user.email','test@example.invalid'],p)
        (p/'a.png').write_bytes(b'abc'); (p/'b.png').write_bytes(b'abc'); (p/'.env').write_text('FAKE=fixture'); (p/'package.json').write_text('{"scripts":{"test":"echo example"}}')
        studio.git(['add','.'],p); studio.git(['commit','-m','fixture'],p)
        before=studio.git(['rev-parse','HEAD'],p); report,out=studio.audit('demo',self.home)
        self.assertEqual(report['commit'],before); self.assertFalse(report['dirty']); self.assertEqual(report['duplicate_assets'],[['a.png','b.png']]); self.assertEqual(report['possible_sensitive_filenames'],['.env']); self.assertEqual(report['quality'],'NOT_RUN'); self.assertEqual(report['scripts'],['test']); self.assertTrue(out.exists()); self.assertNotIn('FAKE=fixture',out.read_text()); self.assertEqual(studio.git(['status','--porcelain'],p),'')
        (p/'a.png').write_bytes(b'changed'); self.assertTrue(studio.audit('demo',self.home)[0]['dirty'])
    def test_setup_preflight(self):
        with patch('studio.doctor',return_value={'node':'v22.16.0','bun':'1.4.5'}),patch('studio.git') as g:
            with self.assertRaises(RuntimeError):studio.setup_engine(self.home)
            g.assert_not_called()
    def test_clone_command(self):
        with patch('studio.git') as g:
            p=studio.clone('AFTERLIGHT-404',self.home)
            self.assertEqual(g.call_args.args[0],['clone','--','https://github.com/ivan7800/AFTERLIGHT-404',str(p)])
    def test_launch_without_install(self):
        with self.assertRaises(ValueError):studio.launch_engine(self.home)

if __name__=='__main__':unittest.main()
