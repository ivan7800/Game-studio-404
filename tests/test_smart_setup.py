import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import desktop
import smart_setup as ss

class SmartSetupTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.home=Path(tmp.name).resolve();self.codex=self.home/'codex';self.codex.mkdir()
        self.launcher=self.home/'launcher.json'
    def write_launcher(self,**kwargs):
        self.launcher.write_text(json.dumps(kwargs),encoding='utf-8');return self.launcher
    def test_missing_tool(self):
        with patch('smart_setup.shutil.which',return_value=None):self.assertEqual(ss.tool_status('codex')['status'],'NO_DETECTADO')
    def test_codex_shim(self):
        with patch('smart_setup.shutil.which',side_effect=lambda n:None if n=='codex.exe' else 'codex.cmd'):self.assertEqual(ss.tool_status('codex')['status'],'SHIM_DETECTADO')
    def test_codex_direct(self):
        with patch('smart_setup.shutil.which',return_value='codex.exe'):self.assertEqual(ss.tool_status('codex')['status'],'DETECTADO')
    def test_rea_mcp_present_without_cli(self):
        (self.codex/'config.toml').write_text('[mcp_servers.rea]\ncommand="private-secret"\n',encoding='utf-8')
        r=ss.rea_status(self.codex);self.assertEqual(r['status'],'CONFIGURADO');self.assertNotIn('private-secret',json.dumps(r))
    def test_rea_disabled(self):
        (self.codex/'config.toml').write_text('[mcp_servers.rea]\nenabled=false\n',encoding='utf-8');self.assertEqual(ss.rea_status(self.codex)['status'],'DESHABILITADO')
    def test_rea_invalid(self):
        (self.codex/'config.toml').write_text('[mcp_servers.rea',encoding='utf-8');self.assertEqual(ss.rea_status(self.codex)['status'],'NO_LEGIBLE')
    def test_rea_missing(self):self.assertEqual(ss.rea_status(self.codex)['status'],'NO_CONFIG_DETECTADA')
    def test_launcher_invalid(self):
        for data in ({'command':'x','args':'not-list'},{'command':'x','env':{'A':1}},{'command':'x','extra':1},{'command':'x\0'},{'command':'x','env':{'a=b':'c'}}):
            with self.subTest(data=data):self.assertEqual(ss.launcher_status(self.write_launcher(**data))['status'],'CONFIG_INVALIDA')
    def test_launcher_shim(self):
        with patch('smart_setup.shutil.which',return_value='launcher.cmd'):self.assertEqual(ss.launcher_status(self.write_launcher(command='x'))['status'],'SHIM_NO_COMPATIBLE')
    def test_launcher_valid_and_save_only_path(self):
        p=self.write_launcher(command='x',args=['secret-argument'],env={'TOKEN':'secret-value'})
        with patch('smart_setup.shutil.which',return_value='launcher.exe'):
            self.assertIn('No se ha ejecutado',ss.configure_launcher(p,self.home));r=ss.scan(self.home,self.codex)
        self.assertEqual(desktop.preferences(self.home)['mcp_config'],str(p.resolve()));self.assertNotIn('secret',json.dumps(r));self.assertNotIn(str(p),json.dumps(r));self.assertNotIn('secret',(self.home/'desktop.json').read_text(encoding='utf-8'))
    def test_invalid_does_not_replace_config(self):
        good=self.write_launcher(command='x');desktop.set_mcp_config(good,self.home);before=(self.home/'desktop.json').read_bytes();bad=self.home/'bad.json';bad.write_text('{}',encoding='utf-8')
        with self.assertRaises(ValueError):ss.configure_launcher(bad,self.home)
        self.assertEqual((self.home/'desktop.json').read_bytes(),before)
    def test_bounded_file(self):
        p=self.write_launcher(command='x')
        with patch.object(ss,'MAX_CONFIG',2):self.assertEqual(ss.launcher_status(p)['status'],'CONFIG_INVALIDA')
    def test_mcp_no_consent(self):
        with patch('final_acceptance.mcp') as fn:self.assertEqual(ss.probe_mcp(self.home)['status'],'NO_EJECUTADO');fn.assert_not_called()
    def test_mcp_explicit_discovery(self):
        p=self.write_launcher(command='x');desktop.set_mcp_config(p,self.home)
        with patch('smart_setup.shutil.which',return_value='launcher.exe'),patch('final_acceptance.mcp',return_value={'status':'PASS'}) as fn:
            self.assertEqual(ss.probe_mcp(self.home,trusted=True)['status'],'PASS');fn.assert_called_once_with(str(p.resolve()),True)
    def test_browser_isolated(self):
        def fake(folder):self.assertTrue(folder.is_dir());return {'status':'PASS','fixture':str(folder)}
        with patch('final_acceptance.browser',side_effect=fake):r=ss.probe_browser()
        self.assertFalse(Path(r['fixture']).exists())
    def test_report_export_and_render(self):
        (self.codex/'config.toml').write_text('[mcp_servers.rea]\ncommand="never-export-secret"\n',encoding='utf-8');f=ss.export_report(self.home,self.codex);r=json.loads(f.read_text(encoding='utf-8'));self.assertEqual(r['rea_mcp']['status'],'CONFIGURADO');self.assertNotIn('never-export-secret',f.read_text(encoding='utf-8'));self.assertIn('SMART SETUP 404',ss.render(r));self.assertNotEqual(f,ss.export_report(self.home,self.codex))
    def test_scan_readonly(self):
        before=set(self.home.iterdir());ss.scan(self.home,self.codex);self.assertEqual(set(self.home.iterdir()),before)
    def test_corrupt_desktop_no_overwrite(self):
        p=self.home/'desktop.json';p.write_text('{"secret":"untouched"}',encoding='utf-8');self.assertEqual(ss.scan(self.home,self.codex)['ohmygame_mcp']['status'],'CONFIG_INVALIDA');self.assertIn('untouched',p.read_text(encoding='utf-8'))
