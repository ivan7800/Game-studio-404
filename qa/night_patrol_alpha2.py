"""Isolated QA pilot. Only the exact two checked out commits are accepted."""
import json
from pathlib import Path
import sys
import traceback
STUDIO="52cba8e1769c2b5ba46ddde934d1edd079812444"
PILOT="622f66aeb9ed90595aaabab39f91a44f68af481e"
PROJECT="NIGHT-PATROL-404"
root=Path.cwd()
sys.path.insert(0,str(root/"studio"))
import studio
import production_readiness as pr

home=root/"pilot-home"
repo=home/"projects"/PROJECT
out=root/"pilot-results";out.mkdir(exist_ok=False)
assert studio.git(["rev-parse","HEAD"],root/"studio")==STUDIO
assert studio.git(["rev-parse","HEAD"],repo)==PILOT
assert not studio.git(["status","--porcelain","--untracked-files=all"],repo)
studio.write_json(home/"catalog.json",{PROJECT:"https://github.com/ivan7800/"+PROJECT})
def click(selector):return {"action":"click","selector":selector}
def visible(selector):return {"action":"visible","selector":selector}
def text(selector,expected):return {"action":"text","selector":selector,"expected":expected}
start=click('#card button:text-is("Nueva campaña")')
back=click('#card button:text-is("Volver a la patrulla")')
active=visible('body[data-playing="yes"] #status')
journal=[click("#journal"),text("#card h1","Libreta de patrulla"),back,active]
scenario={"schema":1,"name":"night-patrol-session","steps":[start,active,*journal,click("#lights"),visible('body[data-lights="on"]'),{"action":"capture"}]}
perf={"schema":1,"folder":".","entry":"index.html","repetitions":2,"wait_ms":100,"sample_ms":3000,
      "targets":["chromium-desktop","windows11","linux-mint","steam-deck","iphone-safari","android","gamepad"],
      "objectives":{"max_load_ms":5000,"max_raf_p95_ms":50,"min_raf_intervals":20,"max_build_bytes":2097152},"scenario":scenario}
offline={"schema":1,"folder":".","entry":"index.html","scenario":{"schema":1,"name":"offline-journal","steps":[start,active,*journal]},
         "events":[{"before_step":3,"action":"offline"},{"before_step":5,"action":"online"}]}
reload={"schema":1,"folder":".","entry":"index.html","scenario":{"schema":1,"name":"reload-saved-session","steps":[start,active,click("#pause"),text("#card h1","Turno en pausa"),
        visible('#card button:text-is("Continuar patrulla")'),click('#card button:text-is("Continuar patrulla")'),active]},"events":[{"before_step":5,"action":"reload"}]}
results={}
for name,fn,key in (
    ("performance",lambda:pr.measure_web(PROJECT,perf,home=home,trusted=True),"performance_review"),
    ("offline",lambda:pr.test_chaos(PROJECT,offline,home=home,trusted=True),"chaos_review"),
    ("reload",lambda:pr.test_chaos(PROJECT,reload,home=home,trusted=True),"chaos_review"),
    ("source",lambda:pr.audit_source(PROJECT,home=home),"source_review")):
    try:
        r=fn()
        assert r["commit"]==PILOT and r["publish_authorized"] is False
        pr.export_report(r,out/(name+".json"),home=home)
        pr.export_report(r,out/(name+".html"),home=home)
        results[name]={"status":r["status"],"detail_status":r[key]["status"],"blockers":r["blockers"]}
    except Exception as e:
        results[name]={"status":"ERROR","error":str(e)}
        traceback.print_exc()
    print(name,json.dumps(results[name],ensure_ascii=True),flush=True)
assert studio.git(["rev-parse","HEAD"],repo)==PILOT
assert not studio.git(["status","--porcelain","--untracked-files=all"],repo)
summary={"studio":STUDIO,"pilot":PILOT,"results":results,"gold_certified":False,"publish_authorized":False,
         "scope":"Actual headless runner; provisional performance thresholds, no physical verification or independent acceptance"}
studio.write_json(out/"summary.json",summary)
# This workflow assesses scenario execution, not release readiness.
sys.exit(0 if results["performance"].get("detail_status")=="WITHIN_OBJECTIVES" and
            all(results[x].get("detail_status")=="CHAOS_PASS" for x in ("offline","reload")) and
            results["source"]["status"]!="ERROR" else 1)
