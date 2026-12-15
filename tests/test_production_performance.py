import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import production_performance as p
import production_readiness as pr
import studio

def profile():
    return {"schema":1,"folder":".","entry":"index.html","repetitions":1,
            "wait_ms":50,"sample_ms":1200,"targets":["chromium-desktop","windows11","steam-deck"],
            "objectives":{"max_load_ms":120000,"max_raf_p95_ms":10000,"min_raf_intervals":2,"max_build_bytes":100000},
            "scenario":{"schema":1,"name":"repeated-input-fixture","steps":[
                {"action":"press","key":"w"},{"action":"press","key":"w"},
                {"action":"text","selector":"#state","expected":"2"}]}}

class ProfileTests(unittest.TestCase):
    def test_validate_profile(self):self.assertEqual(p.validate(profile()),profile())
    def test_invalid_profiles(self):
        for updates in ({"repetitions":0},{"repetitions":4},{"sample_ms":0},{"wait_ms":True},
                        {"folder":"../escape"},{"entry":"http://x/index.html"},{"targets":["steam-deck"]},
                        {"targets":["chromium-desktop","chromium-desktop"]},{"targets":["chromium-desktop","other"]}):
            with self.subTest(updates=updates),self.assertRaises(ValueError):p.validate(dict(profile(),**updates))
    def test_objectives_and_nan(self):
        for key,value in (("max_load_ms",True),("max_raf_p95_ms",float("nan")),("max_build_bytes",0),("min_raf_intervals",1)):
            data=profile();data["objectives"][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):p.validate(data)
    def test_missing_samples_not_pass(self):
        data={"load_ms":5,"build_identity":{"bytes":10},"performance":{"frames":1,"p95_ms":None}}
        result=p.evaluate_metrics(data,profile()["objectives"])
        self.assertIn("raf_intervals",result["missing_or_insufficient"])
        self.assertIn("raf_p95_ms",result["missing_or_insufficient"])
    def test_threshold_failures(self):
        data={"load_ms":1,"build_identity":{"bytes":100001},"performance":{"frames":10,"p95_ms":10001}}
        result=p.evaluate_metrics(data,profile()["objectives"])
        self.assertEqual(set(result["exceeded"]),{"build_bytes","raf_p95_ms"})
    def test_never_execute_without_consent(self):
        with patch.object(p.playtest,"run") as run,self.assertRaises(ValueError):
            p.run("Demo",profile(),"a"*40)
        run.assert_not_called()
    def test_cli_requires_game_consent(self):
        with patch.object(pr,"measure_web") as run:
            self.assertEqual(pr.main(["measure-web","Demo","profile.json","--trust-checkout"]),2)
        run.assert_not_called()

class PerformanceBrowserTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.home=Path(temp.name);self.root=self.home/"projects"/"Demo";self.root.mkdir(parents=True)
        url="https://github.com/example/Demo"
        studio.write_json(self.home/"catalog.json",{"Demo":url})
        (self.root/"index.html").write_text('<div id="state">0</div><script>let n=0;document.addEventListener("keydown",e=>{if(e.key==="w")document.querySelector("#state").textContent=String(++n)})</script>',encoding="utf-8")
        studio.git(["init","-b","main"],self.root);studio.git(["remote","add","origin",url],self.root)
        studio.git(["add","index.html"],self.root)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","fixture"],self.root)
    def test_real_browser_repeated_scenario(self):
        data=profile();data["repetitions"]=2
        result=pr.measure_web("Demo",data,home=self.home,trusted=True)
        m=result["performance_review"]
        self.assertEqual(m["status"],"WITHIN_OBJECTIVES",m)
        self.assertEqual(result["status"],"PENDING_EVALUATION")
        self.assertEqual(len(m["runs"]),2)
        self.assertNotEqual(m["runs"][0]["run_id"],m["runs"][1]["run_id"])
        self.assertTrue(all(x["measurements"]["raf_intervals"]>=2 for x in m["runs"]))
        self.assertTrue(all((self.home/"playtests"/"Demo"/x["run_id"]/"report.json").is_file() for x in m["runs"]))
        self.assertEqual([x["status"] for x in m["device_matrix"]],["WITHIN_OBJECTIVES","PENDIENTE","PENDIENTE"])
        self.assertTrue(all(x["physical_verified"] is False for x in m["device_matrix"]))
        self.assertFalse(result["publish_authorized"])
        self.assertIn("Rendimiento y dispositivos",pr.render(result,"html"))
        self.assertIn("WITHIN_OBJECTIVES",pr.render(result,"md"))
    def test_real_browser_objective_exceeded(self):
        data=profile();data["objectives"]["max_build_bytes"]=1
        result=pr.measure_web("Demo",data,home=self.home,trusted=True)
        self.assertEqual(result["status"],"BLOCKED")
        self.assertEqual(result["performance_review"]["status"],"FAILED")
        self.assertIn("build_bytes",result["performance_review"]["runs"][0]["exceeded"])
    def test_real_browser_assertion_failure(self):
        data=profile();data["scenario"]["steps"][-1]["expected"]="3"
        result=pr.measure_web("Demo",data,home=self.home,trusted=True)
        self.assertEqual(result["status"],"BLOCKED")
        self.assertEqual(result["performance_review"]["runs"][0]["status"],"SCENARIO_FAILED")
    def test_dirty_checkout_no_execution(self):
        (self.root/"index.html").write_text("dirty",encoding="utf-8")
        with patch.object(p.playtest,"run") as run,self.assertRaises(ValueError):
            pr.measure_web("Demo",profile(),home=self.home,trusted=True)
        run.assert_not_called()
