"""Controlled browser recovery runs. No modification of real saves or OS network."""
import hashlib
from pathlib import Path
import build_identity
import chaos_controls
import omega_evidence as evidence
import omega_qa
import playtest
import production_performance as performance
import qa_scenarios
import studio

def require(ok,message):
    if not ok:raise ValueError(message)

def validate(data):
    require(isinstance(data,dict) and set(data)=={"schema","folder","entry","scenario","events"} and type(data["schema"]) is int and data["schema"]==1,"Perfil CHAOS inválido")
    # Reuse the same bounded web path and scenario contract as PERFORMANCE.
    p=performance.validate({"schema":1,"folder":data["folder"],"entry":data["entry"],"scenario":data["scenario"],
        "repetitions":1,"wait_ms":50,"sample_ms":1000,"targets":["chromium-desktop"],
        "objectives":{"max_load_ms":120000,"max_raf_p95_ms":10000,"min_raf_intervals":2,"max_build_bytes":build_identity.MAX_BYTES}})
    return {**data,"scenario":p["scenario"],"events":chaos_controls.validate(p["scenario"],data["events"])}

def run(project,profile,expected_commit,*,home=studio.HOME,trusted=False):
    require(trusted is True,"Autoriza explícitamente el juego local")
    studio.valid_name(project)
    require(omega_qa.hex_digest(expected_commit,40),"Commit esperado inválido")
    p=validate(profile)
    root=evidence.directory(studio.project_path(project,Path(home)))
    def current():
        require(studio.git(["rev-parse","HEAD"],root)==expected_commit and not studio.git(["status","--porcelain","--untracked-files=all"],root),"Checkout modificado o sucio")
        return build_identity.snapshot(root,p["folder"])[0]
    identity=current()
    report,out=playtest.run(project,p["folder"],p["entry"],home=Path(home),trusted=True,wait_ms=100,
                            scenario=p["scenario"],chaos=p["events"])
    ref=performance.report_ref(home,project,out,report)
    require(current()==identity and report.get("project")==project and report.get("commit")==expected_commit
            and report.get("end_commit")==expected_commit and report.get("dirty") is False
            and report.get("end_dirty") is False and report.get("build_identity")==identity
            and report.get("end_build_identity")==identity,"Identidad de ejecución no estable")
    require(report.get("status") in ("CHAOS_PASS","CHAOS_FAIL","CHAOS_INCONCLUSIVE"),"Informe no es de resistencia")
    detail=report.get("chaos",{})
    require(detail.get("events")==p["events"],"Calendario de ejecución incoherente")
    if report["status"]=="CHAOS_PASS":
        require(not report["errors"] and not report["blocked_external"] and report["scenario"]["plan"]==p["scenario"]
                and report["scenario"]["status"]=="PASS" and
                [{k:x[k] for k in ("before_step","action")} for x in detail["observed"] if x["status"]=="PASS"]==p["events"],
                "Resultado de resistencia incoherente")
    return {"schema":1,"project":project,"commit":expected_commit,"build_identity":identity,
            "profile":p,"profile_sha256":hashlib.sha256(evidence.canonical(p)).hexdigest(),
            "status":report["status"],"scope":"CHROMIUM_HEADLESS_DISPOSABLE_CONTEXT",
            "observed":detail["observed"],"scenario_result":report.get("scenario"),"errors":report["errors"],
            "blocked_external":report["blocked_external"],"evidence":ref,
            "publish_authorized":False,"gold_certified":False,
            "limitations":["Desconexión de contexto emulada, no pérdida física de red.",
                           "Recarga de página, no cierre inesperado del proceso ni suspensión del sistema.",
                           "Solo aserciones definidas; no prueba de guardados reales ni recuperación completa.",
                           "Los errores de red/consola no se ocultan, incluso durante la inyección.",
                           "Pendientes: red lenta, recursos ausentes inyectados, corrupción de guardados y concurrencia."]}
