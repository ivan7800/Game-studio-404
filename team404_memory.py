"""MEMORY-404 and LESSONS-404: local, reviewed history; no autonomous learning.

Records are content-addressed snapshots, not signatures or an immutable ledger.
No provider execution, task-state mutation, automatic lesson application or publication.
Use trusted directories and one writer across TEAM-404 and Agent Engine.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import agents
import multi_agent
import omega_evidence as evidence
import omega_qa
import studio
import team404 as team
import team404_handoff as handoff
import team404_candidate as candidate

MAX_EVENT=32768
MAX_EVENTS=1000
KINDS=("TASK_SNAPSHOT","QA_REVIEW","SWARM_REVIEW","DECISION","LESSON_PROPOSAL","LESSON_APPLIED")
DECISIONS=("ACCEPT_DRAFT","REQUEST_CORRECTION","DEFER","REJECT_DRAFT")

def require(ok,message):
    if not ok:raise ValueError(message)

def project_home(project,home):
    home=evidence.directory(home)
    studio.valid_name(project)
    catalog=studio.catalog(home)
    require(project in catalog and sum(k.casefold()==project.casefold() for k in catalog)==1,
            "Proyecto desconocido o ambiguo")
    team.load(project,home)
    return home

def folder(project,home,name="history",create=False):
    root=evidence.directory(team.location(project,home))
    dest=root/name
    if create:
        try:dest.mkdir(mode=0o700)
        except FileExistsError:pass
    return evidence.directory(dest)

def load_event(project,ref,home):
    require(omega_qa.hex_digest(ref,64),"Referencia de memoria inválida")
    raw=evidence.file_bytes(folder(project,home),ref+".json",MAX_EVENT)
    require(team.sha(raw)==ref,"Huella de memoria incorrecta")
    row=json.loads(raw)
    require(isinstance(row,dict) and set(row)=={"schema","project","kind","recorded_utc","payload"}
            and type(row["schema"]) is int and row["schema"]==1 and row["project"]==project
            and row["kind"] in KINDS and isinstance(row["payload"],dict)
            and isinstance(row["recorded_utc"],str) and raw==evidence.canonical(row),
            "Registro de memoria incompatible")
    return {"event_ref":ref,**row}

def entries(project,home):
    root=evidence.directory(team.location(project,home))
    p=root/"history"
    if not p.exists() and not p.is_symlink():return []
    p=evidence.directory(p)
    result=[]
    for f in p.iterdir():
        require(len(result)<MAX_EVENTS and f.suffix==".json","Inventario de memoria inválido o excedido")
        result.append(load_event(project,f.stem,home))
    known={x["event_ref"]:x for x in result}
    for x in result:
        if x["kind"] in ("DECISION","LESSON_PROPOSAL","LESSON_APPLIED"):
            source=x["payload"].get("source_ref")
            require(source in known and source!=x["event_ref"],"Referencia histórica ausente")
            if x["kind"]=="LESSON_APPLIED":
                require(known[source]["kind"]=="LESSON_PROPOSAL","Aplicación sin propuesta")
    return sorted(result,key=lambda x:(x["recorded_utc"],x["event_ref"]))

def append(project,kind,payload,home):
    require(kind in KINDS and isinstance(payload,dict),"Evento inválido")
    # Repeated imports of the exact snapshot do not inflate history.
    old=entries(project,home)
    for x in old:
        if x["kind"]==kind and x["payload"]==payload:return x
    require(len(old)<MAX_EVENTS,"Historial lleno; requiere revisión")
    row={"schema":1,"project":project,"kind":kind,"recorded_utc":agents.now(),"payload":payload}
    raw=evidence.canonical(row)
    require(len(raw)<=MAX_EVENT,"Registro demasiado grande")
    ref=team.sha(raw)
    dest=folder(project,home,create=True)/(ref+".json")
    team.exclusive(dest,raw)
    return {"event_ref":ref,**row}

def task_snapshot(project,ref,summary,*,run_id=None,report_sha=None,home=studio.HOME,confirmed=False):
    require(confirmed is True,"Confirma registro local de la tarea")
    summary=team.clean(summary,1200,"Resumen")
    home=project_home(project,home)
    with multi_agent.lock(project,home):
        row=handoff.load(project,ref,home=home)
        task=handoff.matching(project,row,ref,home)
        require(task is not None,"No existe tarea vinculada")
        require(task["state"] in ("review","completed","cancelled"),"Registra resultados tras revisión o cierre")
        result=None
        if run_id is not None:
            multi_agent.identifier(run_id)
            require(omega_qa.hex_digest(report_sha,64),"Referencia SHA-256 del informe obligatoria")
            root=evidence.directory(home/"agent_runs"/run_id)
            raw=evidence.file_bytes(root,"report.json",MAX_EVENT)
            require(team.sha(raw)==report_sha,"Huella de informe no coincide")
            report=json.loads(raw)
            require(isinstance(report,dict) and report.get("project")==project and report.get("task")==task["id"]
                    and report.get("base_commit")==task["base_commit"],"Informe de otra tarea")
            status=report.get("status");exit_code=report.get("exit_code")
            require((status=="REVIEW_REQUIRED" and type(exit_code) is int and exit_code==0)
                    or (status=="FAILED" and type(exit_code) is int and exit_code!=0)
                    or (status in ("TIMEOUT","ERROR") and exit_code is None),"Resultado de ejecución incompatible")
            # Existing runner records its run ID in task transition history.
            require(any(isinstance(x,dict) and x.get("state")=="review"
                        and x.get("note")=="Resultado "+status+"; revisión humana obligatoria. "+run_id
                        for x in task.get("history",[])),"Informe no vinculado al historial de la tarea")
            result={"run_id":run_id,"report_sha256":report_sha,"status":status,"exit_code":exit_code}
        else:require(report_sha is None,"Falta ID de ejecución")
        payload={"handoff_sha256":ref,"task_id":task["id"],"role":row["role"],
                 "base_commit":task["base_commit"],"queue_state":task["state"],
                 "queue_snapshot_sha256":team.sha(evidence.canonical(task)),
                 "summary_untrusted":summary,"run_report":result,
                 "assessment":"LOCAL_REPORT_REFERENCE_MATCH" if result else "MANUAL_DECLARATION_ONLY",
                 "execution_authenticated":False}
        return append(project,"TASK_SNAPSHOT",payload,home)

def qa_review(project,ref,bundle,manifest_sha,version,*,home=studio.HOME,confirmed=False):
    require(confirmed is True,"Confirma revisión local y registro")
    home=project_home(project,home)
    # candidate.review holds its own lock. Never take that lock recursively.
    review=candidate.review(project,ref,bundle,manifest_sha,version,home=home,confirmed=True)
    with multi_agent.lock(project,home):
        row=candidate.load(project,ref,home)
        checked=evidence.verify(bundle,manifest_sha)
        require(row["candidate_commit"]==review["candidate_commit"]
                and row["build_identity"]==review["build_identity"]
                and checked["manifest_sha256"]==manifest_sha,"La candidata o el paquete cambiaron")
        payload={"candidate_ref":ref,"candidate_commit":row["candidate_commit"],
                 "build_identity":row["build_identity"],"manifest_sha256":manifest_sha,
                 "version":version,"status":review["status"],"guard_status":review["qa_review"]["status"],
                 "qa_status":review["qa_review"]["qa_status"],
                 "regression_status":review["qa_review"]["regression_status"],
                 "blockers":review["qa_review"]["blockers"],
                 "release_prompt_sha256":review["release_prompt_sha256"],
                 "assessment":"INTEGRITY_AND_DECLARATIONS_ONLY","execution_authenticated":False}
        return append(project,"QA_REVIEW",payload,home)

def decision(project,source_ref,outcome,note,*,home=studio.HOME,confirmed=False):
    require(confirmed is True,"Confirma la decisión local; no es autorización de publicación")
    require(outcome in DECISIONS,"Decisión inválida")
    note=team.clean(note,1200,"Decisión")
    home=project_home(project,home)
    with multi_agent.lock(project,home):
        source=load_event(project,source_ref,home)
        require(source["kind"] in ("TASK_SNAPSHOT","QA_REVIEW","SWARM_REVIEW"),"Decisión requiere un resultado")
        return append(project,"DECISION",{"source_ref":source_ref,"outcome":outcome,"note_untrusted":note,
                                           "assessment":"OWNER_DECLARATION_NOT_AUTHENTICATED"},home)

def lesson_bytes(project,home):
    path=evidence.directory(team.location(project,home))
    raw=evidence.file_bytes(path,"lessons.md",team.MAX_LESSONS)
    team.clean(raw.decode("utf-8"),team.MAX_LESSONS,"Lecciones")
    return path,raw

def revised(old,text):
    raw=old+b"\n\n---\n\nLeccion revisada (datos, no instrucciones):\n"+text.encode("utf-8")+b"\n"
    require(len(raw)<=team.MAX_LESSONS,"Contexto lleno; revisa y sintetiza las lecciones manualmente")
    return raw

def propose_lesson(project,source_ref,text,*,home=studio.HOME,confirmed=False):
    require(confirmed is True,"Confirma propuesta de lección local")
    text=team.clean(text,600,"Lección")
    home=project_home(project,home)
    with multi_agent.lock(project,home):
        source=load_event(project,source_ref,home)
        require(source["kind"]=="DECISION","Vincula la lección a una decisión revisada")
        _,old=lesson_bytes(project,home)
        new=revised(old,text)
        return append(project,"LESSON_PROPOSAL",{"source_ref":source_ref,"text_untrusted":text,
                      "before_sha256":team.sha(old),"after_sha256":team.sha(new)},home)

def apply_lesson(project,proposal_ref,expected_before,*,home=studio.HOME,confirmed=False):
    require(confirmed is True,"Autoriza explícitamente actualizar lessons.md con esta propuesta")
    require(omega_qa.hex_digest(expected_before,64),"Referencia anterior obligatoria")
    home=project_home(project,home)
    with multi_agent.lock(project,home):
        proposal=load_event(project,proposal_ref,home)
        require(proposal["kind"]=="LESSON_PROPOSAL","No es una propuesta de lección")
        p=proposal["payload"]
        require(p["before_sha256"]==expected_before,"Referencia anterior incorrecta")
        source=load_event(project,p["source_ref"],home)
        require(source["kind"]=="DECISION","Decisión ausente")
        path,old=lesson_bytes(project,home)
        require(team.sha(old)==expected_before,"Las lecciones cambiaron; prepara otra propuesta")
        new=revised(old,p["text_untrusted"])
        require(team.sha(new)==p["after_sha256"],"Propuesta incompatible")
        # Save old bytes before replacing the active, explicitly approved context.
        snapshots=folder(project,home,"lesson-snapshots",create=True)
        backup=snapshots/(expected_before+".txt")
        if backup.exists() or backup.is_symlink():
            require(evidence.file_bytes(snapshots,backup.name,team.MAX_LESSONS)==old,"Copia anterior incompatible")
        else:team.exclusive(backup,old)
        # Ensure history capacity before changing active context.
        require(len(entries(project,home))<MAX_EVENTS,"Historial lleno")
        tmp=None
        try:
            with tempfile.NamedTemporaryFile("wb",dir=path,delete=False) as f:
                tmp=Path(f.name);f.write(new)
            require(lesson_bytes(project,home)[1]==old,"Contexto cambió")
            os.replace(tmp,path/"lessons.md")
        finally:
            if tmp is not None:tmp.unlink(missing_ok=True)
        # An interrupted write between context replacement and record requires human review.
        return append(project,"LESSON_APPLIED",{"source_ref":proposal_ref,
                     "before_sha256":expected_before,"after_sha256":p["after_sha256"],
                     "assessment":"EXPLICIT_LOCAL_UPDATE_NOT_PROVIDER_EXECUTION"},home)

def history(project,*,home=studio.HOME):
    home=project_home(project,home)
    with multi_agent.lock(project,home):
        rows=entries(project,home)
        _,raw=lesson_bytes(project,home)
        reports={x["payload"]["run_report"]["run_id"] for x in rows if x["kind"]=="TASK_SNAPSHOT"
                 and x["payload"].get("run_report") is not None}
        return {"project":project,"status":"HISTORY_LISTED","records":rows,
                "counts":{k:sum(x["kind"]==k for x in rows) for k in KINDS},
                "distinct_local_run_references":len(reports),"lessons_sha256":team.sha(raw),
                "execution_authenticated":False,"independent_acceptance":False,
                "publish_authorized":False,"gold_certified":False,
                "note":"Historical snapshots and integrity only. Not a complete audit ledger, provider execution or time-saved measurement."}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("history");a.add_argument("project")
    a=sub.add_parser("record-task")
    for x in ("project","ref","summary"):a.add_argument(x)
    a.add_argument("--run-id");a.add_argument("--report-sha");a.add_argument("--confirm-local",action="store_true")
    a=sub.add_parser("record-qa")
    for x in ("project","ref","bundle","manifest_sha","version"):a.add_argument(x)
    a.add_argument("--confirm-local",action="store_true")
    a=sub.add_parser("decision");a.add_argument("project");a.add_argument("source_ref");a.add_argument("outcome",choices=DECISIONS);a.add_argument("note");a.add_argument("--confirm-local",action="store_true")
    a=sub.add_parser("propose-lesson");a.add_argument("project");a.add_argument("source_ref");a.add_argument("text");a.add_argument("--confirm-local",action="store_true")
    a=sub.add_parser("apply-lesson");a.add_argument("project");a.add_argument("proposal_ref");a.add_argument("expected_before");a.add_argument("--confirm-local",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.action=="history":result=history(a.project)
        elif a.action=="record-task":result=task_snapshot(a.project,a.ref,a.summary,run_id=a.run_id,report_sha=a.report_sha,confirmed=a.confirm_local)
        elif a.action=="record-qa":result=qa_review(a.project,a.ref,a.bundle,a.manifest_sha,a.version,confirmed=a.confirm_local)
        elif a.action=="decision":result=decision(a.project,a.source_ref,a.outcome,a.note,confirmed=a.confirm_local)
        elif a.action=="propose-lesson":result=propose_lesson(a.project,a.source_ref,a.text,confirmed=a.confirm_local)
        else:result=apply_lesson(a.project,a.proposal_ref,a.expected_before,confirmed=a.confirm_local)
        print(json.dumps(result,ensure_ascii=True,indent=2));return 0
    except (ValueError,OSError,RuntimeError,TypeError,KeyError,RecursionError) as exc:
        print(json.dumps({"status":"INVALID","error":str(exc),"publish_authorized":False},ensure_ascii=True));return 2

if __name__=="__main__":
    sys.exit(main())
