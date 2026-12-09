"""Tk tile editor. All edits stay in a draft until a new revision is saved."""
import copy
import queue
import threading
import live_preview
import json
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import world_builder as world
import designer
import level_editor as edit

COLORS={'.':'#354956','#':'#101820','~':'#174e77','D':'#98703b'}
MARKS={'spawn':('S','#68d7a2'),'exit':('X','#8ad8ff'),'enemy':('E','#f28b82'),'boss':('B','#d5a5fa'),'checkpoint':('C','#f9dd82'),'item':('I','#fafafa')}


def open_editor(root,project):
    win=tk.Toplevel(root); win.transient(root); win.grab_set(); win.title('Visual Level Editor 404 — '+project); win.geometry('1120x750'); win.minsize(850,600)
    outer=ttk.Frame(win,padding=10); outer.pack(fill='both',expand=True)
    ttk.Label(outer,text='VISUAL LEVEL EDITOR 404 · '+project,style='Section.TLabel').pack(anchor='w')
    records=world.listing(project); state={'map':world.template(),'parent':None,'saved':None,'index':0,'history':edit.History(),'enemy':None,'anchor':None,'moving':None}; status=tk.StringVar(value='Mapa nuevo · herramientas de arquitectura y capas')
    chooser=ttk.Combobox(outer,state='readonly'); chooser.pack(fill='x',pady=4)
    def choices(): chooser.configure(values=['Nuevo mapa']+[r['id']+' | '+r['map']['title'] for r in records])
    choices(); chooser.current(0)
    area=ttk.Frame(outer); area.pack(fill='both',expand=True); sidebar=ttk.Frame(area,padding=6); sidebar.pack(side='left',fill='y'); grid=ttk.Frame(area); grid.pack(side='left',fill='both',expand=True)
    canvas=tk.Canvas(grid,background='#0e151d',highlightthickness=0); canvas.grid(row=0,column=0,sticky='nsew'); xs=ttk.Scrollbar(grid,orient='horizontal',command=canvas.xview); xs.grid(row=1,column=0,sticky='ew'); ys=ttk.Scrollbar(grid,command=canvas.yview); ys.grid(row=0,column=1,sticky='ns'); canvas.configure(xscrollcommand=xs.set,yscrollcommand=ys.set); grid.columnconfigure(0,weight=1); grid.rowconfigure(0,weight=1)
    tool=tk.StringVar(value='tile:.'); size=tk.IntVar(value=24); selected=tk.StringVar(value='Sin enemigo seleccionado'); info=tk.StringVar(); ttk.Label(sidebar,text='HERRAMIENTAS').pack(anchor='w')
    tools=ttk.Frame(sidebar);tools.pack(fill='x')
    for i,(key,label) in enumerate([(f'tile:{k}',v) for k,v in world.TILES.items()]+[('entity:spawn','Inicio'),('entity:exit','Salida'),('entity:enemy','Enemigo'),('entity:boss','Jefe'),('entity:checkpoint','Checkpoint'),('entity:item','Objeto'),('select','Seleccionar enemigo'),('patrol','Añadir punto patrulla'),('clearpatrol','Borrar patrulla'),('erase','Eliminar entidad'),('rect','Rectángulo'),('room','Habitación'),('fill','Rellenar zona'),('move','Mover entidad')]):
        ttk.Radiobutton(tools,text=label,value=key,variable=tool).grid(row=i//2,column=i%2,sticky='w',padx=2,pady=1)
    material=tk.StringVar(value='.')
    ttk.Label(sidebar,text='Material de rectángulo / relleno').pack(anchor='w',pady=(6,0))
    ttk.Combobox(sidebar,textvariable=material,values=tuple(world.TILES),state='readonly',width=8).pack(anchor='w')
    ttk.Label(sidebar,text='CAPAS VISUALES').pack(anchor='w',pady=(6,0))
    layers={k:tk.BooleanVar(value=v) for k,v in [('grid',True),('entities',True),('patrols',True),('collision',False),('reachable',False)]}
    layerbar=ttk.Frame(sidebar);layerbar.pack(fill='x')
    for i,(key,label) in enumerate([('grid','Cuadrícula'),('entities','Entidades'),('patrols','Patrullas'),('collision','Colisiones'),('reachable','Alcance')]):
        ttk.Checkbutton(layerbar,text=label,variable=layers[key],command=lambda:draw()).grid(row=i//2,column=i%2,sticky='w')
    ttk.Label(sidebar,text='Rojo: sólido · Verde: accesible\nÁmbar: zona aislada. Puertas transitables.',wraplength=240).pack(anchor='w',pady=2)
    ttk.Label(sidebar,textvariable=selected,wraplength=170).pack(anchor='w',pady=4); ttk.Label(sidebar,text='Zoom').pack(anchor='w'); ttk.Scale(sidebar,from_=12,to=40,variable=size,command=lambda _:draw()).pack(fill='x')
    ttk.Label(outer,textvariable=info,wraplength=1000).pack(fill='x'); ttk.Label(outer,textvariable=status,wraplength=1000).pack(fill='x',pady=4)
    def draw():
        d=state['map']; z=size.get(); canvas.delete('all'); canvas.configure(scrollregion=(0,0,d['width']*z,d['height']*z))
        for y,row in enumerate(d['tiles']):
            for x,t in enumerate(row): canvas.create_rectangle(x*z,y*z,(x+1)*z,(y+1)*z,fill=COLORS[t],outline='#23303a' if layers['grid'].get() else COLORS[t],tags=('terrain',))
        if layers['collision'].get() or layers['reachable'].get():
            o=edit.overlay(d)
            for key,enabled,color in [('blocked',layers['collision'].get(),'#d15c60'),('reachable',layers['reachable'].get(),'#51b48a'),('unreachable',layers['reachable'].get(),'#d9aa55')]:
                if enabled:
                    for x,y in o[key]:canvas.create_rectangle(x*z+2,y*z+2,(x+1)*z-2,(y+1)*z-2,outline=color,width=2,tags=('overlay',))
        if state['anchor'] is not None:
            x,y=state['anchor'];canvas.create_rectangle(x*z+1,y*z+1,(x+1)*z-1,(y+1)*z-1,outline='#fff',width=3,tags=('anchor',))
        for e in d['entities']:
            if e['patrol'] and layers['patrols'].get():
                pts=[(e['x'],e['y'])]+[tuple(p) for p in e['patrol']]; coords=[n for x,y in pts for n in ((x+.5)*z,(y+.5)*z)]
                canvas.create_line(*coords,fill='#e4a95c',dash=(3,3),width=2)
                for x,y in pts[1:]: canvas.create_oval((x+.38)*z,(y+.38)*z,(x+.62)*z,(y+.62)*z,fill='#e4a95c',outline='')
        for e in d['entities'] if layers['entities'].get() else []:
            x,y=e['x'],e['y']; mark,col=MARKS[e['kind']]; canvas.create_oval(x*z+2,y*z+2,(x+1)*z-2,(y+1)*z-2,fill=col,outline='white' if e['id'] in (state['enemy'],state['moving']) else '#101820',width=2); canvas.create_text((x+.5)*z,(y+.5)*z,text=mark,fill='#101820',font=('TkDefaultFont',max(7,z//2),'bold'))
        binding=d['gdd']; info.set(f"{d['title']} · {d['width']}×{d['height']} · {len(d['entities'])} entidades · GDD: "+(binding['level']+' / '+binding['revision'][:8] if binding else 'sin vincular'))
    def dirty(): return state['saved'] is None or state['map']!=state['saved']['map']
    def remember():
        state['history'].record(state['map'])
    def reset_selection():
        state.update(enemy=None,anchor=None,moving=None);selected.set('Sin enemigo seleccionado')
    def cancel_tool(*_):
        state.update(anchor=None,moving=None);draw()
    def undo():
        if state['history'].past:
            state['map']=state['history'].undo(state['map']);reset_selection();draw();status.set('Cambio deshecho')
    def redo():
        if state['history'].future:
            state['map']=state['history'].redo(state['map']);reset_selection();draw();status.set('Cambio rehecho')
    def apply(draft):
        if draft!=state['map']:
            remember();state['map']=draft
        state.update(anchor=None,moving=None);draw();status.set('Borrador · valida y guarda una revisión')
    def guard(fn):
        def execute(*args):
            try:return fn(*args)
            except (ValueError,RuntimeError,OSError,KeyError) as e:messagebox.showerror('World Builder',str(e),parent=win)
        return execute
    def click(event):
        z=size.get(); x,y=int(canvas.canvasx(event.x)//z),int(canvas.canvasy(event.y)//z); d=state['map']
        if not (0<=x<d['width'] and 0<=y<d['height']):return
        mode=tool.get(); e=next((e for e in d['entities'] if (e['x'],e['y'])==(x,y)),None)
        if mode.startswith('tile:'):
            apply(edit.paint(d,{(x,y):mode[-1]}));return
        elif mode in ('rect','room'):
            if state['anchor'] is None:
                state['anchor']=(x,y);draw();status.set('Selecciona la esquina opuesta (Esc cancela)');return
            apply(edit.rectangle(d,state['anchor'],(x,y),material.get(),room=mode=='room'));return
        elif mode=='fill':
            apply(edit.fill(d,(x,y),material.get()));return
        elif mode=='move':
            if state['moving'] is None:
                if not e:raise ValueError('Selecciona la entidad que quieres mover.')
                state['moving']=e['id'];draw();status.set('Selecciona el destino libre (Esc cancela)');return
            apply(edit.move(d,state['moving'],(x,y)));return
        elif mode=='erase':
            if not e:return
            remember(); d['entities'].remove(e)
            if state['enemy']==e['id']:state['enemy']=None; selected.set('Sin enemigo seleccionado')
        elif mode=='select':
            if not e or e['kind']!='enemy':raise ValueError('Selecciona un enemigo existente.')
            state['enemy']=e['id']; selected.set('Patrulla: '+e['id'])
        elif mode in ('patrol','clearpatrol'):
            enemy=next((v for v in d['entities'] if v['id']==state['enemy'] and v['kind']=='enemy'),None)
            if enemy is None:raise ValueError('Selecciona un enemigo primero.')
            if mode=='patrol' and (d['tiles'][y][x] not in world.WALKABLE or len(enemy['patrol'])>=32):raise ValueError('Punto bloqueado o límite de patrulla alcanzado.')
            remember(); enemy['patrol']=[] if mode=='clearpatrol' else enemy['patrol']+[[x,y]]
        else:
            k=mode.split(':')[1]
            if e or d['tiles'][y][x] not in world.WALKABLE:raise ValueError('Usa una casilla libre y transitable.')
            if len(d['entities'])>=300:raise ValueError('Límite de entidades.')
            ref=''
            if k in ('enemy','boss','item','exit'):
                ref=simpledialog.askstring('Referencia','ID de tipo o destino (vacío para salida final u objeto sin tipo):',parent=win)
                if ref is None:return
                if ref:designer.ident(ref,'Referencia')
                if k in ('enemy','boss') and not ref:raise ValueError('Referencia obligatoria.')
            i=1
            while any(v['id']==f'{k}_{i}' for v in d['entities']):i+=1
            remember()
            if k=='spawn':d['entities']=[v for v in d['entities'] if v['kind']!='spawn']
            d['entities'].append({'id':f'{k}_{i}','kind':k,'x':x,'y':y,'ref':ref,'patrol':[]})
        draw(); status.set('Borrador · valida y guarda una revisión')
    def check():
        r=world.validate(state['map'],project); status.set(r['status']+f" · {r['reachable_tiles']}/{r['walkable_tiles']} tiles alcanzables")
        messagebox.showinfo('Topología', '\n'.join([status.get(),*r['errors'],*r['warnings'],r['note']]),parent=win)
    def choose(event=None):
        i=chooser.current()
        if dirty() and not messagebox.askyesno('Mapa','¿Descartar borrador?',parent=win):chooser.current(state['index']);return
        r=records[i-1] if i else None; state.update(map=copy.deepcopy(r['map']) if r else world.template(),parent=r['id'] if r else None,saved=r,index=i,history=edit.History(),enemy=None,anchor=None,moving=None); selected.set('Sin enemigo seleccionado'); draw(); status.set('Revisión cargada' if r else 'Mapa nuevo')
    def new():
        if dirty() and not messagebox.askyesno('Mapa','¿Descartar borrador?',parent=win):return
        w=simpledialog.askinteger('Nuevo mapa','Ancho (5–80)',minvalue=5,maxvalue=80,parent=win)
        if w is None:return
        h=simpledialog.askinteger('Nuevo mapa','Alto (5–80)',minvalue=5,maxvalue=80,parent=win)
        if h is None:return
        state.update(map=world.template(w,h),parent=None,saved=None,index=0,history=edit.History(),enemy=None,anchor=None,moving=None); chooser.current(0);selected.set('Sin enemigo seleccionado');draw();status.set('Mapa nuevo')
    def title():
        t=simpledialog.askstring('Mapa','Título:',initialvalue=state['map']['title'],parent=win)
        if t is not None:designer.text(t,'Título',120);remember();state['map']['title']=t;draw()
    def bind():
        rs=designer.listing(project)
        if not rs:raise ValueError('Guarda primero una revisión del GDD.')
        rev=simpledialog.askstring('GDD','ID de revisión (última por defecto):',initialvalue=rs[0]['id'],parent=win)
        if not rev:return
        r=designer.load(project,rev); level=simpledialog.askstring('GDD','Nivel: '+', '.join(x['id'] for x in r['design']['levels']),parent=win)
        if not level:return
        d=world.bind(project,state['map'],rev,level);remember();state['map']=d;draw()
    def unbind():
        if state['map']['gdd'] is not None:
            remember();state['map']['gdd']=None;draw();status.set('Vínculo retirado del borrador')
    def save():
        r=world.save(project,state['map'],state['parent']); records.insert(0,r); choices();chooser.current(1);state.update(parent=r['id'],saved=r,index=1);status.set('Guardada '+r['id']+' · '+r['validation']['status'])
    def export():
        if dirty():raise ValueError('Guarda una revisión antes de exportar.')
        status.set(str(world.export(project,state['saved']['id'])))
    preview_busy=False
    def preview(sprites=None,audio_revision=None):
        nonlocal preview_busy
        if preview_busy:return
        if not messagebox.askyesno('Vista previa aislada','¿Crear y abrir una copia jugable del borrador? Las salidas terminarán este nivel. Sin publicar ni guardar el mapa. '+('Confirmas también los derechos de todos los recursos elegidos.' if sprites or audio_revision else 'Se utilizan recursos de referencia.'),parent=win):return
        snapshot=copy.deepcopy(state['map']);preview_busy=True;status.set('Preparando vista previa aislada…');preview_button.state(['disabled'])
        results=queue.Queue()
        def worker():
            try:results.put((True,live_preview.prepare(project,snapshot, sprites=sprites,audio_revision=audio_revision,rights_reviewed=bool(sprites or audio_revision))))
            except Exception as e:results.put((False,str(e)))
        def poll_preview():
            nonlocal preview_busy
            try:ok,value=results.get_nowait()
            except queue.Empty:win.after(80,poll_preview);return
            preview_busy=False;preview_button.state(['!disabled'])
            if not ok:status.set('Vista previa bloqueada');messagebox.showerror('Vista previa',value,parent=win);return
            status.set('Vista previa lista: '+str(value/'build'/'index.html'))
            try:
                if not live_preview.open_preview(value):messagebox.showinfo('Vista previa','Abre manualmente: '+str(value/'build'/'index.html'),parent=win)
            except (ValueError,OSError,RuntimeError) as e:messagebox.showerror('Vista previa',str(e),parent=win)
        threading.Thread(target=worker,daemon=True).start();win.after(80,poll_preview)
    def preview_media():
        if preview_busy:return
        import creative, atmosphere, runtime
        records=creative.inventory(project);audio_records=atmosphere.listing(project)
        popup=tk.Toplevel(win);popup.title('Recursos de vista previa');popup.transient(win);popup.geometry('650x550');popup.grab_set()
        panel=ttk.Frame(popup,padding=10);panel.pack(fill='both',expand=True)
        ttk.Label(panel,text='Sprites y audio de la biblioteca en revisión',wraplength=600).pack(anchor='w')
        labels=['(Referencia)']+[r['id']+' | '+r['filename'] for r in records if r.get('integrity')=='OK' and r.get('asset','').endswith(('.png','.jpg','.jpeg','.gif','.webp'))]
        keys=sorted(runtime.SPRITES|{e['ref'] for e in state['map']['entities'] if e['kind'] in ('enemy','boss')})
        # Bounded form: add individual role assignments, rather than one row per enemy.
        role=ttk.Combobox(panel,values=keys,state='readonly');role.pack(fill='x',pady=3);role.current(0)
        asset=ttk.Combobox(panel,values=labels,state='readonly');asset.pack(fill='x',pady=3);asset.current(0)
        assignments={};summary=tk.StringVar(value='Sin sprites personalizados');ttk.Label(panel,textvariable=summary,wraplength=600).pack(fill='x',pady=5)
        def assign():
            if asset.current()==0:assignments.pop(role.get(),None)
            else:assignments[role.get()]=asset.get().split(' | ',1)[0]
            summary.set('\n'.join(k+': '+v for k,v in sorted(assignments.items())) or 'Sin sprites personalizados')
        ttk.Button(panel,text='Asignar / quitar sprite del rol',command=assign).pack(fill='x')
        ttk.Label(panel,text='Perfil de atmósfera (todos los audios deben estar asignados)').pack(anchor='w',pady=(12,0))
        audio=ttk.Combobox(panel,values=['(Sin audio personalizado)']+[r['id']+' | '+r['profile']['title'] for r in audio_records],state='readonly');audio.pack(fill='x');audio.current(0)
        def start():
            revision=audio.get().split(' | ',1)[0] if audio.current()>0 else None
            popup.destroy();win.grab_set();preview(dict(assignments),revision)
        def close_popup():popup.destroy();win.grab_set()
        ttk.Button(panel,text='Probar con estos recursos',command=guard(start)).pack(fill='x',pady=8)
        popup.protocol('WM_DELETE_WINDOW',close_popup)
    def native_preview():
        from native_world_ui import open_preview
        open_preview(win,state['map'])
    def modular_rooms():
        if state['map']['gdd'] is not None:
            raise ValueError('Desvincula explícitamente el GDD antes de reemplazar el borrador.')
        count=simpledialog.askinteger('Kit modular','Salas (2–4):',minvalue=2,maxvalue=4,parent=win)
        if count is None:return
        theme=simpledialog.askstring('Kit modular','Estilo: archive, bunker o dungeon',initialvalue='archive',parent=win)
        if theme is None:return
        from native_world import rooms
        draft=rooms(count,theme=theme.strip().lower())
        if not messagebox.askyesno('Kit modular','¿Reemplazar el borrador por estas salas? Se puede deshacer. No modifica revisiones guardadas.',parent=win):return
        apply(draft);reset_selection();draw()
    bar=ttk.Frame(outer);bar.pack(fill='x')
    for i,(label,fn) in enumerate([('Nuevo',new),('Título',title),('Deshacer',undo),('Rehacer',redo),('Vincular GDD',bind),('Desvincular',unbind),('Validar',check),('Guardar revisión',save),('Exportar JSON',export)]):
        ttk.Button(bar,text=label,command=guard(fn)).grid(row=i//5,column=i%5,sticky='ew',padx=2,pady=2)
    preview_button=ttk.Button(bar,text='Probar borrador',command=guard(preview));preview_button.grid(row=1,column=4,sticky='ew',padx=2,pady=2)
    ttk.Button(bar,text='Probar con multimedia',command=guard(preview_media)).grid(row=2,column=0,columnspan=5,sticky='ew',padx=2,pady=2)
    ttk.Button(bar,text='Vista 3D / Exportar Rust',command=guard(native_preview)).grid(row=3,column=0,columnspan=3,sticky='ew',padx=2,pady=2)
    ttk.Button(bar,text='Kit modular de salas',command=guard(modular_rooms)).grid(row=3,column=3,columnspan=2,sticky='ew',padx=2,pady=2)
    for i in range(5):bar.columnconfigure(i,weight=1)
    tool.trace_add('write',cancel_tool)
    win.bind('<Escape>',cancel_tool);win.bind('<Control-z>',lambda e:undo());win.bind('<Control-y>',lambda e:redo())
    def close():
        if preview_busy:messagebox.showinfo('Vista previa','La copia todavía se está preparando.',parent=win);return
        if not dirty() or messagebox.askyesno('Mapa','¿Cerrar y descartar borrador?',parent=win):win.destroy()
    win.protocol('WM_DELETE_WINDOW',close);chooser.bind('<<ComboboxSelected>>',guard(choose));canvas.bind('<Button-1>',guard(click));draw();return win
