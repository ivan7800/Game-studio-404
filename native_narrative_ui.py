"""JSON authoring workbench for Rust agents, conversations, objectives and rules."""
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import native_narrative as model

def open_editor(root,project=None):
    source=filedialog.askopenfilename(parent=root,title='Proyecto Rust original',filetypes=[('JSON','*.json')])
    if not source:return
    try:
        data,digest=model.load_project(source)
        model._scene(data,0)
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:
        messagebox.showerror('Inteligencia y narrativa',str(e),parent=root);return
    index=simpledialog.askinteger('Escena','Índice de escena (desde 0)',minvalue=0,maxvalue=len(data['scenes'])-1,parent=root)
    if index is None:return
    try:scene,objects=model._scene(data,index)
    except (ValueError,TypeError,KeyError) as e:messagebox.showerror('Escena',str(e),parent=root);return
    win=tk.Toplevel(root);win.transient(root);win.title('Intelligence & Narrative Studio 404');win.geometry('920x740');win.minsize(680,500)
    panel=ttk.Frame(win,padding=10);panel.pack(fill='both',expand=True)
    ttk.Label(panel,text='INTELLIGENCE & NARRATIVE STUDIO',style='Section.TLabel').pack(anchor='w')
    ttk.Label(panel,text=f"Escena {index} · {scene['demo']} · modifica un parche JSON, no el original.",wraplength=820).pack(anchor='w')
    info=ttk.Frame(panel);info.pack(fill='x',pady=4)
    agents=ttk.Combobox(info,state='readonly',values=[f"{i} | {str(o.get('name',''))[:60]}" for i,o in objects.items() if o.get('kind')=='Enemy']);agents.pack(side='left',fill='x',expand=True)
    if agents['values']:agents.current(0)
    profiles=ttk.Combobox(info,state='readonly',values=('sentinel','hunter','creature','civilian'),width=12);profiles.pack(side='right',padx=5);profiles.current(0)
    body=ttk.Frame(panel);body.pack(fill='both',expand=True)
    editor=tk.Text(body,wrap='none',undo=True,height=18,bg='#111923',fg='#d6e0e9',insertbackground='white',font=('Consolas',10));editor.pack(side='left',fill='both',expand=True)
    sc=ttk.Scrollbar(body,command=editor.yview);sc.pack(side='right',fill='y');editor.configure(yscrollcommand=sc.set)
    status=tk.StringVar(value='Sin validación nativa');ttk.Label(panel,textvariable=status,wraplength=820).pack(fill='x',pady=5)
    def replace(p):
        editor.delete('1.0','end');editor.insert('1.0',json.dumps(p,ensure_ascii=False,indent=2))
    replace(model.blank())
    def patch():return model.parse_patch(editor.get('1.0','end-1c'))
    def npc():
        if not agents.get():raise ValueError('No hay entidades Enemy para configurar')
        return int(agents.get().split(' | ',1)[0])
    def add_profile():
        p=patch();i=npc()
        if any(a.get('id')==i for a in p['agents']):raise ValueError('Edita el agente ya presente en el parche')
        p['agents'].append({'id':i,'profile':profiles.get(),'overrides':{}});replace(p)
    def template(gdd=False):
        i=npc()
        slot=simpledialog.askinteger('Misión','Flag (0–15). Revisa conflictos con la lógica existente.',minvalue=0,maxvalue=15,parent=win)
        if slot is None:return
        if gdd:
            if project is None:raise ValueError('Selecciona antes un proyecto GAME STUDIO')
            rev=simpledialog.askstring('GDD','ID revisión GDD',parent=win)
            if not rev:return
            level=simpledialog.askstring('GDD','ID nivel GDD',parent=win)
            if not level:return
            p,evidence=model.gdd_mission(project,rev,level,i,slot)
            status.set('GDD '+evidence['revision']+' SHA-256 '+evidence['sha256'])
        else:
            title=simpledialog.askstring('Objetivo','Título (máximo 100 bytes)',parent=win)
            if title is None:return
            intro=simpledialog.askstring('Diálogo','Texto inicial (máximo 320 bytes)',parent=win)
            if intro is None:return
            p=model.mission_patch(i,slot,title,intro)
        if messagebox.askyesno('Plantilla','¿Sustituir el parche en edición? No cambia el proyecto original.',parent=win):replace(p)
    def validate():
        _,r=model.apply(data,index,patch())
        status.set(f"{r['advanced_agents']} agentes · {r['talks']} conversaciones · {r['objectives']} objetivos · {r['rules']} reglas\n"+' | '.join(r['warnings']))
    def save():
        p=patch();model.apply(data,index,p)
        dest=filedialog.asksaveasfilename(parent=win,title='Proyecto derivado nuevo',defaultextension='.json',filetypes=[('JSON','*.json')])
        if not dest:return
        if not messagebox.askyesno('Exportación','Aplica los perfiles a los agentes indicados y añade conversaciones/reglas/objetivos a una copia. ¿Continuar?',parent=win):return
        r=model.export(source,dest,index,p,expected_sha256=digest)
        status.set('Guardado: '+r['path']+' · SHA-256 '+r['sha256']+' · validar con bridge Rust')
    def guarded(fn):
        def call():
            try:fn()
            except (OSError,ValueError,TypeError,KeyError,RecursionError,RuntimeError) as e:messagebox.showerror('Inteligencia y narrativa',str(e),parent=win)
        return call
    bar=ttk.Frame(panel);bar.pack(fill='x')
    for j,(label,fn) in enumerate((('Añadir perfil IA',add_profile),('Plantilla diálogo',lambda:template(False)),('Objetivo desde GDD',lambda:template(True)),('Validar parche',validate),('Exportar variante',save))):
        ttk.Button(bar,text=label,command=guarded(fn)).grid(row=j//3,column=j%3,sticky='ew',padx=2,pady=2)
    for j in range(3):bar.columnconfigure(j,weight=1)
    win.grab_set()
    return win
