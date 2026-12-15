"""Read-only local reference browser for TEAM-404.

Selections are navigation aids, not acceptance. Existing adapters revalidate on use.
Bounded, project-specific, no provider calls, no queue or memory modifications.
"""
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, simpledialog
import agents
import omega_evidence as evidence
import omega_qa
import studio
import team404 as team
import team404_handoff as handoff
import team404_memory as memory

MAX_ITEMS=200

def require(ok,message):
    if not ok:raise ValueError(message)

def records(project,home,name,limit):
    root=evidence.directory(team.location(project,home))
    p=root/name
    if not p.exists() and not p.is_symlink():return []
    p=evidence.directory(p)
    result=[]
    for f in p.iterdir():
        require(len(result)<MAX_ITEMS,"Demasiadas referencias para este selector; usa el campo manual")
        require(f.suffix==".json" and omega_qa.hex_digest(f.stem,64),"Inventario local incompatible")
        raw=evidence.file_bytes(p,f.name,limit)
        require(team.sha(raw)==f.stem,"Referencia modificada")
        row=json.loads(raw)
        require(isinstance(row,dict) and row.get("project")==project and raw==evidence.canonical(row),
                "Referencia de otro proyecto o formato incompatible")
        result.append((f.stem,row))
    return sorted(result,key=lambda x:x[0])

def queue_index(project,home):
    result={}
    for task in handoff.queue_items(project,home):
        goal=task.get("goal")
        if not isinstance(goal,str) or not goal.startswith("HANDOFF-404 SHA256 "):continue
        ref=goal.split("\n",1)[0].removeprefix("HANDOFF-404 SHA256 ")
        require(omega_qa.hex_digest(ref,64) and ref not in result,"Cola de transferencias incompatible")
        result[ref]=task
    return result

def rows(project,kind,action,role="",*,home=studio.HOME):
    home=memory.project_home(project,home)
    result=[]
    if kind=="handoff":
        tasks=queue_index(project,home)
        for ref,_ in records(project,home,"handoffs",handoff.MAX_RECORD):
            record=handoff.load(project,ref,home=home)
            task=tasks.get(ref)
            state="draft"
            ident=""
            if task is not None:
                require(task["project"]==project and task["role"]==team.MAPPING[record["role"]]
                        and task["base_commit"]==record["base_commit"]
                        and task["goal"]==handoff.queue_goal(record,ref)
                        and task["state"] in agents.TRANSITIONS,"Tarea vinculada incompatible")
                state=task["state"];ident=task["id"]
            agent=record["role"]
            if action=="transfer" and (agent!=handoff.PREVIOUS.get(role) or state!="completed"):continue
            if action=="candidate" and (agent!="developer" or state!="completed"):continue
            if action in ("codex-plan","codex-run") and (agent!="developer" or state!="approved"):continue
            if action in ("record-task","record-run") and state not in ("review","completed","cancelled"):continue
            if action=="stage" and agent not in handoff.STAGEABLE:continue
            result.append({"ref":ref,"task_id":ident,"category":agent.upper(),"state":state,
                           "detail":record["goal"],"commit":record["base_commit"]})
    elif kind=="candidate":
        for ref,row in records(project,home,"candidates",65536):
            build=row.get("build_identity")
            require(type(row.get("schema")) is int and row["schema"]==1
                    and omega_qa.hex_digest(row.get("candidate_commit"),40) and isinstance(build,dict)
                    and omega_qa.hex_digest(build.get("sha256"),64),"Candidata incompatible")
            result.append({"ref":ref,"category":"QA / WEB","state":"saved · revalidate",
                           "detail":"Build "+build["sha256"][:12],"commit":row["candidate_commit"]})
    elif kind=="event":
        allowed={"decision":("TASK_SNAPSHOT","QA_REVIEW","SWARM_REVIEW"),
                 "lesson":("DECISION",),"apply":("LESSON_PROPOSAL",)}.get(action,())
        for row in reversed(memory.entries(project,home)):
            if row["kind"] not in allowed:continue
            p=row["payload"]
            detail=p.get("summary_untrusted") or p.get("note_untrusted") or p.get("text_untrusted") or p.get("status") or p.get("assessment") or ""
            result.append({"ref":row["event_ref"],"category":row["kind"],"state":row["recorded_utc"][:19],
                           "detail":str(detail),"before":p.get("before_sha256",""),"commit":p.get("candidate_commit",p.get("base_commit",""))})
            require(len(result)<=MAX_ITEMS,"Demasiados resultados; usa referencia manual")
    else:raise ValueError("Tipo de selector desconocido")
    return result

def select(parent,items):
    """Explicit selection; cancellation never changes fields."""
    win=tk.Toplevel(parent);win.title("Seleccionar referencia local");win.transient(parent)
    win.geometry("850x430");win.minsize(630,340)
    frame=ttk.Frame(win,padding=12);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Referencias del proyecto",style="Section.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Estados locales; se revalidan al ejecutar. No constituyen aceptación.",wraplength=790).pack(anchor="w")
    search=tk.StringVar()
    ttk.Entry(frame,textvariable=search).pack(fill="x",pady=6)
    body=ttk.Frame(frame);body.pack(fill="both",expand=True)
    tree=ttk.Treeview(body,columns=("role","state","commit","goal"),show="headings",selectmode="browse")
    for key,label,width in (("role","Tipo / rol",135),("state","Estado",140),("commit","Commit",95),("goal","Objetivo / referencia",360)):
        tree.heading(key,text=label);tree.column(key,width=width,minwidth=70,stretch=key=="goal")
    tree.pack(side="left",fill="both",expand=True)
    scroll=ttk.Scrollbar(body,command=tree.yview);scroll.pack(side="right",fill="y");tree.configure(yscrollcommand=scroll.set)
    selected=[];by_ref={x["ref"]:x for x in items}
    status=tk.StringVar()
    def refresh(*_):
        tree.delete(*tree.get_children())
        q=search.get().casefold().strip()
        for row in items:
            if q not in " ".join(str(v) for v in row.values()).casefold():continue
            tree.insert("","end",iid=row["ref"],values=(row["category"],row["state"],row.get("commit","")[:10],row["detail"][:180]))
        status.set(str(len(tree.get_children()))+" referencias visibles")
    def accept(*_):
        ids=tree.selection()
        if ids:selected.append(by_ref[ids[0]]);win.destroy()
    bottom=ttk.Frame(frame);bottom.pack(fill="x",pady=5)
    ttk.Label(bottom,textvariable=status).pack(side="left")
    ttk.Button(bottom,text="Cancelar",command=win.destroy).pack(side="right")
    ttk.Button(bottom,text="Seleccionar",command=accept,style="Accent.TButton").pack(side="right",padx=4)
    tree.bind("<Double-1>",accept);search.trace_add("write",refresh);refresh()
    win.reference_fields={"tree":tree,"search":search,"accept":accept}
    win.grab_set();parent.wait_window(win)
    if parent.winfo_exists():parent.grab_set()
    return selected[0] if selected else None

class NoteDialog(simpledialog.Dialog):
    def __init__(self,parent,initial=None):
        self.initial=initial or {};self.result=None
        super().__init__(parent,title="Nota de transferencia")
    def body(self,master):
        self.fields={}
        for i,(key,label) in enumerate((("done","Realizado"),("resources","Recursos (uno por línea, opcional)"),
                                         ("pending","Pendiente"),("check_first","Primera comprobación"))):
            ttk.Label(master,text=label).grid(row=i,column=0,sticky="nw",pady=4)
            t=tk.Text(master,width=52,height=3,wrap="word")
            value=self.initial.get(key,"")
            t.insert("1.0","\n".join(value) if key=="resources" and isinstance(value,list) else str(value))
            t.grid(row=i,column=1,sticky="ew",pady=4);self.fields[key]=t
        self.error=tk.StringVar();ttk.Label(master,textvariable=self.error,wraplength=500).grid(row=4,column=0,columnspan=2,sticky="w")
        return self.fields["done"]
    def validate(self):
        raw={k:t.get("1.0","end-1c") for k,t in self.fields.items()}
        raw["resources"]=[x.strip() for x in raw["resources"].splitlines() if x.strip()]
        try:self.normalized=handoff.normalized_note(raw)
        except (ValueError,TypeError) as exc:self.error.set(str(exc));return False
        return True
    def apply(self):self.result=self.normalized
