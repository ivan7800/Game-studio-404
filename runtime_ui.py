"""Desktop exporter for standalone reference games."""
import json
import tkinter as tk
from tkinter import ttk,messagebox
import runtime, world_builder, combat, atmosphere


def open_editor(root,project,task):
    win=tk.Toplevel(root); win.title('Game Runtime 404 — '+project); win.geometry('850x650')
    frame=ttk.Frame(win,padding=12); frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='Exportación de prototipo 2D: turnos y acción',style='Section.TLabel').pack(anchor='w')
    ttk.Label(frame,text='Selecciona revisiones por ID. El resultado se guarda fuera del repositorio.',wraplength=790).pack(anchor='w')
    maps=world_builder.listing(project); profiles=combat.listing(project); audio=atmosphere.listing(project)
    info=tk.Text(frame,height=9,wrap='word'); info.pack(fill='x',pady=6)
    info.insert('end','MAPAS\n'+'\n'.join(r['id']+' · '+r['map']['title'] for r in maps[:30])+'\nPERFILES COMBATE\n'+'\n'.join(r['id']+' · '+r['profile']['id'] for r in profiles[:30])+'\nATMÓSFERAS\n'+'\n'.join(r['id']+' · '+r['profile']['id'] for r in audio[:30]));info.configure(state='disabled')
    text=tk.Text(frame,wrap='word');text.pack(fill='both',expand=True);text.insert('1.0',json.dumps({'maps':[],'combat':[],'atmosphere':{},'sprites':{},'player':{'health':120,'damage':20}},indent=2))
    def run():
        try:
            spec=json.loads(text.get('1.0','end')); review=False
            if spec.get('sprites') or spec.get('atmosphere'):
                review=messagebox.askyesno('Derechos','¿Has revisado licencia y autorización de todos los recursos seleccionados?',parent=win)
                if not review:return
            win.destroy();task('Exportando Runtime…',lambda:runtime.export(project,spec,rights_reviewed=review))
        except (ValueError,TypeError,AttributeError) as e: messagebox.showerror('Runtime',str(e),parent=win)
    def demo():
        if messagebox.askyesno('Demo','¿Crear nuevas revisiones de ejemplo y un prototipo aparte?',parent=win):win.destroy();task('Generando demo…',lambda:runtime.demo(project))
    ttk.Button(frame,text='Exportar configuración JSON',command=run).pack(fill='x',pady=3)
    ttk.Button(frame,text='Crear demo La estación vacía',command=demo).pack(fill='x')
    return win
