import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import native_engine as native

class NativeEngineTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        (self.root/'assets').mkdir()
        (self.root/'integration').mkdir()
        self.cap={'protocol':native.PROTOCOL,'protocol_version':1,'engine_version':'1.0.0-rc.1',
                  'commands':sorted(native.COMMANDS)}
        self.marker=self.root/'integration'/'capabilities.json'
        self.marker.write_text(json.dumps(self.cap),encoding='utf-8')
        self.engine=native.Engine(self.root)
        self.engine.bridge.parent.mkdir(parents=True)
        self.engine.bridge.touch()
        self.engine.editor.touch()

    def reply(self, argv, **kwargs):
        data=self.cap if argv[1]=='capabilities' else {'scene_count':5,'created':True}
        if argv[1] in ('demo-project','showcase-project'):
            Path(argv[2]).write_text('{}')
        kwargs['stdout'].write(json.dumps({'protocol':native.PROTOCOL,
             'protocol_version':1,'ok':True,'data':data}).encode())
        return subprocess.CompletedProcess(argv,0)

    def test_diagnostics_no_execution(self):
        with patch('native_engine.subprocess.run') as run:
            self.assertFalse(self.engine.diagnostics()['native_verified'])
            run.assert_not_called()

    def test_trust_required(self):
        with patch('native_engine.subprocess.run') as run:
            with self.assertRaises(ValueError): self.engine.connect()
            run.assert_not_called()

    def test_handshake(self):
        with patch('native_engine.subprocess.run',side_effect=self.reply) as run:
            self.assertEqual(self.engine.connect(trusted=True)['status'],'PROTOCOL_OK')
            self.assertEqual(run.call_args.args[0],[str(self.engine.bridge),'capabilities'])
            self.assertFalse(run.call_args.kwargs['shell'])

    def test_create_and_no_overwrite(self):
        p=self.root/'new game.json'
        with patch('native_engine.subprocess.run',side_effect=self.reply) as run:
            self.assertEqual(self.engine.create(p,showcase=True,trusted=True)['status'],'PROJECT_CREATED')
            self.assertEqual(run.call_args.args[0][1:],[ 'showcase-project',str(p)])
            with self.assertRaises(ValueError): self.engine.create(p,trusted=True)
            self.assertEqual(run.call_count,2)

    def test_validate_project_paths(self):
        p=self.root/'my project.json';p.write_text('{}')
        with patch('native_engine.subprocess.run',side_effect=self.reply) as run:
            self.assertEqual(self.engine.validate(p,trusted=True)['status'],'SCHEMA_ASSETS_CHECKED')
            self.assertEqual(run.call_args.args[0][1:],['validate-project',str(p),str(self.root/'assets')])

    def test_nonzero_exit_rejected_even_with_ok(self):
        def bad(argv,**kwargs):
            self.reply(argv,**kwargs)
            return subprocess.CompletedProcess(argv,1)
        with patch('native_engine.subprocess.run',side_effect=bad):
            with self.assertRaises(ValueError):self.engine.connect(trusted=True)

    def test_bad_protocol(self):
        self.cap['protocol_version']=2
        with patch('native_engine.subprocess.run',side_effect=self.reply):
            with self.assertRaises(ValueError):self.engine.connect(trusted=True)

    def test_stale_binary(self):
        self.cap['engine_version']='0.9.5'
        with patch('native_engine.subprocess.run',side_effect=self.reply):
            with self.assertRaises(ValueError):self.engine.connect(trusted=True)

    def test_invalid_json(self):
        with patch('native_engine.subprocess.run',return_value=subprocess.CompletedProcess([],0)):
            with self.assertRaises(ValueError):self.engine.connect(trusted=True)

    def test_linked_manifest_rejected(self):
        target=self.root/'other.json';self.marker.rename(target)
        try:self.marker.symlink_to(target)
        except OSError:self.skipTest('No symlinks')
        with self.assertRaises(ValueError):native.Engine(self.root)

    def test_launch_fixed_command(self):
        with patch('native_engine.subprocess.run',side_effect=self.reply),patch('native_engine.subprocess.Popen') as popen:
            self.engine.launch(trusted=True,showcase=True)
            self.assertEqual(popen.call_args.args[0],[str(self.engine.editor),'--showcase'])
            self.assertFalse(popen.call_args.kwargs['shell'])
