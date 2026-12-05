import os, shutil, tempfile, unittest
from pathlib import Path
import studio, playtest

class PlaytestTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.home=Path(self.tmp.name); self.root=self.home/'projects'/'Demo'; self.root.mkdir(parents=True)
        studio.git(['init'],self.root); studio.git(['-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-m','fixture'],self.root)
        self.exe=os.environ.get('PLAYTEST_CHROMIUM')
    def test_requires_consent(self):
        with self.assertRaises(ValueError): playtest.run('Demo',home=self.home)
    def test_escape(self):
        with self.assertRaises(ValueError): playtest.run('Demo','../',trusted=True,home=self.home)
    def test_missing(self):
        with self.assertRaises(ValueError): playtest.run('Demo',trusted=True,home=self.home)
    def browser(self,html):
        (self.root/'index.html').write_text(html,encoding='utf-8')
        studio.git(['add','index.html'],self.root); studio.git(['-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','browser fixture'],self.root)
        r,p=playtest.run('Demo',trusted=True,home=self.home,executable=self.exe,wait_ms=100)
        self.assertTrue((p/'report.json').is_file()); self.assertNotEqual(r['status'],'ERROR',r)
        self.assertTrue((p/'desktop.png').is_file()); return r
    def test_clean_browser(self):
        r=self.browser('<title>Demo</title><canvas></canvas>'); self.assertEqual(r['status'],'PASS_SMOKE'); self.assertEqual(r['canvas_count'],1)
    def test_script_error(self):
        r=self.browser('<script>throw new Error("fixture crash")</script>'); self.assertEqual(r['status'],'FAIL'); self.assertTrue(any('fixture crash' in x for x in r['errors']))
    def test_missing_asset(self):
        r=self.browser('<img src="missing.png">'); self.assertEqual(r['status'],'FAIL')
    def test_external_block(self):
        r=self.browser('<img src="https://example.invalid/a.png">'); self.assertIn('example.invalid',r['blocked_external']); self.assertNotEqual(r['status'],'PASS_SMOKE')
