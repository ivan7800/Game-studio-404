"""KANBAN-404: read-only projection of the existing TEAM handoffs and Agent Engine queue.

No new persistence, drag/drop transitions, task approval or provider calls.
The existing command-center forms and adapters validate any subsequent operation.
"""
import tkinter as tk
from tkinter import ttk
import studio
import team404 as team
import team404_picker as picker

COLUMNS=("Borradores","Pendientes","Trabajo","Revisión","Cerradas")
LANES={"draft":"Borradores","pending":"Pendientes","approved":"Trabajo",
       "in_progress":"Trabajo","review":"Revisión","completed":"Cerradas","cancelled":"Cerradas"}
STATES={"draft":"Borrador","pending":"Pendiente","approved":"Aprobada",
        "in_progress":"En curso","review":"En revisión","completed":"Completada","cancelled":"Cancelada"}
ROLES=("Todos",*(r.upper() for r in team.ORDER))

def snapshot(project,*,home=studio.HOME):
    rows=picker.rows(project,"handoff","show",home=home)
    return {"project":project,"rows":rows,"counts":{k:sum(r["state"]==k for r in rows) for k in STATES},
            "scope":"LOCAL_HANDOFF_QUEUE_SNAPSHOT","acceptance_verified":False}

def lanes(rows,role="Todos",query=""):
    if role not in ROLES:raise ValueError("Rol desconocido")
    result={k:[] for k in COLUMNS}
    q=query.strip().casefold()
    for row in rows:
        if role!="Todos" and row["category"]!=role:continue
        if q not in " ".join(str(x) for x in row.values()).casefold():continue
        result[LANES[row["state"]]].append(row)
    return result

def actions(row):
    # Navigation only. QA and Release drafts are never dispatched from this board.
    result=["show"]
    role=row["category"].lower();state=row["state"]
    if state=="draft" and role in ("director","architect","developer"):result.append("stage")
    if state=="completed" and role in ("director","architect"):result.append("transfer")
    if state=="completed" and role=="developer":result.append("candidate")
    if state=="approved" and role=="developer":result.append("codex-plan")
    if state in ("review","completed","cancelled") and row["task_id"]:result.append("record-task")
    return result

ACTION_LABELS={"show":"Consultar transferencia","stage":"Preparar creación pendiente",
               "transfer":"Preparar siguiente transferencia","candidate":"Preparar candidata QA",
               "codex-plan":"Revisar plan Codex","record-task":"Registrar resultado"}

def window(parent,project,*,home=studio.HOME):
    win=tk.Toplevel(parent);win.title("KANBAN-404 · "+project);win.transient(parent)
    win.geometry("1100x610");win.minsize(800,460)
    frame=ttk.Frame(win,padding=12);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="KANBAN-404 / COLA DE TRABAJO",style="Brand.TLabel").pack(anchor="w")
    ttk.Label(frame,text=project,style="Section.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Estados declarados de la cola local. Aprobada no significa ejecutada; completada no significa verificada.",wraplength=950).pack(anchor="w")
    tools=ttk.Frame(frame);tools.pack(fill="x",pady=8)
    role=tk.StringVar(value="Todos");query=tk.StringVar()
    ttk.Combobox(tools,textvariable=role,values=ROLES,state="readonly",width=15).pack(side="left")
    ttk.Entry(tools,textvariable=query).pack(side="left",fill="x",expand=True,padx=6)
    status=tk.StringVar()
    board=ttk.Frame(frame);board.pack(fill="both",expand=True)
    trees={};titles={};data={};current=[];selected=[];result=[]
    detail=tk.StringVar(value="Selecciona una tarea para consultar sus referencias.")
    action=tk.StringVar(value=ACTION_LABELS["show"])
    def choose(tree):
        ids=tree.selection()
        if not ids:return
        for other in trees.values():
            if other is not tree:other.selection_remove(*other.selection())
        row=data[ids[0]];selected[:]=[row]
        detail.set(row["category"]+" · "+STATES[row["state"]]+" · "+row["detail"][:600]+"\nCommit: "+row["commit"]+" | Ref: "+row["ref"])
        options=[ACTION_LABELS[k] for k in actions(row)];menu.configure(values=options);action.set(options[0])
    for i,name in enumerate(COLUMNS):
        board.columnconfigure(i,weight=1,uniform="kanban")
        panel=ttk.Frame(board,style="Card.TFrame",padding=5);panel.grid(row=0,column=i,sticky="nsew",padx=2)
        titles[name]=tk.StringVar(value=name)
        ttk.Label(panel,textvariable=titles[name],style="Brand.TLabel").pack(anchor="w",pady=4)
        tree=ttk.Treeview(panel,columns=("role","state","goal"),show="headings",selectmode="browse",height=9)
        for k,label,w in (("role","Agente",75),("state","Estado",75),("goal","Objetivo",115)):
            tree.heading(k,text=label);tree.column(k,width=w,minwidth=38,stretch=k=="goal")
        tree.pack(side="left",fill="both",expand=True)
        scroll=ttk.Scrollbar(panel,command=tree.yview);scroll.pack(side="right",fill="y");tree.configure(yscrollcommand=scroll.set)
        tree.bind("<<TreeviewSelect>>",lambda _,t=tree:choose(t));trees[name]=tree
    board.rowconfigure(0,weight=1)
    ttk.Label(frame,textvariable=status,style="Muted.TLabel",wraplength=950).pack(anchor="w",pady=4)
    ttk.Label(frame,textvariable=detail,wraplength=950).pack(anchor="w",pady=5)
    footer=ttk.Frame(frame);footer.pack(fill="x")
    menu=ttk.Combobox(footer,textvariable=action,state="readonly",values=(ACTION_LABELS["show"],),width=30);menu.pack(side="left")
    def render(*_):
        selected.clear();data.clear();detail.set("Selecciona una tarea para consultar sus referencias.")
        grouped=lanes(current,role.get(),query.get())
        for name,tree in trees.items():
            tree.delete(*tree.get_children());titles[name].set(name+" · "+str(len(grouped[name])))
            for row in grouped[name]:
                data[row["ref"]]=row
                tree.insert("","end",iid=row["ref"],values=(row["category"],STATES[row["state"]],row["detail"][:100]))
        status.set(str(sum(map(len,grouped.values())))+" de "+str(len(current))+" referencias locales. QA/Release: borradores manuales, no ejecución automática.")
    def reload():
        try:current[:]=snapshot(project,home=home)["rows"];render()
        except (ValueError,OSError,RuntimeError,TypeError,KeyError,RecursionError) as exc:
            current.clear();render();status.set("No se pudo leer la cola: "+str(exc))
    def accept():
        if not selected:return
        row=selected[0];key=next((k for k,v in ACTION_LABELS.items() if v==action.get()),None)
        if key in actions(row):result.append((key,row));win.destroy()
    ttk.Button(tools,text="Actualizar",command=reload).pack(side="right")
    ttk.Button(footer,text="Cerrar",command=win.destroy).pack(side="right")
    ttk.Button(footer,text="Abrir operación",command=accept,style="Accent.TButton").pack(side="right",padx=5)
    role.trace_add("write",render);query.trace_add("write",render);reload()
    win.kanban_fields={"trees":trees,"role":role,"query":query,"reload":reload,"choose":choose,"action":action,"accept":accept,"status":status}
    win.grab_set();parent.wait_window(win)
    if parent.winfo_exists():parent.grab_set()
    return result[0] if result else None
