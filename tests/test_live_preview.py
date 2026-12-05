import copy,json,tempfile,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
import combat,live_preview as lp,studio,world_builder as w,verify_export

class PreviewTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.home=Path(tmp.name).resolve();self.name='Demo'
        studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'});self.map=w.template(8,8)
    def prepare(self):return lp.prepare(self.name,self.map,home=self.home)
    def report(self,p):return json.loads((p/'report.json').read_text(encoding='utf-8'))
    def enemy(self):self.map['entities'].append({'id':'e','kind':'enemy','ref':'vigia','x':3,'y':2,'patrol':[[4,2]]})
    def test_isolated(self):
        original=copy.deepcopy(self.map);p=self.prepare();self.assertEqual(original,self.map);self.assertFalse((self.home/'creative').exists());self.assertFalse((self.home/'projects').exists());self.assertEqual(verify_export.verify(p/'build')['status'],'INTEGRITY_OK');self.assertNotEqual(p,self.prepare())
    def test_blocked(self):
        self.map['tiles'][6]='########'
        with self.assertRaises(ValueError):self.prepare()
        self.assertFalse((self.home/'previews').exists())
    def test_external_exit(self):
        self.map['entities'][1]['ref']='other';p=self.prepare();self.assertEqual(self.report(p)['redirected_exits'],['other']);self.assertEqual(self.map['entities'][1]['ref'],'other')
    def test_profile_template(self):
        self.enemy();self.assertEqual(self.report(self.prepare())['profiles']['vigia']['source'],'REFERENCE_TEMPLATE')
    def test_saved_profile(self):
        self.enemy();r=combat.save(self.name,combat.template(),home=self.home);p=self.prepare();self.assertEqual(self.report(p)['profiles']['vigia']['revision'],r['id']);self.assertEqual(len(combat.listing(self.name,self.home)),1)
    def test_mixed_kind(self):
        self.enemy();self.map['entities'].append({'id':'b','kind':'boss','ref':'vigia','x':4,'y':4,'patrol':[]})
        with self.assertRaises(ValueError):self.prepare()
    def test_open_verified(self):
        p=self.prepare()
        with patch('live_preview.webbrowser.open',return_value=True) as op:
            self.assertTrue(lp.open_preview(p));op.assert_called_once_with((p/'build'/'index.html').as_uri())
            (p/'build'/'app.js').write_text('tampered',encoding='utf-8')
            with self.assertRaises(ValueError):lp.open_preview(p)
            self.assertEqual(op.call_count,1)
    def test_report_hash(self):
        p=self.prepare();self.assertEqual(self.report(p)['draft_sha256'],hashlib.sha256(__import__('designer').canonical(self.map)).hexdigest());self.assertEqual(self.report(p)['status'],'PREVIEW_READY_NOT_PLAYTESTED')
    def test_linked_path(self):
        outside=self.home/'outside';outside.mkdir()
        try:(self.home/'previews').symlink_to(outside,target_is_directory=True)
        except OSError:self.skipTest('Symlinks not available')
        with self.assertRaises(ValueError):self.prepare()
        self.assertEqual(list(outside.iterdir()),[])
