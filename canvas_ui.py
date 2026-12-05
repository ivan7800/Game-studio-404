"""Tk visual board, per-project, with durable edits and local asset preview."""
import math
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
from PIL import ImageTk
import creative_canvas as model
import creative
import multimedia
import asset_studio
import studio

COLORS={'idea':'#41566b','planificado':'#266c87','en revisión':'#91662d','listo para integrar':'#287461'}

def open_canvas(parent,project,home=studio.HOME):
    board=model.load(project,home);selected=None;drag=None;photo=None
    win=tk.Toplevel(parent);win.title('Creative Canvas 404 · '+project);win.geometry('1120x720');win.minsize(850,520)
    ttk.Label(win,text='CREATIVE CANVAS 404  /  '+project,style='Section.TLabel').pack(anchor='w',padx=12,pady=8)
    toolbar=ttk.Frame(win);toolbar.pack(fill='x',padx=10)
    status=tk.StringVar();ttk.Label(win,textvariable=status).pack(side='bottom',anchor='w',padx=12,pady=5)
    body=ttk.Panedwindow(win,orient='horizontal');body.pack(fill='both',expand=True,padx=10,pady=8)
    left=ttk.Frame(body);right=ttk.Frame(body,padding=8);body.add(left,weight=4);body.add(right,weight=1)
    c=tk.Canvas(left,bg='#101820',highlightthickness=0,scrollregion=(0,0,model.WIDTH,model.HEIGHT));c.grid(row=0,column=0,sticky='nsew')
    sy=ttk.Scrollbar(left,orient='vertical',command=c.yview);sy.grid(row=0,column=1,sticky='ns');sx=ttk.Scrollbar(left,orient='horizontal',command=c.xview);sx.grid(row=1,column=0,sticky='ew');c.configure(xscrollcommand=sx.set,yscrollcommand=sy.set);left.rowconfigure(0,weight=1);left.columnconfigure(0,weight=1)
    info=tk.StringVar(value='Selecciona una tarjeta');detail_label=ttk.Label(right,textvariable=info,wraplength=230,justify='left')
    preview=ttk.Label(right)
    def current():
        n=next((n for n in board['nodes'] if n['id']==selected),None)
        if n is None:raise ValueError('Selecciona una tarjeta.')
        return n
    def draw():
        c.delete('all');nodes={n['id']:n for n in board['nodes']}
        for l in board['links']:
            a,b=nodes[l['source']],nodes[l['target']];x,y=a['x']+110,a['y']+50;xx,yy=b['x']+110,b['y']+50
            dx,dy=xx-x,yy-y
            if dx or dy:
                scale=min(110/abs(dx) if dx else math.inf,50/abs(dy) if dy else math.inf)
                x,y,xx,yy=x+dx*scale,y+dy*scale,xx-dx*scale,yy-dy*scale
            c.create_line(x,y,xx,yy,fill='#8196aa',width=2,arrow='last',arrowshape=(12,15,5));c.create_text((x+xx)/2,(y+yy)/2,text=l['label'][:35],fill='#b9ccdf',font=('Segoe UI',9))
        for n in board['nodes']:
            x,y=n['x'],n['y'];tag='node:'+n['id'];tags=(tag,)
            c.create_rectangle(x,y,x+220,y+100,fill='#223342',outline='#72e0c8' if n['id']==selected else COLORS[n['status']],width=3,tags=tags)
            c.create_rectangle(x+1,y+1,x+219,y+25,fill=COLORS[n['status']],outline='',tags=tags)
            c.create_text(x+9,y+13,anchor='w',text=n['kind'].upper()+' · '+n['status'],fill='white',font=('Segoe UI',9),tags=tags)
            c.create_text(x+9,y+31,anchor='nw',text=n['title'][:65],width=200,fill='#f2f6fa',font=('Segoe UI',11,'bold'),tags=tags)
            c.create_text(x+9,y+88,anchor='w',text='Referencia: '+n['ref']['type'] if n['ref'] else 'Sin referencia',fill='#acbfd0',font=('Segoe UI',9),tags=tags)
        status.set(f"Revisión {board['revision']}  |  {len(nodes)} tarjetas · {len(board['links'])} conexiones  |  guardado local")
    def details():
        nonlocal photo
        photo=None;preview.configure(image='');
        try:n=current()
        except ValueError:info.set('Selecciona una tarjeta');return
        r=n['ref'];info.set(f"{n['title']}\n{n['kind']} · {n['status']}\n\n{n['notes'][:350]}{'…' if len(n['notes'])>350 else ''}\n\n"+(f"{r['type']}: {r['id']}" if r else 'Sin referencia'))
    def commit(new):
        nonlocal board
        board=model.save(project,new,home);draw();details()
    def guarded(fn):
        def call():
            try:fn()
            except Exception as e:messagebox.showerror('Creative Canvas',str(e),parent=win)
        return call
    def pick(title,options):
        # A compact selection dialog, with labels and stable underlying values.
        dlg=tk.Toplevel(win);dlg.title(title);dlg.geometry('640x420');dlg.transient(win);dlg.grab_set();answer=[]
        ls=tk.Listbox(dlg,exportselection=False);ls.pack(fill='both',expand=True,padx=10,pady=10)
        for label,_ in options:ls.insert('end',label)
        def accept():
            if ls.curselection():answer.append(options[ls.curselection()[0]][1]);dlg.destroy()
        ttk.Button(dlg,text='Seleccionar',command=accept).pack(pady=6);ls.bind('<Double-Button-1>',lambda e:accept());win.wait_window(dlg);return answer[0] if answer else None
    def new_card():
        nonlocal selected
        kind=pick('Categoría',[(k,k) for k in model.KINDS]);
        if not kind:return
        title=simpledialog.askstring('Tarjeta','Título:',parent=win)
        if not title:return
        notes=simpledialog.askstring('Tarjeta','Notas (opcional):',parent=win)
        if notes is None:return
        x=min(model.WIDTH-220,int(c.canvasx(20)));y=min(model.HEIGHT-120,int(c.canvasy(20)))
        positions=[(max(0,x),max(0,y))]+[(xx,yy) for yy in range(20,model.HEIGHT-120,125) for xx in range(20,model.WIDTH-220,245)]
        free=next(((xx,yy) for xx,yy in positions if all(abs(xx-n['x'])>=230 or abs(yy-n['y'])>=110 for n in board['nodes'])),None)
        if free is None:raise ValueError('No queda espacio libre; reorganiza las tarjetas.')
        new=model.add(board,kind,title,notes,*free);selected=new['nodes'][-1]['id'];commit(new)
    def edit_card():
        n=current();title=simpledialog.askstring('Editar','Título:',initialvalue=n['title'],parent=win)
        if title is None:return
        notes=simpledialog.askstring('Editar','Notas:',initialvalue=n['notes'],parent=win)
        if notes is None:return
        state=pick('Estado',[(s,s) for s in model.STATES]);
        if state:commit(model.edit(board,n['id'],title=title,notes=notes,status=state))
    def attach(kind):
        n=current()
        if kind=='asset':options=[(r['filename']+' · '+r['id'],r['id']) for r in creative.inventory(project,home) if r.get('integrity')=='OK']
        else:
            options=[]
            for p in creative.area(home,project,'multimedia').iterdir():
                try:r=multimedia.load(project,p.name,home);options.append((r['profile']+' · '+p.name,p.name))
                except (ValueError,OSError,KeyError,TypeError):continue
        ident=pick('Vincular '+kind,options)
        if ident:commit(model.edit(board,n['id'],ref=model.reference(project,kind,ident,home)))
    def show_preview():
        nonlocal photo
        n=current();r=n['ref']
        if not r or r['type']!='asset':raise ValueError('Selecciona una tarjeta con recurso raster.')
        if model.reference(project,'asset',r['id'],home)!=r:raise ValueError('La referencia cambió.')
        im,record=asset_studio.load(project,r['id'],home)
        if record['sha256']!=r['sha256']:raise ValueError('La referencia cambió.')
        im.thumbnail((220,180));photo=ImageTk.PhotoImage(im,master=win);preview.configure(image=photo)
    def link():
        n=current();target=pick('Destino',[(x['title']+' · '+x['id'][:8],x['id']) for x in board['nodes'] if x['id']!=n['id']]);
        if not target:return
        label=simpledialog.askstring('Relación','Ejemplo: usa / inspira / depende de',parent=win)
        if label:commit(model.connect(board,n['id'],target,label))
    def unlink():
        n=current();target=pick('Quitar conexión saliente',[(l['label']+' · '+next(x['title'] for x in board['nodes'] if x['id']==l['target']),l['target']) for l in board['links'] if l['source']==n['id']]);
        if target:commit(model.disconnect(board,n['id'],target))
    def delete():
        nonlocal selected
        n=current()
        if messagebox.askyesno('Eliminar tarjeta','Se elimina la tarjeta y sus conexiones, no el recurso original. ¿Continuar?',parent=win):
            new=model.remove(board,n['id']);commit(new);selected=None;draw();details()
    def reload():
        nonlocal board,selected
        board=model.load(project,home);selected=None;draw();details()
    def audit():
        report=model.audit(project,board,home);counts={}
        for item in report['cards']:counts[item['reference_status']]=counts.get(item['reference_status'],0)+1
        problems=[f"{x['title']}: {x['reference_status']}" for x in report['cards'] if x['reference_status'] in ('MISSING','MISMATCH')]
        messagebox.showinfo('Referencias',str(counts)+'\n'+'\n'.join(problems[:20])+'\nNo certifica calidad ni publicación.',parent=win)
    def press(e):
        nonlocal selected,drag
        tags=c.gettags('current');tag=next((t for t in tags if t.startswith('node:')),None)
        selected=tag[5:] if tag else None;drag=None
        if selected:
            n=current();drag=(selected,int(c.canvasx(e.x)),int(c.canvasy(e.y)),n['x'],n['y'])
        draw();details()
    def motion(e):
        if not drag:return
        ident,a,b,x,y=drag;nx=max(0,min(model.WIDTH-220,x+int(c.canvasx(e.x))-a));ny=max(0,min(model.HEIGHT-120,y+int(c.canvasy(e.y))-b));bounds=c.bbox('node:'+ident)
        if bounds:c.move('node:'+ident,nx-(bounds[0]+2),ny-(bounds[1]+2))
    def release(e):
        nonlocal drag
        if not drag:return
        ident,a,b,x,y=drag;drag=None;nx=max(0,min(model.WIDTH-220,x+int(c.canvasx(e.x))-a));ny=max(0,min(model.HEIGHT-120,y+int(c.canvasy(e.y))-b))
        try:
            if (nx,ny)!=(x,y):commit(model.edit(board,ident,x=nx,y=ny))
            else:draw()
        except Exception as exc:draw();messagebox.showerror('Guardar',str(exc),parent=win)
    for label,fn in [('Nueva',new_card),('Editar',edit_card),('Conectar',link),('Quitar conexión',unlink),('Eliminar',delete),('Recargar',reload),('Verificar',audit),('Exportar',lambda:messagebox.showinfo('Snapshot',str(model.export(project,home)),parent=win))]:ttk.Button(toolbar,text=label,command=guarded(fn)).pack(side='left',padx=2)
    for label,fn in [('Vincular recurso',lambda:attach('asset')),('Vincular plan RC14',lambda:attach('plan')),('Quitar referencia',lambda:commit(model.edit(board,current()['id'],ref=None))),('Vista previa raster',show_preview)]:ttk.Button(right,text=label,command=guarded(fn)).pack(fill='x',pady=3)
    detail_label.pack(anchor='w',fill='x',pady=8);preview.pack(pady=8);ttk.Label(right,text='Estado de producción, no aprobación de publicación.',wraplength=230).pack(anchor='w')
    c.bind('<Button-1>',press);c.bind('<B1-Motion>',motion);c.bind('<ButtonRelease-1>',release);draw();return win
