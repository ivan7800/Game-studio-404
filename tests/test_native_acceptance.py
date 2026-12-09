import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
import native_acceptance as a

class NativeAcceptanceTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name).resolve();self.engine=Mock(root=self.root/'engine',profile='release')
        self.engine.root.mkdir();self.output=self.root/'out';self.output.mkdir()
    def test_requires_trust(self):
        with patch.object(a.quality,'source_identity') as scan:
            with self.assertRaises(ValueError):a.run(self.engine,self.output)
            scan.assert_not_called()
            self.assertEqual(list(self.output.iterdir()),[])
    def test_missing_lock_blocks(self):
        with patch.object(a.quality,'source_identity',return_value={'lock_sha256':None}):
            r=a.run(self.engine,self.output,trusted=True)
            self.assertEqual(r['status'],'BLOCKED')
            self.engine.connect.assert_not_called()
            self.assertFalse(r['release_ready'])
            self.assertEqual(r['passed'],0)
    def test_bad_bridge_stops(self):
        with patch.object(a.quality,'source_identity',return_value={'lock_sha256':'test'}),patch.object(a.build,'binary_info',return_value={'sha256':'test'}):
            self.engine.connect.side_effect=ValueError('bad bridge')
            r=a.run(self.engine,self.output,trusted=True)
            self.assertEqual(r['status'],'FAILED')
            self.assertEqual(len(r['cases']),1)
            self.assertEqual(r['cases'][0]['status'],'FAIL')
            self.engine.create.assert_not_called()
    def test_validate_rejects_claimed_playthrough(self):
        self.engine.validate.return_value={'data':{'scene_count':1,'project_schema':1,'scope':'schema_and_referenced_assets_only','playthrough_verified':True}}
        with self.assertRaises(ValueError):a._validate(self.engine,self.root/'p.json',1)
    def test_project_exclusive(self):
        a._project(self.output,'test',{'schema':1})
        with self.assertRaises(FileExistsError):a._project(self.output,'test',{})
    def test_complete_plan_with_simulated_bridge(self):
        def create(path,showcase=False,**kw):
            path.write_text('{}')
        def validate(path,**kw):
            if path.stem=='invalid-schema':raise ValueError('Bridge rechazado (exit 1): schema')
            count=5 if path.stem=='showcase' else 3 if path.stem=='demo' else 1
            return {'data':{'scene_count':count,'project_schema':1,'scope':'schema_and_referenced_assets_only','playthrough_verified':False}}
        self.engine.connect.return_value={'status':'PROTOCOL_OK'}
        self.engine.create.side_effect=create;self.engine.validate.side_effect=validate
        calls={}
        def pack(engine,source,dest,parent,cfg,mode,**kw):
            calls[mode]=(cfg,1 if mode=='scene' else 5)
            return {'status':'PACKAGE_CHECKS_PASSED','evidence':str(parent/mode)}
        def verify(engine,dest,receipt,**kw):
            cfg,count=calls[receipt.parent.name]
            return {'status':'PACKAGE_HASHES_MATCH','inventory':{'bridge_validation':{'scene_count':count,'settings':cfg},'files':{}}}
        with patch.object(a.quality,'source_identity',return_value={'lock_sha256':'test'}),patch.object(a.build,'binary_info',return_value={'sha256':'test'}),patch.object(a.build,'pack',side_effect=pack),patch.object(a.build,'verify',side_effect=verify):
            r=a.run(self.engine,self.output,trusted=True)
        self.assertEqual(r['status'],'REAL_BRIDGE_AND_PACKAGE_CHECKS_PASSED')
        self.assertEqual(r['passed'],35);self.assertEqual(r['expected_cases'],35)
        self.assertFalse(r['native_verified']);self.assertFalse(r['release_ready'])
