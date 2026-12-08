import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import desktop_shell as shell
import desktop, studio


class DesktopShellTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name)
        studio.write_json(self.home/'catalog.json',{'Alpha':'https://github.com/test/alpha','Beta':'https://github.com/test/beta','Gamma':'https://github.com/test/gamma'})
        (self.home/'projects'/'Alpha'/'.git').mkdir(parents=True)
        (self.home/'projects'/'Beta').mkdir()
        self.ident='a'*32
    def record(self,kind='quality',ident=None,**data):
        ident=ident or self.ident
        base=shell._base('Alpha',kind,self.home);path=base/ident/shell.REPORT_KINDS[kind][2]
        studio.write_json(path,{'project':'Alpha','status':'STATIC_PASS','commit':'b'*40,'timestamp':'2026-01-01T00:00:00Z',**data});return path
    def test_module_groups_unique_complete(self):
        members=[m for _,group in shell.GROUPS for m in group]
        self.assertEqual(len(members),len(set(members)));self.assertEqual(set(members),set(shell.MODULES));self.assertEqual(len(members),19);self.assertIn('Native Engine',members)
    def test_filter_casefold_whitespace(self):
        self.assertEqual([p['project'] for p in shell.filtered_projects(desktop.dashboard(self.home),' ALPh ')],['Alpha'])
    def test_filter_state(self):
        data=desktop.dashboard(self.home)
        for state,name in [('Copia local','Alpha'),('Carpeta sin Git','Beta'),('Sin clonar','Gamma')]:
            self.assertEqual([p['project'] for p in shell.filtered_projects(data,'',state)],[name])
    def test_filter_intersection_and_empty(self):
        self.assertEqual(shell.filtered_projects(desktop.dashboard(self.home),'Beta','Copia local'),[])
    def test_no_reports_no_write(self):
        self.assertEqual(shell.reports('Alpha',('quality','game-use'),self.home),{'rows':[],'truncated':False})
        self.assertFalse((self.home/'quality').exists());self.assertFalse((self.home/'creative').exists())
    def test_all_report_types(self):
        for kind in shell.REPORT_KINDS:self.record(kind)
        result=shell.reports('Alpha',tuple(shell.REPORT_KINDS),self.home)
        self.assertEqual({r['kind'] for r in result['rows']},set(shell.REPORT_KINDS));self.assertFalse(result['truncated'])
        self.assertEqual(shell.report_detail('Alpha','quality',self.ident,self.home)['commit'],'b'*40)
    def test_other_project_hidden(self):
        self.record();self.assertEqual(shell.reports('Beta',('quality',),self.home)['rows'],[])
    def test_plan_not_authorization(self):
        path=self.record('publish');record=json.loads(path.read_text());record.pop('status');studio.write_json(path,record)
        result=shell.reports('Alpha',('publish','receipt'),self.home)['rows']
        self.assertEqual(len(result),1);self.assertEqual(result[0]['status'],'PLAN GUARDADO')
    def test_sort_by_recorded_date(self):
        self.record();self.record(ident='c'*32,timestamp='2026-03-01T00:00:00Z');self.assertEqual(shell.reports('Alpha',('quality',),self.home)['rows'][0]['id'],'c'*32)
    def test_reject_traversal_and_unknown_kind(self):
        self.record()
        for kind,ident in [('quality','../outside'),('../outside',self.ident)]:
            with self.subTest(kind=kind,ident=ident),self.assertRaises(ValueError):shell.report_detail('Alpha',kind,ident,self.home)
    def test_reject_unknown_project(self):
        with self.assertRaises(ValueError):shell.reports('Unknown',('quality',),self.home)
    def test_invalid_identity_is_not_pass(self):
        self.record(project='Beta')
        self.assertEqual(shell.reports('Alpha',('quality',),self.home)['rows'][0]['status'],'NO LEGIBLE')
        with self.assertRaises(ValueError):shell.report_detail('Alpha','quality',self.ident,self.home)
    def test_corrupt_json_is_not_pass(self):
        self.record().write_text('{')
        self.assertEqual(shell.reports('Alpha',('quality',),self.home)['rows'][0]['status'],'NO LEGIBLE')
    def test_report_size_limit(self):
        self.record()
        with patch.object(shell,'MAX_REPORT',10):
            self.assertEqual(shell.reports('Alpha',('quality',),self.home)['rows'][0]['status'],'NO LEGIBLE')
    def test_report_count_limit(self):
        self.record();self.record(ident='c'*32)
        with patch.object(shell,'MAX_RECORDS',1):
            result=shell.reports('Alpha',('quality',),self.home);self.assertTrue(result['truncated']);self.assertEqual(len(result['rows']),1)
    def test_symlink_report_rejected(self):
        p=self.record();target=self.home/'target.json';p.rename(target)
        try:p.symlink_to(target)
        except OSError:self.skipTest('No se permiten symlinks')
        with self.assertRaises(ValueError):shell.report_detail('Alpha','quality',self.ident,self.home)
    def test_symlink_directory_rejected(self):
        p=self.record();base=p.parent.parent;target=self.home/'target';base.rename(target)
        try:base.symlink_to(target,target_is_directory=True)
        except OSError:self.skipTest('No se permiten symlinks')
        with self.assertRaises(ValueError):shell.reports('Alpha',('quality',),self.home)
    def test_reports_never_modify_source(self):
        p=self.record();before=p.read_bytes();shell.reports('Alpha',('quality',),self.home);shell.report_detail('Alpha','quality',self.ident,self.home);self.assertEqual(p.read_bytes(),before)
