"""Integration regressions for the OMEGA source payload and CLI."""
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
from installer.build import payload_paths
import studio
import game_anything_bridge as ga
import tempfile

ROOT=Path(__file__).resolve().parents[1]

class OmegaReleaseTests(unittest.TestCase):
    def test_payload_contains_all_omega_code(self):
        names={n for n,_ in payload_paths(ROOT)}
        expected={'game_anything_bridge.py','art_director.py','opengame_bridge.py','lean_context.py',
                  'omega_console.py','omega/arena.mjs','omega/bug-hunter.mjs','omega/balance.mjs',
                  'omega/pilot/ga.json','omega/pilot/game/index.html','omega/pilot/game/engine.mjs',
                  'tests/omega_browser.py','tests/test_omega_release.py','AUDITORIA-OMEGA-2.md',
                  'MANUAL-OMEGA-GAME-ANYTHING.md','omega/README.md'}
        self.assertTrue(expected<=names,expected-names)
        for p in (ROOT/'tests').glob('test_omega_*.py'):
            self.assertIn('tests/'+p.name,names)
    def test_cli_dispatch(self):
        for command,module,args in [('omega-ga','game_anything_bridge',['inspect','report.json']),
                                    ('omega-art','art_director',['Demo']),
                                    ('omega-opengame','opengame_bridge',['catalogue','/path']),
                                    ('omega-lean','lean_context',['slice','Demo','x.js','1','2'])]:
            with self.subTest(command=command),patch(module+'.main',return_value=2) as run:
                self.assertEqual(studio.main([command,*args]),2)
                run.assert_called_once_with(args)
    def test_ga_failure_preserves_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);game=root/'game';game.mkdir();(game/'ga.json').write_text('{}')
            harness=root/'harness';harness.mkdir();out=root/'evidence'
            with patch.object(ga.sys,'platform','linux'),patch.object(ga.swarm_bridge,'context',return_value=('owner/game','a'*40)),patch.object(ga.studio,'project_path',return_value=game),patch.object(ga,'harness_path',return_value=(harness,harness/'ga.mjs')),patch.object(ga.shutil,'which',return_value='node'),patch.object(ga.studio,'command',return_value=subprocess.CompletedProcess([],0,'v22.18.0')),patch.object(ga.subprocess,'run',side_effect=subprocess.TimeoutExpired('node',900)):
                result=ga.run('Demo',harness,out,trusted=True)
                self.assertEqual(result['status'],'EXECUTION_REVIEW_REQUIRED')
                self.assertEqual(result['reason'],'TimeoutExpired')
                self.assertTrue((out/'summary.json').is_file())
