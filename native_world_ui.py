"""Tk static native preview; no execution, saving or modification of source map."""
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import copy
import native_world as model
import native_project_exchange as exchange

def open_preview(parent,draft):
    snapshot=copy.deepcopy(draft)
    win=tk.Toplevel(parent);win.title('Unified World Builder · Rust Explorer');win.transient(parent)
    win.geometry('900x650');win.minsize(580,420)
    frame=ttk.Frame(win,padding=10);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='GEOMETRÍA NATIVA · VISTA ISOMÉTRICA',style='Section.TLabel').pack(anchor='w')
    ttk.Label(frame,text='Vista estática de cajas y colisiones. No es el render de Bevy ni una partida.',wraplength=740).pack(anchor='w')
    controls=ttk.Frame(frame);controls.pack(fill='x',pady=6)
    height=tk.StringVar(value='3.0');allow=tk.BooleanVar(value=False);status=tk.StringVar()
    ttk.Label(controls,text='Altura (2,5–6 u)').pack(side='left')
    ttk.Combobox(controls,textvariable=height,values=('2.5','3.0','4.0','5.0','6.0'),state='readonly',width=6).pack(side='left',padx=6)
    ttk.Checkbutton(controls,text='Aceptar adaptaciones RC2',variable=allow).pack(side='left',padx=8)
    canvas=tk.Canvas(frame,bg='#111923',highlightthickness=0);canvas.pack(fill='both',expand=True)
    ttk.Label(frame,textvariable=status,wraplength=760).pack(fill='x',pady=5)
    cache={'preview':None}
    def redraw(event=None):
        canvas.delete('all')
        result=cache['preview']
        if result is None:return
        x0,y0,x1,y1=result['bounds']
        w=max(1,canvas.winfo_width());h=max(1,canvas.winfo_height())
        if w<60 or h<60:return
        scale=min((w-40)/(x1-x0),(h-40)/(y1-y0))
        ox=(w-(x1+x0)*scale)/2;oy=(h-(y1+y0)*scale)/2
        for face in result['faces']:
            coords=[v for x,y in face['points'] for v in (x*scale+ox,y*scale+oy)]
            canvas.create_polygon(*coords,fill=face['color'],outline='#1b2731',tags=('geometry',))
    def refresh(*_):
        try:
            cache['preview']=model.project_faces(snapshot,wall_height=float(height.get()),allow_adaptation=allow.get())
            r=cache['preview']['report']
            status.set(f"{r['objects']} entidades · {r['wall_height']} u · {r['status']}\n"+' | '.join(r['warnings']))
            save.state(['!disabled'])
        except (ValueError,TypeError,KeyError) as e:
            cache['preview']=None;status.set(str(e));save.state(['disabled'])
        redraw()
    def export():
        if cache['preview'] is None:return
        dest=filedialog.asksaveasfilename(parent=win,title='Exportar borrador Rust (JSON nuevo)',defaultextension='.json',filetypes=[('JSON','*.json')])
        if not dest:return
        try:
            r=exchange.export_draft(snapshot,dest,wall_height=float(height.get()),allow_adaptation=allow.get())
            status.set('Proyecto nuevo: '+r['path']+' · SHA-256 '+r['output_sha256']+' · validar con bridge RC1')
        except (OSError,ValueError,TypeError,KeyError) as e:messagebox.showerror('Exportación Rust',str(e),parent=win)
    save=ttk.Button(controls,text='Exportar JSON Rust',command=export);save.pack(side='right')
    height.trace_add('write',refresh);allow.trace_add('write',refresh);canvas.bind('<Configure>',redraw)
    def close():
        win.destroy()
        if parent.winfo_exists():parent.grab_set()
    win.protocol('WM_DELETE_WINDOW',close);win.grab_set();refresh()
    return win
