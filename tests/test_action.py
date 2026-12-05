import json,shutil,subprocess,tempfile,unittest
from pathlib import Path
import runtime,studio

@unittest.skipUnless(shutil.which('node'),'Node requerido')
class ActionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.home=Path(cls.tmp.name);studio.write_json(cls.home/'catalog.json',{'Demo':'https://github.com/example/Demo'});cls.build=runtime.demo('Demo',cls.home)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def run_js(self,mode):
        r=subprocess.run(['node',str(Path(__file__).with_name('action_engine.cjs')),str(self.build),mode],capture_output=True,text=True,timeout=30);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('ACTION_OK',r.stdout)
    def test_movement(self):self.run_js('movement')
    def test_door(self):self.run_js('door')
    def test_combat(self):self.run_js('combat')
    def test_ai(self):self.run_js('ai')
    def test_checkpoint(self):self.run_js('checkpoint')
    def test_determinism(self):self.run_js('determinism')
    def test_campaign(self):self.run_js('campaign')
    def test_export(self):
        manifest=json.loads((self.build/'manifest.json').read_text(encoding='utf-8'));self.assertIn('realtime.js',manifest['files']);html=(self.build/'index.html').read_text(encoding='utf-8');self.assertIn('id="mode"',html);self.assertLess(html.index('realtime.js'),html.index('app.js'))
    def test_app_boot(self):
        r=subprocess.run(['node',str(Path(__file__).with_name('app_boot.cjs')),str(self.build)],capture_output=True,text=True,timeout=30);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('APP_BOOT_OK',r.stdout)
