"""Local plan inspector and approved export handoff."""
import json
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import designer, director


def open_editor(root,project,task):
    win=tk.Toplevel(root); win.title('Game Director 404 — '+project); win.geometry('900x720')
    frame=ttk.Frame(win,padding=12); frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='Director de producción · GDD → prototipo',style='Section.TLabel').pack(anchor='w')
    ttk.Label(frame,text='Selecciona una revisión GDD. Las revisiones únicas se resuelven automáticamente; elige las ambiguas en el JSON.',wraplength=840).pack(anchor='w')
    revisions=designer.listing(project); options=[r['id']+' · '+r['design']['title'] for r in revisions]
    selection=tk.StringVar(value=options[0] if options else '')
    ttk.Combobox(frame,state='readonly',values=options,textvariable=selection).pack(fill='x',pady=4)
    text=tk.Text(frame,height=10,wrap='word'); text.pack(fill='both',expand=True); text.insert('1.0',json.dumps(director.defaults(),indent=2))
    ttk.Label(frame,text='Plan / informe (las operaciones no consumen créditos ni publican)').pack(anchor='w')
    report=tk.Text(frame,height=13,wrap='word'); report.pack(fill='both',expand=True)
    plan=tk.StringVar(); ttk.Entry(frame,textvariable=plan).pack(fill='x',pady=4)
    def display(value):
        report.delete('1.0','end'); report.insert('1.0',json.dumps(value,ensure_ascii=False,indent=2))
    def args():
        if not selection.get(): raise ValueError('Crea primero un GDD en Game Designer.')
        return selection.get().split(' · ',1)[0],json.loads(text.get('1.0','end'))
    def check():
        try: display(director.inspect(project,*args()))
        except Exception as e: messagebox.showerror('Director',str(e),parent=win)
    def freeze():
        try:
            r=director.create(project,*args()); plan.set(r['id']); display(r)
        except Exception as e: messagebox.showerror('Director',str(e),parent=win)
    def export():
        try:
            ident=plan.get().strip(); r=director.load(project,ident); review=False
            if r['snapshot']['rights_review_required']:
                review=messagebox.askyesno('Derechos','¿Has revisado las condiciones de uso de todos los recursos?',parent=win)
                if not review:return
            win.destroy(); task('Exportando plan Director…',lambda:director.export(project,ident,rights_reviewed=review))
        except Exception as e: messagebox.showerror('Director',str(e),parent=win)
    def handoff():
        try:
            ident=plan.get().strip(); director.load(project,ident)
            goal=simpledialog.askstring('Factory','Objetivo de implementación:',parent=win)
            if not goal:return
            criteria=simpledialog.askstring('Factory','Criterios de aceptación:',parent=win)
            if not criteria:return
            win.destroy(); task('Preparando campaña Factory…',lambda:json.dumps(director.handoff(project,ident,goal,criteria),ensure_ascii=False,indent=2))
        except Exception as e:messagebox.showerror('Director',str(e),parent=win)
    buttons=ttk.Frame(frame); buttons.pack(fill='x')
    for label,fn in [('Analizar',check),('Fijar plan',freeze),('Exportar plan',export),('Enviar a Factory',handoff)]: ttk.Button(buttons,text=label,command=fn).pack(side='left',expand=True,fill='x',padx=2)
    return win
