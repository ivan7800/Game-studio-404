import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import final_acceptance as fa

class RC20(unittest.TestCase):
    def test_missing_tool(self):
        with patch('final_acceptance.shutil.which',return_value=None):
            self.assertEqual(fa.tool('missing')['status'],'BLOCKED')
    def test_shim_not_executed(self):
        with patch('final_acceptance.shutil.which',return_value='codex.cmd'),patch('final_acceptance.subprocess.run') as run:
            self.assertEqual(fa.tool('codex')['status'],'PARTIAL');run.assert_not_called()
    def test_mcp_no_consent(self):
        with patch('final_acceptance.mcp_probe.probe') as probe:
            self.assertEqual(fa.mcp('config.json',False)['status'],'NOT_RUN');probe.assert_not_called()
    def test_mcp_partial(self):
        with patch('final_acceptance.mcp_probe.probe',return_value={'status':'PARTIAL','protocol':'2025-03-26','expected_missing':['game_use']}):
            self.assertEqual(fa.mcp('config.json',True)['status'],'PARTIAL')
    def test_mcp_error_no_secret(self):
        with patch('final_acceptance.mcp_probe.probe',side_effect=ValueError('secret token')):
            self.assertNotIn('secret',json.dumps(fa.mcp('config.json',True)))
    def test_source_identity(self):
        a=fa.source_identity();self.assertEqual(a,fa.source_identity());self.assertEqual(len(a['sha256']),64)
    def test_report_not_gold(self):
        with tempfile.TemporaryDirectory() as tmp, patch('final_acceptance.tool',return_value=fa.result('PASS')),patch('final_acceptance.dependencies',return_value=fa.result('PASS')),patch('final_acceptance.browser',return_value=fa.result('PASS')):
            self.assertEqual(fa.main(['--output',tmp]),0)
            report=json.loads(next(Path(tmp).glob('*/report.json')).read_text())
            self.assertFalse(report['stable_certified']);self.assertEqual(report['status'],'ACCEPTANCE_INCOMPLETE');self.assertTrue(report['manual_pending'])
    def test_skip_not_pass(self):
        with tempfile.TemporaryDirectory() as tmp,patch('final_acceptance.tool',return_value=fa.result('PASS')),patch('final_acceptance.dependencies',return_value=fa.result('PASS')),patch('final_acceptance.browser') as browser:
            self.assertEqual(fa.main(['--output',tmp,'--skip-browser']),1);browser.assert_not_called()
