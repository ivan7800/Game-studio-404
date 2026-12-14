import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import ecosystem404 as e
import studio

class EcosystemTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home=Path(t.name).resolve()
        self.catalog={"Demo":"https://github.com/ivan7800/AFTERLIGHT-404",
                      "Review":"https://github.com/ivan7800/SWARM-404-ENGINE"}
        (self.home/"catalog.json").write_text(json.dumps(self.catalog),encoding="utf-8")

    def test_inventory_absent(self):
        rows=e.inventory(self.home)["projects"]
        self.assertEqual(len(rows),2)
        self.assertTrue(all(x["local"]=="NOT_CLONED" for x in rows))

    def test_service_no_remote_claim(self):
        service=next(x for x in e.inventory(self.home)["services"] if x["role"]=="review")
        self.assertEqual(service["registered_projects"],["Review"])
        self.assertEqual(service["remote_status"],"NOT_CHECKED")

    def test_engine_marker(self):
        root=self.home/"projects"/"Demo"
        root.mkdir(parents=True)
        (root/"project.godot").write_text("fixture")
        row=e.local_inventory("Demo",self.catalog["Demo"],self.home)
        self.assertEqual(row["engines"],["GODOT"])
        self.assertEqual(row["local"],"DIRECTORY_ONLY")

    def test_origin_mismatch(self):
        root=self.home/"projects"/"Demo"
        (root/".git").mkdir(parents=True)
        with patch("studio.git",return_value="https://github.com/other/demo"):
            self.assertEqual(e.local_inventory("Demo",self.catalog["Demo"],self.home)["local"],"ORIGIN_MISMATCH")

    def test_clean_identity(self):
        root=self.home/"projects"/"Demo"
        (root/".git").mkdir(parents=True)
        with patch("studio.git",side_effect=[self.catalog["Demo"],"a"*40,""]):
            row=e.local_inventory("Demo",self.catalog["Demo"],self.home)
        self.assertEqual(row["commit"],"a"*40)
        self.assertEqual(row["local"],"CLEAN")

    def test_dirty_identity(self):
        root=self.home/"projects"/"Demo"
        (root/".git").mkdir(parents=True)
        with patch("studio.git",side_effect=[self.catalog["Demo"],"a"*40," M main.gd"]):
            self.assertEqual(e.local_inventory("Demo",self.catalog["Demo"],self.home)["local"],"DIRTY")

    def test_export_exclusive(self):
        path=self.home/"snapshot.json"
        r=e.export_snapshot(path,self.home)
        self.assertEqual(r["status"],"EXPORTED_FOR_REVIEW")
        self.assertEqual(json.loads(path.read_bytes())["schema"],1)
        with self.assertRaises(ValueError):
            e.export_snapshot(path,self.home)

    def test_request_reuses_bridge(self):
        packet={"repository":"ivan7800/Demo","commit":"a"*40}
        with patch("swarm_bridge.make_request",return_value=packet) as make:
            result=e.request_review("Demo","QA",self.home/"request.json",self.home)
        make.assert_called_once_with("Demo","QA",self.home)
        self.assertEqual(result["status"],"REVIEW_REQUEST_EXPORTED")

    def test_cli_dispatch(self):
        with patch.object(e,"main",return_value=1) as run:
            self.assertEqual(studio.main(["ecosystem","inventory"]),1)
            run.assert_called_once_with(["inventory"])

if __name__=="__main__":
    unittest.main()
