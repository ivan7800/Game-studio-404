import json, tempfile, unittest, sys
from pathlib import Path
from unittest.mock import patch
import creative, mcp_probe, studio

PNG=b'\x89PNG\r\n\x1a\nfixture' # signature fixture, not a decodable image

class CreativeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.home=Path(self.tmp.name); self.p='AFTERLIGHT-404'
        self.source=self.home/'image.png'; self.source.write_bytes(PNG)
    def tearDown(self): self.tmp.cleanup()
    def test_brief(self):
        path=creative.brief(self.p,'sprite','Original survivor',self.home)
        self.assertIn('Original survivor',(path/'PROMPT.md').read_text(encoding='utf-8'))
        self.assertEqual(json.loads((path/'brief.json').read_text())['status'],'DRAFT')
        self.assertFalse((self.home/'projects').exists())
    def test_brief_unique(self): self.assertNotEqual(creative.brief(self.p,'audio','Rain',self.home),creative.brief(self.p,'audio','Rain',self.home))
    def test_invalid_kind(self):
        with self.assertRaises(ValueError):creative.brief(self.p,'unknown','x',self.home)
    def test_unknown_project(self):
        with self.assertRaises(ValueError):creative.brief('unknown','sprite','x',self.home)
    def test_stage(self):
        original=self.source.read_bytes(); path=creative.stage(self.p,self.source,'fixture','unknown',self.home)
        self.assertEqual((path/'asset.png').read_bytes(),original); self.assertEqual(self.source.read_bytes(),original)
        record=creative.inventory(self.p,self.home)[0]
        self.assertEqual(record['integrity'],'OK'); self.assertEqual(record['status'],'PENDING_REVIEW'); self.assertEqual(record['rights'],'unknown')
        self.assertFalse((self.home/'projects').exists())
    def test_no_overwrite(self):
        a=creative.stage(self.p,self.source,'fixture','unknown',self.home); b=creative.stage(self.p,self.source,'fixture','unknown',self.home)
        self.assertNotEqual(a,b); self.assertEqual(len(creative.inventory(self.p,self.home)),2)
    def test_signature(self):
        self.source.write_bytes(b'bad')
        with self.assertRaises(ValueError):creative.stage(self.p,self.source,'fixture','unknown',self.home)
        self.assertEqual(creative.inventory(self.p,self.home),[])
    def test_size(self):
        with patch('creative.MAX_BYTES',4),self.assertRaises(ValueError):creative.stage(self.p,self.source,'fixture','unknown',self.home)
        self.assertEqual(creative.inventory(self.p,self.home),[])
    def test_rights_required(self):
        with self.assertRaises(ValueError):creative.stage(self.p,self.source,'fixture','',self.home)
    def test_active_file_rejected(self):
        p=self.home/'bad.svg';p.write_text('<svg/>')
        with self.assertRaises(ValueError):creative.stage(self.p,p,'fixture','unknown',self.home)
    def test_corruption(self):
        p=creative.stage(self.p,self.source,'fixture','unknown',self.home);(p/'asset.png').write_bytes(b'tampered')
        self.assertEqual(creative.inventory(self.p,self.home)[0]['integrity'],'MISMATCH')
    def test_traversal_in_metadata(self):
        p=creative.stage(self.p,self.source,'fixture','unknown',self.home);m=p/'metadata.json';r=json.loads(m.read_text());r['asset']='../../image.png';studio.write_json(m,r)
        self.assertEqual(creative.inventory(self.p,self.home)[0]['integrity'],'ERROR')
    def test_worktree_unchanged(self):
        p=studio.project_path(self.p,self.home);p.mkdir(parents=True);studio.git(['init'],p);studio.git(['config','user.name','Test'],p);studio.git(['config','user.email','test@example.invalid'],p);(p/'README.md').write_text('fixture');studio.git(['add','.'],p);studio.git(['commit','-m','fixture'],p)
        sha=studio.git(['rev-parse','HEAD'],p);b=creative.brief(self.p,'sprite','x',self.home);creative.stage(self.p,self.source,'fixture','unknown',self.home)
        self.assertEqual(json.loads((b/'brief.json').read_text())['commit'],sha);self.assertEqual(studio.git(['status','--porcelain'],p),'')

SERVER='''import json,sys,time
mode=sys.argv[1]
for line in sys.stdin:
    m=json.loads(line); method=m['method']
    if method=='initialize':
        if mode=='timeout': time.sleep(10);continue
        result={'protocolVersion':'2025-03-26','capabilities':{'tools':{}},'serverInfo':{'name':'fixture','version':'1'}}
    elif method=='notifications/initialized': continue
    elif method=='tools/list':
        if mode=='error':
            print(json.dumps({'jsonrpc':'2.0','id':m['id'],'error':{'code':-1,'message':'secret test'}}),flush=True);continue
        if mode=='full':
            result={'tools':[{'name':n} for n in %s]}
        elif mode=='pages':
            result={'tools':[{'name':'generate_image'}],'nextCursor':'second'} if not m['params'] else {'tools':[{'name':'game_use'}]}
        else: result={'tools':[]}
    else: raise RuntimeError('Unexpected method '+method)
    print(json.dumps({'jsonrpc':'2.0','id':m['id'],'result':result}),flush=True)
''' % repr(sorted(mcp_probe.EXPECTED))

class MCPTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.server=self.root/'server.py';self.server.write_text(SERVER);self.config=self.root/'config.json'
    def tearDown(self):self.tmp.cleanup()
    def run_mode(self,mode,timeout=5):
        studio.write_json(self.config,{'command':sys.executable,'args':['-u',str(self.server),mode]});return mcp_probe.probe(self.config,timeout)
    def test_discovery(self):self.assertEqual(self.run_mode('full')['status'],'DISCOVERY_OK')
    def test_partial(self):self.assertEqual(self.run_mode('empty')['status'],'PARTIAL')
    def test_pagination(self):self.assertEqual(self.run_mode('pages')['tools'],['game_use','generate_image'])
    def test_error_redaction(self):
        with self.assertRaisesRegex(RuntimeError,'rechazó'):self.run_mode('error')
    def test_timeout(self):
        with self.assertRaises(TimeoutError):self.run_mode('timeout',0.15)
    def test_bad_config(self):
        studio.write_json(self.config,{'command':sys.executable,'args':'bad'})
        with self.assertRaises(ValueError):mcp_probe.probe(self.config)
    def test_missing_consent(self):self.assertEqual(studio.main(['mcp-probe',str(self.config)]),1)
