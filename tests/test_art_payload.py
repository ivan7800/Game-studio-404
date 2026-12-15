import json
import tempfile
import unittest
from pathlib import Path
from installer.art_payload import PACKAGES, ART, payload

class ArtPayloadTests(unittest.TestCase):
    def fixtures(self,root):
        for folder,name,version,bundle in PACKAGES:
            parent=root/ART/folder
            parent.mkdir(parents=True,exist_ok=True)
            lock=parent/"package-lock.json"
            data=json.loads(lock.read_text()) if lock.exists() else {"packages":{}}
            data["packages"]["node_modules/"+name]={"version":version,"license":"MIT","integrity":"sha512-fixture"}
            lock.write_text(json.dumps(data))
            pkg=parent/"node_modules"/name
            pkg.mkdir(parents=True)
            (pkg/"package.json").write_text(json.dumps({"name":name,"version":("v" if name=="two.js" else "")+version,"license":"MIT"}))
            (pkg/"LICENSE").write_text("MIT fixture")
            path=pkg/bundle;path.parent.mkdir(parents=True,exist_ok=True);path.write_text("// fixture")
            (pkg/"unneeded.js").write_text("// not included")
    def test_exact_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixtures(root)
            items=list(payload(root))
            self.assertEqual(len(items),12)
            self.assertEqual(len({n for n,_ in items}),12)
            self.assertFalse(any("unneeded" in n for n,_ in items))
    def test_missing_license(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixtures(root)
            (root/ART/"node_modules/konva/LICENSE").unlink()
            with self.assertRaises(ValueError):list(payload(root))
    def test_wrong_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixtures(root)
            path=root/ART/"node_modules/konva/package.json"
            path.write_text(json.dumps({"name":"konva","version":"10.12.0","license":"MIT"}))
            with self.assertRaises(ValueError):list(payload(root))

if __name__=="__main__":
    unittest.main()
