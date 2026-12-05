import json, tempfile, unittest, sys
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import studio, agents, creative, animation, mcp_session, agent_runner

class AdvancedTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.base=Path(t.name);self.home=self.base/'studio';self.home.mkdir();studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/test/Demo'});self.work=self.base/'art';self.work.mkdir()
        self.cfg=self.base/'mcp.json';server=self.base/'server.py';self.calls=self.base/'calls.jsonl'
        server.write_text('''import json,sys
from pathlib import Path
for line in sys.stdin:
 m=json.loads(line); method=m['method']; p=m.get('params',{}); i=m.get('id'); r={}
 if i is None:continue
 if method=='initialize':r={'protocolVersion':'2025-03-26'}
 elif method=='tools/list':r={'tools':[{'name':n,'inputSchema':{'type':'object'}} for n in ('list_projects','open_project','get_project','generate_image','inspect_media_models','get_job')]}
 elif method=='tools/call':
  n=p['name'];open(sys.argv[2],'a').write(n+'\\n');v={'id':'demo','workspacePath':sys.argv[1]} if n=='get_project' else {'jobId':'job-1'};r={'content':[{'type':'text','text':json.dumps(v)}]}
 print(json.dumps({'jsonrpc':'2.0','id':i,'result':r}),flush=True)
''');studio.write_json(self.cfg,{'command':sys.executable,'args':[str(server),str(self.work),str(self.calls)]})
    def test_mcp_no_consent(self):
        with self.assertRaises(ValueError):mcp_session.execute(self.cfg,'list_projects')
    def test_paid_consent(self):
        with self.assertRaises(ValueError):mcp_session.execute(self.cfg,'generate_image',trust=True)
    def test_mcp_generation_once(self):
        r=mcp_session.execute(self.cfg,'generate_image',{'prompt':'test'},workspace=str(self.work),project_id='demo',trust=True,paid=True,home=self.home);self.assertEqual(mcp_session.decoded(r)['jobId'],'job-1');self.assertEqual(self.calls.read_text().splitlines(),['open_project','get_project','generate_image'])
    def test_mcp_wrong_project(self):
        with self.assertRaises(ValueError):mcp_session.execute(self.cfg,'generate_image',workspace=str(self.work),project_id='wrong',trust=True,paid=True,home=self.home)
        self.assertNotIn('generate_image',self.calls.read_text())
    def test_mcp_no_game_workspace(self):
        with self.assertRaises(ValueError):mcp_session.execute(self.cfg,'generate_image',workspace=str(self.home),project_id='demo',trust=True,paid=True,home=self.home)
    def test_mcp_schema(self):
        self.assertIn('generate_image',mcp_session.execute(self.cfg,'schema',trust=True))
    def sheet(self,empty=False):
        im=Image.new('RGBA',(8,4));im.paste((255,0,0,255),(0,0,4,4));
        if not empty:im.paste((0,255,0,255),(4,0,8,4))
        p=self.base/'sheet.png';im.save(p);return creative.stage('Demo',p,'fixture','original',self.home).name
    def test_animation(self):
        ident=self.sheet();dest=animation.export('Demo',ident,2,1,fps=10,home=self.home)
        with Image.open(dest/'asset.png') as im:self.assertEqual(im.n_frames,2);self.assertEqual(im.info['duration'],100);self.assertEqual(im.size,(4,4))
        self.assertEqual(len(creative.inventory('Demo',self.home)),2)
    def test_animation_empty(self):
        with self.assertRaises(ValueError):animation.export('Demo',self.sheet(True),2,1,home=self.home)
    def test_animation_invalid_fps(self):
        with self.assertRaises(ValueError):animation.export('Demo',self.sheet(),2,1,fps=0,home=self.home)
    def test_agent_no_consent(self):
        with self.assertRaises(ValueError):agent_runner.run('Demo','x',home=self.home)
    def test_agent_pending(self):
        t=agents.create('Demo','codigo','test',self.home)
        with self.assertRaises(ValueError):agent_runner.run('Demo',t['id'],trusted=True,home=self.home)
    def test_agent_isolated_clone(self):
        root=studio.project_path('Demo',self.home);root.mkdir(parents=True);studio.git(['init'],root);(root/'game.txt').write_text('original');studio.git(['add','.'],root);studio.git(['-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','fixture'],root)
        t=agents.create('Demo','codigo','test',self.home);agents.transition('Demo',t['id'],'approved','fixture',self.home)
        import subprocess
        original=subprocess.run;which=agent_runner.shutil.which
        def fake_run(args,*a,**kw):
            if args[0]==sys.executable:
                self.assertIn('workspace-write',args);self.assertNotEqual(kw['cwd'],root);(kw['cwd']/'game.txt').write_text('changed');return subprocess.CompletedProcess(args,0)
            return original(args,*a,**kw)
        with patch('agent_runner.shutil.which',side_effect=lambda n:sys.executable if n in ('codex.exe','codex') else which(n)),patch('agent_runner.subprocess.run',side_effect=fake_run):
            result=agent_runner.run('Demo',t['id'],trusted=True,home=self.home)
        self.assertEqual(result['status'],'REVIEW_REQUIRED');self.assertEqual((root/'game.txt').read_text(),'original');self.assertEqual(studio.git(['remote'],Path(result['workspace'])),'');self.assertEqual(studio.git(['status','--porcelain'],root),'');self.assertEqual(agents.load('Demo',t['id'],self.home)['state'],'review')
