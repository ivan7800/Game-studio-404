"""Native desktop views. Existing service functions retain all authorization gates."""
import json
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import desktop_shell as model
import agents, multi_agent


def choose(parent,title,prompt,values):
    """Readonly selection with no implicit default or destructive action."""
    values=tuple(values)
    if not values: return None
    class Choice(simpledialog.Dialog):
        def body(self, master):
            ttk.Label(master,text=prompt,wraplength=390).pack(anchor='w',pady=(0,8))
            self.selection=ttk.Combobox(master,values=values,state='readonly',width=43)
            self.selection.pack(fill='x'); return self.selection
        def validate(self):
            if self.selection.get() not in values:
                messagebox.showwarning(title,'Selecciona una opción.',parent=self); return False
            return True
        def apply(self): self.result=self.selection.get()
    return Choice(parent,title).result


def table(parent,columns,rows=9):
    frame=ttk.Frame(parent); frame.pack(fill='both',expand=True)
    tree=ttk.Treeview(frame,columns=[c[0] for c in columns],show='headings',height=rows,selectmode='browse')
    for key,label,width in columns:
        tree.heading(key,text=label); tree.column(key,width=width,minwidth=60,stretch=key==columns[-1][0])
    scroll=ttk.Scrollbar(frame,orient='vertical',command=tree.yview); scroll.grid(row=0,column=1,sticky='ns')
    horizontal=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview);horizontal.grid(row=1,column=0,sticky='ew')
    tree.configure(yscrollcommand=scroll.set,xscrollcommand=horizontal.set);tree.grid(row=0,column=0,sticky='nsew');frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1)
    return tree


def detail(parent):
    frame=ttk.Frame(parent); frame.pack(fill='both',expand=True,pady=(8,0))
    out=tk.Text(frame,height=11,wrap='word',bg='#0b1521',fg='#d8e6f4',insertbackground='white',state='disabled',font=('Consolas',10),relief='flat',padx=10,pady=8)
    scroll=ttk.Scrollbar(frame,command=out.yview);scroll.pack(side='right',fill='y');out.configure(yscrollcommand=scroll.set);out.pack(fill='both',expand=True)
    def display(value):
        out.configure(state='normal');out.delete('1.0','end');out.insert('1.0',value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2));out.configure(state='disabled')
    return display


def viewer(parent,title,subtitle,columns,records,display_values,details):
    win=tk.Toplevel(parent); win.title(title);win.geometry('920x630');win.minsize(720,460);win.transient(parent)
    frame=ttk.Frame(win,padding=16);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text=title,style='Section.TLabel').pack(anchor='w')
    ttk.Label(frame,text=subtitle,wraplength=850,style='Muted.TLabel').pack(anchor='w',pady=(4,12))
    tree=table(frame,columns)
    for i,r in enumerate(records):tree.insert('','end',iid=str(i),values=display_values(r))
    controls=ttk.Frame(frame);controls.pack(fill='x',pady=(6,0))
    message=detail(frame)
    def pick(event=None):
        selection=tree.selection()
        if not selection:return
        try:message(details(records[int(selection[0])]))
        except Exception as e:message('No se pudo leer el registro: '+str(e))
    def copy_id():
        selection=tree.selection()
        if selection:
            win.clipboard_clear();win.clipboard_append(records[int(selection[0])]['id'])
    ttk.Button(controls,text='Copiar ID seleccionado',command=copy_id).pack(side='left')
    ttk.Button(controls,text='Cerrar',command=win.destroy).pack(side='right')
    tree.bind('<<TreeviewSelect>>',pick)
    message('Selecciona un registro para consultar sus detalles.' if records else 'No hay registros locales de este tipo.')
    return win


def agent_center(parent,project):
    tasks=[{'type':'Tarea Codex',**t} for t in agents.listing(project)]
    plans=[{'type':'Plan multiagente',**p} for p in multi_agent.listing(project)]
    records=tasks+plans
    return viewer(parent,'Centro de agentes · '+project,
        f'{len(tasks)} tareas · {len(plans)} planes. Solo lectura; abre las herramientas existentes para ejecutar o revisar.',
        [('type','Tipo',150),('status','Estado',155),('role','Rol / progreso',130),('goal','Objetivo',300)],records,
        lambda r:(r['type'],r.get('state',r.get('status','')),r.get('role',f"{r.get('accepted',0)}/{r.get('total',0)}"),r.get('goal','')[:160]),
        lambda r:r)


def report_center(parent,project,kinds):
    data=model.reports(project,kinds)
    suffix=' Se alcanzó el límite de lectura; consulta las carpetas originales para el historial completo.' if data['truncated'] else ''
    return viewer(parent,'Evidencias locales · '+project,'Informes históricos; no prueban el estado actual de main ni autorizan publicación.'+suffix,
        [('type','Tipo',165),('status','Estado registrado',155),('commit','Commit',100),('date','Fecha registrada',215)],data['rows'],
        lambda r:(r['type'],r['status'],r['commit'][:12],r['date']),lambda r:model.report_detail(project,r['kind'],r['id']))
