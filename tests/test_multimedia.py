import json, tempfile, unittest, struct, wave
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import multimedia as m, creative

class MultimediaTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.base=Path(t.name);self.home=self.base/'studio';self.home.mkdir();self.work=self.base/'work';self.work.mkdir();self.project='AFTERLIGHT-404'
    def plan(self,profile):return m.create(self.project,profile,'Original',self.home).name
    def asset(self,path):return creative.stage(self.project,path,'fixture','original',self.home).name
    def review(self,plan,asset):return m.review(self.project,plan,asset,self.home)
    def test_profiles(self):
        for profile in m.PROFILES:
            p=m.load(self.project,self.plan(profile),self.home);self.assertEqual(p['profile'],profile);self.assertIn('Original',p['args']['prompt'])
        self.assertEqual(m.load(self.project,self.plan('sfx'),self.home)['args']['kind'],'sound-effect')
    def test_tamper(self):
        p=self.plan('cover');path=m.plan_dir(self.project,p,self.home)/'plan.json';r=json.loads(path.read_text());r['plan']['target']['width']=1;path.write_text(json.dumps(r));self.assertRaises(ValueError,m.load,self.project,p,self.home)
    def test_invalid_profile(self):self.assertRaises(ValueError,self.plan,'bad')
    def test_no_consent(self):
        with patch.object(m.bridge,'generate') as g:
            self.assertRaises(ValueError,m.submit,'cfg',self.project,self.plan('sprite'),'demo',self.work,home=self.home);g.assert_not_called()
    def test_submit_once(self):
        p=self.plan('sprite')
        with patch.object(m.bridge,'generate',return_value={'id':'receipt','status':'RUNNING'}) as g:
            r=m.submit('cfg',self.project,p,'demo',self.work,trust=True,paid=True,home=self.home);self.assertEqual(r['id'],'receipt')
            self.assertRaises(ValueError,m.submit,'cfg',self.project,p,'demo',self.work,trust=True,paid=True,home=self.home);g.assert_called_once()
    def test_ambiguous_never_retries(self):
        p=self.plan('sprite')
        with patch.object(m.bridge,'generate',side_effect=RuntimeError('unknown')) as g:
            for e in (RuntimeError,ValueError):self.assertRaises(e,m.submit,'cfg',self.project,p,'demo',self.work,trust=True,paid=True,home=self.home)
            g.assert_called_once()
    def test_prompt_override(self):
        with patch.object(m.bridge,'generate') as g:
            self.assertRaises(ValueError,m.submit,'cfg',self.project,self.plan('sprite'),'demo',self.work,{'prompt':'new'},trust=True,paid=True,home=self.home);g.assert_not_called()
    def test_sprite_pass_manual(self):
        f=self.base/'sprite.png';im=Image.new('RGBA',(64,64));im.putpixel((1,1),(255,0,0,255));im.save(f);r=self.review(self.plan('sprite'),self.asset(f));self.assertEqual(r['status'],'MANUAL_REVIEW_REQUIRED');self.assertFalse(r['release_approved']);self.assertEqual(len([c for c in r['checks'] if c['status']=='PASS']),3)
    def test_sheet_empty(self):
        f=self.base/'sheet.png';im=Image.new('RGBA',(256,192));im.putpixel((0,0),(255,0,0,255));im.save(f);r=self.review(self.plan('spritesheet'),self.asset(f));self.assertEqual(r['status'],'TECHNICAL_FAIL')
    def test_cover_wrong_size(self):
        f=self.base/'cover.png';Image.new('RGB',(16,16)).save(f);self.assertEqual(self.review(self.plan('cover'),self.asset(f))['status'],'TECHNICAL_FAIL')
    def test_sound(self):
        f=self.base/'sound.wav'
        with wave.open(str(f),'wb') as w:w.setparams((1,2,8000,0,'NONE','not compressed'));w.writeframes(struct.pack('<h',123)*16000)
        r=self.review(self.plan('sfx'),self.asset(f));self.assertEqual(r['status'],'MANUAL_REVIEW_REQUIRED');self.assertEqual(r['metrics']['duration_s'],2)
    def test_silence(self):
        f=self.base/'sound.wav'
        with wave.open(str(f),'wb') as w:w.setparams((1,2,8000,0,'NONE','not compressed'));w.writeframes(b'\0'*32000)
        self.assertEqual(self.review(self.plan('sfx'),self.asset(f))['status'],'TECHNICAL_FAIL')
    def glb(self,doc):
        f=self.base/'model.glb';data=json.dumps(doc).encode();data+=b' '*(-len(data)%4);f.write_bytes(struct.pack('<4sIIII',b'glTF',2,20+len(data),len(data),0x4e4f534a)+data);return f
    def test_glb_manual(self):
        f=self.glb({'asset':{'version':'2.0'},'meshes':[{}]});self.assertEqual(self.review(self.plan('model3d'),self.asset(f))['status'],'MANUAL_REVIEW_REQUIRED')
    def test_glb_external(self):
        f=self.glb({'asset':{'version':'2.0'},'meshes':[{}],'images':[{'uri':'https://example.com/image.png'}]});self.assertEqual(self.review(self.plan('model3d'),self.asset(f))['status'],'TECHNICAL_FAIL')
    def test_video_manual(self):
        f=self.base/'clip.mp4';f.write_bytes(b'\0\0\0\x18ftyp'+b'fixture');r=self.review(self.plan('video'),self.asset(f));self.assertEqual(r['status'],'MANUAL_REVIEW_REQUIRED');self.assertFalse(any(c['status']=='PASS' for c in r['checks']))
