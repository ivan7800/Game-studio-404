import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch,Mock
import native_quality as q

class NativeQualityTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name).resolve();self.engine=Mock(root=self.root/'engine')
        self.engine.root.mkdir();self.reports=self.root/'reports';self.reports.mkdir()
        (self.engine.root/'Cargo.toml').write_text('[package]\nversion="1.0.0"\n',encoding='utf-8')
        (self.engine.root/'src').mkdir();(self.engine.root/'src'/'main.rs').write_text('fn main() {}')
    def test_identity_change(self):
        a=q.source_identity(self.engine.root)
        (self.engine.root/'src'/'main.rs').write_text('changed')
        self.assertNotEqual(a,q.source_identity(self.engine.root))
    def test_target_ignored(self):
        a=q.source_identity(self.engine.root)
        (self.engine.root/'target').mkdir();(self.engine.root/'target'/'exe').write_text('build')
        self.assertEqual(a,q.source_identity(self.engine.root))
    def test_lock_separate(self):
        a=q.source_identity(self.engine.root);(self.engine.root/'Cargo.lock').write_text('lock')
        b=q.source_identity(self.engine.root)
        self.assertEqual(a['source_sha256'],b['source_sha256']);self.assertIsNotNone(b['lock_sha256'])
    def test_blocked_static(self):
        with patch.object(q.shutil,'which',return_value=None):
            r=q.inspect(self.engine)
            self.assertEqual(len(r['blockers']),3);self.assertFalse(r['release_ready'])
    def test_no_trust(self):
        with patch.object(q.subprocess,'run') as run:
            with self.assertRaises(ValueError):q.collect(self.engine,self.reports)
            run.assert_not_called()
    def test_missing_tools(self):
        with patch.object(q.shutil,'which',return_value=None),patch.object(q.subprocess,'run') as run:
            r=q.collect(self.engine,self.reports,trusted=True)
            self.assertEqual(r['status'],'BLOCKED');run.assert_not_called()
    def test_prompt_no_execution(self):
        with patch.object(q.subprocess,'run') as run:
            r=q.handoff(self.engine,self.reports,'security')
            self.assertEqual(r['status'],'PROMPT_READY_NOT_EXECUTED')
            self.assertIn(r['identity']['source_sha256'],(Path(r['evidence'])/'PROMPT.md').read_text(encoding='utf-8'))
            run.assert_not_called()
    def test_guard_without_receipt(self):
        r=q.guard_packet(self.engine,self.reports)
        self.assertFalse(r['automated_evidence_checked']);self.assertFalse(r['release_ready'])
    def fixture(self):
        (self.engine.root/'Cargo.lock').write_text('lock')
        ident=q.source_identity(self.engine.root);folder=self.reports/'collector';folder.mkdir()
        stages=[]
        for name in q.STAGES:
            s={'name':name,'status':'passed','exit_code':0}
            for stream in ('stdout','stderr'):
                n=name+'.'+stream+'.log';(folder/n).write_bytes(b'')
                s[stream]=n;s[stream+'_sha256']=hashlib.sha256(b'').hexdigest()
            stages.append(s)
        report={'protocol':'rust-engine-404.quality','protocol_version':1,**ident,'status':'automated_checks_passed','source_unchanged':True,'lock_unchanged':True,'stages':stages}
        (folder/'quality-report.json').write_text(json.dumps(report))
        (folder/'dependency-licenses.json').write_text(json.dumps({'packages':[{'license':'MIT'},{'license':None}]}))
        return folder,ident,report
    def test_collector_checks(self):
        folder,ident,r=self.fixture()
        c=q._validate_collector(self.engine,folder,ident)
        self.assertTrue(c['complete']);self.assertEqual(c['licenses']['missing'],1)
        (folder/'metadata.stdout.log').write_text('altered')
        with self.assertRaises(ValueError):q._validate_collector(self.engine,folder,ident)
    def test_not_run_not_pass(self):
        folder,ident,r=self.fixture()
        r['stages'][-1]={'name':q.STAGES[-1],'status':'not_run'}
        (folder/'quality-report.json').write_text(json.dumps(r))
        self.assertFalse(q._validate_collector(self.engine,folder,ident)['complete'])
    def test_bad_exit(self):
        folder,ident,r=self.fixture();r['stages'][0]['exit_code']=1
        (folder/'quality-report.json').write_text(json.dumps(r))
        with self.assertRaises(ValueError):q._validate_collector(self.engine,folder,ident)
    def test_receipt_mismatch(self):
        p=self.reports/'receipt.json';p.write_text(json.dumps({'kind':'native-quality','schema':1,'static':{'identity':{}}}))
        with self.assertRaises(ValueError):q.guard_packet(self.engine,self.reports,p)
