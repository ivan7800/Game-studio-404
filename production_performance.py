"""Bounded performance and repeatability measurements on the existing web Playtest.

Only the headless Chromium profile is executed. Other devices remain pending.
No engine FPS, physical-device, memory, CPU or GPU certification.
"""
import hashlib
import json
import math
import platform
from pathlib import Path
import build_identity
import omega_evidence as evidence
import omega_qa
import omega_regression
import playtest
import qa_scenarios
import studio

TARGETS={
    "chromium-desktop":"Chromium headless, 1280x720, desktop context",
    "windows11":"Windows 11 físico",
    "linux-mint":"Linux Mint físico",
    "steam-deck":"Steam Deck físico",
    "iphone-safari":"iPhone / Safari físico",
    "android":"Android físico",
    "chrome":"Chrome de usuario",
    "edge":"Microsoft Edge",
    "firefox":"Firefox",
    "touch":"Pantalla táctil real",
    "gamepad":"Mando físico",
    "pwa":"Instalación y ciclo de vida PWA",
    "godot-wasm":"Godot WebAssembly: escenario semántico específico"
}
CHAOS_PENDING=("offline","slow_network","unexpected_close","suspend_resume",
               "background_tab","corrupt_save","missing_resources","dependency_failure",
               "concurrent_actions")
def require(ok,message):
    if not ok:raise ValueError(message)

def integer(value,lo,hi,label):
    require(type(value) is int and lo<=value<=hi,label+" inválido")
    return value

def number(value,lo,hi,label):
    require(type(value) in (int,float) and lo<=value<=hi and math.isfinite(value),label+" inválido")
    return value

def validate(data):
    keys={"schema","folder","entry","repetitions","wait_ms","sample_ms","targets","objectives","scenario"}
    require(isinstance(data,dict) and set(data)==keys and type(data["schema"]) is int and data["schema"]==1,"Perfil inválido")
    for field in ("folder","entry"):
        value=data[field]
        require(isinstance(value,str) and 0<len(value)<=240 and "\\" not in value and ":" not in value
                and not value.startswith("/") and not any(x in ("","..") for x in value.split("/"))
                and not any(ord(c)<32 for c in value),"Ruta relativa inválida: "+field)
    require(data["entry"].lower().endswith(".html") and all(x!="." for x in data["entry"].split("/")),"Entrada HTML inválida")
    require(data["folder"]=="." or all(x!="." for x in data["folder"].split("/")),"Carpeta inválida")
    integer(data["repetitions"],1,3,"Repeticiones")
    integer(data["wait_ms"],0,10000,"Espera")
    integer(data["sample_ms"],1000,5000,"Muestra")
    targets=data["targets"]
    require(isinstance(targets,list) and 1<=len(targets)<=len(TARGETS)
            and all(isinstance(t,str) and t in TARGETS for t in targets)
            and len(set(targets))==len(targets) and "chromium-desktop" in targets,"Matriz de dispositivos inválida")
    obj=data["objectives"]
    require(isinstance(obj,dict) and set(obj)=={"max_load_ms","max_raf_p95_ms","min_raf_intervals","max_build_bytes"},"Objetivos inválidos")
    integer(obj["max_load_ms"],1,120000,"Carga máxima")
    number(obj["max_raf_p95_ms"],0.1,10000,"P95 máximo")
    integer(obj["min_raf_intervals"],2,10000,"Intervalos mínimos")
    integer(obj["max_build_bytes"],1,build_identity.MAX_BYTES,"Tamaño máximo")
    return {**data,"scenario":qa_scenarios.validate(data["scenario"])}

def evaluate_metrics(report,objectives):
    """Evaluate only recorded navigation, eligible bytes and RAF intervals."""
    measurements={}
    failures=[]
    incomplete=[]
    load=report.get("load_ms")
    if type(load) is int and 0<=load<=120000:
        measurements["load_ms"]=load
        if load>objectives["max_load_ms"]:failures.append("load_ms")
    else:incomplete.append("load_ms")
    size=report.get("build_identity",{}).get("bytes")
    if type(size) is int and 0<=size<=build_identity.MAX_BYTES:
        measurements["build_bytes"]=size
        if size>objectives["max_build_bytes"]:failures.append("build_bytes")
    else:incomplete.append("build_bytes")
    perf=report.get("performance")
    if not isinstance(perf,dict):perf={}
    count=perf.get("frames")
    p95=perf.get("p95_ms")
    if type(count) is int and 0<=count<=100000:
        measurements["raf_intervals"]=count
        if count<objectives["min_raf_intervals"]:incomplete.append("raf_intervals")
    else:incomplete.append("raf_intervals")
    if type(p95) in (int,float) and 0<p95<=120000 and math.isfinite(p95):
        measurements["raf_p95_ms"]=p95
        if p95>objectives["max_raf_p95_ms"]:failures.append("raf_p95_ms")
    else:incomplete.append("raf_p95_ms")
    return {"measurements":measurements,"exceeded":failures,"missing_or_insufficient":incomplete}

def report_ref(home,project,out,report):
    parent=evidence.directory(Path(home)/"playtests"/project)
    path=evidence.directory(out)
    require(path.parent==parent and omega_qa.hex_digest(path.name,32),"Ruta de Playtest inesperada")
    raw=evidence.file_bytes(path,"report.json",2*1024*1024)
    require(json.loads(raw)==report,"Informe de Playtest modificado")
    result={"run_id":path.name,"report_sha256":hashlib.sha256(raw).hexdigest()}
    image=path/"desktop.png"
    if image.exists():
        shot=evidence.file_bytes(path,"desktop.png",omega_qa.MAX_BYTES)
        result["screenshot_sha256"]=hashlib.sha256(shot).hexdigest()
    return result

def run(project,profile,expected_commit,*,home=studio.HOME,trusted=False):
    require(trusted is True,"Autoriza explícitamente el juego local")
    studio.valid_name(project)
    require(omega_qa.hex_digest(expected_commit,40),"Commit esperado inválido")
    p=validate(profile)
    root=evidence.directory(studio.project_path(project,Path(home)))
    def current():
        require(studio.git(["rev-parse","HEAD"],root)==expected_commit
                and not studio.git(["status","--porcelain","--untracked-files=all"],root),"Checkout modificado o sucio")
        return build_identity.snapshot(root,p["folder"])[0]
    identity=current()
    rows=[]
    for i in range(p["repetitions"]):
        if current()!=identity:raise ValueError("Build modificado entre ejecuciones")
        report,out=playtest.run(project,p["folder"],p["entry"],home=Path(home),trusted=True,
                               wait_ms=p["wait_ms"],performance_ms=p["sample_ms"],scenario=p["scenario"])
        ref=report_ref(home,project,out,report)
        metrics=evaluate_metrics(report,p["objectives"])
        stable=(report.get("project")==project and report.get("commit")==expected_commit
                and report.get("end_commit")==expected_commit and report.get("dirty") is False
                and report.get("end_dirty") is False and report.get("build_identity")==identity
                and report.get("end_build_identity")==identity and current()==identity)
        status="INCONCLUSIVE"
        if stable and report.get("status") in ("PASS_SCENARIO","FAIL"):
            plan,steps,clean,_=omega_regression.inspect(report)
            require(plan==p["scenario"] and clean,"Escenario o identidad incoherente")
            if report["blocked_external"]:status="INCONCLUSIVE"
            elif report["status"]=="FAIL":status="SCENARIO_FAILED"
            elif metrics["exceeded"]:status="OBJECTIVE_EXCEEDED"
            elif not metrics["missing_or_insufficient"]:status="WITHIN_OBJECTIVES"
        rows.append({"iteration":i+1,**ref,"status":status,"playtest_status":report.get("status"),**metrics})
        if not stable:break
    statuses={r["status"] for r in rows}
    if "SCENARIO_FAILED" in statuses or "OBJECTIVE_EXCEEDED" in statuses:
        overall="FAILED"
    elif len(rows)!=p["repetitions"] or statuses!={"WITHIN_OBJECTIVES"}:
        overall="INCONCLUSIVE"
    else:overall="WITHIN_OBJECTIVES"
    matrix=[{"id":key,"target":TARGETS[key],
             "status":overall if key=="chromium-desktop" else "PENDIENTE",
             "scope":"HEADLESS_BROWSER_ONLY" if key=="chromium-desktop" else "NOT_EXECUTED",
             "physical_verified":False}
            for key in p["targets"]]
    return {"schema":1,"project":project,"commit":expected_commit,"build_identity":identity,
            "profile":p,"profile_sha256":hashlib.sha256(evidence.canonical(p)).hexdigest(),
            "environment":{"os":platform.system(),"release":platform.release(),"machine":platform.machine(),
                           "browser":"Playwright Chromium headless","viewport":[1280,720],"physical_status":"UNKNOWN"},
            "status":overall,"runs":rows,"device_matrix":matrix,
            "chaos":{"repeated_scenario":{"status":overall,"executions":len(rows),"required":p["repetitions"],
                                         "scope":"Fresh browser contexts; no fault injection"},
                     "pending":[{"id":x,"status":"PENDIENTE"} for x in CHAOS_PENDING]},
            "publish_authorized":False,"gold_certified":False,
            "limitations":["load_ms mide navegación del documento, no arranque completo del juego.",
                           "RAF p95 mide intervalos del navegador después del escenario, no FPS del motor.",
                           "Tamaño limitado al inventario web elegible, no memoria, CPU o GPU.",
                           "Muestras breves en Chromium; no pruebas físicas ni resistencia prolongada.",
                           "Los umbrales son configurados por proyecto, no una certificación universal."]}
