import json,tempfile,unittest,wave,struct
from pathlib import Path
from PIL import Image
import creative,asset_studio,media_engine as media,studio,live_preview,atmosphere,world_builder as world,verify_export

class MediaTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name).resolve();self.name='Demo';studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/test/Demo'})
    def sprite(self,color=(200,40,20,255),size=(8,8),rights='Original'):
        f=self.home/'input.png';Image.new('RGBA',size,color).save(f);return creative.stage(self.name,f,'Fixture',rights,self.home).name
    def audio(self):
        p=self.home/'sound.wav'
        with wave.open(str(p),'wb') as f:f.setparams((1,2,8000,0,'NONE','not compressed'));f.writeframes(struct.pack('<800h',*([5000,-5000]*400)))
        return creative.stage(self.name,p,'Fixture','Original',self.home).name
    def load(self,ident):return asset_studio.load(self.name,ident,self.home)
    def test_palette(self):
        im=Image.new('RGBA',(3,1));im.putdata([(1,2,3,255),(1,2,3,255),(0,0,0,0)]);self.assertEqual(media.palette(im),[(1,2,3,255)])
    def test_save_immutable(self):
        ident=self.sprite();im,old=self.load(ident);im.putpixel((0,0),(0,0,0,0));p=media.save_sprite(self.name,im,ident,home=self.home);self.assertNotEqual(p.name,ident);self.assertEqual(self.load(ident)[0].getpixel((0,0)),(200,40,20,255));self.assertEqual(self.load(p.name)[1]['rights'],old['rights'])
    def test_blank_rejected(self):
        with self.assertRaises(ValueError):media.save_sprite(self.name,Image.new('RGBA',(8,8)),home=self.home)
    def test_atlas_and_extract(self):
        a=self.sprite();b=self.sprite((20,40,200,128));r=media.pack_atlas(self.name,[a,b],2,home=self.home);im,_=self.load(r['id']);self.assertEqual(im.size,(16,8));p=media.extract(self.name,r['id'],2,1,1,home=self.home);self.assertEqual(self.load(p.name)[0].tobytes(),self.load(b)[0].tobytes())
    def test_atlas_incompatible(self):
        a=self.sprite();b=self.sprite(rights='Other');c=self.sprite(size=(9,8))
        for ids in ([a,b],[a,c],[a,a]):
            with self.assertRaises(ValueError):media.pack_atlas(self.name,ids,home=self.home)
    def test_waveform(self):
        r=media.waveform(self.name,self.audio(),home=self.home,bins=10);self.assertEqual(len(r['peaks']),10);self.assertEqual(r['duration'],.1)
    def test_pcm_edit(self):
        a=self.audio();p=media.edit_audio(self.name,a,start_ms=10,end_ms=90,fade_ms=5,peak_percent=80,home=self.home);samples,ch,rate,_=media.pcm(self.name,p.name,home=self.home);self.assertEqual((len(samples),ch,rate),(640,1,8000));self.assertEqual(samples[0],0);self.assertEqual(samples[-1],0);self.assertEqual(max(abs(v) for v in samples),26214);self.assertEqual(len(media.pcm(self.name,a,home=self.home)[0]),800)
    def test_bad_audio(self):
        a=self.audio()
        for kwargs in ({'start_ms':101},{'peak_percent':float('nan')},{'fade_ms':60}):
            with self.assertRaises(ValueError):media.edit_audio(self.name,a,home=self.home,**kwargs)
    def test_preview_rights(self):
        a=self.sprite()
        with self.assertRaises(ValueError):live_preview.prepare(self.name,world.template(),home=self.home,sprites={'player':a})
    def test_preview_media(self):
        a=self.sprite();b=self.audio();m=world.template(8,8);profile=atmosphere.template()
        for row in profile['layers']+profile['events']:row['asset']=b
        rev=atmosphere.save(self.name,profile,home=self.home)['id'];p=live_preview.prepare(self.name,m,home=self.home,sprites={'player':a},audio_revision=rev,rights_reviewed=True);self.assertEqual(verify_export.verify(p/'build')['status'],'INTEGRITY_OK');self.assertEqual(len(list((p/'build'/'media').iterdir())),2);self.assertIn('player',json.loads((p/'report.json').read_text(encoding='utf-8'))['media']['sprites']);self.assertFalse((self.home/'projects').exists());self.assertEqual(len(creative.inventory(self.name,self.home)),2)
    def test_wrong_map_audio(self):
        m=world.template(8,8);r=world.save(self.name,m,home=self.home);profile=atmosphere.bind(self.name,atmosphere.template(),r['id'],self.home);a=self.audio()
        for row in profile['layers']+profile['events']:row['asset']=a
        rev=atmosphere.save(self.name,profile,home=self.home)['id'];m['title']='Changed'
        with self.assertRaises(ValueError):live_preview.prepare(self.name,m,home=self.home,audio_revision=rev,rights_reviewed=True)
