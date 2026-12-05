import base64, io, json, tempfile, unittest, sys
from pathlib import Path
from PIL import Image
import game_use as g
import studio

class GameUseTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.base=Path(temp.name).resolve();self.home=self.base/'studio';self.home.mkdir();self.work=self.base/'game';self.work.mkdir();self.log=self.base/'calls.jsonl';self.mode=self.base/'mode';self.mode.write_text('ok');self.cfg=self.base/'launcher.json'
        studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'})
        b=io.BytesIO();Image.new('RGB',(16,16),(40,100,150)).save(b,format='JPEG');self.image=self.base/'image';self.image.write_text(base64.b64encode(b.getvalue()).decode())
        server=self.base/'server.py';server.write_text('''import json,sys
from pathlib import Path
work,log,mode,image=sys.argv[1:]
for line in sys.stdin:
 m=json.loads(line);i=m.get('id');method=m['method'];p=m.get('params',{})
 if i is None:continue
 if method=='initialize':r={'protocolVersion':'2025-03-26'}
 elif method=='tools/list':r={'tools':[{'name':n,'inputSchema':{'type':'object'}} for n in ('open_project','get_project','game_use')]}
 elif method=='tools/call':
  n=p['name'];a=p['arguments'];state=Path(mode).read_text();op=a.get('operation',n)
  with open(log,'a') as f:f.write(json.dumps({'op':op,'args':a})+'\\n')
  if n in ('open_project','get_project'):v={'id':'wrong' if state=='wrong' else 'demo','workspacePath':work}
  elif op=='close':
   r={'content':[{'type':'text','text':'bad close' if state=='close' else 'Closed game session sid'}]};print(json.dumps({'jsonrpc':'2.0','id':i,'result':r}),flush=True);continue
  elif op=='capture':
   v={'sessionId':'sid','width':16,'height':16,'analysis':{'likelyBlank':state=='blank'}}
   r={'content':[{'type':'text','text':json.dumps(v)},{'type':'image','mimeType':'image/jpeg','data':'bad' if state=='badimage' else Path(image).read_text()}]};print(json.dumps({'jsonrpc':'2.0','id':i,'result':r}),flush=True);continue
  else:
   if op=='act' and state=='drop':sys.exit(0)
   v={'sessionId':'wrong' if op=='act' and state=='wrongid' else 'sid','runtime':'web','capabilities':{},'text':'Ready','logs':[{'level':'error'}] if state=='error' else [],'failedRequests':[]}
   if state=='missing':v.pop('logs')
  r={'content':[{'type':'text','text':json.dumps(v)}]}
 print(json.dumps({'jsonrpc':'2.0','id':i,'result':r}),flush=True)
''');studio.write_json(self.cfg,{'command':sys.executable,'args':[str(server),str(self.work),str(self.log),str(self.mode),str(self.image)]})
    def plan(self):return {'steps':[{'operation':'act','actions':[{'type':'press','key':'Enter'}]},{'operation':'inspect'},{'operation':'check','kind':'no_console_errors'},{'operation':'capture'},{'operation':'check','kind':'not_blank'}]}
    def execute(self,plan=None,**kw):
        f=g.run(self.cfg,'Demo','demo',self.work,plan or self.plan(),home=self.home,**{'trust':True,'trust_game':True,**kw});return f,json.loads((f/'report.json').read_text())
    def ops(self):return [json.loads(x)['op'] for x in self.log.read_text().splitlines()]
    def test_roundtrip(self):
        f,r=self.execute();self.assertEqual(r['status'],'CHECKS_PASSED');self.assertEqual(r['closure'],'CLOSED');self.assertFalse(r['release_approved']);self.assertEqual(self.ops(),['open_project','get_project','open','act','inspect','capture','close']);self.assertTrue((f/'004-capture.jpg').exists());self.assertEqual(r['steps'][3]['sha256'],__import__('hashlib').sha256((f/'004-capture.jpg').read_bytes()).hexdigest())
    def test_consent(self):
        with self.assertRaises(ValueError):self.execute(trust_game=False)
        self.assertFalse(self.log.exists())
    def test_identity(self):
        self.mode.write_text('wrong');_,r=self.execute();self.assertEqual(r['status'],'INCOMPLETE');self.assertNotIn('open',self.ops())
    def test_errors(self):
        self.mode.write_text('error');_,r=self.execute();self.assertEqual(r['status'],'CHECKS_FAILED');self.assertEqual(r['closure'],'CLOSED')
    def test_blank(self):
        self.mode.write_text('blank');_,r=self.execute();self.assertEqual(r['status'],'CHECKS_FAILED')
    def test_missing(self):
        self.mode.write_text('missing');_,r=self.execute();self.assertEqual(r['status'],'CHECKS_INCONCLUSIVE')
    def test_bad_image(self):
        self.mode.write_text('badimage');_,r=self.execute();self.assertEqual(r['status'],'INCOMPLETE');self.assertEqual(r['closure'],'CLOSED')
    def test_wrong_session(self):
        self.mode.write_text('wrongid');_,r=self.execute();self.assertEqual(r['status'],'INCOMPLETE');self.assertEqual(r['closure'],'CLOSED')
    def test_drop_no_retry(self):
        self.mode.write_text('drop');_,r=self.execute();self.assertEqual(r['status'],'INCOMPLETE');self.assertEqual(r['closure'],'CLOSE_UNKNOWN');self.assertEqual(self.ops().count('act'),1)
    def test_close_unknown(self):
        self.mode.write_text('close');_,r=self.execute();self.assertEqual(r['status'],'INCOMPLETE');self.assertEqual(r['closure'],'CLOSE_UNKNOWN')
    def test_no_checks(self):
        _,r=self.execute({'steps':[{'operation':'inspect'}]});self.assertEqual(r['status'],'RECORDED_ONLY')
    def test_invalid_plans(self):
        for p in ({'steps':[]},{'steps':[{'operation':'close'}]},{'steps':[{'operation':'act','actions':[{'type':'press','key':'a','duration':6000}]}]},{'steps':[{'operation':'inspect','sessionId':'x'}]},{'steps':[{'operation':'act','actions':[{'type':'eval','code':'x'}]}]}):
            with self.assertRaises(ValueError):self.execute(p)
        self.assertFalse(self.log.exists())
    def test_stale_capture(self):
        _,r=self.execute({'steps':[{'operation':'capture'},{'operation':'act','actions':[{'type':'press','key':'a'}]},{'operation':'check','kind':'not_blank'}]});self.assertEqual(r['status'],'CHECKS_INCONCLUSIVE')
    def test_git_workspace(self):
        (self.work/'.git').mkdir()
        with self.assertRaises(ValueError):self.execute()
        self.assertFalse(self.log.exists())
