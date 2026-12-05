import tempfile, unittest
from pathlib import Path
from PIL import Image
import creative, asset_studio as a
class Assets(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.home=Path(self.tmp.name); self.p='AFTERLIGHT-404'
        self.file=self.home/'sprite.png'; im=Image.new('RGBA',(8,4)); im.putpixel((1,1),(255,0,0,255)); im.save(self.file)
        self.id=creative.stage(self.p,self.file,'test','original',self.home).name
    def tearDown(self): self.tmp.cleanup()
    def test_grid(self):
        r=a.analyze(self.p,self.id,2,1,self.home); self.assertEqual(r['cell'],[4,4]); self.assertTrue(r['frames'][1]['empty']); self.assertEqual(r['transparent_pixels'],31)
    def test_bad_grid(self):
        with self.assertRaises(ValueError): a.analyze(self.p,self.id,3,1,self.home)
    def test_scale(self):
        p=a.derive(self.p,self.id,'scale',2,self.home); self.assertEqual(a.analyze(self.p,p.name,home=self.home)['width'],16); self.assertEqual(a.analyze(self.p,self.id,home=self.home)['width'],8)
    def test_trim(self):
        p=a.derive(self.p,self.id,'trim',home=self.home); self.assertEqual(a.analyze(self.p,p.name,home=self.home)['width'],1)
    def test_flip(self):
        p=a.derive(self.p,self.id,'flip',home=self.home); im,_=a.load(self.p,p.name,self.home); self.assertEqual(im.getpixel((6,1)),(255,0,0,255))
    def test_invalid_id(self):
        with self.assertRaises(ValueError): a.load(self.p,'../bad',self.home)
    def test_reuse(self):
        p=a.reuse(self.p,self.id,'DEAD-CABIN-404',self.home); r=creative.inventory('DEAD-CABIN-404',self.home)[0]; self.assertEqual(r['rights'],'original'); self.assertIn(self.id,r['origin'])
    def test_bad_scale(self):
        with self.assertRaises(ValueError): a.derive(self.p,self.id,'scale',100,self.home)
    def test_corrupt(self):
        (creative.area(self.home,self.p,'assets')/self.id/'asset.png').write_bytes(b'bad')
        with self.assertRaises(ValueError): a.load(self.p,self.id,self.home)
