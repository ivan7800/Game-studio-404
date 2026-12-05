"""Tabbed GDD editor for the desktop shell."""
import json
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import designer


def open_editor(root,project,task):
    win=tk.Toplevel(root); win.transient(root); win.grab_set(); win.title('Professional Game Designer — '+project); win.geometry('960x720'); win.minsize(680,500)
    outer=ttk.Frame(win,padding=10); outer.pack(fill='both',expand=True)
    ttk.Label(outer,text='GAME DESIGN DOCUMENT · '+project,style='Section.TLabel').pack(anchor='w')
    ttk.Label(outer,text='Edita cada sección; las revisiones guardadas no se sobrescriben. El ejemplo es ficticio.').pack(anchor='w',pady=4)
    records=designer.listing(project); choices=['Nuevo ejemplo editable']+[r['id']+' | '+r['design']['title'][:45] for r in records]
    selector=ttk.Combobox(outer,values=choices,state='readonly'); selector.current(0); selector.pack(fill='x',pady=4)
    notebook=ttk.Notebook(outer); notebook.pack(fill='both',expand=True)
    editors={}; groups={'Concepto':designer.TOP[:9], 'Mecánicas':('mechanics',),'Enemigos':('enemies',),'Jefes':('bosses',),'Niveles':('levels',),'Capítulos':('chapters',)}
    for label,fields in groups.items():
        frame=ttk.Frame(notebook,padding=4); notebook.add(frame,text=label)
        ttk.Label(frame,text='JSON editable · '+', '.join(fields),wraplength=800).pack(anchor='w',pady=4)
        pane=ttk.Frame(frame); pane.pack(fill='both',expand=True)
        edit=tk.Text(pane,wrap='word',font=('Consolas',11),undo=True); edit.pack(side='left',fill='both',expand=True)
        sc=ttk.Scrollbar(pane,command=edit.yview); sc.pack(side='right',fill='y'); edit.configure(yscrollcommand=sc.set); editors[label]=edit
    state={'index':0,'parent':None,'saved':None}; status=tk.StringVar(); ttk.Label(outer,textvariable=status,wraplength=850).pack(fill='x',pady=6)
    def data():
        result={}
        for label,fields in groups.items():
            v=json.loads(editors[label].get('1.0','end-1c'))
            if len(fields)==1: result[fields[0]]=v
            else:
                if not isinstance(v,dict) or set(v)!=set(fields): raise ValueError('Campos de concepto inválidos.')
                result.update(v)
        return result
    def fill(d):
        for label,fields in groups.items():
            e=editors[label]; e.delete('1.0','end'); e.insert('1.0',json.dumps(d[fields[0]] if len(fields)==1 else {k:d[k] for k in fields},ensure_ascii=False,indent=2)); e.edit_reset(); e.edit_modified(False)
    def choose(event=None):
        i=selector.current()
        if any(e.edit_modified() for e in editors.values()) and not messagebox.askyesno('GDD','¿Descartar cambios sin guardar?',parent=win): selector.current(state['index']); return
        r=records[i-1] if i>0 else None; state.update(index=i,parent=r['id'] if r else None,saved=r); fill(r['design'] if r else designer.template()); status.set('Revisión '+r['id'] if r else 'Ejemplo nuevo · no guardado')
    def validate():
        check=designer.validate(data()); status.set(check['status']+' · '+str(check['counts'])+' · '+('; '.join(check['warnings']) or 'Sin advertencias estructurales.')); return check
    def guard(fn):
        def execute():
            try:fn()
            except (ValueError,RuntimeError,OSError,KeyError) as e:messagebox.showerror('GDD',str(e),parent=win)
        return execute
    def save():
        d=data(); r=designer.save(project,d,state['parent']); records.insert(0,r); choices.insert(1,r['id']+' | '+r['design']['title'][:45]); selector.configure(values=choices); selector.current(1); state.update(index=1,parent=r['id'],saved=r); fill(d); status.set('Guardada revisión '+r['id']+' · '+r['validation']['status'])
    def saved():
        r=state['saved']
        if r is None or designer.canonical(data())!=designer.canonical(r['design']): raise ValueError('Guarda una revisión antes de exportar o transferir.')
        return r['id']
    def export(): status.set(str(designer.export(project,saved())))
    def campaign():
        rev=saved(); goal=simpledialog.askstring('Factory','Objetivo concreto de implementación:',parent=win)
        if not goal:return
        criteria=simpledialog.askstring('Factory','Criterios verificables de aceptación:',parent=win)
        if not criteria:return
        if not messagebox.askyesno('Factory','Se creará una campaña DRAFT, sin ejecutar Codex ni publicar. ¿Continuar?',parent=win):return
        win.destroy(); task('Creando campaña desde GDD…',lambda:json.dumps(designer.campaign(project,rev,goal,criteria),ensure_ascii=False,indent=2))
    def brief():
        rev=saved(); section=simpledialog.askstring('Brief','Sección: enemies, bosses o levels',parent=win)
        if not section:return
        if section not in ('enemies','bosses','levels'):raise ValueError('Sección inválida.')
        item=simpledialog.askstring('Brief','ID: '+', '.join(x['id'] for x in state['saved']['design'][section]),parent=win)
        if item:status.set(str(designer.brief(project,rev,section,item)))
    bar=ttk.Frame(outer); bar.pack(fill='x')
    for label,fn in [('Validar estructura',validate),('Guardar revisión',save),('Exportar GDD',export),('Crear campaña Factory',campaign),('Brief artístico',brief)]:ttk.Button(bar,text=label,command=guard(fn)).pack(side='left',padx=2)
    def close():
        if any(e.edit_modified() for e in editors.values()) and not messagebox.askyesno('GDD','¿Cerrar y descartar cambios sin guardar?',parent=win):return
        win.destroy()
    win.protocol('WM_DELETE_WINDOW',close); selector.bind('<<ComboboxSelected>>',choose); choose(); return win
