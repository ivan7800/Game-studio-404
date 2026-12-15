"""Native guided project wizard and offline Academy. No automatic external execution."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import experience

def wizard(root,on_submit):
    win=tk.Toplevel(root);win.title("Nuevo videojuego · Experience 404")
    win.transient(root);win.resizable(True,True)
    outer=ttk.Frame(win,padding=20);outer.pack(fill="both",expand=True)
    outer.columnconfigure(1,weight=1)
    ttk.Label(outer,text="Crea tu primer proyecto",style="Section.TLabel").grid(row=0,column=0,columnspan=3,sticky="w")
    ttk.Label(outer,text="1. Elige la plantilla   2. Define tu objetivo   3. Crea y abre Godot",wraplength=500).grid(row=1,column=0,columnspan=3,sticky="w",pady=(4,14))
    name=tk.StringVar(value="Mi juego 404")
    parent=tk.StringVar(value="")
    profile=tk.StringVar(value=experience.PROFILES["horror"])
    genre=tk.StringVar(value=experience.GENRES["terror"])
    duration=tk.StringVar(value=experience.DURATIONS["short"])
    targets={k:tk.BooleanVar(value=k=="windows") for k in experience.PLATFORMS}
    ttk.Label(outer,text="Nombre").grid(row=2,column=0,sticky="w",pady=4)
    name_entry=ttk.Entry(outer,textvariable=name,width=38);name_entry.grid(row=2,column=1,columnspan=2,sticky="ew",pady=4)
    ttk.Label(outer,text="Carpeta padre").grid(row=3,column=0,sticky="w",pady=4)
    ttk.Entry(outer,textvariable=parent).grid(row=3,column=1,sticky="ew",padx=(0,5),pady=4)
    def browse():
        p=filedialog.askdirectory(parent=win,title="Carpeta donde crear el nuevo proyecto")
        if p:parent.set(p)
    ttk.Button(outer,text="Elegir…",command=browse).grid(row=3,column=2,sticky="ew")
    for row,label,var,values in ((4,"Plantilla",profile,experience.PROFILES),(5,"Género objetivo",genre,experience.GENRES),(6,"Duración objetivo",duration,experience.DURATIONS)):
        ttk.Label(outer,text=label).grid(row=row,column=0,sticky="w",pady=4)
        ttk.Combobox(outer,textvariable=var,values=tuple(values.values()),state="readonly").grid(row=row,column=1,columnspan=2,sticky="ew",pady=4)
    ttk.Label(outer,text="Plataformas objetivo").grid(row=7,column=0,sticky="nw",pady=4)
    target_frame=ttk.Frame(outer);target_frame.grid(row=7,column=1,columnspan=2,sticky="ew")
    for i,(k,label) in enumerate(experience.PLATFORMS.items()):
        ttk.Checkbutton(target_frame,text=label,variable=targets[k]).grid(row=i//2,column=i%2,sticky="w",padx=4,pady=2)
    hint=tk.StringVar(value="HORROR LAB: demostrador jugable. Las otras plantillas son escenas básicas.")
    ttk.Label(outer,textvariable=hint,wraplength=540,style="Muted.TLabel").grid(row=8,column=0,columnspan=3,sticky="ew",pady=(12,5))
    ttk.Label(outer,text="Se crearán archivos locales, presets de exportación y START-HERE.md. No se instalará Godot, no se publicará ni se generará una campaña completa.",wraplength=540).grid(row=9,column=0,columnspan=3,sticky="ew",pady=5)
    error=tk.StringVar()
    ttk.Label(outer,textvariable=error,wraplength=540).grid(row=10,column=0,columnspan=3,sticky="ew")
    buttons=ttk.Frame(outer);buttons.grid(row=11,column=0,columnspan=3,sticky="e",pady=(10,0))
    def key(table,value):return next(k for k,v in table.items() if v==value)
    def submit():
        try:
            if not parent.get().strip():raise ValueError("Elige una carpeta padre.")
            args=(parent.get(),name.get(),key(experience.PROFILES,profile.get()),key(experience.GENRES,genre.get()),key(experience.DURATIONS,duration.get()),[k for k,v in targets.items() if v.get()])
            p=experience.plan(*args)
            if on_submit(args,p):win.destroy()
            else:error.set("Hay una operación en curso. Inténtalo cuando termine.")
        except (ValueError,OSError) as exc:error.set(str(exc))
    ttk.Button(buttons,text="Cancelar",command=win.destroy).pack(side="right",padx=(6,0))
    create=ttk.Button(buttons,text="Crear proyecto",command=submit,style="Accent.TButton");create.pack(side="right")
    win.grab_set();name_entry.focus_set()
    # Accessible to the real Tk smoke harness; no hidden network or execution.
    win.experience_fields={"name":name,"parent":parent,"profile":profile,"genre":genre,"duration":duration,"platforms":targets,"error":error,"create":create}
    return win

def academy(root):
    try:courses=experience.load_courses()
    except (ValueError,OSError) as exc:
        messagebox.showerror("404 Academy",str(exc),parent=root);return None
    win=tk.Toplevel(root);win.title("404 Academy · Aprende a crear")
    win.geometry("920x620");win.minsize(620,420)
    frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="404 Academy",style="Section.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Guía sin conexión · empieza por el curso 1 o busca una tarea.",wraplength=650).pack(anchor="w",pady=(3,8))
    tools=ttk.Frame(frame);tools.pack(fill="x")
    query=tk.StringVar();category=tk.StringVar(value="Todos")
    ttk.Label(tools,text="Buscar").pack(side="left")
    ttk.Entry(tools,textvariable=query).pack(side="left",fill="x",expand=True,padx=6)
    ttk.Combobox(tools,textvariable=category,values=("Todos","Inicio","Producción","Calidad"),state="readonly",width=14).pack(side="left")
    panes=ttk.Panedwindow(frame,orient="horizontal");panes.pack(fill="both",expand=True,pady=8)
    left=ttk.Frame(panes);right=ttk.Frame(panes);panes.add(left,weight=1);panes.add(right,weight=3)
    listing=tk.Listbox(left,exportselection=False,width=30,height=12);listing.pack(side="left",fill="both",expand=True)
    ls=ttk.Scrollbar(left,command=listing.yview);ls.pack(side="right",fill="y");listing.configure(yscrollcommand=ls.set)
    body=tk.Text(right,wrap="word",state="disabled",padx=10,pady=10);body.pack(side="left",fill="both",expand=True)
    scroll=ttk.Scrollbar(right,command=body.yview);scroll.pack(side="right",fill="y");body.configure(yscrollcommand=scroll.set)
    count=tk.StringVar();ttk.Label(frame,textvariable=count).pack(anchor="w")
    visible=[]
    def select(event=None):
        indices=listing.curselection()
        content=experience.course_text(visible[indices[0]]) if indices else "Sin cursos que coincidan. Cambia la búsqueda."
        body.configure(state="normal");body.delete("1.0","end");body.insert("1.0",content);body.configure(state="disabled")
    def refresh(*_):
        visible[:]=experience.search_courses(courses,query.get(),category.get())
        listing.delete(0,"end")
        for c in visible:listing.insert("end",c["title"])
        if visible:listing.selection_set(0)
        count.set(f"{len(visible)} de {len(courses)} cursos");select()
    listing.bind("<<ListboxSelect>>",select);query.trace_add("write",refresh);category.trace_add("write",refresh)
    ttk.Button(frame,text="Cerrar",command=win.destroy).pack(anchor="e")
    refresh()
    win.academy_fields={"query":query,"category":category,"listing":listing,"body":body,"count":count}
    return win
