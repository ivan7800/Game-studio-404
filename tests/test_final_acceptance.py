import json, tempfile, unittest, os
from pathlib import Path
from unittest.mock import patch
import studio, quality_gate, build_identity, runtime, verify_export, acceptance

class FinalTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name).resolve();self.root=self.home/'repo';self.root.mkdir();studio.git(['init','-b','main'],self.root)
    def test_utf16_secret(self):
        secret='ghp_'+'a'*36;(self.root/'script.ps1').write_bytes(('token="'+secret+'"').encode('utf-16'));studio.git(['add','-A'],self.root)
        findings,_=quality_gate.static_scan(self.root);self.assertIn('GITHUB_TOKEN',[f['code'] for f in findings]);self.assertNotIn(secret,json.dumps(findings))
    def test_utf32_secret(self):
        (self.root/'script.py').write_bytes(('token="ghp_'+'a'*36+'"').encode('utf-32'));studio.git(['add','-A'],self.root)
        findings,_=quality_gate.static_scan(self.root);self.assertIn('GITHUB_TOKEN',[f['code'] for f in findings])
    def test_invalid_text_fails_closed(self):
        (self.root/'script.js').write_bytes(b'\xff');studio.git(['add','-A'],self.root);findings,coverage=quality_gate.static_scan(self.root);self.assertEqual(coverage['coverage'],'partial');self.assertIn('TEXT_ENCODING_REVIEW',[f['code'] for f in findings])
    def test_unicode_name(self):
        name='estación.js';(self.root/name).write_text('let x=1');studio.git(['add','-A'],self.root);self.assertEqual(studio.git_file_names(self.root),[name]);self.assertIn(name,build_identity.snapshot(self.root)[1])
    def test_cr_name(self):
        name='a b.js' if os.name=='nt' else 'a\rb.js';(self.root/name).write_text('let x=1');studio.git(['add','-A'],self.root);self.assertEqual(studio.git_file_names(self.root),[name]);self.assertIn(name,build_identity.snapshot(self.root)[1])
    def test_atomic_json_failure_cleanup(self):
        p=self.root/'safe.json';studio.write_json(p,{'x':1});before=set(self.root.iterdir())
        with self.assertRaises(ValueError):studio.write_json(p,{'bad':float('nan')})
        self.assertEqual(set(self.root.iterdir()),before);self.assertEqual(json.loads(p.read_text()),{'x':1})
    def demo(self):
        studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'});return runtime.demo('Demo',self.home)
    def test_verify_export(self):self.assertEqual(verify_export.verify(self.demo())['status'],'INTEGRITY_OK')
    def test_changed_export(self):
        p=self.demo();(p/'app.js').write_text('changed');self.assertRaises(ValueError,verify_export.verify,p)
    def test_extra_file(self):
        p=self.demo();(p/'unexpected.txt').write_text('extra');self.assertRaises(ValueError,verify_export.verify,p)
    def test_missing_file(self):
        p=self.demo();(p/'engine.js').unlink();self.assertRaises(ValueError,verify_export.verify,p)
    def test_invalid_manifest_path(self):
        p=self.demo();f=p/'manifest.json';data=json.loads(f.read_text());data['files']['../outside']='0'*64;studio.write_json(f,data);self.assertRaises(ValueError,verify_export.verify,p)
    def test_manifest_required_core(self):
        p=self.demo();f=p/'manifest.json';data=json.loads(f.read_text());del data['files']['engine.js'];(p/'engine.js').unlink();studio.write_json(f,data);self.assertRaises(ValueError,verify_export.verify,p)
