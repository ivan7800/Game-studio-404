import json, tempfile, unittest, subprocess
from pathlib import Path
from unittest.mock import patch
import studio, quality_gate as q

class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.home=Path(self.tmp.name); self.root=self.home/'projects'/'Demo'; self.root.mkdir(parents=True)
        studio.git(['init'],self.root); self.commit()
    def commit(self):
        studio.git(['add','-A'],self.root); studio.git(['-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-m','fixture'],self.root)
    def put(self,name,content):
        p=self.root/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(content,encoding='utf-8'); return p
    def run_gate(self,**kwargs): return q.run('Demo',home=self.home,**kwargs)
    def test_clean_no_authorization(self):
        with patch.object(q,'npm_check') as call:
            r,p=self.run_gate(); call.assert_not_called()
        self.assertEqual(r['status'],'STATIC_PASS'); self.assertFalse(r['publish_authorized']); self.assertEqual(r['checks']['manual']['status'],'NOT_RUN'); self.assertTrue(p.exists()); self.assertFalse(studio.git(['status','--porcelain'],self.root))
    def test_secret_redaction(self):
        secret='ghp_'+'a'*36; self.put('src.js','const x = "'+secret+'";'); self.commit(); r,p=self.run_gate()
        self.assertEqual(r['status'],'BLOCKED'); self.assertIn('GITHUB_TOKEN',[x['code'] for x in r['findings']]); self.assertNotIn(secret,p.read_text()); self.assertEqual(r['findings'][0]['line'],1)
    def test_untracked_secret(self):
        self.put('.env','password="longSecret1234"'); r,p=self.run_gate(); self.assertEqual(r['status'],'BLOCKED'); self.assertIn('HARDCODED_SECRET',[x['code'] for x in r['findings']]); self.assertNotIn('longSecret1234',p.read_text())
    def test_env_example_not_flagged(self):
        self.put('.env.example','password="placeholderPassword"'); self.commit(); r,_=self.run_gate(); self.assertEqual(r['status'],'STATIC_PASS')
    def test_empty_and_duplicate_asset(self):
        self.put('a.png','abc'); self.put('b.png','abc'); self.put('zero.wav',''); self.commit(); r,_=self.run_gate(); self.assertEqual(r['status'],'BLOCKED'); self.assertTrue({'EMPTY_ASSET','DUPLICATE_ASSET'}<={x['code'] for x in r['findings']})
    def test_invalid_package(self):
        self.put('package.json','[]'); self.commit(); r,_=self.run_gate(); self.assertEqual(r['status'],'BLOCKED')
    def test_lockfile_review(self):
        self.put('package.json','{"dependencies":{"demo":"latest"}}'); self.commit(); r,_=self.run_gate(); self.assertEqual(r['status'],'REVIEW_REQUIRED'); self.assertIn('NO_LOCKFILE',[x['code'] for x in r['findings']])
    def test_scan_limits(self):
        self.put('large.js','123456789'); self.commit()
        with patch.object(q,'MAX_TEXT',4): r,_=self.run_gate()
        self.assertEqual(r['coverage']['coverage'],'partial'); self.assertEqual(r['status'],'REVIEW_REQUIRED')
    def npm_fixture(self):
        self.put('package.json','{"scripts":{"test":"echo ok","build":"echo ok"}}'); self.put('package-lock.json','{}'); self.commit()
    def test_npm_opt_in_and_fail(self):
        self.npm_fixture()
        with patch.object(q,'npm_check',return_value=subprocess.CompletedProcess([],1,'secret','secret')) as call:
            r,p=self.run_gate(trusted=True)
        self.assertEqual(call.call_count,2); self.assertEqual(r['status'],'BLOCKED'); self.assertNotIn('secret',p.read_text().lower().replace('secretos',''))
    def test_npm_audit_high(self):
        self.npm_fixture(); counts=dict(info=0,low=0,moderate=0,high=1,critical=0,total=1)
        with patch.object(q,'npm_check',return_value=subprocess.CompletedProcess([],1,json.dumps({'metadata':{'vulnerabilities':counts}}),'')) as call: r,_=self.run_gate(network=True)
        self.assertEqual(call.call_count,1); self.assertEqual(r['status'],'BLOCKED'); self.assertEqual(r['checks']['dependencies']['counts'],counts)
    def test_npm_audit_invalid(self):
        self.npm_fixture()
        with patch.object(q,'npm_check',return_value=subprocess.CompletedProcess([],0,'{}','')): r,_=self.run_gate(network=True)
        self.assertEqual(r['status'],'REVIEW_REQUIRED')
    def test_script_changes_stop_next_check(self):
        self.npm_fixture()
        def changed(*args): self.put('unexpected.txt','changed'); return subprocess.CompletedProcess([],0,'','')
        with patch.object(q,'npm_check',side_effect=changed) as call: r,_=self.run_gate(trusted=True,network=True)
        self.assertEqual(call.call_count,1); self.assertEqual(r['checks']['build']['status'],'NOT_RUN'); self.assertEqual(r['status'],'BLOCKED')
    def test_compare(self):
        a,ap=self.run_gate(); self.put('key.pem','-----BEGIN PRIVATE KEY-----'); self.commit(); b,bp=self.run_gate()
        d=q.compare('Demo',ap.parent.name,bp.parent.name,home=self.home); self.assertEqual(d['after_status'],'BLOCKED'); self.assertIn(('PRIVATE_KEY','key.pem',1,''),d['new'])
        with self.assertRaises(ValueError): q.compare('Demo','../',bp.parent.name,home=self.home)
    @unittest.skipUnless(__import__('shutil').which('npm'),'npm no disponible')
    def test_real_npm_scripts(self):
        self.put('package.json',json.dumps({'scripts':{'test':'node -e "process.exit(0)"','build':'node -e "process.exit(0)"'}})); self.commit()
        r,_=self.run_gate(trusted=True)
        self.assertEqual(r['checks']['test']['status'],'PASS'); self.assertEqual(r['checks']['build']['status'],'PASS'); self.assertFalse(r['publish_authorized'])
