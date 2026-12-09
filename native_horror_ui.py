"""Horror Studio: bounded profiles, editable settings and new scenario export."""
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from native_media import _strict_json
from native_narrative import _scene,load_project
import native_horror as model

def open_editor(root):
    win=tk.Toplevel(root);win.title('HORROR STUDIO 404');win.transient(root);win.geometry('920x740');win.minsize(680,500)
    panel=ttk.Frame(win,padding=10);panel.pack(fill='both',expand=True)
    ttk.Label(panel,text='HORROR STUDIO 404 · RUST ENGINE',style='Section.TLabel').pack(anchor='w')
    ttk.Label(panel,text='Cordura, linterna, amenazas y luces. Las estimaciones no simulan una partida.',wraplength=790).pack(anchor='w')
    top=ttk.Frame(panel);top.pack(fill='x',pady=5)
    preset=tk.StringVar(value='cosmic');count=tk.StringVar(value='3');threat=tk.BooleanVar(value=False)
    ttk.Combobox(top,textvariable=preset,values=model.PRESETS,state='readonly',width=15).pack(side='left')
    ttk.Combobox(top,textvariable=count,values=('2','3','4'),state='readonly',width=4).pack(side='left',padx=6)
    ttk.Checkbutton(top,text='Añadir amenaza hostil',variable=threat).pack(side='left')
    state={'source':None,'sha':None,'index':None,'project':None}
    label=tk.StringVar(value='Sin proyecto original; puedes generar escenarios nuevos.')
    ttk.Label(panel,textvariable=label,wraplength=790).pack(fill='x')
    body=ttk.Frame(panel);body.pack(fill='both',expand=True)
    editor=tk.Text(body,wrap='none',undo=True,bg='#111923',fg='#d6e0e9',insertbackground='white',font=('Consolas',10));editor.pack(side='left',fill='both',expand=True)
    scroll=ttk.Scrollbar(body,command=editor.yview);scroll.pack(side='right',fill='y');editor.configure(yscrollcommand=scroll.set)
    status=tk.StringVar(value='Pendiente de validación nativa');ttk.Label(panel,textvariable=status,wraplength=790).pack(fill='x',pady=6)
    def replace(data):
        editor.delete('1.0','end');editor.insert('1.0',json.dumps(data,ensure_ascii=False,indent=2))
    def select_preset():
        if not messagebox.askyesno('Preset','¿Reemplazar los ajustes en edición por el preset? No modifica archivos.',parent=win):return
        replace({**model.preset(preset.get()),'lights':{}})
    replace({**model.preset(preset.get()),'lights':{}})
    def values():
        raw=editor.get('1.0','end-1c')
        if len(raw.encode('utf-8'))>128*1024:raise ValueError('Ajustes demasiado grandes')
        d=_strict_json(raw)
        if not isinstance(d,dict) or set(d)!={'horror','environment','lights'}:raise ValueError('Campos de ajustes incorrectos')
        model.validate_settings(d['horror']);model.validate_environment(d['environment'])
        return d
    def select_project():
        source=filedialog.askopenfilename(parent=win,title='Proyecto Rust existente',filetypes=[('JSON','*.json')])
        if not source:return
        p,sha=load_project(source);_scene(p,0)
        index=simpledialog.askinteger('Escena Horror','Índice (desde 0)',minvalue=0,maxvalue=len(p['scenes'])-1,parent=win)
        if index is None:return
        s,objects=_scene(p,index)
        if s['demo']!='Horror':raise ValueError('La escena seleccionada no es Horror')
        if not messagebox.askyesno('Cargar','¿Cargar los ajustes de la escena y sustituir el borrador del panel?',parent=win):return
        base=model.preset(preset.get())
        # Settings may be partial (serde default); fill omitted fields with Rust defaults.
        defaults=model.preset('cosmic')['horror'];defaults.update(s.get('horror') or {})
        lights={str(i):o.get('light') or {'intensity':7000.,'range':10.} for i,o in objects.items() if o.get('kind')=='Light'}
        replace({'horror':defaults,'environment':s.get('environment') or base['environment'],'lights':lights})
        state.update(source=source,sha=sha,index=index,project=p)
        label.set('Escena '+str(index)+' · '+s['title']+' · '+str(len(lights))+' luces')
    def validate():
        d=values()
        if state['project'] is not None:
            _,r=model.configure(state['project'],state['index'],d['horror'],d['environment'],d['lights'])
            status.set(str(r['potential_beacons'])+' · '+str(r['budget'])+' · '+' | '.join(r['warnings']))
        else:
            if d['lights']!={}:raise ValueError('Selecciona un proyecto para editar IDs de luz')
            status.set(str(model.budget(d['horror'])))
    def target():
        return filedialog.asksaveasfilename(parent=win,title='Proyecto Horror nuevo (sin sobrescribir)',defaultextension='.json',filetypes=[('JSON','*.json')])
    def scenario():
        if not messagebox.askyesno('Escenario nuevo','Usa el preset de la lista, número de salas y amenaza. No usa el JSON editado. ¿Continuar?',parent=win):return
        dest=target()
        if dest:
            r=model.export_scenario(dest,preset.get(),int(count.get()),threats=threat.get())
            status.set('Nuevo escenario: '+r['path']+' · '+str(r['relics'])+' reliquias · validar con bridge Rust')
    def variant():
        if state['source'] is None:raise ValueError('Abre primero un proyecto Horror')
        d=values();model.configure(state['project'],state['index'],d['horror'],d['environment'],d['lights'])
        dest=target()
        if dest:
            r=model.export_variant(state['source'],dest,state['index'],d['horror'],d['environment'],d['lights'],expected_sha256=state['sha'])
            status.set('Variante: '+r['path']+' · SHA-256 '+r['sha256']+' · validar con bridge Rust')
    def guard(fn):
        def call():
            try:fn()
            except (OSError,ValueError,TypeError,KeyError,RecursionError,RuntimeError) as e:messagebox.showerror('Horror Studio',str(e),parent=win)
        return call
    bar=ttk.Frame(panel);bar.pack(fill='x')
    for j,(label,fn) in enumerate((('Cargar preset',select_preset),('Abrir proyecto Horror',select_project),('Validar ajustes',validate),('Generar escenario',scenario),('Exportar variante',variant))):
        ttk.Button(bar,text=label,command=guard(fn)).grid(row=j//3,column=j%3,sticky='ew',padx=2,pady=2)
    for j in range(3):bar.columnconfigure(j,weight=1)
    win.grab_set();return win
