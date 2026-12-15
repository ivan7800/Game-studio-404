"""Native guided access to the existing Production Readiness adapters."""
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog
import production_readiness as pr

MODES={
    "Resumen del proyecto":("inspect",()),
    "Seguridad y licencias":("audit_source",()),
    "Plan de cumplimiento":("plan_compliance",(("profile","Perfil JSON","file"),)),
    "Rendimiento web":("measure_web",(("profile","Perfil JSON","file"),)),
    "Resistencia web":("test_chaos",(("profile","Perfil JSON","file"),)),
    "Revisar evidencias":("review_evidence",(("version","Versión","text"),("build","SHA-256 del build","text"),("bundle","Paquete EVIDENCE","dir"),("manifest_sha","SHA-256 manifiesto","text"))),
    "Revisar recuperación":("review_recovery",(("bundle","Copia","dir"),("manifest_sha","SHA-256 manifiesto","text"),("restored","Carpeta restaurada","dir"))),
    "Preflight web existente":("review_web",(("folder","Carpeta web relativa","text"),("version","Versión","text"),("bundle","Paquete de aceptación","dir"),("manifest_sha","SHA-256 manifiesto","text"),("quality_id","ID Quality Gate","text"),("playtest_id","ID Playtest","text"))),
}
EXECUTES={"measure_web","test_chaos"}

def execute(project,action,values,output="",*,trusted=False,trust_game=False,home=None):
    if trusted is not True:raise ValueError("Confirma el checkout y evidencias de confianza.")
    spec=next((v for v in MODES.values() if v[0]==action),None)
    if spec is None or set(values)!={f[0] for f in spec[1]}:raise ValueError("Operación o campos inválidos.")
    if action in EXECUTES and trust_game is not True:raise ValueError("Autoriza explícitamente la ejecución del juego.")
    args=dict(values)
    if any(not isinstance(v,str) or not v.strip() for v in args.values()):raise ValueError("Completa los campos requeridos.")
    if "profile" in args:
        with Path(args["profile"]).open("rb") as stream:raw=stream.read(65537)
        if len(raw)>65536:raise ValueError("Perfil demasiado grande.")
        args["profile"]=json.loads(raw)
    if action in EXECUTES:args["trusted"]=True
    if home is not None:args["home"]=home
    result=getattr(pr,action)(project,**args)
    exported=pr.export_report(result,output,**({"home":home} if home is not None else {})) if output else None
    return ("Informe: "+str(exported)+"\n\n" if exported else "")+pr.render(result,"md")

def window(root,project,on_submit):
    win=tk.Toplevel(root);win.title("Production Readiness Center · "+project)
    win.transient(root);win.geometry("690x570");win.minsize(630,550)
    frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Production Readiness Center",style="Section.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Proyecto: "+project+" · OMEGA 2.2 (candidata)",style="Muted.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Elige una revisión. Los informes no autorizan publicación ni certifican GOLD.",wraplength=620).pack(anchor="w",pady=8)
    mode=tk.StringVar(value=next(iter(MODES)))
    ttk.Combobox(frame,textvariable=mode,values=tuple(MODES),state="readonly").pack(fill="x")
    fields=ttk.Frame(frame);fields.pack(fill="x",pady=8);fields.columnconfigure(1,weight=1)
    values={}
    trust=tk.BooleanVar(value=False);game=tk.BooleanVar(value=False);output=tk.StringVar();error=tk.StringVar()
    def choose(var,kind):
        path=(filedialog.askdirectory(parent=win) if kind=="dir" else filedialog.askopenfilename(parent=win,filetypes=[("Perfil JSON","*.json")]))
        if path:var.set(path)
    def refresh(*_):
        for w in fields.winfo_children():w.destroy()
        values.clear();game.set(False)
        action,spec=MODES[mode.get()]
        for i,(key,label,kind) in enumerate(spec):
            v=tk.StringVar(value="." if key=="folder" else "");values[key]=v
            ttk.Label(fields,text=label).grid(row=i,column=0,sticky="w",pady=3)
            ttk.Entry(fields,textvariable=v).grid(row=i,column=1,sticky="ew",padx=5,pady=3)
            if kind!="text":ttk.Button(fields,text="Elegir…",command=lambda v=v,k=kind:choose(v,k)).grid(row=i,column=2)
        game_check.state(["!disabled"] if action in EXECUTES else ["disabled"])
        hint.set("Usa perfiles de ejemplo del directorio examples y adapta sus aserciones." if any(k=="profile" for k,_,_ in spec) else "Completa las referencias del candidato seleccionado.")
    hint=tk.StringVar()
    ttk.Label(frame,textvariable=hint,wraplength=620).pack(anchor="w")
    ttk.Checkbutton(frame,text="Confío en el checkout y las evidencias locales",variable=trust).pack(anchor="w",pady=(8,0))
    game_check=ttk.Checkbutton(frame,text="Autorizo ejecutar el juego local en Chromium",variable=game);game_check.pack(anchor="w")
    out=ttk.Frame(frame);out.pack(fill="x",pady=8)
    ttk.Label(out,text="Exportar (opcional)").pack(side="left")
    ttk.Entry(out,textvariable=output).pack(side="left",fill="x",expand=True,padx=5)
    def save():
        path=filedialog.asksaveasfilename(parent=win,defaultextension=".html",filetypes=[("HTML","*.html"),("JSON","*.json"),("Markdown","*.md")])
        if path:output.set(path)
    ttk.Button(out,text="Elegir…",command=save).pack(side="right")
    ttk.Label(frame,textvariable=error,wraplength=620).pack(anchor="w")
    bottom=ttk.Frame(frame);bottom.pack(fill="x",side="bottom")
    def submit():
        action,spec=MODES[mode.get()];args={k:v.get().strip() for k,v in values.items()}
        if not trust.get():error.set("Confirma el checkout de confianza.");return
        if action in EXECUTES and not game.get():error.set("Autoriza la ejecución del juego.");return
        if any(not v for v in args.values()):error.set("Completa los campos.");return
        destination=output.get().strip()
        allow=game.get()
        if on_submit(mode.get(),lambda:execute(project,action,args,destination,trusted=True,trust_game=allow)):
            win.destroy()
        else:error.set("Hay una operación en curso.")
    ttk.Button(bottom,text="Cancelar",command=win.destroy).pack(side="right")
    run=ttk.Button(bottom,text="Ejecutar revisión",command=submit,style="Accent.TButton");run.pack(side="right",padx=6)
    mode.trace_add("write",refresh);refresh();win.grab_set()
    win.production_fields={"mode":mode,"values":values,"trust":trust,"game":game,"output":output,"error":error,"run":run}
    return win
