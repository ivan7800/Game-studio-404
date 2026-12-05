import json, tempfile, unittest, wave, struct
from pathlib import Path
import atmosphere as a, creative, studio, world_builder as w

class AtmosphereTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name);self.project='Demo';studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'});self.d=a.template()
    def validate(self):return a.validate(self.d,self.project,self.home)
    def save(self,parent=None):return a.save(self.project,self.d,parent,self.home)
    def stage(self,width=2,values=(0,16384,-32768,32767),channels=1):
        p=self.home/'demo.wav'
        data=bytes(v+128 for v in values) if width==1 else b''.join(v.to_bytes(width,'little',signed=True) for v in values)
        with wave.open(str(p),'wb') as f:f.setnchannels(channels);f.setsampwidth(width);f.setframerate(8000);f.writeframes(data)
        return creative.stage(self.project,p,'fixture','original',self.home).name
    def map(self):
        m=w.template(10,10);m['entities'].append({'id':'enemy_1','kind':'enemy','ref':'vigia','x':3,'y':2,'patrol':[]});return w.save(self.project,m,home=self.home)
    def bind(self):
        m=self.map();self.d=a.bind(self.project,self.d,m['id'],self.home);return m
    def step(self,state='tension',ms=750,listener=None,events=None):return {'state':state,'ms':ms,'listener':listener,'events':events or []}
    def preview(self,*steps):return a.preview(self.d,list(steps),self.project,self.home)['trace']
    def complete(self):
        ident=self.stage()
        for row in self.d['layers']+self.d['events']:row['asset']=ident
        return ident
    def test_default(self):self.assertEqual(self.validate()['status'],'REVIEW_REQUIRED')
    def test_bad_gain(self):self.d['layers'][0]['gain']=True;self.assertRaises(ValueError,self.validate)
    def test_duplicate(self):self.d['events'][0]['id']='drone';self.assertRaises(ValueError,self.validate)
    def test_invalid_state(self):self.d['layers'][0]['states']=['silence'];self.assertRaises(ValueError,self.validate)
    def test_bad_asset_id(self):self.d['layers'][0]['asset']=[];self.assertRaises(ValueError,self.validate)
    def test_missing_asset(self):self.d['layers'][0]['asset']='a'*32;self.assertRaises(ValueError,self.validate)
    def test_pcm(self):r=a.analyze(self.project,self.stage(),self.home);self.assertEqual(r['peak_dbfs'],0);self.assertEqual(r['full_scale_samples'],2);self.assertEqual(r['frames'],4);self.assertAlmostEqual(r['loop_boundary_delta'],.999969,places=5)
    def test_silence(self):r=a.analyze(self.project,self.stage(1,(0,0)),self.home);self.assertIsNone(r['peak_dbfs']);self.assertIsNone(r['rms_dbfs'])
    def test_pcm24(self):r=a.analyze(self.project,self.stage(3,(-8388608,0,8388607)),self.home);self.assertEqual(r['bits'],24);self.assertEqual(r['full_scale_samples'],2)
    def test_pcm32_stereo(self):r=a.analyze(self.project,self.stage(4,(0,0,2147483647,-2147483648),2),self.home);self.assertEqual(r['frames'],2);self.assertEqual(r['channels'],2);self.assertEqual(r['peak_dbfs'],0)
    def test_compressed(self):p=self.home/'sample.ogg';p.write_bytes(b'OggSfixture');i=creative.stage(self.project,p,'fixture','original',self.home).name;self.assertEqual(a.analyze(self.project,i,self.home)['status'],'METADATA_ONLY')
    def test_tamper(self):i=self.complete();r=self.save();p=creative.area(self.home,self.project,'assets')/i/'asset.wav';p.write_bytes(b'changed');self.assertRaises(ValueError,a.load,self.project,r['id'],self.home)
    def test_map(self):m=self.bind();self.assertEqual(self.d['map']['sha256'],m['sha256'])
    def test_pos_without_map(self):self.d['layers'][1]['position']={'x':2,'y':2,'radius':4};self.assertRaises(ValueError,self.validate)
    def test_wall_source(self):self.bind();self.d['layers'][1]['position']={'x':0,'y':0,'radius':4};self.assertRaises(ValueError,self.validate)
    def test_unknown_entity(self):self.bind();self.d['events'][0]['entity']='missing';self.assertRaises(ValueError,self.validate)
    def test_positional(self):self.bind();self.d['fade_ms']=0;self.d['layers'][1]['position']={'x':3,'y':2,'radius':4};t=self.preview(self.step(listener=[3,2]),self.step(listener=[5,2]),self.step(listener=[7,2]));self.assertEqual([x['layers']['viento'] for x in t],[.2925,.14625,0])
    def test_fade(self):t=self.preview(self.step(),self.step(),self.step('silence'),self.step('silence'));self.assertEqual([x['layers']['drone'] for x in t],[.1925,.385,.1925,0])
    def test_retarget(self):t=self.preview(self.step(),self.step('silence'));self.assertEqual(t[1]['layers']['drone'],.09625)
    def test_event(self):t=self.preview(self.step(events=[{'trigger':'enemy_alert','entity':None}]));self.assertEqual(t[0]['events'],[{'id':'alerta','gain':.48}])
    def test_entity_event(self):self.bind();self.d['events'][0]['entity']='enemy_1';t=self.preview(self.step(listener=[1,1],events=[{'trigger':'enemy_alert','entity':None}]),self.step(listener=[1,1],events=[{'trigger':'enemy_alert','entity':'enemy_1'}]));self.assertEqual(t[0]['events'],[]);self.assertEqual(len(t[1]['events']),1)
    def test_listener_required(self):self.bind();self.assertRaises(ValueError,self.preview,self.step())
    def test_nominal_warning(self):self.d['buses']['music']=100;self.d['buses']['ambience']=100;self.d['layers'][0]['gain']=100;self.d['layers'][1]['gain']=100;self.assertTrue(any('saturación' in x for x in self.validate()['warnings']))
    def test_revision(self):r=self.save();self.d['fade_ms']=0;s=self.save(r['id']);self.assertEqual(s['parent'],r['id']);self.assertNotEqual(s['sha256'],r['sha256']);self.assertEqual(a.load(self.project,r['id'],self.home)['profile']['fade_ms'],1500)
    def test_export_pending(self):r=self.save();self.assertRaises(ValueError,a.export,self.project,r['id'],self.home)
    def test_export(self):self.complete();r=self.save();p=a.export(self.project,r['id'],self.home);self.assertEqual(json.loads(p.read_text())['schema'],'game-studio-404/atmosphere/v1');self.assertRaises(FileExistsError,a.export,self.project,r['id'],self.home)
    def test_brief(self):r=self.save();p=a.brief(self.project,r['id'],'drone',self.home);self.assertTrue(p.exists());self.assertIn(r['sha256'],(p/'PROMPT.md').read_text(encoding='utf-8'))
