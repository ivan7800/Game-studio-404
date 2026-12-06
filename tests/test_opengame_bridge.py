import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock
import opengame_bridge as og

def manifest(games):
    return json.dumps({'schemaVersion':1,'games':games}).encode()

class OpenGameBridgeTests(unittest.TestCase):
    def test_metadata_only(self):
        r=og.catalogue_bytes(manifest({'last-light':{'sha256':'a'*64,'bytes':123,'url':'https://example.invalid'}}))
        self.assertEqual(r['count'],1)
        self.assertEqual(r['status'],'METADATA_ONLY')
        self.assertNotIn('url',r['entries'][0])
        self.assertEqual(r['entries'][0]['sha256'],'a'*64)

    def test_invalid_manifest(self):
        for games in ({'../x':{'sha256':'a'*64,'bytes':1}},
                      {'x':{'sha256':'wrong','bytes':1}},
                      {'x':{'sha256':'a'*64,'bytes':True}},
                      {'x':{'sha256':'a'*64,'bytes':0}},{}):
            with self.assertRaises(ValueError):og.catalogue_bytes(manifest(games))
        with self.assertRaises(ValueError):og.catalogue_bytes(b'{"schemaVersion":1,"schemaVersion":1,"games":{}}')

    def test_trust_and_workspace_isolation(self):
        with patch.object(og,'connection') as conn:
            with self.assertRaises(ValueError):og.discover('x','y')
            conn.assert_not_called()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();engine=root/'engine';engine.mkdir()
            with patch.object(og,'checkout',return_value=engine):
                with self.assertRaises(ValueError):og.connection(engine,engine,root/'home')

    def test_generated_config_and_discovery(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();engine=root/'engine';engine.mkdir()
            workspace=root/'workspace';workspace.mkdir();(engine/'mcp.ts').write_text('',encoding='utf-8')
            with patch.object(og,'checkout',return_value=engine),patch.object(og.shutil,'which',return_value=str(root/'node')),patch.object(og.studio,'command',return_value=MagicMock(returncode=0,stdout='v22.18.0')):
                c=og.connection(engine,workspace,root/'home')
                self.assertEqual(c['env']['OPENMOTION_AUTO_UPDATE'],'0')
                self.assertEqual(c['env']['MOTION_DATA_DIR'],str(workspace))
                self.assertEqual(c['args'][-1],str(engine/'mcp.ts'))
            with patch.object(og,'connection',return_value=c),patch.object(og.mcp_session,'Session') as session:
                s=session.return_value.__enter__.return_value
                s.tools={'opendesign_discover':{},'opendesign_publish':{}}
                s.call.return_value={'content':[]}
                r=og.discover(engine,workspace,trust=True)
                self.assertEqual(r['status'],'RESPONSE_RECEIVED')
                s.call.assert_called_once_with('opendesign_discover',{'target':'workspace'})
                s.tools={}
                with self.assertRaises(ValueError):og.discover(engine,workspace,trust=True)

    def test_checkout_rejects_moved_revision(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();(root/'.git').mkdir()
            with patch.object(og.studio,'git',side_effect=[og.UPSTREAM+'.git','0'*40]):
                with self.assertRaises(ValueError):og.checkout(root)
