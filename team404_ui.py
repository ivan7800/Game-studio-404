"""TEAM-404 desktop command center: guided access to the existing local adapters."""
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog
import team404 as team
import team404_handoff as handoff
import team404_candidate as candidate
import team404_memory as memory
import team404_providers as providers
import team404_picker as picker
import team404_kanban as kanban
import team404_activity as activity
import team404_productivity as productivity
import studio

def field(key,label,kind="text",default=""):
    return (key,label,kind,default)

F=field
REF=F("ref","SHA-256 de transferencia")
CAND=F("candidate_ref","SHA-256 de candidata")
NOTE=F("note","Nota de transferencia","note")
GOAL=F("goal","Objetivo")
SOURCE=F("previous","SHA-256 anterior")
TASK=F("task_id","ID de tarea anterior")
BUNDLE=F("bundle","Paquete EVIDENCE","dir")
MANIFEST=F("manifest_sha","SHA-256 manifiesto")
VERSION=F("version","Versión","text","0.1.0-alpha.1")
EVENT=F("source_ref","SHA-256 del resultado")
TIMEOUT=F("timeout","Tiempo máximo (segundos)","text","600")
GROUPS={
 "1 · Equipo": {
  "Estado del equipo":("status",()),
  "Configurar equipo local":("init",(F("provider","Preferencia","provider","manual"),)),
  "Biblioteca de prompts":("library",()),
  "Preparar prompt":("prompt",(F("role","Agente","role","director"),GOAL)),
 },
 "2 · Tareas": {
  "Encargo inicial del Director":("director",(GOAL,)),
  "Transferir al Arquitecto o Developer":("transfer",(F("role","Destinatario","transfer-role","architect"),GOAL,SOURCE,TASK,NOTE)),
  "Consultar transferencia":("show",(REF,)),
  "Crear tarea pendiente":("stage",(REF,)),
 },
 "3 · Candidata y QA": {
  "Medir candidata web y preparar QA":("candidate",(REF,TASK,NOTE)),
  "Revisar evidencias para Release":("review",(CAND,BUNDLE,MANIFEST,VERSION)),
  "Registrar revisión QA":("record-qa",(CAND,BUNDLE,MANIFEST,VERSION)),
 },
 "4 · Proveedores": {
  "PROVIDER CENTER-404 · Diagnóstico":("provider-diagnostics",()),
  "Comprobar versión Codex (local)":("provider-version",()),
  "Preparar ejecución Codex":("codex-plan",(REF,TIMEOUT)),
  "Ejecutar Developer con Codex":("codex-run",(REF,F("plan_ref","SHA-256 plan revisado"),TIMEOUT)),
  "Exportar solicitud SWARM":("swarm-request",(CAND,GOAL)),
  "Registrar respuesta SWARM":("swarm-receive",(F("request_ref","SHA-256 solicitud"),F("response","Respuesta JSON","file"),F("expected_sha","SHA-256 respuesta"))),
 },
 "5 · Memoria": {
  "Consultar historial":("history",()),
  "Registrar tarea manual":("record-task",(REF,F("summary","Resumen del resultado"))),
  "Registrar informe Codex":("record-run",(REF,F("summary","Resumen del resultado"),F("run_id","ID de ejecución"),F("report_sha","SHA-256 informe"))),
  "Registrar decisión":("decision",(EVENT,F("outcome","Decisión","decision","REQUEST_CORRECTION"),F("note","Motivo"))),
  "Proponer lección":("lesson",(EVENT,F("text","Lección concreta"))),
  "Aplicar lección revisada":("apply",(F("proposal_ref","SHA-256 propuesta"),F("expected_before","SHA-256 contexto anterior"))),
 }
}
OPTIONS={"provider":team.PROVIDERS,"role":team.ORDER,"transfer-role":("architect","developer"),"decision":memory.DECISIONS}
SPECS={action:spec for group in GROUPS.values() for action,spec in group.values()}
READ_ONLY={"status","library","show","history","codex-plan","provider-diagnostics"}
HINTS={
 "init":"Solo una vez por proyecto registrado, limpio y con origen coincidente. No conecta proveedores.",
 "transfer":"La tarea anterior debe estar completada tras revisión humana. Redacta la nota desde Editar o importa JSON.",
 "stage":"Revisa primero el SHA y el prompt. La tarea queda pendiente: apruébala en Agent Engine.",
 "candidate":"Integra manualmente los cambios del Developer en un commit descendiente. Solo web versionada con index.html.",
 "review":"Necesita paquete de aceptación y referencia SHA independiente. No ejecuta pruebas ni autoriza publicar.",
 "provider-diagnostics":"Diagnóstico local sin ejecutar proveedores ni leer credenciales. Incluye pasos de configuración.",
 "provider-version":"Ejecuta solo --version tras autorización del binario local. No prueba autenticación ni conexión.",
 "codex-plan":"Revisa el prompt completo, la ruta del ejecutable y el SHA del plan antes de ejecutar.",
 "codex-run":"Solo Developer aprobado. Revisa antes los permisos de Codex/MCP y posibles costes. No integra cambios.",
 "swarm-request":"Exporta un JSON local. Impórtalo manualmente en SWARM-404, sin transferir memoria automáticamente.",
 "swarm-receive":"Los hallazgos externos no constituyen una aprobación QA.",
 "apply":"Actualiza lessons.md únicamente con la propuesta y huella previa aprobadas. Invalida borradores antiguos."
}

def read_note(path):
    if isinstance(path,str) and path.lstrip().startswith("{"):
        if len(path.encode("utf-8"))>8192:raise ValueError("Nota demasiado grande")
        return handoff.normalized_note(json.loads(path))
    p=Path(path).absolute()
    import omega_evidence as evidence
    raw=evidence.file_bytes(evidence.directory(p.parent),p.name,8192)
    return handoff.normalized_note(json.loads(raw))

def provider_diagnostics(project,home):
    """Read-only preflight. Never starts Codex, reads credentials or sends data."""
    import shutil
    import sys
    import swarm_bridge as swarm
    checks={}
    for name in ("git","node","npm"):
        checks[name]="DETECTED" if shutil.which(name) else "NOT_DETECTED"
    try:
        providers.codex_executable()
        codex="DIRECT_EXECUTABLE_DETECTED"
    except (ValueError,OSError):
        codex="MANUAL_PROMPT_REQUIRED"
    try:
        swarm.context(project,home)
        context="LOCAL_CONTEXT_VALID"
    except (ValueError,OSError,RuntimeError,KeyError):
        context="BLOCKED"
    return {"status":"DIAGNOSTIC_ONLY","python":sys.version.split()[0],
            "dependencies":checks,"codex":codex,"swarm_contract":swarm.FORMAT,
            "project_context":context,"codex_version":"NOT_CHECKED",
            "authentication":"NOT_CHECKED","remote_connectivity":"NOT_CHECKED",
            "provider_invoked":False,"publish_authorized":False,
            "next_steps":[
                "Codex: instala o configura el cliente oficial fuera del estudio. Revisa permisos y MCP.",
                "Usa Comprobar versión Codex (local) o codex --version en una terminal de confianza.",
                "Si solo existe un shim .cmd/.bat/.ps1, utiliza el prompt manual.",
                "SWARM: exporta una solicitud de la candidata, revisa el JSON e impórtalo manualmente.",
                "Registra la respuesta y su SHA-256; verifica los hallazgos mediante QA.",
                "La detección local no acredita autenticación, conexión ni costes."
            ]}

def provider_version_probe(*,confirmed=False,trust_config=False):
    """Opt-in local executable probe, not a login or model request."""
    import re
    import subprocess
    if confirmed is not True or trust_config is not True:
        raise ValueError("Autoriza ejecutar el binario local de Codex")
    result={"status":"VERSION_PROBE_ONLY","version":None,
            "authentication":"NOT_CHECKED","remote_connectivity":"NOT_CHECKED",
            "model_request_made":False,"publish_authorized":False}
    try:
        exe=providers.codex_executable()
    except (ValueError,OSError):
        return {**result,"status":"DIRECT_EXECUTABLE_UNAVAILABLE"}
    try:
        # Fixed argv, no shell, no config dump, no login, no model prompt.
        p=subprocess.run([exe,"--version"],stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         timeout=5,check=False,shell=False)
    except subprocess.TimeoutExpired:
        return {**result,"status":"VERSION_TIMEOUT"}
    except OSError:
        return {**result,"status":"VERSION_EXECUTION_FAILED"}
    if p.returncode!=0:
        return {**result,"status":"VERSION_NONZERO_EXIT"}
    raw=p.stdout[:256]
    match=re.fullmatch(rb"codex(?:-cli)?[ \t]+([0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.+-]{1,60})?)[ \t\r\n]*",raw)
    if not match or len(p.stdout)>256:
        return {**result,"status":"VERSION_OUTPUT_UNRECOGNIZED"}
    return {**result,"status":"VERSION_REPORTED","version":match.group(1).decode("ascii")}

def execute(project,action,values,*,home=None,confirmed=False,trust_config=False):
    if action not in SPECS or set(values)!={f[0] for f in SPECS[action]}:
        raise ValueError("Operación o campos inválidos")
    if confirmed is not True:raise ValueError("Confirma el proyecto y las referencias locales")
    v=dict(values)
    if any(not isinstance(x,str) or not x.strip() for x in v.values()):
        raise ValueError("Completa todos los campos")
    for key,label,kind,default in SPECS[action]:
        if kind in OPTIONS and v[key] not in OPTIONS[kind]:raise ValueError("Selección inválida")
    if action in ("codex-run","provider-version") and trust_config is not True:raise ValueError("Autoriza configuración Codex/MCP y posibles costes")
    h=studio.HOME if home is None else Path(home)
    if action=="library":return team.team_markdown(team.library())
    if action=="provider-diagnostics":r=provider_diagnostics(project,h)
    elif action=="provider-version":r=provider_version_probe(confirmed=True,trust_config=trust_config)
    elif action=="status":r=team.status(project,home=h)
    elif action=="init":r=team.init(project,v["provider"],home=h,confirmed=True)
    elif action=="prompt":r=team.prompt(project,v["role"],v["goal"],home=h,confirmed=True)
    elif action=="director":r=handoff.prepare(project,"director",v["goal"],home=h,confirmed=True)
    elif action=="transfer":r=handoff.prepare(project,v["role"],v["goal"],source={"handoff_sha256":v["previous"],"task_id":v["task_id"]},note=read_note(v["note"]),home=h,confirmed=True)
    elif action=="show":r=handoff.receipt(handoff.load(project,v["ref"],home=h),v["ref"])
    elif action=="stage":r=handoff.stage(project,v["ref"],home=h,confirmed=True)
    elif action=="candidate":r=candidate.prepare(project,v["ref"],v["task_id"],read_note(v["note"]),home=h,confirmed=True)
    elif action in ("review","record-qa"):
        fn=candidate.review if action=="review" else memory.qa_review
        r=fn(project,v["candidate_ref"],v["bundle"],v["manifest_sha"],v["version"],home=h,confirmed=True)
    elif action=="codex-plan":r=providers.codex_plan(project,v["ref"],int(v["timeout"]),home=h)
    elif action=="codex-run":r=providers.run_codex(project,v["ref"],v["plan_ref"],int(v["timeout"]),home=h,confirmed=True,trust_config=True)
    elif action=="swarm-request":r=providers.swarm_request(project,v["candidate_ref"],v["goal"],home=h,confirmed=True)
    elif action=="swarm-receive":r=providers.swarm_receive(project,v["request_ref"],v["response"],v["expected_sha"],home=h,confirmed=True)
    elif action=="history":r=memory.history(project,home=h)
    elif action in ("record-task","record-run"):
        r=memory.task_snapshot(project,v["ref"],v["summary"],run_id=v.get("run_id"),report_sha=v.get("report_sha"),home=h,confirmed=True)
    elif action=="decision":r=memory.decision(project,v["source_ref"],v["outcome"],v["note"],home=h,confirmed=True)
    elif action=="lesson":r=memory.propose_lesson(project,v["source_ref"],v["text"],home=h,confirmed=True)
    elif action=="apply":r=memory.apply_lesson(project,v["proposal_ref"],v["expected_before"],home=h,confirmed=True)
    else:raise ValueError("Operación no disponible")
    return json.dumps(r,ensure_ascii=False,indent=2)

def window(root,project,on_submit,*,home=None):
    win=tk.Toplevel(root);win.title("TEAM-404 Command Center · "+project)
    win.transient(root);win.geometry("900x600");win.minsize(790,540)
    frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="TEAM-404  /  COMMAND CENTER",style="Brand.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Tu equipo de desarrollo",style="Title.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Proyecto: "+project+"  ·  5 roles  ·  Autorización humana",style="Muted.TLabel").pack(anchor="w")
    roles=ttk.Frame(frame);roles.pack(fill="x",pady=(8,10))
    for i,name in enumerate(("DIRECTOR","ARCHITECT","DEVELOPER","QA","RELEASE")):
        roles.columnconfigure(i,weight=1)
        tile=ttk.Frame(roles,padding=8,style="Card.TFrame");tile.grid(row=0,column=i,sticky="nsew",padx=2)
        ttk.Label(tile,text=name,style="Brand.TLabel").pack(anchor="w")
        ttk.Label(tile,text="Perfil 404",style="Muted.TLabel").pack(anchor="w")
    body=ttk.Frame(frame);body.pack(fill="both",expand=True)
    side=ttk.Frame(body);side.pack(side="left",fill="y",padx=(0,12))
    group=tk.StringVar(value=next(iter(GROUPS)))
    for name in GROUPS:ttk.Radiobutton(side,text=name,value=name,variable=group).pack(anchor="w",fill="x",pady=4)
    ttk.Label(side,text="Flujo local supervisado.\nSin publicaciones automáticas.",style="Muted.TLabel",wraplength=180).pack(anchor="w",pady=12)
    work=ttk.Frame(body);work.pack(side="left",fill="both",expand=True)
    mode=tk.StringVar();menu=ttk.Combobox(work,textvariable=mode,state="readonly");menu.pack(fill="x")
    hint=tk.StringVar();ttk.Label(work,textvariable=hint,wraplength=580,style="Muted.TLabel").pack(anchor="w",pady=6)
    fields=ttk.Frame(work);fields.pack(fill="x");fields.columnconfigure(1,weight=1)
    values={};trust=tk.BooleanVar(value=False);config=tk.BooleanVar(value=False);error=tk.StringVar()
    bottom=ttk.Frame(work);bottom.pack(side="bottom",fill="x")
    ttk.Checkbutton(bottom,text="Confirmo esta operación y las referencias locales",variable=trust).pack(anchor="w")
    cfg=ttk.Checkbutton(bottom,text="Autorizo Codex/MCP local y posibles costes",variable=config);cfg.pack(anchor="w")
    ttk.Label(bottom,textvariable=error,wraplength=570).pack(anchor="w",pady=4)
    buttons=ttk.Frame(bottom);buttons.pack(fill="x")
    def select_file(var,kind):
        path=filedialog.askdirectory(parent=win) if kind=="dir" else filedialog.askopenfilename(parent=win,filetypes=[("JSON","*.json"),("Todos","*")])
        if path:var.set(path)
    def choose_reference(key):
        action=GROUPS[group.get()][mode.get()][0]
        kind="candidate" if key=="candidate_ref" else "event" if key in ("source_ref","proposal_ref") else "handoff"
        try:
            items=picker.rows(project,kind,action,values["role"].get() if "role" in values else "",
                              home=studio.HOME if home is None else Path(home))
            chosen=picker.select(win,items)
            if chosen is None:return
            values[key].set(chosen["ref"])
            if key in ("ref","previous") and "task_id" in values:values["task_id"].set(chosen.get("task_id",""))
            if key=="proposal_ref" and "expected_before" in values:values["expected_before"].set(chosen.get("before",""))
            trust.set(False);config.set(False);error.set("")
        except (ValueError,OSError,RuntimeError,TypeError,KeyError,RecursionError) as exc:error.set(str(exc))
    def edit_note(var):
        try:
            initial=read_note(var.get()) if var.get().strip() else {}
            d=picker.NoteDialog(win,initial)
            if d.result is not None:
                var.set(json.dumps(d.result,ensure_ascii=False,sort_keys=True));trust.set(False);config.set(False)
        except (ValueError,OSError,TypeError,KeyError) as exc:error.set(str(exc))
    def open_board():
        result=kanban.window(win,project,home=studio.HOME if home is None else Path(home))
        if result is None:return
        action,row=result
        for g,ops in GROUPS.items():
            for label,(key,_) in ops.items():
                if key==action:
                    group.set(g);mode.set(label)
                    if "role" in values and action=="transfer":
                        values["role"].set("architect" if row["category"]=="DIRECTOR" else "developer")
                    if "ref" in values:values["ref"].set(row["ref"])
                    if "previous" in values:values["previous"].set(row["ref"])
                    if "task_id" in values:values["task_id"].set(row["task_id"])
                    trust.set(False);config.set(False)
                    return
    def open_activity():
        result=activity.window(win,project,home=studio.HOME if home is None else Path(home))
        if result is None:return
        action,row=result
        for g,ops in GROUPS.items():
            for label,(key,_) in ops.items():
                if key==action:
                    group.set(g);mode.set(label)
                    if "source_ref" in values:values["source_ref"].set(row["ref"])
                    if "proposal_ref" in values:values["proposal_ref"].set(row["ref"])
                    if "expected_before" in values:values["expected_before"].set(row["payload"]["before_sha256"])
                    trust.set(False);config.set(False)
                    return
    ttk.Button(side,text="KANBAN-404",command=open_board,style="Accent.TButton").pack(fill="x",pady=4)
    def open_productivity():
        productivity.window(win,project,home=studio.HOME if home is None else Path(home))
    ttk.Button(side,text="ACTIVITY-404",command=open_activity,style="Accent.TButton").pack(fill="x",pady=4)
    ttk.Button(side,text="PRODUCTIVITY-404",command=open_productivity,style="Accent.TButton").pack(fill="x",pady=4)
    def refresh(*_):
        for w in fields.winfo_children():w.destroy()
        values.clear();trust.set(False);config.set(False);error.set("")
        if mode.get() not in GROUPS[group.get()]:return
        action,spec=GROUPS[group.get()][mode.get()]
        hint.set(HINTS.get(action,"Revisa el resultado en el panel principal. No se publica automáticamente."))
        cfg.state(["!disabled"] if action in ("codex-run","provider-version") else ["disabled"])
        for i,(key,label,kind,default) in enumerate(spec):
            v=tk.StringVar(value=default);values[key]=v
            v.trace_add("write",lambda *_:(trust.set(False),config.set(False)))
            ttk.Label(fields,text=label).grid(row=i,column=0,sticky="w",pady=3)
            widget=ttk.Combobox(fields,textvariable=v,values=OPTIONS[kind],state="readonly") if kind in OPTIONS else ttk.Entry(fields,textvariable=v)
            widget.grid(row=i,column=1,sticky="ew",padx=5,pady=3)
            if kind in ("file","dir"):ttk.Button(fields,text="Elegir…",command=lambda v=v,k=kind:select_file(v,k)).grid(row=i,column=2)
            elif kind=="note":
                opts=ttk.Frame(fields);opts.grid(row=i,column=2)
                ttk.Button(opts,text="Editar",command=lambda v=v:edit_note(v)).pack(side="left")
                ttk.Button(opts,text="JSON",command=lambda v=v:select_file(v,"file")).pack(side="left")
            elif key in ("ref","previous","candidate_ref","source_ref","proposal_ref"):
                ttk.Button(fields,text="Seleccionar…",command=lambda k=key:choose_reference(k)).grid(row=i,column=2)
    def change_group(*_):
        menu.configure(values=tuple(GROUPS[group.get()]));mode.set(next(iter(GROUPS[group.get()])))
    def submit():
        action,spec=GROUPS[group.get()][mode.get()]
        args={k:v.get().strip() for k,v in values.items()}
        if not trust.get():error.set("Confirma la operación local.");return
        if action in ("codex-run","provider-version") and not config.get():error.set("Autoriza Codex/MCP y posibles costes.");return
        if any(not v for v in args.values()):error.set("Completa los campos.");return
        approved=config.get()
        if on_submit(mode.get(),lambda:execute(project,action,args,home=home,confirmed=True,trust_config=approved)):
            win.destroy()
        else:error.set("Hay otra operación en curso.")
    ttk.Button(buttons,text="Cerrar",command=win.destroy).pack(side="right")
    run=ttk.Button(buttons,text="Continuar",style="Accent.TButton",command=submit);run.pack(side="right",padx=6)
    group.trace_add("write",change_group);mode.trace_add("write",refresh);change_group()
    win.grab_set()
    win.team_fields={"group":group,"mode":mode,"values":values,"trust":trust,"config":config,"error":error,"run":run,"choose_reference":choose_reference,"edit_note":edit_note,"open_board":open_board,"open_activity":open_activity,"open_productivity":open_productivity}
    return win
