"""OMEGA 2.2 production overview: read-only projection of existing studio contracts.

No second release gate, no engine execution, no remote access, no automatic approval.
Trusted local checkouts and evidence only. Full v2.2 evaluation is not implemented.
"""
import argparse
import datetime as dt
import html
import json
from pathlib import Path
import subprocess
import sys
import ecosystem404
import omega_evidence as evidence
import omega_release_guard as guard
import production_evidence
import production_performance
import production_chaos
import production_security
import production_recovery
import production_compliance
import studio

PROTOCOLS=(
    ("FUNCTIONAL-404","logic, gameplay","qa_scenarios / Godot Framework"),
    ("PERFORMANCE-404","performance","Playtest RAF (not engine FPS)"),
    ("DEVICE-404","compatibility","BUILD-404 / INPUT-404"),
    ("CHAOS-404","stability, regression","REGRESSION-404 / save slots"),
    ("SECURITY-404","security","Quality Gate / dependency audit"),
    ("LICENSE-404","licenses","Asset Studio / resource review"),
    ("MONETIZATION-404","","Applicability must be established"),
    ("COMPLIANCE-404","release_review","Manual platform and legal review"),
    ("TELEMETRY-404","","Local diagnostic reports"),
    ("RECOVERY-404","stability","Git / save slots / AutoUpdate"),
    ("PLAYABILITY-404","gameplay, visual","GAME USE / human playtest"),
    ("PRODUCTION-GATE-404","all ten OMEGA 2.1 checks","Existing RELEASE-GUARD / Publisher"),
)
def require(ok,message):
    if not ok:raise ValueError(message)

def inspect(project,*,home=studio.HOME):
    home=Path(home)
    studio.valid_name(project)
    catalog=studio.catalog(home)
    require(project in catalog,"Proyecto no registrado en el catálogo")
    row=ecosystem404.local_inventory(project,catalog[project],home)
    clean=row["local"]=="CLEAN" and row["dirty"] is False and row["origin_matches"] is True
    protocols=[{"id":key,"status":"PENDIENTE","legacy_scope":scope,"adapter":adapter,
                "note":"No se ha evaluado el alcance completo de v2.2."}
               for key,scope,adapter in PROTOCOLS]
    return {"schema":1,"format":"404-production-overview-v1",
            "created_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
            "project":project,"local":row["local"],"commit":row["commit"],
            "build_sha256":None,"version":None,"engine_markers":row["engines"],
            "remote_status":"NOT_CHECKED","legacy_review":None,"evidence_review":None,"performance_review":None,"chaos_review":None,"source_review":None,"recovery_review":None,"compliance_review":None,
            "status":"PENDING_EVALUATION" if clean else "BLOCKED",
            "protocols":protocols,
            "blockers":[] if clean else ["Se requiere checkout local limpio con origen coincidente."],
            "next_action":"Selecciona evidencia del candidato exacto; para web usa review-web." if clean else "Revisa o clona manualmente el proyecto registrado.",
            "publish_authorized":False,"gold_certified":False,
            "limitations":["Marcadores de motor en raíz; no prueban ejecución ni compatibilidad.",
                           "No se ejecutan pruebas, motores, npm, ni conexiones remotas.",
                           "No se afirma que las evidencias declaradas acrediten autenticidad o revisión humana.",
                           "La evaluación completa OMEGA v2.2 y la integración GUI están pendientes."]}

def review_web(project,folder,version,bundle,manifest_sha,quality_id,playtest_id,*,home=studio.HOME):
    home=Path(home)
    result=inspect(project,home=home)
    require(result["local"]=="CLEAN" and result["status"]=="PENDING_EVALUATION",
            "Checkout local no apto para revisión")
    # Use the existing mandatory web preflight, not a second implementation.
    checked=guard.preflight(project,folder,version,bundle,manifest_sha,quality_id,playtest_id,home=home)
    require(checked["project"]==project and checked["commit"]==result["commit"]
            and checked["version"]==version and checked["manifest_sha256"]==manifest_sha,
            "La revisión no coincide con el candidato seleccionado")
    require(checked["status"] in ("BLOCKED","READY_FOR_HUMAN_REVIEW")
            and checked["publish_authorized"] is False and checked["gold_certified"] is False,
            "Respuesta de preflight incompatible")
    after=inspect(project,home=home)
    require(after["local"]=="CLEAN" and after["commit"]==result["commit"],
            "El checkout cambió durante la revisión")
    result.update(build_sha256=checked["build_sha256"],version=version,
                  legacy_review={k:checked[k] for k in ("status","qa_status","regression_status","manifest_sha256","publisher_evidence")},
                  status="BLOCKED" if checked["status"]=="BLOCKED" else "PENDING_EVALUATION",
                  blockers=list(checked["blockers"]),
                  next_action="Resuelve los bloqueos del preflight existente." if checked["status"]=="BLOCKED"
                    else "Preflight v2.1 listo para revisión humana. Completa controles v2.2 y aceptación independiente.")
    for p in result["protocols"]:
        if p["id"]=="PRODUCTION-GATE-404" and checked["status"]=="BLOCKED":
            p["status"]="BLOQUEADO"
            p["note"]="RELEASE-GUARD existente ha detectado bloqueos; no se autoriza publicación."
    result["limitations"].append("Preflight existente comprueba identidad, informes vigentes, integridad y regresión web; no cubre toda v2.2 ni publicación nativa.")
    return result

def review_evidence(project,version,build,bundle,manifest_sha,*,home=studio.HOME):
    home=Path(home)
    guard.version_stage(version)
    result=inspect(project,home=home)
    require(result["local"]=="CLEAN" and result["status"]=="PENDING_EVALUATION","Checkout local no apto para revisión")
    packet=production_evidence.load(bundle,manifest_sha,project,result["commit"],build,version,{p[0] for p in PROTOCOLS})
    after=inspect(project,home=home)
    require(after["local"]=="CLEAN" and after["commit"]==result["commit"],"El checkout cambió durante la revisión")
    result["version"]=version
    # The build reference is supplied by the caller; no artifact was measured here.
    result["evidence_review"]={"build_reference_sha256":build,"build_identity":"SUPPLIED_NOT_MEASURED",
                              **packet}
    for protocol in result["protocols"]:
        rec=packet["records"].get(protocol["id"])
        if rec is None:continue
        protocol["declared_status"]=rec["declared_status"]
        protocol["evidence_integrity"]="REFERENCE_MATCH"
        protocol["note"]="Declaración con integridad comprobada; ejecución, autoría y alcance pendientes de revisión."
        if rec["declared_status"] in {"FALLIDO","BLOQUEADO"}:
            protocol["status"]="BLOQUEADO"
            result["blockers"].append(protocol["id"]+": resultado adverso declarado")
        # No declaration (including NO APLICABLE) can upgrade a protocol to verified.
    for issue in packet["issues"]:
        if issue["state"]=="open" and issue["severity"] in {"critical","high"}:
            result["blockers"].append("Incidencia abierta declarada: "+issue["id"])
    if result["blockers"]:result["status"]="BLOCKED"
    result["next_action"]="Revisa los resultados adversos y las incidencias." if result["blockers"] else "Revisa las evidencias originales y ejecuta los controles aplicables."
    result["limitations"].append("Hash de build suministrado, no medido. Integridad del paquete no acredita ejecución, autoría, revisión independiente ni aprobación de exclusiones.")
    return result

def measure_web(project,profile,*,home=studio.HOME,trusted=False):
    require(trusted is True,"Autoriza explícitamente el juego local")
    result=inspect(project,home=home)
    require(result["local"]=="CLEAN" and result["status"]=="PENDING_EVALUATION","Checkout local no apto para pruebas")
    measured=production_performance.run(project,profile,result["commit"],home=home,trusted=True)
    after=inspect(project,home=home)
    require(after["local"]=="CLEAN" and after["commit"]==result["commit"],"El checkout cambió durante las pruebas")
    require(measured["project"]==project and measured["commit"]==result["commit"],"Medición de otro candidato")
    result["performance_review"]=measured
    result["build_sha256"]=measured["build_identity"]["sha256"]
    result["limitations"].remove("No se ejecutan pruebas, motores, npm, ni conexiones remotas.")
    result["limitations"].extend(measured["limitations"])
    result["limitations"].append("Ejecuta Playtest local con las conexiones externas bloqueadas; no ejecuta motores nativos ni publica.")
    for row in result["protocols"]:
        if row["id"]=="PERFORMANCE-404":
            row["note"]="Objetivos de navegación, RAF y tamaño: "+measured["status"]+". Alcance completo pendiente."
            if measured["status"]=="FAILED":row["status"]="BLOQUEADO"
        elif row["id"]=="DEVICE-404":
            row["note"]="Matriz de objetivos; solo Chromium headless ejecutado. Sin verificación física."
        elif row["id"]=="CHAOS-404":
            row["note"]="Escenario repetido en sesiones nuevas; inyección de fallos pendiente."
    if measured["status"]!="WITHIN_OBJECTIVES":
        result["status"]="BLOCKED"
        result["blockers"].append("Medición web: "+measured["status"])
    result["next_action"]="Revisa los informes originales y completa las pruebas de hardware y resistencia." if not result["blockers"] else "Revisa las mediciones y los informes Playtest antes de repetir."
    return result

def test_chaos(project,profile,*,home=studio.HOME,trusted=False):
    require(trusted is True,"Autoriza explícitamente el juego local")
    result=inspect(project,home=home)
    require(result["local"]=="CLEAN" and result["status"]=="PENDING_EVALUATION","Checkout local no apto para pruebas")
    measured=production_chaos.run(project,profile,result["commit"],home=home,trusted=True)
    after=inspect(project,home=home)
    require(after["local"]=="CLEAN" and after["commit"]==result["commit"],"El checkout cambió durante las pruebas")
    result["chaos_review"]=measured
    result["build_sha256"]=measured["build_identity"]["sha256"]
    result["limitations"].remove("No se ejecutan pruebas, motores, npm, ni conexiones remotas.")
    result["limitations"].extend(measured["limitations"])
    for row in result["protocols"]:
        if row["id"]=="CHAOS-404":
            row["note"]="Resultado acotado: "+measured["status"]+". Alcance completo pendiente."
            if measured["status"]!="CHAOS_PASS":row["status"]="BLOQUEADO"
    if measured["status"]!="CHAOS_PASS":
        result["status"]="BLOCKED"
        result["blockers"].append("Resistencia web: "+measured["status"])
    result["next_action"]="Revisa la evidencia original y completa los escenarios de resistencia pendientes."
    return result

def audit_source(project,*,home=studio.HOME):
    result=inspect(project,home=home)
    require(result["local"]=="CLEAN" and result["status"]=="PENDING_EVALUATION","Checkout local no apto para auditoría")
    review=production_security.audit(project,result["commit"],home=home)
    after=inspect(project,home=home)
    require(after["local"]=="CLEAN" and after["commit"]==result["commit"],"El checkout cambió durante la auditoría")
    result["source_review"]=review
    result["limitations"].extend(review["limitations"])
    for row in result["protocols"]:
        if row["id"]=="SECURITY-404":
            state=review["security"]["status"]
            row["note"]="Escaneo estático: "+state+". Auditoría de vulnerabilidades pendiente."
            if state!="STATIC_SCOPE_CLEAR":
                row["status"]="BLOQUEADO";result["blockers"].append("Seguridad estática: "+state)
        elif row["id"]=="LICENSE-404":
            license=review["licenses"]
            row["note"]="Recursos sin declaración documentada: "+str(license["unresolved"])+". Revisión jurídica y de build pendiente."
            if license["status"]=="REVIEW_REQUIRED":
                row["status"]="BLOQUEADO";result["blockers"].append("Licencias: recursos o entradas pendientes de revisión")
    if result["blockers"]:result["status"]="BLOCKED"
    result["next_action"]="Revisa los hallazgos, documentos de derechos y dependencias; no publiques recursos sin autorización."
    return result

def review_recovery(project,bundle,manifest_sha,restored,*,home=studio.HOME):
    result=inspect(project,home=home)
    require(result["local"]=="CLEAN" and result["status"]=="PENDING_EVALUATION","Checkout local no apto para revisión")
    review=production_recovery.verify_restored(bundle,manifest_sha,restored,home=home)
    require(review["project"]==project and review["commit"]==result["commit"],"Copia de otro candidato")
    after=inspect(project,home=home)
    require(after["local"]=="CLEAN" and after["commit"]==result["commit"],"El checkout cambió durante la revisión")
    result["recovery_review"]=review
    result["limitations"].extend(review["limitations"])
    for row in result["protocols"]:
        if row["id"]=="RECOVERY-404":
            row["note"]="Bytes restaurados coinciden con copia referenciada. Arranque, historial y guardados pendientes."
        elif row["id"]=="TELEMETRY-404":
            row["note"]="Recibo local con duración, bytes y alcance; sin telemetría de usuarios."
    result["next_action"]="Revisa la copia privada y comprueba el arranque en un entorno desechable."
    return result

def plan_compliance(project,profile,*,home=studio.HOME):
    planned=production_compliance.plan(profile)
    # Reuse actual static audit instead of aggregating arbitrary saved PASS reports.
    result=audit_source(project,home=home)
    result["compliance_review"]=planned
    result["limitations"].extend(planned["limitations"])
    if planned["unknown_features"]:
        result["status"]="BLOCKED"
        result["blockers"].append("Alcance de cumplimiento sin resolver: "+", ".join(planned["unknown_features"]))
    for row in result["protocols"]:
        if row["id"]=="COMPLIANCE-404":
            row["note"]="Plan de revisión por plataformas y canales; cumplimiento no evaluado."
            if planned["unknown_features"]:row["status"]="BLOQUEADO"
        elif row["id"]=="MONETIZATION-404":
            row["note"]="Compras, publicidad y distribución declaradas; revisión y exclusiones pendientes."
        elif row["id"]=="TELEMETRY-404":
            row["note"]="Recogida de datos y analítica declaradas; revisar flujos reales y retención."
    result["next_action"]="Resuelve los bloqueos estáticos y revisa requisitos oficiales, datos y derechos antes de aceptar."
    return result

def render(report,fmt):
    if fmt=="json":return json.dumps(report,indent=2,ensure_ascii=True,allow_nan=False)+"\n"
    if fmt not in ("md","html"):raise ValueError("Formato no soportado")
    # Encode the structured data before presenting it; never render report fields as HTML.
    summary=[("Proyecto",report["project"]),("Estado",report["status"]),
             ("Checkout",report["local"]),("Commit",report["commit"] or "Sin comprobar"),
             ("Build SHA-256",report["build_sha256"] or "Sin comprobar"),
             ("Versión",report["version"] or "Sin comprobar"),
             ("Marcadores de motor",", ".join(report["engine_markers"]) or "Ninguno detectado"),
             ("Preflight v2.1",(report["legacy_review"] or {}).get("status","No ejecutado")),
             ("Integridad de evidencias",(report.get("evidence_review") or {}).get("integrity","No comprobada")),
             ("Referencia de build declarada",(report.get("evidence_review") or {}).get("build_reference_sha256","Ninguna")),
             ("Publicación autorizada","No"),("GOLD certificado","No"),
             ("Siguiente paso",report["next_action"])]
    packet=report.get("evidence_review")
    details=json.dumps(packet,indent=2,ensure_ascii=False) if packet else None
    measurements=json.dumps(report["performance_review"],indent=2,ensure_ascii=False) if report.get("performance_review") else None
    chaos_details=json.dumps(report["chaos_review"],indent=2,ensure_ascii=False) if report.get("chaos_review") else None
    source_details=json.dumps(report["source_review"],indent=2,ensure_ascii=False) if report.get("source_review") else None
    recovery_details=json.dumps(report["recovery_review"],indent=2,ensure_ascii=False) if report.get("recovery_review") else None
    compliance_details=json.dumps(report["compliance_review"],indent=2,ensure_ascii=False) if report.get("compliance_review") else None
    if fmt=="html":
        esc=lambda s:html.escape(str(s),quote=True)
        return ("<!doctype html>\n<html lang=\"es\"><head><meta charset=\"utf-8\">"
                "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
                "<title>404 Production Readiness</title>"
                "<style>body{font:16px/1.6 system-ui;max-width:980px;margin:2rem auto;padding:0 1rem}"
                "table{border-collapse:collapse;width:100%}td,th{border:1px solid #888;padding:8px;text-align:left;overflow-wrap:anywhere}"
                "dt{font-weight:bold}dd{margin:0 0 8px;overflow-wrap:anywhere}</style></head><body>"
                "<h1>404 Production Readiness</h1><p>Informe inicial; no autorización de publicación.</p><dl>"
                +"".join("<dt>"+esc(k)+"</dt><dd>"+esc(v)+"</dd>" for k,v in summary)+"</dl>"
                "<h2>Protocolos</h2><table><thead><tr><th>Protocolo</th><th>Estado</th><th>Base reutilizada</th><th>Nota</th></tr></thead><tbody>"
                +"".join("<tr>"+"".join("<td>"+esc(p[k])+"</td>" for k in ("id","status","adapter","note"))+"</tr>" for p in report["protocols"])
                +"</tbody></table><h2>Bloqueos</h2><ul>"
                +"".join("<li>"+esc(v)+"</li>" for v in report["blockers"])+"</ul><h2>Limitaciones</h2><ul>"
                +"".join("<li>"+esc(v)+"</li>" for v in report["limitations"])+"</ul>"+("<h2>Evidencias e incidencias declaradas</h2><pre style=\"white-space:pre-wrap;overflow-wrap:anywhere\">"+esc(details)+"</pre>" if details else "") + ("<h2>Rendimiento y dispositivos</h2><pre style=\"white-space:pre-wrap;overflow-wrap:anywhere\">"+esc(measurements)+"</pre>" if measurements else "")+("<h2>Resistencia web</h2><pre style=\"white-space:pre-wrap;overflow-wrap:anywhere\">"+esc(chaos_details)+"</pre>" if chaos_details else "")+("<h2>Seguridad y licencias</h2><pre style=\"white-space:pre-wrap;overflow-wrap:anywhere\">"+esc(source_details)+"</pre>" if source_details else "")+("<h2>Recuperación y diagnóstico local</h2><pre style=\"white-space:pre-wrap;overflow-wrap:anywhere\">"+esc(recovery_details)+"</pre>" if recovery_details else "")+("<h2>Plan de cumplimiento</h2><pre style=\"white-space:pre-wrap;overflow-wrap:anywhere\">"+esc(compliance_details)+"</pre>" if compliance_details else "")+"</body></html>\n")
    # A JSON indented code block is safe in Markdown and retains exact values.
    lines=["# 404 Production Readiness","","Informe inicial; no autorización de publicación.",""]
    for k,v in summary:lines.extend([k+":","    "+json.dumps(v,ensure_ascii=False),""])
    lines.extend(["## Protocolos",""])
    for p in report["protocols"]:
        lines.extend(["### "+p["id"],"","    "+json.dumps(p,ensure_ascii=False),""])
    for title,key in (("Bloqueos","blockers"),("Limitaciones","limitations")):
        lines.extend(["## "+title,""]+["    "+json.dumps(v,ensure_ascii=False) for v in report[key]]+[""])
    if details:lines.extend(["## Evidencias e incidencias declaradas",""]+["    "+line for line in details.splitlines()]+[""])
    if measurements:lines.extend(["## Rendimiento y dispositivos",""]+["    "+line for line in measurements.splitlines()]+[""])
    if chaos_details:lines.extend(["## Resistencia web",""]+["    "+line for line in chaos_details.splitlines()]+[""])
    if source_details:lines.extend(["## Seguridad y licencias",""]+["    "+line for line in source_details.splitlines()]+[""])
    if recovery_details:lines.extend(["## Recuperación y diagnóstico local",""]+["    "+line for line in recovery_details.splitlines()]+[""])
    if compliance_details:lines.extend(["## Plan de cumplimiento",""]+["    "+line for line in compliance_details.splitlines()]+[""])
    return "\n".join(lines)+"\n"

def export_report(report,output,*,home=studio.HOME):
    dest=Path(output).absolute()
    parent=evidence.directory(dest.parent)
    dest=parent/dest.name
    require(dest.suffix.lower() in (".json",".md",".html"),"Usa .json, .md o .html")
    projects=(Path(home).resolve()/"projects").resolve()
    require(not dest.is_relative_to(projects),"Guarda el informe fuera de los repositorios administrados")
    require(not dest.exists() and not dest.is_symlink(),"El destino ya existe; no se sobrescribe")
    raw=render(report,dest.suffix.lower()[1:]).encode("utf-8")
    require(len(raw)<=2*1024*1024,"Informe demasiado grande")
    with dest.open("xb") as stream:stream.write(raw)
    return dest

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    for action in ("inspect","review-web","review-evidence","measure-web","chaos-web","audit-source","review-recovery","plan-compliance"):
        p=sub.add_parser(action)
        p.add_argument("project");p.add_argument("--output")
        p.add_argument("--trust-checkout",action="store_true",help="Solo repositorios locales y evidencias revisados")
        if action=="review-web":
            for arg in ("folder","version","bundle","manifest_sha","quality_id","playtest_id"):p.add_argument(arg)
        elif action=="review-evidence":
            for arg in ("version","build","bundle","manifest_sha"):p.add_argument(arg)
        elif action=="plan-compliance":
            p.add_argument("profile",type=Path)
        elif action=="review-recovery":
            for arg in ("bundle","manifest_sha","restored"):p.add_argument(arg)
        elif action in ("measure-web","chaos-web"):
            p.add_argument("profile",type=Path);p.add_argument("--trust-game",action="store_true")
    a=parser.parse_args(argv)
    try:
        require(a.trust_checkout,"Confirma que confías en el checkout y la evidencia con --trust-checkout.")
        if a.action=="inspect":result=inspect(a.project)
        elif a.action=="audit-source":result=audit_source(a.project)
        elif a.action=="plan-compliance":
            with a.profile.open("rb") as stream:raw=stream.read(65537)
            require(len(raw)<=65536,"Perfil demasiado grande")
            result=plan_compliance(a.project,json.loads(raw))
        elif a.action=="review-recovery":result=review_recovery(a.project,a.bundle,a.manifest_sha,a.restored)
        elif a.action=="review-web":result=review_web(a.project,a.folder,a.version,a.bundle,a.manifest_sha,a.quality_id,a.playtest_id)
        elif a.action=="review-evidence":result=review_evidence(a.project,a.version,a.build,a.bundle,a.manifest_sha)
        else:
            require(a.trust_game,"Se requiere --trust-game para ejecutar el proyecto")
            with a.profile.open("rb") as stream:raw=stream.read(65537)
            require(len(raw)<=65536,"Perfil demasiado grande")
            action=measure_web if a.action=="measure-web" else test_chaos
            result=action(a.project,json.loads(raw),trusted=True)
        if a.output:export_report(result,a.output)
        print(render(result,"json"),end="")
        # 0 means the report was generated, never that production is accepted.
        return 0
    except (ValueError,OSError,RuntimeError,TypeError,KeyError,RecursionError,subprocess.TimeoutExpired) as exc:
        print(json.dumps({"status":"INVALID","error":str(exc),"publish_authorized":False,"gold_certified":False},ensure_ascii=True))
        return 2

if __name__=="__main__":
    sys.exit(main())
