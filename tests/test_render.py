import hashlib,json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from PIL import Image,ImageChops
import make_atlas,runtime,studio

class RenderTests(unittest.TestCase):
    def test_atlas_geometry(self):
        with Image.open(runtime.ROOT/'atlas.png') as im:
            self.assertEqual(im.size,(352,256));self.assertEqual(im.mode,'RGBA')
            for i in range(8):
                for j in (4,5,6,7,8,9):
                    alpha=im.crop((j*32,i*32,(j+1)*32,(i+1)*32)).getchannel('A');self.assertEqual(alpha.getextrema(),(0,255))
    def test_atlas_reproducibility(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'atlas.png';make_atlas.make_atlas(p)
            # PNG compression may differ between platforms; all decoded pixels must match.
            with Image.open(p) as generated, Image.open(runtime.ROOT/'atlas.png') as committed:
                self.assertEqual(generated.mode,committed.mode);self.assertEqual(generated.size,committed.size)
                self.assertEqual(generated.tobytes(),committed.tobytes())
    def test_atlas_palettes(self):
        with Image.open(runtime.ROOT/'atlas.png') as im:
            self.assertNotEqual(im.crop((0,0,32,32)).tobytes(),im.crop((0,128,32,160)).tobytes())
    def test_atlas_animation(self):
        with Image.open(runtime.ROOT/'atlas.png') as im:
            for x in (2,4,5,6):self.assertGreater(len({im.crop((x*32,i*32,(x+1)*32,(i+1)*32)).tobytes() for i in range(4)}),1)
    def demo(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);home=Path(t.name);studio.write_json(home/'catalog.json',{'Demo':'https://github.com/example/Demo'});return runtime.demo('Demo',home)
    def test_export_renderer(self):
        p=self.demo();m=json.loads((p/'manifest.json').read_text(encoding='utf-8'));self.assertIn('render.js',m['files']);self.assertIn('atlas.png',m['files']);self.assertEqual(m['files']['atlas.png'],hashlib.sha256((p/'atlas.png').read_bytes()).hexdigest());html=(p/'index.html').read_text(encoding='utf-8');self.assertLess(html.index('render.js'),html.index('app.js'));self.assertIn('id="motion"',html);self.assertIn('id="lighting"',html)
    @unittest.skipUnless(shutil.which('node'),'Node requerido')
    def test_renderer_contract(self):
        p=self.demo();r=subprocess.run(['node',str(Path(__file__).with_name('render_engine.cjs')),str(p)],capture_output=True,text=True,timeout=30);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('RENDER_OK',r.stdout)
