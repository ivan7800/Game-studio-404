import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import production_chaos as chaos
import production_readiness as pr
import studio

def profile():
    return {"schema":1,"folder":".","entry":"index.html","scenario":{"schema":1,"name":"offline-fixture","steps":[
        {"action":"text","selector":"#state","expected":"online"},
        {"action":"text","selector":"#state","expected":"offline"},
        {"action":"text","selector":"#state","expected":"online"}]},
        "events":[{"before_step":2,"action":"offline"},{"before_step":3,"action":"online"}]}

class Contract(unittest.TestCase):
    def test_validate(self):self.assertEqual(chaos.validate(profile()),profile())
    def test_invalid_schedule(self):
        for events in ([],[{"before_step":1,"action":"reload"}],[{"before_step":2,"action":"offline"}],
                       [{"before_step":2,"action":"offline"},{"before_step":2,"action":"online"}],
                       [{"before_step":2,"action":"script"}]):
            with self.subTest(events=events),self.assertRaises(ValueError):chaos.validate(dict(profile(),events=events))
    def test_requires_assertions(self):
        p=profile();p["scenario"]["steps"][1]={"action":"wait","ms":100}
        with self.assertRaises(ValueError):chaos.validate(p)
    def test_consent(self):
        with patch.object(chaos.playtest,"run") as run,self.assertRaises(ValueError):
            chaos.run("Demo",profile(),"a"*40)
        run.assert_not_called()

class Browser(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.home=Path(t.name);self.root=self.home/"projects"/"Demo";self.root.mkdir(parents=True)
        url="https://github.com/example/Demo"
        studio.write_json(self.home/"catalog.json",{"Demo":url})
        (self.root/"index.html").write_text('<div id="state"></div><button id="save">save</button><div id="saved"></div><script>const state=()=>document.querySelector("#state").textContent=navigator.onLine?"online":"offline";window.addEventListener("online",state);window.addEventListener("offline",state);state();const saved=()=>document.querySelector("#saved").textContent=localStorage.getItem("fixture")||"empty";document.querySelector("#save").onclick=()=>{localStorage.setItem("fixture","stored");saved()};saved()</script>',encoding="utf-8")
        studio.git(["init","-b","main"],self.root);studio.git(["remote","add","origin",url],self.root)
        studio.git(["add","index.html"],self.root)
        studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","fixture"],self.root)
    def run_profile(self,p):
        return pr.test_chaos("Demo",p,home=self.home,trusted=True)
    def test_offline_online_real(self):
        r=self.run_profile(profile());m=r["chaos_review"]
        self.assertEqual(m["status"],"CHAOS_PASS",m)
        self.assertEqual([x["navigator_online"] for x in m["observed"]],[False,True])
        self.assertEqual(r["status"],"PENDING_EVALUATION")
        self.assertFalse(r["publish_authorized"])
        self.assertIn("Resistencia web",pr.render(r,"html"))
    def test_reload_storage_fixture(self):
        p=profile();p["scenario"]["steps"]=[{"action":"text","selector":"#saved","expected":"empty"},
            {"action":"click","selector":"#save"},{"action":"text","selector":"#saved","expected":"stored"},
            {"action":"text","selector":"#saved","expected":"stored"}]
        p["events"]=[{"before_step":4,"action":"reload"}]
        m=self.run_profile(p)["chaos_review"]
        self.assertEqual(m["status"],"CHAOS_PASS",m)
        self.assertEqual(m["observed"][0]["http_status"],200)
    def test_failed_assertion_blocks(self):
        p=profile();p["scenario"]["steps"][1]["expected"]="wrong"
        r=self.run_profile(p)
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(r["chaos_review"]["status"],"CHAOS_FAIL")
        self.assertEqual(len(r["chaos_review"]["observed"]),1)
    def test_dirty_blocks(self):
        (self.root/"index.html").write_text("dirty",encoding="utf-8")
        with patch.object(chaos.playtest,"run") as run,self.assertRaises(ValueError):self.run_profile(profile())
        run.assert_not_called()
