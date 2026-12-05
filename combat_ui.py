"""Editor for reference combat profiles and deterministic simulation traces."""
import json
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import combat, designer, world_builder as world


def open_editor(root,project):
    win=tk.Toplevel(root); win.title('Enemy & Combat Intelligence 404 · '+project); win.geometry('1050x720'); win.minsize(800,550)
    outer=ttk.Frame(win,padding=12); outer.pack(fill='both',expand=True)
    ttk.Label(outer,text='ENEMY & COMBAT INTELLIGENCE',style='Section.TLabel').pack(anchor='w')
    ttk.Label(outer,text='Perfiles JSON editables · simulador ortogonal de referencia · no modifica el videojuego').pack(anchor='w')
    top=ttk.Frame(outer); top.pack(fill='x',pady=8)
    records=combat.listing(project); state={'parent':None,'saved':None,'index':0}
    chooser=ttk.Combobox(top,state='readonly',width=48); chooser.pack(side='left',fill='x',expand=True)
    def choices(): chooser.configure(values=['Nuevo perfil']+[r['profile']['id']+' · '+r['id'] for r in records])
    choices(); chooser.current(0)
    panes=ttk.Panedwindow(outer,orient='horizontal'); panes.pack(fill='both',expand=True)
    left=ttk.Frame(panes); right=ttk.Frame(panes); panes.add(left,weight=1); panes.add(right,weight=1)
    def editor(parent,label):
        ttk.Label(parent,text=label).pack(anchor='w'); f=ttk.Frame(parent); f.pack(fill='both',expand=True)
        t=tk.Text(f,wrap='none',bg='#101820',fg='#d8e6f4',insertbackground='white',font=('Consolas',10),height=12,undo=True); t.pack(side='left',fill='both',expand=True)
        s=ttk.Scrollbar(f,command=t.yview); s.pack(side='right',fill='y'); t.configure(yscrollcommand=s.set); return t
    profile=editor(left,'Perfil de comportamiento'); actions=editor(right,'Guion del jugador (JSON)'); result=editor(right,'Resultado / traza'); result.configure(state='disabled')
    def put(t,v): t.delete('1.0','end'); t.insert('1.0',json.dumps(v,ensure_ascii=False,indent=2))
    def read(t): return json.loads(t.get('1.0','end'))
    def show(v): result.configure(state='normal'); put(result,v); result.configure(state='disabled')
    put(profile,combat.template()); put(actions,[{'x':1,'y':1,'noise':False,'damage':0} for _ in range(8)])
    status=tk.StringVar(value='Borrador nuevo'); ttk.Label(outer,textvariable=status,wraplength=950).pack(fill='x',pady=4)
    def guard(fn):
        def go(*args):
            try:return fn(*args)
            except (ValueError,OSError,RuntimeError,KeyError,TypeError) as e:messagebox.showerror('Combat Intelligence',str(e),parent=win)
        return go
    def dirty():
        try:return state['saved']!=read(profile)
        except ValueError:return True
    def discard():return not dirty() or messagebox.askyesno('Perfil','¿Descartar borrador?',parent=win)
    def choose(_=None):
        i=chooser.current()
        if not discard():chooser.current(state['index']);return
        r=records[i-1] if i else None; d=r['profile'] if r else combat.template(); put(profile,d); state.update(parent=r['id'] if r else None,saved=d if r else None,index=i); status.set('Revisión cargada' if r else 'Borrador nuevo')
    chooser.bind('<<ComboboxSelected>>',guard(choose))
    def new_boss():
        if discard():put(profile,combat.template('boss'));state.update(parent=None,saved=None,index=0);chooser.current(0);status.set('Borrador jefe')
    def save():
        r=combat.save(project,read(profile),state['parent']); records.insert(0,r); choices(); chooser.current(1);state.update(parent=r['id'],saved=r['profile'],index=1);status.set('Guardado '+r['id']);show(r['validation'])
    def bind():
        revisions=designer.listing(project)
        if not revisions:raise ValueError('Guarda un GDD primero.')
        rev=simpledialog.askstring('GDD','ID exacto de revisión:\n'+'\n'.join(r['id']+' · '+r['design']['title'][:45] for r in revisions[:8]),parent=win)
        if rev:put(profile,combat.bind(project,read(profile),rev));status.set('GDD vinculado al borrador')
    def duel():
        hp=simpledialog.askinteger('Duelo','Vida del jugador',initialvalue=100,minvalue=1,maxvalue=1000000,parent=win)
        if hp is None:return
        dmg=simpledialog.askinteger('Duelo','Daño por golpe del jugador',initialvalue=8,minvalue=1,maxvalue=1000000,parent=win)
        if dmg is None:return
        interval=simpledialog.askinteger('Duelo','Intervalo de ataque del jugador (turnos)',initialvalue=2,minvalue=1,maxvalue=60,parent=win)
        if interval is not None:show(combat.duel(read(profile),hp,dmg,interval,project=project))
    def sim():
        maps=world.listing(project)
        if not maps:raise ValueError('Guarda un mapa primero.')
        rev=simpledialog.askstring('Simular','ID de revisión de mapa:\n'+'\n'.join(r['id']+' · '+r['map']['title'][:45] for r in maps[:8]),parent=win)
        if not rev:return
        m=world.load(project,rev); e=simpledialog.askstring('Simular','ID de entidad:\n'+'\n'.join(x['id']+' · '+x['ref'] for x in m['map']['entities'] if x['kind'] in ('enemy','boss'))[:2000],parent=win)
        if e:show(combat.simulate(project,read(profile),rev,e,read(actions)))
    def export():
        if dirty() or not state['parent']:raise ValueError('Guarda una revisión antes de exportar.')
        status.set(str(combat.export(project,state['parent'])))
    buttons=ttk.Frame(outer);buttons.pack(fill='x')
    for i,(label,fn) in enumerate([('Nuevo jefe',new_boss),('Vincular GDD',bind),('Validar',lambda:show(combat.validate(read(profile),project))),('Guardar',save),('Duelo',duel),('Simular mapa',sim),('Exportar',export)]):ttk.Button(buttons,text=label,command=guard(fn)).grid(row=i//4,column=i%4,sticky='ew',padx=2,pady=2)
    for i in range(4):buttons.columnconfigure(i,weight=1)
    win.protocol('WM_DELETE_WINDOW',lambda:win.destroy() if discard() else None)
    return win
