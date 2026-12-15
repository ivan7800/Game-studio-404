import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import production_recovery as recovery
import production_readiness as pr
import studio

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name);self.root=self.home/"projects"/"Demo";self.root.mkdir(parents=True)
        url="https://github.com/example/Demo"
        studio.write_json(self.home/"catalog.json",{"Demo":url})
        studio.git(["init","-b","main"],self.root);studio.git(["remote","add","origin",url],self.root)
        (self.root/"assets").mkdir()
        (self.root/"assets"/"sprite.png").write_bytes(b"synthetic fixture")
        (self.root/"index.html").write_bytes(b"<p>fixture</p>")
        (self.root/".gitignore").write_text("private.save\n",encoding="utf-8")
        (self.root/"empty.txt").write_bytes(b"")
        (self.root/"private.save").write_bytes(b"ignored user data fixture")
        self.commit()
        self.bundle=self.home/"snapshot";self.dest=self.home/"restored"
    def commit(self):
        studio.git(["add","-A"],self.root)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","fixture"],self.root)
    def capture(self):
        return recovery.capture("Demo",self.bundle,home=self.home,trusted=True,private_copy=True)
    def restore(self,ref):
        return recovery.restore(self.bundle,ref,self.dest,home=self.home,private_copy=True)
    def test_roundtrip_real_files_and_empty_file(self):
        c=self.capture()
        self.assertEqual(c["file_count"],4)
        self.assertEqual(c["status"],"SNAPSHOT_CREATED")
        self.assertEqual(recovery.verify(self.bundle,c["manifest_sha256"])["status"],"SNAPSHOT_INTEGRITY_MATCH")
        r=self.restore(c["manifest_sha256"])
        self.assertEqual(r["status"],"RESTORED_BYTES_MATCH")
        for path in ("assets/sprite.png","index.html",".gitignore","empty.txt"):
            self.assertEqual((self.root/path).read_bytes(),(self.dest/path).read_bytes())
        self.assertFalse((self.dest/".git").exists())
        self.assertFalse((self.dest/"private.save").exists())
        self.assertEqual(studio.git(["status","--porcelain"],self.root),"")
        self.assertFalse(r["publish_authorized"])
    def test_integrated_review_rechecks_restoration(self):
        c=self.capture();self.restore(c["manifest_sha256"])
        r=pr.review_recovery("Demo",self.bundle,c["manifest_sha256"],self.dest,home=self.home)
        self.assertEqual(r["status"],"PENDING_EVALUATION")
        self.assertEqual(r["recovery_review"]["status"],"RESTORED_BYTES_MATCH")
        self.assertTrue(all(x["status"]=="PENDIENTE" for x in r["protocols"]))
        self.assertIn("Recuperación y diagnóstico local",pr.render(r,"html"))
        (self.dest/"index.html").write_text("changed")
        with self.assertRaises(ValueError):pr.review_recovery("Demo",self.bundle,c["manifest_sha256"],self.dest,home=self.home)
    def test_tampered_copy_never_creates_restore(self):
        c=self.capture()
        (self.bundle/"files"/"index.html").write_text("tampered")
        with self.assertRaises(ValueError):self.restore(c["manifest_sha256"])
        self.assertFalse(self.dest.exists())
    def test_wrong_manifest_reference(self):
        self.capture()
        with self.assertRaises(ValueError):self.restore("f"*64)
        self.assertFalse(self.dest.exists())
    def test_extra_file_or_empty_directory(self):
        c=self.capture()
        extra=self.bundle/"files"/"extra"
        extra.mkdir()
        with self.assertRaises(ValueError):recovery.verify(self.bundle,c["manifest_sha256"])
        extra.rmdir()
        extra.write_text("extra")
        with self.assertRaises(ValueError):recovery.verify(self.bundle,c["manifest_sha256"])
    def test_no_overwrite(self):
        c=self.capture()
        with self.assertRaises(ValueError):self.capture()
        self.dest.mkdir()
        (self.dest/"keep.txt").write_text("keep")
        with self.assertRaises(ValueError):self.restore(c["manifest_sha256"])
        self.assertEqual((self.dest/"keep.txt").read_text(),"keep")
    def test_destination_inside_managed_projects(self):
        with self.assertRaises(ValueError):recovery.capture("Demo",self.root/"copy",home=self.home,trusted=True,private_copy=True)
        c=self.capture()
        with self.assertRaises(ValueError):recovery.restore(self.bundle,c["manifest_sha256"],self.root/"copy",home=self.home,private_copy=True)
    def test_dirty_and_no_consent(self):
        with self.assertRaises(ValueError):recovery.capture("Demo",self.bundle,home=self.home,trusted=True)
        (self.root/"index.html").write_text("dirty")
        with self.assertRaises(ValueError):self.capture()
        self.assertFalse(self.bundle.exists())
    def test_portable_names_and_collisions(self):
        for names in (["../x"],["A.txt","a.txt"],["A/x","a/y"],["x","x/y"],[".git/config"],["CON.txt"],["bad:stream"],["a."],["LPT¹"]):
            with self.subTest(names=names),self.assertRaises(ValueError):recovery.paths_ok(names)
    def test_bounded_snapshot_preserves_original(self):
        with patch.object(recovery,"MAX_FILE",1),self.assertRaises(ValueError):self.capture()
        self.assertFalse((self.bundle/recovery.MANIFEST).exists())
        self.assertEqual((self.root/"assets"/"sprite.png").read_bytes(),b"synthetic fixture")
    def test_review_other_commit(self):
        c=self.capture();self.restore(c["manifest_sha256"])
        (self.root/"index.html").write_text("new version");self.commit()
        with self.assertRaises(ValueError):pr.review_recovery("Demo",self.bundle,c["manifest_sha256"],self.dest,home=self.home)
    def test_manifest_path_traversal_even_with_matching_hash(self):
        c=self.capture()
        p=self.bundle/recovery.MANIFEST
        m=json.loads(p.read_bytes());m["files"][0]["path"]="../escape"
        raw=json.dumps(m).encode();p.write_bytes(raw)
        with self.assertRaises(ValueError):self.restore(hashlib.sha256(raw).hexdigest())
        self.assertFalse(self.dest.exists())
