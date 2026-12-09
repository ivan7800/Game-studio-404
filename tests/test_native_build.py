import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch,Mock
import native_build as m
from native_engine import Engine

def elf():
    h=bytearray(64);h[:6]=b'\x7fELF\x02\x01'
    struct.pack_into('<HH',h,16,3,62)
    return bytes(h)

def pe():
    h=bytearray(90);h[:2]=b'MZ';struct.pack_into('<I',h,60,64)
    h[64:68]=b'PE\0\0';struct.pack_into('<H',h,68,0x8664)
    struct.pack_into('<H',h,86,2);h[88:90]=b'\x0b\x02'
    return bytes(h)

class NativeBuildTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name).resolve();self.engine=Mock(root=self.root/'engine')
        self.engine.root.mkdir();self.reports=self.root/'reports';self.reports.mkdir()
        self.engine.editor=self.engine.root/'editor';self.engine.bridge=self.engine.root/'bridge'
        for p in (self.engine.editor,self.engine.bridge):
            p.write_bytes(pe() if os.name=='nt' else elf());p.chmod(0o755)
        self.cfg=m.settings('Demo','1.0',1280,720)
    def test_settings(self):
        for field,value in [('width',True),('height',359),('title','\n'),('version','../bad'),('fullscreen',1)]:
            with self.subTest(field=field),self.assertRaises(ValueError):m.settings(**{**self.cfg,field:value})
    def test_trust(self):
        with patch.object(m,'run_stage') as run:
            with self.assertRaises(ValueError):m.build(self.engine,self.reports)
            run.assert_not_called();self.assertEqual(list(self.reports.iterdir()),[])
    def test_lock_missing(self):
        with patch.object(m,'cargo_path',return_value='cargo'),patch.object(m,'target',return_value=('Linux','x86_64')),patch.object(m,'run_stage') as run:
            r=m.build(self.engine,self.reports,trusted=True)
            self.assertEqual(r['status'],'BLOCKED');run.assert_not_called()
            self.assertTrue((Path(r['evidence'])/'report.json').is_file())
    def test_lock_existing_protected(self):
        lock=self.engine.root/'Cargo.lock';lock.write_text('reviewed')
        with patch.object(m,'run_stage') as run:
            r=m.generate_lock(self.engine,self.reports,trusted=True)
            self.assertEqual(r['status'],'BLOCKED');run.assert_not_called();self.assertEqual(lock.read_text(),'reviewed')
    def test_build_failure_stops(self):
        (self.engine.root/'Cargo.lock').write_text('lock');(self.engine.root/'Cargo.toml').write_text('manifest')
        with patch.object(m,'cargo_path',return_value='cargo'),patch.object(m,'target',return_value=('Linux','x86_64')),patch.object(m,'run_stage',return_value={'status':'FAILED'}) as run:
            r=m.build(self.engine,self.reports,'debug',trusted=True)
            self.assertEqual(r['status'],'FAILED');self.assertEqual(run.call_count,1)
            self.assertIn('--locked',run.call_args.args[-1]);self.assertNotIn('--release',run.call_args.args[-1])
    def test_build_success_fixed_stages(self):
        (self.engine.root/'Cargo.lock').write_text('lock');(self.engine.root/'Cargo.toml').write_text('manifest')
        self.engine.connect.return_value={'status':'PROTOCOL_OK'}
        with patch.object(m,'cargo_path',return_value='cargo'),patch.object(m,'target',return_value=('Linux','x86_64')),patch.object(m,'run_stage',return_value={'status':'PASS'}) as run,patch.object(m,'Engine',return_value=self.engine),patch.object(m,'binary_info',return_value={'sha256':'a'}):
            r=m.build(self.engine,self.reports,trusted=True)
            self.assertEqual(r['status'],'BUILD_CHECKS_PASSED');self.assertFalse(r['release_ready'])
            self.assertEqual(run.call_count,4)
            self.assertTrue(all('--locked' in c.args[-1] and '--release' in c.args[-1] for c in run.call_args_list))
    def test_binary_header(self):
        for system,raw in [('Windows',pe()),('Linux',elf())]:
            self.engine.editor.write_bytes(raw);self.engine.editor.chmod(0o755)
            with self.subTest(system=system),patch.object(m,'target',return_value=(system,'x86_64')),patch.object(m.os,'access',return_value=True):
                self.assertEqual(m.binary_info(self.engine.editor)['architecture'],'x86_64')
                self.engine.editor.write_bytes(b'bad')
                with self.assertRaises(ValueError):m.binary_info(self.engine.editor)
    def test_destination_protected(self):
        with self.assertRaises(ValueError):m.new_dir(self.engine.root/'game',self.engine)
        with self.assertRaises(ValueError):m.new_dir(self.reports,self.engine)
        self.assertEqual(m.new_dir(self.root/'new',self.engine),self.root/'new')
    def test_pack_exact_arguments_and_receipt(self):
        source=self.root/'project.json';source.write_text('{}')
        dest=self.root/'game';(self.engine.root/'assets').mkdir()
        binary={'sha256':'f','bytes':64,'platform':'Linux','architecture':'x86_64'}
        self.engine._invoke.return_value={'status':'candidate_exported'}
        inv={'executable':binary,'bridge_validation':{'settings':self.cfg},'files':{}}
        with patch.object(m,'binary_info',return_value=binary),patch.object(m,'_bundle_inventory',return_value=inv):
            r=m.pack(self.engine,source,dest,self.reports,self.cfg,'campaign',trusted=True)
            self.assertEqual(r['status'],'PACKAGE_CHECKS_PASSED')
            args=self.engine._invoke.call_args.args
            self.assertEqual(args[:4],('pack',source,self.engine.root/'assets',self.engine.editor))
            self.assertEqual(args[-2:],(dest,'campaign'))
            self.assertEqual(json.loads(args[4].read_text()),self.cfg)
            self.assertFalse(r['native_verified'])
    def test_pack_rejects_mismatched_executable(self):
        src=self.root/'p.json';src.write_text('{}');(self.engine.root/'assets').mkdir()
        self.engine._invoke.return_value={}
        with patch.object(m,'binary_info',return_value={'sha256':'a'}),patch.object(m,'_bundle_inventory',return_value={'executable':{'sha256':'b'}}):
            r=m.pack(self.engine,src,self.root/'game',self.reports,self.cfg,'scene',trusted=True)
            self.assertEqual(r['status'],'BLOCKED')
    def test_inventory_and_tamper(self):
        windows=os.name=='nt'
        exe='game-404.exe' if windows else 'game-404'
        launcher='PLAY.bat' if windows else 'PLAY.sh'
        root=self.root/'game';(root/'assets'/'audio').mkdir(parents=True)
        for name,data in [('game.json',b'{}'),(exe,pe() if windows else elf()),(launcher,m.LAUNCHERS['Windows' if windows else 'Linux']),('README-PLAYER.txt',b'readme'),('assets/audio/signal.wav',b'audio')]:
            p=root/name;p.write_bytes(data);p.chmod(0o755)
        self.engine.validate_game.return_value={'data':{'resources':['audio/signal.wav'],'settings':self.cfg,'scope':'schema_and_referenced_assets_only','playthrough_verified':False}}
        with patch.object(m,'target',return_value=('Windows' if windows else 'Linux','x86_64')):
            r=m._bundle_inventory(self.engine,root,trusted=True)
            receipt=self.root/'receipt.json';receipt.write_text(json.dumps({'schema':1,'kind':'native-export','status':'PACKAGE_CHECKS_PASSED','inventory':r}))
            self.assertEqual(m.verify(self.engine,root,receipt,trusted=True)['status'],'PACKAGE_HASHES_MATCH')
            (root/launcher).write_text('tampered')
            with self.assertRaises(ValueError):m.verify(self.engine,root,receipt,trusted=True)
            (root/'extra.txt').write_text('extra')
            with self.assertRaises(ValueError):m._bundle_inventory(self.engine,root,trusted=True)
    def test_resource_paths_match_rust(self):
        for name in ('models/a_1.glb','textures/stone.png','audio/last-light.wav'):
            self.assertIsNotNone(m.RESOURCE.fullmatch(name))
        for name in ('models/a.b.glb','models/'+('a'*65)+'.glb','textures/../stone.png','audio/custom.wav'):
            self.assertIsNone(m.RESOURCE.fullmatch(name))
    def test_preflight_bad_launcher_never_calls_bridge(self):
        root=self.root/'game';(root/'assets').mkdir(parents=True)
        for name in ('game.json','game-404','README-PLAYER.txt','PLAY.sh'):
            (root/name).write_bytes(b'bad')
        with patch.object(m,'target',return_value=('Linux','x86_64')):
            with self.assertRaisesRegex(ValueError,'Lanzador'):
                m._bundle_inventory(self.engine,root,trusted=True)
        self.engine.validate_game.assert_not_called()
    def test_preflight_extra_file_never_calls_bridge(self):
        root=self.root/'game';(root/'assets').mkdir(parents=True)
        for name in ('game.json','game-404','README-PLAYER.txt'):
            (root/name).write_bytes(b'fixture')
        (root/'PLAY.sh').write_bytes(m.LAUNCHERS['Linux'])
        (root/'unknown.exe').write_bytes(b'fixture')
        with patch.object(m,'target',return_value=('Linux','x86_64')):
            with self.assertRaisesRegex(ValueError,'Archivo inesperado'):
                m._bundle_inventory(self.engine,root,trusted=True)
        self.engine.validate_game.assert_not_called()
    def test_pack_rejects_changed_resource(self):
        src=self.root/'p.json';src.write_text('{}')
        assets=self.engine.root/'assets'/'audio';assets.mkdir(parents=True)
        (assets/'signal.wav').write_bytes(b'original')
        binary={'sha256':'f','bytes':64,'platform':'Linux','architecture':'x86_64'}
        self.engine._invoke.return_value={'status':'candidate_exported'}
        inv={'executable':binary,'bridge_validation':{'settings':self.cfg},
             'files':{'assets/audio/signal.wav':{'bytes':8,'sha256':'wrong'}}}
        with patch.object(m,'binary_info',return_value=binary),patch.object(m,'_bundle_inventory',return_value=inv):
            r=m.pack(self.engine,src,self.root/'game',self.reports,self.cfg,'campaign',trusted=True)
            self.assertEqual(r['status'],'BLOCKED')
            self.assertIn('Recurso copiado diferente',r['reason'])
    def test_profile_paths(self):
        root=self.engine.root;(root/'assets').mkdir();(root/'integration').mkdir()
        from native_engine import COMMANDS,PROTOCOL
        (root/'integration'/'capabilities.json').write_text(json.dumps({'protocol':PROTOCOL,'protocol_version':1,'engine_version':'1','commands':sorted(COMMANDS)}))
        self.assertEqual(Engine(root,profile='debug').editor.parent.name,'debug')
        self.assertEqual(Engine(root).bridge.parent.parent.name,'release')
        with self.assertRaises(ValueError):Engine(root,profile='bad')
