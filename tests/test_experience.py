import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import html
import experience
import studio
from installer.build import payload_paths

class ExperienceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
    def args(self,name="Demo",profile="horror",platforms=None):
        return (self.root,name,profile,"terror","short",platforms if platforms is not None else ["windows","web"])
    def test_plan_is_read_only(self):
        p=experience.plan(*self.args())
        self.assertEqual(p["status"],"PLANNED")
        self.assertEqual(list(self.root.iterdir()),[])
    def test_three_real_templates(self):
        for profile in experience.PROFILES:
            with self.subTest(profile=profile):
                r=experience.create_project(*self.args("Demo "+profile,profile))
                dest=Path(r["project"])
                self.assertEqual(r["status"],"CREATED")
                self.assertEqual(r["verification"],"PENDING")
                self.assertTrue((dest/"framework"/"health.gd").is_file())
                self.assertTrue((dest/"export_presets.cfg").is_file())
                self.assertIn("404 web",(dest/"export_presets.cfg").read_text())
                self.assertTrue((dest/"START-HERE.md").is_file())
                self.assertEqual(json.loads((dest/"experience-plan.json").read_text())["profile"],profile)
                self.assertEqual("res://framework/horror_lab.tscn" in (dest/"project.godot").read_text(),profile=="horror")
                self.assertFalse((dest/".git").exists())
    def test_no_overwrite(self):
        dest=self.root/"Demo";dest.mkdir();(dest/"keep.txt").write_text("keep")
        with self.assertRaises(ValueError):experience.create_project(*self.args())
        self.assertEqual((dest/"keep.txt").read_text(),"keep")
    def test_bad_name(self):
        for name in ("../escape","a/b","CON","name ","","a\\b"):
            with self.subTest(name=name),self.assertRaises(ValueError):experience.plan(*self.args(name))
    def test_invalid_targets(self):
        for targets in ([],["unknown"],["web","web"]):
            with self.subTest(targets=targets),self.assertRaises(ValueError):experience.plan(*self.args(platforms=targets))
    def test_bad_profile(self):
        with self.assertRaises(ValueError):experience.plan(*self.args(profile="unity"))
    def test_failed_configuration_preserves_files(self):
        with patch("godot_build.configure",side_effect=OSError("fixture")),self.assertRaisesRegex(RuntimeError,"preparación incompleta"):
            experience.create_project(*self.args())
        self.assertTrue((self.root/"Demo"/"project.godot").is_file())
    def test_courses_search(self):
        courses=experience.load_courses()
        self.assertEqual(len(courses),8)
        self.assertEqual(len(experience.search_courses(courses,"","Inicio")),3)
        self.assertTrue(experience.search_courses(courses,"exportacion"))
        self.assertEqual(experience.search_courses(courses,"___no_match___"),[])
        self.assertIn("Resultado esperado:",experience.course_text(courses[0]))
    def test_versioned_manual_name_and_traversal(self):
        courses=experience.load_courses()
        self.assertIn("OMEGA-2.1-QA.md",[c["manual"] for c in courses])
        fake=self.root/"docs"
        fake.mkdir()
        for bad in ("../README.md","a/README.md","a\\README.md",".hidden.md","a..b.md"):
            with self.subTest(bad=bad):
                data=[dict(c) for c in courses]
                data[0]["manual"]=bad
                (fake/"academy.json").write_text(json.dumps(data),encoding="utf-8")
                with patch.object(experience,"ROOT",self.root),self.assertRaises(ValueError):
                    experience.load_courses()
    def test_courses_and_web_match(self):
        page=(experience.ROOT/"docs"/"academy.html").read_text(encoding="utf-8")
        for c in experience.load_courses():
            self.assertTrue((experience.ROOT/c["manual"]).is_file(),c["manual"])
            for part in [c["title"],c["summary"],*c["steps"],c["result"],c["command"]]:
                if part:self.assertIn(html.escape(part),page)
    def test_payload(self):
        names={n for n,_ in payload_paths(experience.ROOT)}
        self.assertTrue({"experience.py","experience_ui.py","docs/academy.json","docs/academy.html","docs/academy.js","tests/test_experience.py","EXPERIENCE-404.md"}<=names)
    def test_cli_dispatch(self):
        with patch("experience.main",return_value=0) as main:
            self.assertEqual(studio.main(["experience","academy"]),0)
            main.assert_called_once_with(["academy"])
