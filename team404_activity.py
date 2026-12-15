"""ACTIVITY-404: read-only historical projection of MEMORY-404.

Event counts are not bug counts, execution authentication or productivity.
No raw provider logs, network requests, queue changes or automatic acceptance.
"""
import json
import tkinter as tk
from tkinter import ttk
import studio
import team404_memory as memory
import omega_qa

KINDS={"TASK_SNAPSHOT":"Tareas","QA_REVIEW":"Revisiones QA","SWARM_REVIEW":"Auditorías SWARM",
       "DECISION":"Decisiones","LESSON_PROPOSAL":"Lecciones propuestas","LESSON_APPLIED":"Lecciones aplicadas"}
FILTERS=("Todos","Requieren atención",*KINDS.values())
RUN_ERRORS={"FAILED","TIMEOUT","ERROR"}
ACTION_LABELS={"decision":"Preparar decisión","lesson":"Proponer lección","apply":"Revisar aplicación de lección"}

def require(ok,message):
    if not ok:raise ValueError(message)

def project_event(row):
    p=row["payload"];kind=row["kind"]
    require(kind in KINDS and isinstance(p,dict),"Evento incompatible")
    state="";summary="";attention=False;run=None
    role="";commit=p.get("candidate_commit",p.get("base_commit",p.get("commit","")))
    if kind=="TASK_SNAPSHOT":
        run=p.get("run_report")
        role=p["role"].upper()
        state=p["queue_state"]
        summary=p["summary_untrusted"]
        if run is not None:
            require(isinstance(run,dict) and isinstance(run.get("run_id"),str)
                    and len(run["run_id"])==32 and all(c in "0123456789abcdef" for c in run["run_id"])
                    and omega_qa.hex_digest(run.get("report_sha256"),64)
                    and run.get("status") in RUN_ERRORS|{"REVIEW_REQUIRED"},"Referencia de ejecución incompatible")
            state+=" / "+run["status"]
            attention=run["status"] in RUN_ERRORS
    elif kind=="QA_REVIEW":
        role="QA";state=p["guard_status"]
        blockers=p["blockers"]
        require(isinstance(blockers,list) and all(isinstance(x,str) for x in blockers),"Bloqueos QA inválidos")
        summary="; ".join(blockers) or p["status"]
        attention=state=="BLOCKED" or p["status"]=="RETURN_TO_QA"
    elif kind=="SWARM_REVIEW":
        role="QA / SWARM";state="HALLAZGOS NO VERIFICADOS"
        n=p["candidate_count"];coverage=p["coverage"]
        require(type(n) is int and n>=0 and isinstance(coverage,dict),"Cobertura inválida")
        summary=f"{n} candidatos de auditoría; {coverage['read']}/{coverage['eligible']} archivos elegibles leídos."
        attention=bool(n or coverage.get("errors") or coverage.get("treePartial") or coverage.get("stopped") or coverage.get("capped") or coverage.get("omitted") or coverage["read"]<coverage["eligible"])
    elif kind=="DECISION":
        state=p["outcome"];summary=p["note_untrusted"]
        attention=state in ("REQUEST_CORRECTION","REJECT_DRAFT","DEFER")
    elif kind=="LESSON_PROPOSAL":
        state="PROPUESTA";summary=p["text_untrusted"]
    elif kind=="LESSON_APPLIED":
        state="APLICACIÓN REGISTRADA";summary="Actualización local de contexto; no implica ejecución."
    require(isinstance(summary,str) and isinstance(state,str) and isinstance(commit,str),"Contenido histórico incompatible")
    return {"ref":row["event_ref"],"kind":kind,"category":KINDS[kind],"recorded_utc":row["recorded_utc"],
            "role":role,"state":state,"summary":summary,"attention":attention,"commit":commit,
            "run":run,"payload":p,"assessment":p.get("assessment","DECLARATION_ONLY")}

def snapshot(project,*,home=studio.HOME):
    history=memory.history(project,home=home)
    rows=[project_event(row) for row in reversed(history["records"])]
    # One run may be referenced in several task snapshots. Do not count it repeatedly.
    runs={}
    for row in rows:
        run=row["run"]
        if run is not None:
            runs.setdefault(run["run_id"],set()).add((run["report_sha256"],run["status"],row["payload"]["task_id"],row["commit"]))
    conflicts=sum(len(v)!=1 for v in runs.values())
    failed=sum(len(v)==1 and next(iter(v))[1] in RUN_ERRORS for v in runs.values())
    applied={r["payload"]["source_ref"] for r in rows if r["kind"]=="LESSON_APPLIED"}
    for row in rows:
        row["lesson_application_recorded"]=row["kind"]=="LESSON_PROPOSAL" and row["ref"] in applied
    return {"project":project,"rows":rows,"counts":history["counts"],"events":len(rows),
            "distinct_run_refs":len(runs),"conflicting_run_refs":conflicts,"failed_run_refs":failed,
            "attention_events":sum(r["attention"] for r in rows),
            "scope":"HISTORICAL_LOCAL_RECORDS_ONLY","execution_authenticated":False,
            "human_time_savings":"NOT_MEASURED","publication_authorized":False}

def filtered(rows,kind="Todos",query=""):
    require(kind in FILTERS,"Filtro inválido")
    q=query.strip().casefold()
    return [r for r in rows if (kind=="Todos" or kind=="Requieren atención" and r["attention"] or kind==r["category"])
            and q in " ".join(str(r[k]) for k in ("ref","category","recorded_utc","role","state","summary","commit")).casefold()]

def action_for(row):
    kind=row["kind"]
    if kind in ("TASK_SNAPSHOT","QA_REVIEW","SWARM_REVIEW"):return "decision"
    if kind=="DECISION":return "lesson"
    if kind=="LESSON_PROPOSAL" and not row.get("lesson_application_recorded"):return "apply"
    return None

def window(parent,project,*,home=studio.HOME):
    win=tk.Toplevel(parent);win.title("ACTIVITY-404 · "+project);win.transient(parent)
    win.geometry("1060x690");win.minsize(820,520)
    frame=ttk.Frame(win,padding=12);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="ACTIVITY-404 / HISTORIAL LOCAL",style="Brand.TLabel").pack(anchor="w")
    ttk.Label(frame,text=project,style="Section.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Registros históricos, no ejecución autenticada. Atención indica eventos registrados, no incidencias abiertas únicas.",wraplength=950).pack(anchor="w")
    metrics=ttk.Frame(frame);metrics.pack(fill="x",pady=8)
    tiles={}
    for i,(key,label) in enumerate((("events","Eventos"),("distinct_run_refs","Referencias de ejecución"),
                                   ("failed_run_refs","Refs. con error"),("attention_events","Eventos de atención"))):
        metrics.columnconfigure(i,weight=1,uniform="activity")
        tile=ttk.Frame(metrics,padding=6,style="Card.TFrame");tile.grid(row=0,column=i,sticky="nsew",padx=2)
        value=tk.StringVar(value="—");tiles[key]=value
        ttk.Label(tile,textvariable=value,style="Metric.TLabel").pack(anchor="w")
        ttk.Label(tile,text=label,style="Muted.TLabel").pack(anchor="w")
    tools=ttk.Frame(frame);tools.pack(fill="x",pady=4)
    kind=tk.StringVar(value="Todos");query=tk.StringVar()
    ttk.Combobox(tools,textvariable=kind,values=FILTERS,state="readonly",width=24).pack(side="left")
    ttk.Entry(tools,textvariable=query).pack(side="left",fill="x",expand=True,padx=6)
    body=ttk.Panedwindow(frame,orient="vertical");body.pack(fill="both",expand=True)
    top=ttk.Frame(body);bottom=ttk.Frame(body);body.add(top,weight=3);body.add(bottom,weight=2)
    tree=ttk.Treeview(top,columns=("date","type","role","state","summary"),show="headings",selectmode="browse",height=7)
    for k,label,w in (("date","Fecha UTC",155),("type","Tipo",150),("role","Agente",95),("state","Estado registrado",175),("summary","Resumen",310)):
        tree.heading(k,text=label);tree.column(k,width=w,minwidth=60,stretch=k=="summary")
    tree.pack(side="left",fill="both",expand=True)
    vs=ttk.Scrollbar(top,command=tree.yview);vs.pack(side="right",fill="y");tree.configure(yscrollcommand=vs.set)
    ttk.Label(bottom,text="Detalle y referencias SHA-256",style="Brand.TLabel").pack(anchor="w")
    box=ttk.Frame(bottom);box.pack(fill="both",expand=True)
    detail=tk.Text(box,height=6,wrap="word",state="disabled")
    detail.pack(side="left",fill="both",expand=True)
    ds=ttk.Scrollbar(box,command=detail.yview);ds.pack(side="right",fill="y");detail.configure(yscrollcommand=ds.set)
    status=tk.StringVar();ttk.Label(frame,textvariable=status,wraplength=950,style="Muted.TLabel").pack(anchor="w",pady=3)
    footer=ttk.Frame(frame);footer.pack(fill="x")
    result=[];rows=[];by_ref={};selected=[]
    def show_text(s):
        detail.configure(state="normal");detail.delete("1.0","end");detail.insert("1.0",s);detail.configure(state="disabled")
    def select(*_):
        ids=tree.selection();selected.clear();open_button.state(["disabled"])
        if not ids or ids[0] not in by_ref:show_text("");return
        row=by_ref[ids[0]];selected.append(row)
        show_text(json.dumps({"event_ref":row["ref"],"recorded_utc":row["recorded_utc"],
            "assessment":row["assessment"],"payload":row["payload"]},ensure_ascii=False,indent=2))
        key=action_for(row)
        open_button.configure(text=ACTION_LABELS.get(key,"Sin acción disponible"))
        if key:open_button.state(["!disabled"])
    def render(*_):
        selected.clear();tree.delete(*tree.get_children());by_ref.clear();show_text("");open_button.state(["disabled"])
        found=filtered(rows,kind.get(),query.get())
        for row in found:
            by_ref[row["ref"]]=row
            tree.insert("","end",iid=row["ref"],values=(row["recorded_utc"][:19].replace("T"," "),row["category"],row["role"],row["state"],row["summary"][:180]))
        status.set(f"{len(found)} de {len(rows)} eventos registrados. Sin medición de ahorro de tiempo.")
    def reload():
        try:
            s=snapshot(project,home=home);rows[:]=s["rows"]
            for key,v in tiles.items():v.set(str(s[key]))
            render()
            if s["conflicting_run_refs"]:status.set("Referencias de ejecución contradictorias: "+str(s["conflicting_run_refs"])+"; revisar historial. Excluidas del recuento de errores.")
        except (ValueError,OSError,RuntimeError,TypeError,KeyError,RecursionError) as exc:
            rows.clear();render()
            for v in tiles.values():v.set("—")
            status.set("Historial no disponible: "+str(exc))
    def accept():
        if selected:
            row=selected[0];key=action_for(row)
            if key:result.append((key,row));win.destroy()
    def copy():
        if selected:
            win.clipboard_clear();win.clipboard_append(detail.get("1.0","end-1c"))
    ttk.Button(tools,text="Actualizar",command=reload).pack(side="right")
    ttk.Button(footer,text="Cerrar",command=win.destroy).pack(side="right")
    open_button=ttk.Button(footer,text="Abrir operación",style="Accent.TButton",command=accept);open_button.pack(side="right",padx=4)
    ttk.Button(footer,text="Copiar detalle",command=copy).pack(side="left")
    tree.bind("<<TreeviewSelect>>",select);kind.trace_add("write",render);query.trace_add("write",render);reload()
    win.activity_fields={"tree":tree,"kind":kind,"query":query,"reload":reload,"select":select,"accept":accept,"metrics":tiles,"detail":detail,"status":status}
    win.grab_set();parent.wait_window(win)
    if parent.winfo_exists():parent.grab_set()
    return result[0] if result else None
