import functools, http.client, http.server, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch
import build_identity, playtest, studio

class BuildIdentityTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name).resolve();studio.git(['init','-b','main'],self.root)
        (self.root/'index.html').write_text('<canvas></canvas>');studio.git(['add','index.html'],self.root)
    def test_only_tracked_at_root(self):
        (self.root/'private.json').write_text('{}');(self.root/'.env').write_text('fixture');studio.git(['add','.env'],self.root)
        _,paths=build_identity.snapshot(self.root);self.assertEqual(paths,{'index.html'})
    def test_digest_changes(self):
        first,_=build_identity.snapshot(self.root);(self.root/'index.html').write_text('<canvas id="new"></canvas>');second,_=build_identity.snapshot(self.root);self.assertNotEqual(first,second)
    def test_explicit_generated_build(self):
        d=self.root/'dist';d.mkdir();(d/'index.html').write_text('build');(d/'credentials.json').write_text('{}');(d/'secret.pem').write_text('fixture');(d/'game.js').write_text('let x=1');identity,paths=build_identity.snapshot(self.root,'dist');self.assertEqual(paths,{'index.html','game.js'});self.assertEqual(identity['folder'],'dist')
    def test_escape(self):
        for folder in ('..',str(self.root),'.git'):
            with self.subTest(folder=folder),self.assertRaises(ValueError):build_identity.snapshot(self.root,folder)
    def test_size_bound(self):
        with patch.object(build_identity,'MAX_BYTES',2),self.assertRaises(ValueError):build_identity.snapshot(self.root)
    def test_file_bound(self):
        with patch.object(build_identity,'MAX_FILES',0),self.assertRaises(ValueError):build_identity.snapshot(self.root)
    def test_symlink(self):
        d=self.root/'dist';d.mkdir();(d/'index.html').write_text('hello')
        try:(d/'linked.html').symlink_to(self.root/'index.html');(self.root/'alias').symlink_to(d,target_is_directory=True)
        except OSError:self.skipTest('Symlinks not available')
        _,paths=build_identity.snapshot(self.root,'dist');self.assertNotIn('linked.html',paths)
        with self.assertRaises(ValueError):build_identity.snapshot(self.root,'alias')
    def test_real_http_access(self):
        (self.root/'private.json').write_text('{}');(self.root/'.blocked-nonexistent').write_text('fixture');_,allowed=build_identity.snapshot(self.root)
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(playtest.StaticHandler,directory=str(self.root),allowed_files=allowed));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            for path,status in [('/index.html',200),('/private.json',404),('/.git/config',404),('/.blocked-nonexistent',404),('/%2e%2e/private.json',404),('/',200)]:
                with self.subTest(path=path):
                    c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3);c.request('GET',path);r=c.getresponse();self.assertEqual(r.status,status);r.read();c.close()
        finally:server.shutdown();server.server_close();thread.join()
