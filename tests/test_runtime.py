import hashlib,json,os,shutil,subprocess,tempfile,unittest,wave
from pathlib import Path
from PIL import Image
import studio,world_builder as w,combat as c,atmosphere as a,creative,runtime

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name);self.project='Demo';studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'});self.m=w.template(10,10)
        self.spec={'maps':[],'combat':[],'atmosphere':{},'sprites':{},'player':{'health':120,'damage':20}}
    def save(self):
        r=w.save(self.project,self.m,home=self.home);self.spec['maps']=[r['id']];return r
    def export(self,rights=False):return runtime.export(self.project,self.spec,rights_reviewed=rights,home=self.home)
    def enemy(self):
        self.m['entities'].append({'id':'e','kind':'enemy','ref':'vigia','x':3,'y':1,'patrol':[]});self.spec['combat']=[c.save(self.project,c.template(),home=self.home)['id']]
    def image(self):
        f=self.home/'image.png';Image.new('RGBA',(16,16),(15,30,40,255)).save(f);return creative.stage(self.project,f,'fixture','Own test image',self.home).name
    def test_export(self):
        self.save();p=self.export();self.assertTrue((p/'index.html').is_file());self.assertNotEqual(p,self.export());self.assertFalse((self.home/'projects').exists())
    def test_manifest(self):
        self.save();p=self.export();r=json.loads((p/'manifest.json').read_text());self.assertEqual(r['status'],'EXPORTED_NOT_PLAYTESTED');self.assertEqual(r['revisions']['maps']['mapa']['id'],self.spec['maps'][0]);self.assertTrue(all(hashlib.sha256((p/k).read_bytes()).hexdigest()==v for k,v in r['files'].items()))
    def test_duplicate(self):self.save();self.spec['maps']*=2;self.assertRaises(ValueError,self.export)
    def test_blocked(self):self.m['entities'][1]['x']=0;self.save();self.assertRaises(ValueError,self.export)
    def test_missing_map(self):self.m['entities'][1]['ref']='absent';self.save();self.assertRaises(ValueError,self.export)
    def test_no_final(self):self.m['entities'][1]['ref']='mapa';self.save();self.assertRaises(ValueError,self.export)
    def test_missing_profile(self):self.enemy();self.spec['combat']=[];self.save();self.assertRaises(ValueError,self.export)
    def test_profile(self):self.enemy();self.save();self.assertTrue((self.export()/'engine.js').exists())
    def test_unreachable(self):self.save();self.m['id']='other';self.spec['maps'].append(w.save(self.project,self.m,home=self.home)['id']);self.assertRaises(ValueError,self.export)
    def test_rights(self):self.save();self.spec['sprites']={'player':self.image()};self.assertRaises(ValueError,self.export)
    def test_sprite(self):self.save();i=self.image();self.spec['sprites']={'player':i};p=self.export(True);self.assertTrue((p/'media'/f'{i}.png').is_file())
    def test_audio(self):
        m=self.save();f=self.home/'sound.wav'
        with wave.open(str(f),'wb') as out:out.setparams((1,2,8000,0,'NONE','not compressed'));out.writeframes(b'\x00\x00'*800)
        i=creative.stage(self.project,f,'fixture','Own test audio',self.home).name;d=a.bind(self.project,a.template(),m['id'],self.home)
        for row in d['layers']+d['events']:row['asset']=i
        r=a.save(self.project,d,home=self.home);self.spec['atmosphere']={'mapa':r['id']};p=self.export(True);self.assertTrue((p/'media'/f'{i}.wav').is_file())
    def test_wrong_audio_map(self):
        self.save();d=a.save(self.project,a.template(),home=self.home);self.spec['atmosphere']={'mapa':d['id']};self.assertRaises(ValueError,self.export,True)
    def test_demo(self):p=runtime.demo(self.project,self.home);r=json.loads((p/'manifest.json').read_text());self.assertEqual(len(r['revisions']['maps']),2)
    @unittest.skipUnless(shutil.which('node'),'Node necesario para probar núcleo JS')
    def test_js_campaign(self):
        p=runtime.demo(self.project,self.home); script=Path(__file__).with_name('runtime_engine.cjs');r=subprocess.run(['node',str(script),str(p)],capture_output=True,text=True,timeout=30);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('CAMPAIGN_OK',r.stdout)
