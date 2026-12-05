import json, tempfile, unittest, sys, uuid
from pathlib import Path
from unittest.mock import patch
import ohmygame_bridge as bridge
import studio, creative

JOB='e890c65c-c8ae-4a63-bbb5-6d3d9b30807e'
class BridgeTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.base=Path(temp.name).resolve();self.home=self.base/'studio';self.home.mkdir();self.work=self.base/'art';self.work.mkdir();self.cfg=self.base/'launcher.json';self.calls=self.base/'calls';self.mode=self.base/'mode';self.mode.write_text('pending');self.server=self.base/'server.py'
        self.server.write_text('''import json,sys
from pathlib import Path
work,log,mode,job=sys.argv[1:]
for line in sys.stdin:
 m=json.loads(line);i=m.get('id');method=m['method'];p=m.get('params',{})
 if i is None:continue
 if method=='initialize':r={'protocolVersion':'2025-03-26'}
 elif method=='tools/list':r={'tools':[{'name':n,'inputSchema':{'type':'object'}} for n in ('list_projects','open_project','get_project','inspect_media_models','generate_image','get_job')]}
 elif method=='tools/call':
  n=p['name'];f=Path(log);f.write_text((f.read_text() if f.exists() else '')+n+'\\n');state=Path(mode).read_text()
  info={'id':'wrong' if state=='wrong' else 'demo','workspacePath':work}
  if n=='list_projects':v=json.dumps({'projects':[info]})
  elif n in ('open_project','get_project'):v=json.dumps(info)
  elif n=='inspect_media_models':v='Fixture model'
  elif n=='generate_image':
   if state=='drop':sys.exit(0)
   v='generate_image is still running as job '+job+'. Call wait_job with {"jobId":"'+job+'"} to wait for the result.' if state=='pending' else 'Generated image saved to .ohmygame/media/generated/scene.png'
  elif n=='get_job':
   assert p['arguments']['jobId']==job
   v='Generated image saved to .ohmygame/media/generated/scene.png'
  r={'content':[{'type':'text','text':v}]}
 print(json.dumps({'jsonrpc':'2.0','id':i,'result':r}),flush=True)
''')
        studio.write_json(self.cfg,{'command':sys.executable,'args':[str(self.server),str(self.work),str(self.calls),str(self.mode),JOB]});studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'})
    def generate(self,**kwargs):
        return bridge.generate(self.cfg,'Demo','demo',str(self.work),'generate_image',{'prompt':'scene'},home=self.home,**kwargs)
    def records(self):return bridge.history('Demo',self.home)
    def test_discovery(self):
        r=bridge.discovery(self.cfg,trust=True);self.assertEqual(r['projects'][0]['id'],'demo');self.assertIn('generate_image',r['schemas']);self.assertEqual(self.calls.read_text().splitlines(),['list_projects'])
    def test_inspect(self):
        bridge.inspect(self.cfg,'demo',str(self.work),{},trust=True,home=self.home);self.assertEqual(self.calls.read_text().splitlines(),['open_project','get_project','inspect_media_models'])
    def test_no_consent(self):
        with self.assertRaises(ValueError):self.generate(trust=True)
        self.assertFalse(self.calls.exists());self.assertEqual(self.records(),[])
    def test_pending_recover(self):
        r=self.generate(trust=True,paid=True);self.assertEqual(r['status'],'RUNNING');self.assertEqual(r['job_id'],JOB)
        self.assertEqual(self.records()[0]['status'],'RUNNING');self.assertNotIn('result',self.records()[0]);r=bridge.recover(self.cfg,'Demo',r['id'],trust=True,home=self.home);self.assertEqual(r['status'],'RESULT_RECEIVED');self.assertEqual(self.calls.read_text().splitlines().count('generate_image'),1);self.assertEqual(self.calls.read_text().splitlines().count('get_job'),1)
    def test_unknown_no_retry(self):
        self.mode.write_text('drop');self.assertRaises(RuntimeError,self.generate,trust=True,paid=True);r=self.records()[0];self.assertEqual(r['status'],'SUBMISSION_UNKNOWN');self.assertRaises(ValueError,bridge.recover,self.cfg,'Demo',r['id'],trust=True,home=self.home);self.assertEqual(self.calls.read_text().splitlines().count('generate_image'),1)
    def test_wrong_identity(self):
        self.mode.write_text('wrong');self.assertRaises(RuntimeError,self.generate,trust=True,paid=True);self.assertEqual(self.records()[0]['status'],'NOT_SUBMITTED');self.assertNotIn('generate_image',self.calls.read_text())
    def test_reject_git(self):
        (self.work/'.git').mkdir();self.assertRaises(ValueError,self.generate,trust=True,paid=True);self.assertFalse(self.calls.exists())
    def test_reject_studio(self):self.assertRaises(ValueError,bridge.workspace_path,self.home,self.home)
    def test_import(self):
        self.mode.write_text('ready');r=self.generate(trust=True,paid=True);a=self.work/'.ohmygame'/'media'/'generated';a.mkdir(parents=True);(a/'scene.png').write_bytes(b'\x89PNG\r\n\x1a\nfixture');dest=bridge.import_asset('Demo',r['id'],'.ohmygame/media/generated/scene.png','fixture rights',home=self.home);self.assertEqual(json.loads((dest/'metadata.json').read_text())['status'],'PENDING_REVIEW');self.assertIn(r['id'],creative.inventory('Demo',self.home)[0]['origin'])
        for path in ('../outside.png',str(a/'scene.png'),'.ohmygame/private.png'):self.assertRaises(ValueError,bridge.import_asset,'Demo',r['id'],path,'rights',home=self.home)
    def test_pending_no_import(self):
        r=self.generate(trust=True,paid=True);self.assertRaises(ValueError,bridge.import_asset,'Demo',r['id'],'a.png','rights',home=self.home)
    def test_job_exact(self):
        self.assertIsNone(bridge.job_id({'content':[{'type':'text','text':'jobId '+JOB}]}))
    def test_pin(self):
        p=self.home/'engine'/'ohmygame';p.mkdir(parents=True)
        with patch('studio.doctor',return_value={'node':'v22.19.0','bun':'1.4.5'}),patch('studio.git',side_effect=[studio.UPSTREAM,'','0'*40]),patch('studio.command') as cmd:
            self.assertRaises(ValueError,studio.setup_engine,self.home);cmd.assert_not_called()
