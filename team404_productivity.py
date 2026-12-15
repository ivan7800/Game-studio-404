"""PRODUCTIVITY-404: local paired effort measurements, not inferred productivity.

Operator-recorded elapsed minutes; no activity surveillance, model calls, or time
savings inferred from queue states. Comparable scope is a human declaration.
"""
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import agents
import multi_agent
import omega_evidence as evidence
import omega_qa
import studio
import team404 as team
import team404_memory as memory
import team404_picker as picker

MAX_RECORD=16384
MAX_MINUTES=10080
FIELDS=("manual_minutes","assisted_minutes","manual_rework","assisted_rework","tool_minutes")

def require(ok,message):
    if not ok:raise ValueError(message)

def reviewed_task(project,ref,home):
    decision=memory.load_event(project,ref,home)
    require(decision["kind"]=="DECISION" and decision["payload"]["outcome"]=="ACCEPT_DRAFT",
            "Selecciona una decisión de aceptación de borrador")
    source=memory.load_event(project,decision["payload"]["source_ref"],home)
    require(source["kind"]=="TASK_SNAPSHOT" and source["payload"]["queue_state"]=="completed",
            "Se necesita un resultado de tarea completada")
    p=source["payload"]
    multi_agent.identifier(p["task_id"])
    require(p["role"] in team.ORDER and omega_qa.hex_digest(p["base_commit"],40),"Identidad inválida")
    return {"decision_ref":ref,"result_ref":source["event_ref"],"task_id":p["task_id"],
            "role":p["role"],"base_commit":p["base_commit"],"run_report":p.get("run_report")}

def validated_values(values):
    require(isinstance(values,dict) and set(values)==set(FIELDS),"Mediciones incompletas")
    for k,v in values.items():
        require(type(v) is int and 0<=v<=MAX_MINUTES,"Minutos inválidos: "+k)
    require(values["manual_minutes"]>0 and values["assisted_minutes"]>0,"Registra ambos tiempos humanos reales")
    require(values["manual_rework"]<=values["manual_minutes"] and values["assisted_rework"]<=values["assisted_minutes"],
            "Las correcciones son parte del esfuerzo humano, no tiempo adicional")
    return dict(values)

def paired(project,manual_ref,assisted_ref,values,scope,home):
    manual=reviewed_task(project,manual_ref,home)
    assisted=reviewed_task(project,assisted_ref,home)
    require(manual["task_id"]!=assisted["task_id"] and manual["role"]==assisted["role"]
            and manual["base_commit"]==assisted["base_commit"],"Tareas distintas, mismo rol y commit base")
    require(manual["run_report"] is None,"La referencia manual tiene un informe de ejecutor")
    run=assisted["run_report"]
    require(isinstance(run,dict) and run.get("status")=="REVIEW_REQUIRED" and type(run.get("exit_code")) is int
            and run["exit_code"]==0 and omega_qa.hex_digest(run.get("report_sha256"),64),
            "La tarea asistida requiere referencia local de ejecución revisable")
    return {"schema":1,"project":project,"manual":manual,"assisted":assisted,
            "minutes":validated_values(values),"scope_untrusted":team.clean(scope,1200,"Comparabilidad"),
            "method":"OPERATOR_RECORDED_COMPARABLE_PAIR","execution_authenticated":False,
            "quality_equivalence":"OPERATOR_DECLARATION_ONLY"}

def records(project,home):
    rows=[]
    for ref,raw in picker.records(project,home,"productivity",MAX_RECORD):
        require(set(raw)=={"schema","project","manual","assisted","minutes","scope_untrusted","method",
                           "execution_authenticated","quality_equivalence","recorded_utc"}
                and type(raw["schema"]) is int and raw["schema"]==1 and isinstance(raw["recorded_utc"],str),
                "Medición incompatible")
        expected=paired(project,raw["manual"]["decision_ref"],raw["assisted"]["decision_ref"],
                        raw["minutes"],raw["scope_untrusted"],home)
        require(raw=={**expected,"recorded_utc":raw["recorded_utc"]},"Medición o referencias modificadas")
        rows.append({"ref":ref,**raw})
    used=set()
    for row in rows:
        for k in ("manual","assisted"):
            ident=row[k]["task_id"]
            require(ident not in used,"Tarea repetida en comparaciones")
            used.add(ident)
    return sorted(rows,key=lambda x:(x["recorded_utc"],x["ref"]),reverse=True)

def record(project,manual_ref,assisted_ref,values,scope,*,home=studio.HOME,confirmed=False):
    require(confirmed is True,"Confirma tiempos medidos y equivalencia de alcance")
    home=memory.project_home(project,home)
    with multi_agent.lock(project,home):
        row=paired(project,manual_ref,assisted_ref,values,scope,home)
        previous=records(project,home)
        for old in previous:
            if {k:v for k,v in old.items() if k not in ("ref","recorded_utc")}==row:return old
        used={x[k]["task_id"] for x in previous for k in ("manual","assisted")}
        require(not any(row[k]["task_id"] in used for k in ("manual","assisted")),"No reutilices tareas en otra comparación")
        require(len(previous)<picker.MAX_ITEMS,"Límite de comparaciones alcanzado")
        row["recorded_utc"]=agents.now()
        raw=evidence.canonical(row);require(len(raw)<=MAX_RECORD,"Registro demasiado grande")
        ref=team.sha(raw);folder=memory.folder(project,home,"productivity",True)
        team.exclusive(folder/(ref+".json"),raw)
        return {"ref":ref,**row}

def snapshot(project,*,home=studio.HOME):
    home=memory.project_home(project,home)
    with multi_agent.lock(project,home):
        rows=records(project,home)
    totals={k:sum(r["minutes"][k] for r in rows) for k in FIELDS}
    difference=totals["manual_minutes"]-totals["assisted_minutes"]
    return {"project":project,"records":rows,"pairs":len(rows),"totals":totals,
            "human_minutes_difference":difference if rows else None,
            "human_percent_difference":round(100*difference/totals["manual_minutes"],2) if rows else None,
            "status":"RECORDED_COMPARISONS" if rows else "NOT_MEASURED",
            "assessment":"SELF_RECORDED_TIMES_AND_DECLARED_EQUIVALENCE_ONLY",
            "execution_authenticated":False,"publication_authorized":False}

def choices(project,mode,home):
    require(mode in ("manual","assisted"),"Modo inválido")
    h=memory.history(project,home=home);result=[]
    for event in reversed(h["records"]):
        if event["kind"]!="DECISION" or event["payload"]["outcome"]!="ACCEPT_DRAFT":continue
        source=memory.load_event(project,event["payload"]["source_ref"],home)
        if source["kind"]!="TASK_SNAPSHOT" or source["payload"]["queue_state"]!="completed":continue
        p=source["payload"];run=p.get("run_report")
        if mode=="manual" and run is not None:continue
        if mode=="assisted" and (not isinstance(run,dict) or run.get("status")!="REVIEW_REQUIRED" or run.get("exit_code")!=0):continue
        result.append({"ref":event["event_ref"],"category":p["role"].upper(),"state":"Aceptación declarada",
                       "commit":p["base_commit"],"detail":p["summary_untrusted"]})
        require(len(result)<=picker.MAX_ITEMS,"Demasiadas referencias; revisa el historial")
    return result

def window(parent,project,*,home=studio.HOME):
    win=tk.Toplevel(parent);win.title("PRODUCTIVITY-404 · "+project);win.transient(parent)
    win.geometry("1000x700");win.minsize(800,590)
    frame=ttk.Frame(win,padding=12);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="PRODUCTIVITY-404 / ESFUERZO HUMANO",style="Brand.TLabel").pack(anchor="w")
    ttk.Label(frame,text=project,style="Section.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Registra minutos realmente medidos. Incluye preparación, revisión, correcciones y pruebas humanas. No estima horas ni autentica ejecuciones.",wraplength=950).pack(anchor="w")
    metrics=ttk.Frame(frame);metrics.pack(fill="x",pady=6);labels={}
    for i,(key,label) in enumerate((("pairs","Comparaciones"),("manual","Humano manual (min)"),("assisted","Humano asistido (min)"),("difference","Diferencia (min)"))):
        metrics.columnconfigure(i,weight=1,uniform="productivity")
        tile=ttk.Frame(metrics,padding=7,style="Card.TFrame");tile.grid(row=0,column=i,sticky="nsew",padx=2)
        v=tk.StringVar(value="—");labels[key]=v
        ttk.Label(tile,textvariable=v,style="Metric.TLabel").pack(anchor="w");ttk.Label(tile,text=label,style="Muted.TLabel").pack(anchor="w")
    form=ttk.Frame(frame);form.pack(fill="x");form.columnconfigure(1,weight=1)
    refs={k:tk.StringVar() for k in ("manual","assisted")};descriptions={k:tk.StringVar(value="Seleccionar resultado revisado") for k in refs}
    confirmed=tk.BooleanVar(value=False);status=tk.StringVar();values={}
    def choose(mode):
        try:
            row=picker.select(win,choices(project,mode,home))
            if row:
                refs[mode].set(row["ref"]);descriptions[mode].set(row["category"]+" · "+row["detail"][:100]);confirmed.set(False)
        except (ValueError,OSError,RuntimeError,TypeError,KeyError,RecursionError) as exc:status.set(str(exc))
    for i,(key,label) in enumerate((("manual","Tarea manual"),("assisted","Tarea asistida"))):
        ttk.Label(form,text=label).grid(row=i,column=0,sticky="w")
        ttk.Label(form,textvariable=descriptions[key],wraplength=590).grid(row=i,column=1,sticky="w",padx=4)
        ttk.Button(form,text="Elegir…",command=lambda k=key:choose(k)).grid(row=i,column=2)
    times=ttk.Frame(frame);times.pack(fill="x",pady=5)
    for i,(key,label) in enumerate((("manual_minutes","Manual total"),("assisted_minutes","Asistido total"),
            ("manual_rework","Correcciones manual"),("assisted_rework","Correcciones asistido"),("tool_minutes","Herramienta (separado)"))):
        times.columnconfigure(i,weight=1)
        ttk.Label(times,text=label).grid(row=0,column=i,sticky="w")
        v=tk.StringVar();values[key]=v;v.trace_add("write",lambda *_:confirmed.set(False))
        ttk.Entry(times,textvariable=v,width=12).grid(row=1,column=i,sticky="ew",padx=2)
    ttk.Label(frame,text="Justificación de alcance comparable y método de medición").pack(anchor="w")
    scope=tk.StringVar();scope.trace_add("write",lambda *_:confirmed.set(False));ttk.Entry(frame,textvariable=scope).pack(fill="x")
    ttk.Checkbutton(frame,text="He medido los tiempos y revisado resultados comparables; no son estimaciones",variable=confirmed).pack(anchor="w",pady=4)
    tree=ttk.Treeview(frame,columns=("date","manual","assisted","diff","tool","scope"),show="headings",height=6)
    for k,label,w in (("date","Fecha UTC",150),("manual","Manual",80),("assisted","Asistido",80),("diff","Diferencia",85),("tool","Herramienta",85),("scope","Alcance declarado",320)):
        tree.heading(k,text=label);tree.column(k,width=w,minwidth=60,stretch=k=="scope")
    tree.pack(fill="both",expand=True)
    ttk.Label(frame,textvariable=status,wraplength=950,style="Muted.TLabel").pack(anchor="w",pady=4)
    def reload():
        try:
            s=snapshot(project,home=home);tree.delete(*tree.get_children())
            labels["pairs"].set(str(s["pairs"]))
            for key,field in (("manual","manual_minutes"),("assisted","assisted_minutes")):
                labels[key].set(str(s["totals"][field]) if s["pairs"] else "—")
            labels["difference"].set(str(s["human_minutes_difference"]) if s["pairs"] else "—")
            for row in s["records"]:
                m=row["minutes"];tree.insert("","end",iid=row["ref"],values=(row["recorded_utc"][:19],
                    m["manual_minutes"],m["assisted_minutes"],m["manual_minutes"]-m["assisted_minutes"],m["tool_minutes"],row["scope_untrusted"][:180]))
            status.set("Sin mediciones" if not s["pairs"] else "Diferencia sobre pares registrados: "+str(s["human_percent_difference"])+" %. No extrapolar.")
        except (ValueError,OSError,RuntimeError,TypeError,KeyError,RecursionError) as exc:
            tree.delete(*tree.get_children())
            for v in labels.values():v.set("—")
            status.set(str(exc))
    def save():
        try:
            require(confirmed.get(),"Confirma la medición y comparabilidad")
            record(project,refs["manual"].get(),refs["assisted"].get(),{k:int(v.get()) for k,v in values.items()},
                   scope.get(),home=home,confirmed=True)
            confirmed.set(False);reload()
        except (ValueError,OSError,RuntimeError,TypeError,KeyError,RecursionError) as exc:status.set(str(exc))
    footer=ttk.Frame(frame);footer.pack(fill="x")
    ttk.Button(footer,text="Cerrar",command=win.destroy).pack(side="right")
    ttk.Button(footer,text="Registrar comparación",command=save,style="Accent.TButton").pack(side="right",padx=4)
    ttk.Button(footer,text="Actualizar",command=reload).pack(side="left")
    reload()
    win.productivity_fields={"metrics":labels,"refs":refs,"values":values,"scope":scope,"confirmed":confirmed,"save":save,"status":status,"tree":tree}
    win.grab_set();parent.wait_window(win)
    if parent.winfo_exists():parent.grab_set()
