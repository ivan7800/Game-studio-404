import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import project_manager as pm
import studio
from installer import windows_setup

class ProjectManagerTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name)
        studio.write_json(self.home/'catalog.json',{'Demo':'https://github.com/example/Demo'})
    def plan(self,raw):return pm.plan_import(raw,self.home)
    def test_import(self):
        raw='https://github.com/example/New https://github.com/example/Other.git'
        plan=self.plan(raw);self.assertEqual(len(plan['additions']),2)
        self.assertEqual(len(studio.catalog(self.home)),1)
        self.assertEqual(len(pm.import_urls(raw,approved=True,expected=plan,home=self.home)['added']),2)
        self.assertFalse((self.home/'projects').exists())
    def test_duplicate_urls(self):
        p=self.plan('https://github.com/EXAMPLE/demo.git; https://github.com/example/New;https://github.com/example/new')
        self.assertEqual(len(p['additions']),1);self.assertEqual(len(p['skipped']),2)
    def test_duplicate_name(self):
        with self.assertRaises(ValueError):self.plan('https://github.com/other/demo')
    def test_invalid_urls(self):
        for raw in ('https://evil.test/x/y','https://user:secret@github.com/x/y','https://github.com/a/b/tree/main','https://github.com/a/..'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):self.plan(raw)
    def test_no_consent(self):
        raw='https://github.com/example/New'
        with self.assertRaises(ValueError):pm.import_urls(raw,expected=self.plan(raw),home=self.home)
    def test_stale_plan(self):
        raw='https://github.com/example/New';plan=self.plan(raw);studio.write_json(self.home/'catalog.json',{})
        with self.assertRaises(ValueError):pm.import_urls(raw,approved=True,expected=plan,home=self.home)
    def test_existing_folder(self):
        (self.home/'projects'/'New').mkdir(parents=True)
        with self.assertRaises(ValueError):self.plan('https://github.com/example/New')
    def test_no_remote_without_consent(self):
        with patch.object(pm,'api') as api:
            with self.assertRaises(ValueError):pm.remote_status('Demo',home=self.home)
            api.assert_not_called()
    def test_remote_no_clone(self):
        with patch.object(pm,'api',side_effect=[{'default_branch':'main','private':False},[{'name':'main','protected':False}],[{'tag_name':'v1'}],{'workflow_runs':[{'name':'QA','conclusion':'success'}]},None]) as api:
            r=pm.remote_status('Demo',approved=True,home=self.home)
        self.assertEqual(r['actions'][0]['conclusion'],'success');self.assertIsNone(r['pages']);self.assertEqual(api.call_count,5)
        self.assertFalse((self.home/'projects').exists())
    def test_remote_unavailable(self):
        with patch.object(pm,'api',return_value=None):self.assertEqual(pm.remote_status('Demo',approved=True,home=self.home)['status'],'NO_DISPONIBLE')
    def fixture(self):
        p=self.home/'projects'/'Demo';p.mkdir(parents=True);studio.git(['init','-b','main'],p)
        (p/'file.txt').write_text('base',encoding='utf-8');studio.git(['add','file.txt'],p);studio.git(['-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','base'],p);return p
    def test_local(self):
        p=self.fixture();(p/'file.txt').write_text('edited',encoding='utf-8');(p/'new.txt').write_text('new',encoding='utf-8');index=(p/'.git'/'index').read_bytes()
        r=pm.inspect_local('Demo',trusted=True,home=self.home)
        self.assertEqual(r['branch'],'main');self.assertEqual(r['changes']['unstaged'],1);self.assertEqual(r['changes']['untracked'],1);self.assertEqual((p/'.git'/'index').read_bytes(),index)
    def test_branch(self):
        p=self.fixture();sha=studio.git(['rev-parse','HEAD'],p)
        pm.create_branch('Demo','feature/rc22',sha,approved=True,home=self.home)
        self.assertEqual(studio.git(['branch','--show-current'],p),'main');self.assertEqual(studio.git(['rev-parse','feature/rc22'],p),sha)
        with self.assertRaises(ValueError):pm.create_branch('Demo','feature/rc22',sha,approved=True,home=self.home)
    def test_branch_wrong_sha(self):
        self.fixture()
        with self.assertRaises(ValueError):pm.create_branch('Demo','feature/x','a'*40,approved=True,home=self.home)
    def test_branch_injection(self):
        with self.assertRaises(ValueError):pm.create_branch('Demo','--force','a'*40,approved=True,home=self.home)
    def test_console_cp1252(self):
        stream=io.BytesIO();out=io.TextIOWrapper(stream,encoding='cp1252')
        with patch('sys.stdout',out):windows_setup.console_line('████ progreso\n')
        self.assertIn(b'progreso',stream.getvalue());self.assertIn(b'\\u2588',stream.getvalue())
        out.detach()
