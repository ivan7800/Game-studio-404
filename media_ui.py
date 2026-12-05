"""RC26 multimedia tools. All writes produce new staging assets."""
import tkinter as tk
from tkinter import ttk,messagebox,simpledialog,colorchooser
from PIL import Image,ImageTk
import asset_studio,creative,media_engine as media,animation,studio


def open_editor(root,project):
    win=tk.Toplevel(root);win.title('Multimedia Engine 404 — '+project);win.geometry('1040x720');win.minsize(850,600);win.transient(root)
    outer=ttk.Frame(win,padding=10);outer.pack(fill='both',expand=True)
    ttk.Label(outer,text='MULTIMEDIA ENGINE 404',style='Section.TLabel').pack(anchor='w')
    ttk.Label(outer,text='Recursos en revisión · los originales y el juego no se modifican.').pack(anchor='w')
    tabs=ttk.Notebook(outer);tabs.pack(fill='both',expand=True,pady=6)
    pixel=ttk.Frame(tabs,padding=8);atlas=ttk.Frame(tabs,padding=8);audio=ttk.Frame(tabs,padding=8)
    for frame,title in [(pixel,'Pixel Studio'),(atlas,'Atlas y animación'),(audio,'Audio PCM')]:tabs.add(frame,text=title)
    status=tk.StringVar(value='Preparado');ttk.Label(outer,textvariable=status,wraplength=900).pack(fill='x')
    def guard(fn):
        def go(*args):
            try:return fn(*args)
            except Exception as e:messagebox.showerror('Multimedia',str(e),parent=win)
        return go
    images=[];sounds=[]
    def reload():
        records=creative.inventory(project)
        images[:]=[r for r in records if r.get('integrity')=='OK' and r.get('asset','').endswith(tuple(asset_studio.RASTER))]
        sounds[:]=[r for r in records if r.get('integrity')=='OK' and r.get('asset','').endswith('.wav')]
        raster.configure(values=[r['id']+' | '+r['filename'] for r in images]);sound.configure(values=[r['id']+' | '+r['filename'] for r in sounds]);atlaslist.delete(0,'end')
        for r in images:atlaslist.insert('end',r['id']+' | '+r['filename'])
    def id_from(combo):
        if not combo.get():raise ValueError('Selecciona un recurso.')
        return combo.get().split(' | ',1)[0]
    bar=ttk.Frame(pixel);bar.pack(fill='x');raster=ttk.Combobox(bar,state='readonly');raster.pack(side='left',fill='x',expand=True)
    state={'im':Image.new('RGBA',(16,16)),'source':None,'color':(104,215,198,255),'history':[],'dirty':False,'stroke':False}
    body=ttk.Frame(pixel);body.pack(fill='both',expand=True,pady=6)
    canvas=tk.Canvas(body,width=410,height=410,background='#192b3b',highlightthickness=0);canvas.pack(side='left',anchor='n')
    tools=ttk.Frame(body,padding=8);tools.pack(side='left',fill='both',expand=True)
    pal=ttk.Frame(tools);pal.pack(fill='x');sample=ttk.Label(tools);sample.pack(anchor='w',pady=8)
    def draw():
        im=state['im'];z=max(1,400//max(im.size));canvas.delete('all')
        for y in range(im.height):
            for x in range(im.width):
                r,g,b,a=im.getpixel((x,y));bg=170 if (x+y)%2 else 215
                rgb=tuple(round(c*a/255+bg*(1-a/255)) for c in (r,g,b));canvas.create_rectangle(x*z,y*z,(x+1)*z,(y+1)*z,fill='#%02x%02x%02x'%rgb,outline='#354657' if z>=8 else '',tags='pixel')
        thumb=im.resize((im.width*max(1,96//max(im.size)),im.height*max(1,96//max(im.size))),Image.Resampling.NEAREST);sample.image=ImageTk.PhotoImage(thumb);sample.configure(image=sample.image)
        for child in pal.winfo_children():child.destroy()
        for i,col in enumerate(media.palette(im)):
            tk.Button(pal,bg='#%02x%02x%02x'%col[:3],width=2,command=lambda c=col:state.update(color=c)).grid(row=i//8,column=i%8,padx=1,pady=1)
    def discard():return not state['dirty'] or messagebox.askyesno('Borrador','¿Descartar cambios de sprite?',parent=win)
    def reset(im,source=None):state.update(im=im,source=source,history=[],dirty=False,stroke=False);draw()
    def load():
        if not discard():return
        ident=id_from(raster);im,_=asset_studio.load(project,ident)
        if max(im.size)>64:raise ValueError('Extrae un fotograma o usa un sprite de hasta 64 × 64.')
        reset(im,ident)
    def new():
        if not discard():return
        n=simpledialog.askinteger('Sprite','Tamaño cuadrado (8–64)',initialvalue=16,minvalue=8,maxvalue=64,parent=win)
        if n:reset(Image.new('RGBA',(n,n)))
    def paint(event,first=False):
        im=state['im'];z=400//max(im.size);x,y=event.x//z,event.y//z
        if first:state['stroke']=False
        if not 0<=x<im.width or not 0<=y<im.height:return
        if im.getpixel((x,y))==state['color']:return
        if not state['stroke']:state['history'].append(im.copy());state['history']=state['history'][-32:];state['stroke']=True
        im.putpixel((x,y),state['color']);state['dirty']=True;draw()
    def undo():
        if state['history']:state['im']=state['history'].pop();state['dirty']=True;draw()
    def color():
        c=colorchooser.askcolor(parent=win)[0]
        if c:state['color']=tuple(round(v) for v in c)+(255,)
    def saved():
        folder=media.save_sprite(project,state['im'],state['source']);state.update(source=folder.name,dirty=False);status.set('Sprite guardado en revisión: '+folder.name);reload()
    ttk.Button(bar,text='Cargar',command=guard(load)).pack(side='left');ttk.Button(bar,text='Nuevo',command=guard(new)).pack(side='left')
    for label,fn in [('Elegir color',color),('Borrador alpha',lambda:state.update(color=(0,0,0,0))),('Deshacer',undo),('Guardar nuevo sprite',saved)]:ttk.Button(tools,text=label,command=guard(fn)).pack(fill='x',pady=3)
    canvas.bind('<Button-1>',guard(lambda e:paint(e,True)));canvas.bind('<B1-Motion>',guard(paint));canvas.bind('<ButtonRelease-1>',lambda e:state.update(stroke=False))
    ttk.Label(atlas,text='Selecciona sprites del mismo tamaño y licencia. El orden es el de la lista.').pack(anchor='w')
    atlaslist=tk.Listbox(atlas,selectmode='extended',exportselection=False,height=10);atlaslist.pack(fill='both',expand=True,pady=4)
    def selected_ids():return [images[i]['id'] for i in atlaslist.curselection()]
    def pack():
        ids=selected_ids();cols=simpledialog.askinteger('Atlas','Columnas (1–8)',initialvalue=4,minvalue=1,maxvalue=8,parent=win)
        if cols:status.set(str(media.pack_atlas(project,ids,cols)));reload()
    def frames(animated=False):
        ids=selected_ids()
        if len(ids)!=1:raise ValueError('Selecciona una sola hoja de sprites.')
        c=simpledialog.askinteger('Cuadrícula','Columnas',minvalue=1,maxvalue=64,parent=win)
        if c is None:return
        r=simpledialog.askinteger('Cuadrícula','Filas',minvalue=1,maxvalue=64,parent=win)
        if r is None:return
        if animated:
            fps=simpledialog.askinteger('Animación','FPS',minvalue=1,maxvalue=30,initialvalue=12,parent=win)
            if fps is None:return
            n=simpledialog.askinteger('Animación','Cantidad de fotogramas',minvalue=1,maxvalue=min(c*r,120),initialvalue=min(c*r,120),parent=win)
            if n is None:return
            p=animation.export(project,ids[0],c,r,fps=fps,count=n)
        else:
            i=simpledialog.askinteger('Fotograma','Índice desde cero',minvalue=0,maxvalue=c*r-1,parent=win)
            if i is None:return
            p=media.extract(project,ids[0],c,r,i)
        status.set('Derivado en revisión: '+p.name);reload()
    for label,fn in [('Construir atlas',pack),('Extraer fotograma',frames),('Exportar animación APNG',lambda:frames(True))]:ttk.Button(atlas,text=label,command=guard(fn)).pack(fill='x',pady=3)
    sound=ttk.Combobox(audio,state='readonly');sound.pack(fill='x')
    waveform=tk.Canvas(audio,height=170,background='#142233',highlightthickness=0);waveform.pack(fill='x',pady=8)
    def analyze():
        info=media.waveform(project,id_from(sound));waveform.delete('all');w=max(1,waveform.winfo_width());h=170
        for i,p in enumerate(info['peaks']):
            x=(i+.5)*w/len(info['peaks']);waveform.create_line(x,h/2-p*80,x,h/2+p*80,fill='#68d7c6',width=2)
        status.set(f"{info['duration']:.3f}s · {info['rate']} Hz · {info['channels']} canales")
        return info
    opts=ttk.Frame(audio);opts.pack(fill='x');fields={}
    for i,(label,value) in enumerate([('Inicio ms','0'),('Fin ms (vacío = final)',''),('Fundido ms','10'),('Pico %','90')]):
        ttk.Label(opts,text=label).grid(row=i,column=0,sticky='w');v=tk.StringVar(value=value);fields[label]=v;ttk.Entry(opts,textvariable=v).grid(row=i,column=1,sticky='ew',pady=2)
    def edit():
        v=[x.get() for x in fields.values()];p=media.edit_audio(project,id_from(sound),start_ms=float(v[0]),end_ms=float(v[1]) if v[1] else None,fade_ms=float(v[2]),peak_percent=float(v[3]));status.set('Audio derivado: '+p.name);reload()
    def audition():
        ident=id_from(sound);media.pcm(project,ident);import atmosphere
        p,_,_=atmosphere.asset(project,ident)
        if not studio.webbrowser.open(p.resolve().as_uri()):status.set('Abre manualmente: '+str(p))
    for label,fn in [('Ver forma de onda',analyze),('Escuchar WAV (reproductor externo)',audition),('Guardar audio editado',edit)]:ttk.Button(audio,text=label,command=guard(fn)).pack(fill='x',pady=4)
    ttk.Button(outer,text='Actualizar biblioteca',command=guard(reload)).pack(anchor='e');win.protocol('WM_DELETE_WINDOW',lambda:win.destroy() if discard() else None)
    reload();draw();return win
