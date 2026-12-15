"""Actual integration pilot, disposable game and deterministic provider fixture.
Not an AI execution, independent review, real game acceptance or publication.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

STUDIO="657ed587b7a566108e9921a4325a72544fc635ed"
SWARM="0635a37daa75a6c667abd0f5fbcce830d98027d4"
root=Path.cwd().resolve()
sys.path.insert(0,str(root/"studio"))
import agents
import studio
import team404 as team
import team404_handoff as handoff
import team404_candidate as candidate
import team404_memory as memory
import team404_providers as providers
import playtest
import omega_evidence as evidence
import omega_regression as regression
import omega_qa

assert studio.git(["rev-parse","HEAD"],root/"studio")==STUDIO
assert studio.git(["rev-parse","HEAD"],root/"swarm")==SWARM
out=root/"pilot-results";out.mkdir()
home=root/"pilot-home";home.mkdir()
project="TeamPilot404"
repo=studio.project_path(project,home);repo.mkdir(parents=True)
studio.write_json(home/"catalog.json",{project:"https://github.com/example/TeamPilot404"})
studio.git(["init","-b","main"],repo)
studio.git(["remote","add","origin","https://github.com/example/TeamPilot404"],repo)
(repo/"index.html").write_bytes(b'<!doctype html><meta charset="utf-8"><title>Fixture</title><link rel="icon" href="data:,"><h1 id="heading">Pilot before</h1><button id="collect">Collect</button><p id="state">0</p><script src="game.js"></script>')
(repo/"game.js").write_bytes(b'let score=0; document.querySelector("#collect").addEventListener("click",()=>{document.querySelector("#state").textContent=String(++score);});\n')
def commit(path):
    studio.git(["add","-A"],path)
    studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","fixture"],path)
    return studio.git(["rev-parse","HEAD"],path)
base=commit(repo)
start=time.monotonic()
scenario={"schema":1,"name":"collect-fixture","steps":[{"action":"visible","selector":"#collect"},
    {"action":"text","selector":"#state","expected":"0"},{"action":"click","selector":"#collect"},
    {"action":"text","selector":"#state","expected":"1"},{"action":"capture"}]}
old,old_path=playtest.run(project,trusted=True,home=home,scenario=scenario,wait_ms=100)
assert old["status"]=="PASS_SCENARIO",old
team.init(project,home=home,confirmed=True)
note={"done":"Deterministic pilot declaration","resources":["index.html","game.js"],
      "pending":"Independent and physical acceptance not performed","check_first":"Check exact commit and build"}
source=None
for role in ("director","architect","developer"):
    d=handoff.prepare(project,role,"Change the heading only; preserve collect behavior",
         source=source,note=note if source else None,home=home,confirmed=True)
    t=handoff.stage(project,d["handoff_sha256"],home=home,confirmed=True)
    assert t["task_state"]=="pending"
    assert handoff.stage(project,d["handoff_sha256"],home=home,confirmed=True)["task_id"]==t["task_id"]
    agents.transition(project,t["task_id"],"approved","Fixture approval only",home)
    if role!="developer":
        for state in ("in_progress","review","completed"):
            agents.transition(project,t["task_id"],state,"Manual fixture declaration; not AI",home)
        memory.task_snapshot(project,d["handoff_sha256"],"Manual fixture declaration; not AI",home=home,confirmed=True)
    source={"handoff_sha256":d["handoff_sha256"],"task_id":t["task_id"]}
# Exercise the actual subprocess and isolated clone via a deliberately non-AI executable.
# It is not OpenAI Codex and must never be reported as a provider execution.
binpath=root/"fixture-bin";binpath.mkdir()
fake=binpath/"codex"
fake.write_text("""#!/usr/bin/env python3
import pathlib,sys
assert sys.argv[1:]==['--ask-for-approval','never','exec','--sandbox','workspace-write','--json','-']
assert 'HANDOFF-404 SHA256' in sys.stdin.read()
p=pathlib.Path('index.html')
data=p.read_bytes()
assert b'Pilot before' in data
p.write_bytes(data.replace(b'Pilot before',b'Pilot after'))
print('DETERMINISTIC_EXECUTABLE_FIXTURE_NOT_AI')
""",encoding="utf-8")
fake.chmod(0o700)
os.environ["PATH"]=str(binpath)+os.pathsep+os.environ["PATH"]
plan=providers.codex_plan(project,source["handoff_sha256"],home=home)
assert Path(plan["executable"])==fake
result=providers.run_codex(project,source["handoff_sha256"],plan["plan_ref"],home=home,confirmed=True,trust_config=True)
assert result["runner_status"]=="REVIEW_REQUIRED" and result["exit_code"]==0,result
work=home/"agent_runs"/result["run_id"]/"workspace"
assert studio.git(["remote"],work)==""
assert studio.git(["rev-parse","HEAD"],work)==base
assert studio.git(["status","--porcelain"],work)=="M index.html"
assert (repo/"index.html").read_bytes().count(b"Pilot before")==1
assert (work/"index.html").read_bytes()==(repo/"index.html").read_bytes().replace(b"Pilot before",b"Pilot after")
assert (work/"game.js").read_bytes()==(repo/"game.js").read_bytes()
memory.task_snapshot(project,source["handoff_sha256"],"Deterministic executable fixture, not AI",
        run_id=result["run_id"],report_sha=result["report_sha256"],home=home,confirmed=True)
agents.transition(project,source["task_id"],"completed","Fixture inspection, not independent human acceptance",home)
# Explicit integration within disposable fixture only.
(repo/"index.html").write_bytes((work/"index.html").read_bytes())
new_commit=commit(repo)
row=candidate.prepare(project,source["handoff_sha256"],source["task_id"],note,home=home,confirmed=True)
new,new_path=playtest.run(project,trusted=True,home=home,scenario=scenario,wait_ms=100)
assert new["status"]=="PASS_SCENARIO",new
assert new["build_identity"]==row["build_identity"]
comparison=regression.compare(old,new)
assert comparison["status"]=="NO_REGRESSION_OBSERVED",comparison
request=providers.swarm_request(project,row["candidate_ref"],"Static review of disposable fixture JavaScript",home=home,confirmed=True)
# Run exact pinned SWARM code-audit and ecosystem-bridge JS on tracked fixture bytes.
response=out/"swarm-response.json"
subprocess.run(["node",str(root/"harness"/"qa"/"team404_swarm.mjs"),
                str(root/"swarm"),request["request_path"],str(repo),str(response)],check=True,timeout=60)
received=providers.swarm_receive(project,request["request_ref"],response,team.sha(response.read_bytes()),home=home,confirmed=True)
assert received["coverage"]["read"]==1 and not received["task_created"]
# Actual browser reports and screenshots; declare only exercised checks.
src=out/"acceptance-input";src.mkdir()
for name,path in (("baseline.json",old_path/"report.json"),("candidate.json",new_path/"report.json"),
                  ("baseline.png",old_path/"desktop.png"),("candidate.png",new_path/"desktop.png")):
    shutil.copyfile(path,src/name)
studio.write_json(src/"comparison.json",comparison)
q={"schema":1,"project":project,"commit":new_commit,"build_sha256":new["build_identity"]["sha256"],
   "known_issues":[],"review":{"developer":"fixture-runner","tester":"fixture-browser","acceptor":"not-performed","independent":False},
   "checks":[{"id":key,"status":"VERIFICADO" if key in ("gameplay","regression") else "PENDIENTE",
              **({"evidence":[{"path":name,"sha256":team.sha((src/name).read_bytes())}]}
                 if key in ("gameplay","regression") else {})}
             for key in omega_qa.CHECKS for name in ["candidate.json" if key=="gameplay" else "comparison.json"]]}
studio.write_json(src/"qa.json",q)
bundle=evidence.capture(out/"store",src,project,new_commit,new["build_identity"]["sha256"],"acceptance",
                        sorted(p.name for p in src.iterdir()))
review=memory.qa_review(project,row["candidate_ref"],bundle["path"],bundle["manifest_sha256"],
                       "0.1.0-alpha.1",home=home,confirmed=True)
assert review["payload"]["status"]=="RETURN_TO_QA"
assert review["payload"]["guard_status"]=="BLOCKED"
decision=memory.decision(project,review["event_ref"],"REQUEST_CORRECTION","Remaining acceptance requirements must be verified",
                         home=home,confirmed=True)
lesson=memory.propose_lesson(project,decision["event_ref"],"Keep independent acceptance pending until actually reviewed.",home=home,confirmed=True)
memory.apply_lesson(project,lesson["event_ref"],lesson["payload"]["before_sha256"],home=home,confirmed=True)
history=memory.history(project,home=home)
assert history["counts"]["LESSON_APPLIED"]==1 and history["counts"]["SWARM_REVIEW"]==1
assert len(agents.listing(project,home))==3
assert studio.git(["status","--porcelain"],repo)==""
summary={"status":"PILOT_SCOPED_PASS","studio_commit":STUDIO,"swarm_commit":SWARM,
         "project_scope":"disposable local fixture, not public game","base_commit":base,"candidate_commit":new_commit,
         "candidate_build":new["build_identity"],"baseline_browser":old["status"],"candidate_browser":new["status"],
         "scenario_steps":len(scenario["steps"]),"regression":comparison["status"],"swarm_coverage":received["coverage"],
         "swarm_findings":len(received["findings"]),"codex_adapter":"DETERMINISTIC_EXECUTABLE_FIXTURE_NOT_AI",
         "ai_provider_calls":0,"isolated_workspace_checked":True,"queue_tasks":3,"history_counts":history["counts"],
         "release_guard":review["payload"]["guard_status"],"blockers":review["payload"]["blockers"],
         "lesson_applied":True,"elapsed_seconds":round(time.monotonic()-start,3),
         "human_time_savings":"NOT_MEASURED","independent_acceptance":False,"gold_certified":False,"publish_authorized":False}
studio.write_json(out/"summary.json",summary)
studio.write_json(out/"history.json",history)
print(json.dumps(summary,ensure_ascii=True),flush=True)
