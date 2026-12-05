"""Audio profile editor and gain trace; all outputs are outside game repositories."""
import json
import tkinter as tk
from tkinter import ttk,messagebox,simpledialog
import atmosphere as audio, creative, studio, world_builder as world


def open_editor(root,project):
    win=tk.Toplevel(root); win.title('Audio & Atmosphere 404 · '+project); win.geometry('1100x740'); win.minsize(800,550)
    outer=ttk.Frame(win,padding=12); outer.pack(fill='both',expand=True)
    ttk.Label(outer,text='AUDIO & ATMOSPHERE ENGINE',style='Section.TLabel').pack(anchor='w')
    ttk.Label(outer,text='Capas · transiciones · eventos · análisis WAV · simulación de ganancias sin reproducción').pack(anchor='w')
    records=audio.listing(project); state={'parent':None,'saved':None,'index':0}
    chooser=ttk.Combobox(outer,state='readonly'); chooser.pack(fill='x',pady=6)
    def choices(): chooser.configure(values=['Nuevo perfil']+[r['profile']['title']+' · '+r['id'] for r in records])
    choices(); chooser.current(0)
    panes=ttk.Panedwindow(outer,orient='horizontal'); panes.pack(fill='both',expand=True)
    left=ttk.Frame(panes);right=ttk.Frame(panes);panes.add(left,weight=1);panes.add(right,weight=1)
    def editor(parent,label):
        ttk.Label(parent,text=label).pack(anchor='w'); f=ttk.Frame(parent);f.pack(fill='both',expand=True)
        t=tk.Text(f,wrap='word',bg='#101820',fg='#d8e6f4',insertbackground='white',font=('Consolas',10),height=12,undo=True);t.pack(side='left',fill='both',expand=True)
        s=ttk.Scrollbar(f,command=t.yview);s.pack(side='right',fill='y');t.configure(yscrollcommand=s.set);return t
    profile=editor(left,'Perfil sonoro JSON');steps=editor(right,'Secuencia de estados JSON');result=editor(right,'Informe / ganancias');result.configure(state='disabled')
    def put(t,v):t.delete('1.0','end');t.insert('1.0',json.dumps(v,ensure_ascii=False,indent=2))
    def read(t):return json.loads(t.get('1.0','end'))
    def show(v):result.configure(state='normal');put(result,v);result.configure(state='disabled')
    put(profile,audio.template());put(steps,[{'state':s,'ms':750,'listener':None,'events':[]} for s in ('exploration','tension','combat','silence')])
    status=tk.StringVar(value='Borrador nuevo');ttk.Label(outer,textvariable=status,wraplength=950).pack(fill='x',pady=4)
    def guard(fn):
        def go(*args):
            try:return fn(*args)
            except (ValueError,OSError,RuntimeError,KeyError,TypeError) as e:messagebox.showerror('Audio & Atmosphere',str(e),parent=win)
        return go
    def dirty():
        try:return state['saved']!=read(profile)
        except ValueError:return True
    def discard():return not dirty() or messagebox.askyesno('Audio','¿Descartar borrador?',parent=win)
    def choose(_=None):
        i=chooser.current()
        if not discard():chooser.current(state['index']);return
        r=records[i-1] if i else None;d=r['profile'] if r else audio.template();put(profile,d);state.update(parent=r['id'] if r else None,saved=d if r else None,index=i);status.set('Revisión cargada' if r else 'Borrador nuevo')
    chooser.bind('<<ComboboxSelected>>',guard(choose))
    def save():
        r=audio.save(project,read(profile),state['parent']);records.insert(0,r);choices();chooser.current(1);state.update(parent=r['id'],saved=r['profile'],index=1);status.set('Guardado '+r['id']);show(r['validation'])
    def bind():
        maps=world.listing(project)
        if not maps:raise ValueError('Guarda un mapa primero.')
        rev=simpledialog.askstring('Mapa','ID de revisión:\n'+'\n'.join(r['id']+' · '+r['map']['title'][:45] for r in maps[:8]),parent=win)
        if rev:put(profile,audio.bind(project,read(profile),rev));status.set('Mapa vinculado. Ajusta listener en los pasos JSON.')
    def inventory():
        show([{'id':r['id'],'filename':r.get('filename'),'integrity':r['integrity'],'rights':r.get('rights')} for r in creative.inventory(project) if r.get('asset','').rsplit('.',1)[-1] in ('wav','mp3','ogg','flac')])
    def analyze():
        ident=simpledialog.askstring('Analizar audio','ID de recurso de Asset Studio:',parent=win)
        if ident:show(audio.analyze(project,ident))
    def saved():
        if dirty() or not state['parent']:raise ValueError('Guarda la revisión antes de continuar.')
        return state['parent']
    def brief():
        rev=saved();cue=simpledialog.askstring('Brief','ID de la señal/capa:',parent=win)
        if cue:status.set(str(audio.brief(project,rev,cue)))
    buttons=ttk.Frame(outer);buttons.pack(fill='x')
    for i,(label,fn) in enumerate([('Vincular mapa',bind),('Biblioteca audio',inventory),('Analizar WAV',analyze),('Validar',lambda:show(audio.validate(read(profile),project))),('Guardar',save),('Simular ganancias',lambda:show(audio.preview(read(profile),read(steps),project))),('Brief OhMyGame',brief),('Exportar',lambda:status.set(str(audio.export(project,saved()))))]):ttk.Button(buttons,text=label,command=guard(fn)).grid(row=i//4,column=i%4,sticky='ew',padx=2,pady=2)
    for i in range(4):buttons.columnconfigure(i,weight=1)
    win.protocol('WM_DELETE_WINDOW',lambda:win.destroy() if discard() else None)
    return win
