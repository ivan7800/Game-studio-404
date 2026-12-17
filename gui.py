"""RC28 native desktop workspace; long-running operations do not block Tk."""
import json, threading, queue, tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import studio
import creative
import mcp_probe
import agents
import desktop
import smart_setup
import autoupdate
import project_manager
import ai_creator
import desktop_shell as shell_model
import desktop_views as views
import premium_ui as premium
import godot_center
import experience
import experience_ui
import production_ui
import team404_ui
import simplicity404 as ux
import art_bridge
import guided_progress
import guided_handoff

def run(smoke=False):
    art=art_bridge.ArtBridge()
    root=tk.Tk(); root.title('GAME STUDIO 404 PRO | '+studio.VERSION); root.geometry('1320x820'); root.minsize(1000,660)
    palette=premium.PALETTE.copy()
    root.bind('<Destroy>',lambda e:art.close() if e.widget is root else None,add='+')
    root.configure(bg=palette['bg']); root.option_add('*Toplevel.background',palette['panel']); style=ttk.Style(root); style.theme_use('clam')
    style.configure('.',font=('Segoe UI',10),background=palette['panel'],foreground=palette['text'],fieldbackground=palette['surface'])
    style.configure('TButton',padding=(10,7),bordercolor=palette['border'],lightcolor=palette['border'],darkcolor=palette['border'],relief='flat',anchor='w',background=palette['surface']); style.map('TButton',background=[('disabled',palette['panel']),('pressed',palette['select']),('active',palette['select'])],bordercolor=[('focus',palette['accent'])],foreground=[('disabled','#72879b')]); style.configure('Accent.TButton',background=palette['select'],foreground=palette['text']);style.configure('Header.TFrame',background=palette['bg']);style.configure('Header.TLabel',background=palette['bg'],foreground=palette['text'],font=('Segoe UI',19,'bold'));style.configure('HeaderBrand.TLabel',background=palette['bg'],foreground=palette['accent'],font=('Segoe UI',10,'bold'));style.configure('HeaderMuted.TLabel',background=palette['bg'],foreground=palette['muted']);style.configure('Card.TFrame',background=palette['surface']);style.configure('Context.TLabel',background=palette['surface'],foreground=palette['accent'],padding=(10,7),font=('Segoe UI',10,'bold'))
    style.configure('Title.TLabel',font=('Segoe UI',21,'bold')); style.configure('Section.TLabel',font=('Segoe UI',16,'bold')); style.configure('Muted.TLabel',foreground=palette['muted']); style.configure('Metric.TLabel',font=('Segoe UI',24,'bold'),foreground=palette['accent']); style.configure('Brand.TLabel',font=('Segoe UI',10,'bold'),foreground=palette['accent'])
    style.configure('Treeview',bordercolor='#30475c',lightcolor='#30475c',darkcolor='#30475c',background=palette['bg'],fieldbackground=palette['bg'],foreground=palette['text'],rowheight=25,borderwidth=0); style.configure('Treeview.Heading',bordercolor='#30475c',lightcolor='#30475c',darkcolor='#30475c',background=palette['surface'],foreground=palette['text'],font=('Segoe UI',10,'bold'));style.map('Treeview',background=[('selected',palette['select'])],foreground=[('selected','#ffffff')])
    style.map('TCombobox',fieldbackground=[('readonly',palette['surface'])],foreground=[('readonly',palette['text'])],selectbackground=[('readonly',palette['surface'])],selectforeground=[('readonly',palette['text'])]); style.configure('TEntry',insertcolor=palette['text'],bordercolor='#30475c',lightcolor='#30475c',darkcolor='#30475c');style.configure('TCombobox',bordercolor='#30475c',lightcolor='#30475c',darkcolor='#30475c',arrowcolor=palette['text']);style.configure('Vertical.TScrollbar',background='#30475c',troughcolor=palette['bg'],bordercolor='#30475c',lightcolor='#30475c',darkcolor='#30475c',arrowcolor=palette['muted']);style.configure('Horizontal.TScrollbar',background='#30475c',troughcolor=palette['bg'],bordercolor='#30475c',lightcolor='#30475c',darkcolor='#30475c',arrowcolor=palette['muted']);style.configure('Horizontal.TProgressbar',background=palette['accent'],troughcolor=palette['bg'],bordercolor='#30475c',lightcolor='#30475c',darkcolor='#30475c');style.configure('Metric.TFrame',background=palette['surface']);style.configure('MetricCaption.TLabel',background=palette['surface'],foreground=palette['muted']);style.configure('Metric.TLabel',background=palette['surface'])
    shell=ttk.Frame(root,padding=14); shell.pack(fill='both',expand=True)
    header=ttk.Frame(shell,padding=(12,8),style='Header.TFrame');header.pack(fill='x',pady=(0,10));brand=ttk.Frame(header,style='Header.TFrame');brand.pack(side='left')
    ttk.Label(brand,text='UNIVERSO 404  /  ESTUDIO DE DESARROLLO',style='HeaderBrand.TLabel').pack(anchor='w');ttk.Label(brand,text='GAME STUDIO 404',style='Header.TLabel').pack(anchor='w')
    ttk.Label(header,text=studio.VERSION+'  |  Local',style='HeaderMuted.TLabel').pack(side='right',anchor='n',pady=8)
    body=ttk.Panedwindow(shell,orient='horizontal'); body.pack(fill='both',expand=True)
    left=ttk.Frame(body,padding=(4,4,12,4)); right=ttk.Frame(body,padding=(12,4,4,4)); body.add(left,weight=0); body.add(right,weight=1)
    ttk.Label(left,text='PROYECTO ACTIVO',style='Brand.TLabel').pack(anchor='w')
    query=tk.StringVar(); state_filter=tk.StringVar(value='Todos')
    search=ttk.Entry(left,textvariable=query,width=27);search.pack(fill='x',pady=(5,3));ttk.Label(left,text='Buscar por nombre',style='Muted.TLabel').pack(anchor='w')
    filters=ttk.Combobox(left,textvariable=state_filter,values=('Todos',*shell_model.STATUS_LABELS.values()),state='readonly',width=25);filters.pack(fill='x',pady=(4,4))
    project_list=ttk.Frame(left); project_list.pack(fill='x',pady=(0,4))
    box=tk.Listbox(project_list,bg=palette['bg'],fg=palette['text'],selectbackground=palette['select'],selectforeground='#ffffff',font=('Segoe UI',10),exportselection=False,height=5,width=29,relief='flat',highlightthickness=1,highlightbackground=palette['border'],highlightcolor=palette['accent']); box.pack(side='left',fill='both',expand=True)
    ps=ttk.Scrollbar(project_list,command=box.yview); ps.pack(side='right',fill='y'); box.configure(yscrollcommand=ps.set)
    summary=tk.StringVar(); ttk.Label(left,textvariable=summary,wraplength=230,style='Muted.TLabel').pack(anchor='w',pady=(0,8))
    ttk.Separator(left).pack(fill='x',pady=(0,8));ttk.Label(left,text='MODO DE TRABAJO',style='Brand.TLabel').pack(anchor='w')
    work_mode=tk.StringVar(value='Guiado')
    mode_picker=ttk.Combobox(left,textvariable=work_mode,values=ux.MODES,state='readonly',width=25);mode_picker.pack(fill='x',pady=(4,4))
    simple_nav=ttk.Frame(left);simple_nav.pack(fill='x',pady=(0,4))
    ttk.Button(simple_nav,text='Inicio',command=lambda:open_module('Inicio')).pack(fill='x',pady=2)
    ttk.Button(simple_nav,text='Asistente de estudio',command=lambda:assistant_dialog()).pack(fill='x',pady=2)
    ttk.Button(simple_nav,text='¿Cómo funciona?',command=lambda:creator_manual() if section.get()=='Inicio' else help_dialog(section.get())).pack(fill='x',pady=2)
    nav_heading=ttk.Label(left,text='HERRAMIENTAS',style='Brand.TLabel');nav_heading.pack(anchor='w')
    nav_frame=ttk.Frame(left); nav_frame.pack(fill='both',expand=True,pady=4)
    nav=ttk.Treeview(nav_frame,show='tree',selectmode='browse',height=10);nav.column('#0',width=245,minwidth=195,stretch=True);nav.pack(side='left',fill='both',expand=True)
    ns=ttk.Scrollbar(nav_frame,command=nav.yview);ns.pack(side='right',fill='y');nav.configure(yscrollcommand=ns.set);nav.tag_configure('group',foreground=palette['accent'],font=('Segoe UI',9,'bold'));nav.tag_configure('module',font=('Segoe UI',10))
    modules=tuple(shell_model.MODULES)
    for i,(group,members) in enumerate(shell_model.GROUPS):
        gid='group-'+str(i);nav.insert('','end',iid=gid,text=group,open=True,tags=('group',))
        for m in members:nav.insert(gid,'end',iid=m,text=shell_model.MODULES[m][0],tags=('module',))
    section=tk.StringVar(value='Inicio'); section_label=tk.StringVar(); description=tk.StringVar(); context=tk.StringVar(value='Ningún proyecto seleccionado')
    ttk.Label(right,textvariable=section_label,style='Section.TLabel').pack(anchor='w');ttk.Label(right,textvariable=context,style='Context.TLabel').pack(fill='x',pady=(5,3));ttk.Label(right,textvariable=description,style='Muted.TLabel',wraplength=650).pack(anchor='w',pady=(0,10))
    expand_actions=False
    toggle_actions=ttk.Button(right,text='Ver todas las opciones',command=lambda:toggle_action_visibility())
    tool_panel=ttk.Frame(right); tool_panel.pack(fill='x'); bar=tool_panel
    panels={m:ttk.Frame(tool_panel) for m in modules};action_index={m:[] for m in modules};layout_cols=2
    for panel in panels.values():
        panel.columnconfigure(0,weight=1,uniform='actions');panel.columnconfigure(1,weight=1,uniform='actions')
    home_panel=ttk.Frame(right);home_metrics=ttk.Frame(home_panel);home_metrics.pack(fill='x',pady=(0,10))
    metrics=[tk.StringVar(value='—') for _ in range(3)]
    for i,title in enumerate(('Proyectos registrados','Copias locales','Sin copia Git local')):
        f=ttk.Frame(home_metrics,padding=10,style='Metric.TFrame');f.grid(row=0,column=i,sticky='nsew',padx=(0,7) if i<2 else 0);home_metrics.columnconfigure(i,weight=1,uniform='metrics');ttk.Label(f,text=title,style='MetricCaption.TLabel').pack(anchor='w');ttk.Label(f,textvariable=metrics[i],style='Metric.TLabel').pack(anchor='w')
    ttk.Label(home_panel,text='Crea tu videojuego',style='Section.TLabel').pack(anchor='w',pady=(2,6))
    home_tree=views.table(home_panel,[('name','Proyecto',210),('state','Estado local',155),('repo','Repositorio',210)],rows=4)
    for tag,color in [('local',palette['accent']),('review',palette['warning']),('pending',palette['muted']),('danger',palette['danger'])]:home_tree.tag_configure(tag,foreground=color)
    home_note=ttk.Label(home_panel,text='Selecciona un proyecto. Los estados describen la copia local, no la disponibilidad en GitHub.',style='Muted.TLabel',wraplength=620);home_note.pack(anchor='w',pady=(4,4))
    shortcuts=ttk.Frame(home_panel);shortcuts.pack(fill='x',pady=(0,8))
    creator_home = (
        ('wizard', 'Nuevo videojuego', 'Crea una plantilla local.'),
        ('Proyectos', 'Continuar proyecto', 'Selecciona un juego existente.'),
        ('academy', 'Aprender con un ejemplo', 'Abre las lecciones existentes.'),
        ('Configuración', 'Configuración inicial', 'Comprueba los requisitos.'),
        ('advanced', 'Herramientas avanzadas', 'Muestra todos los departamentos.'),
    )
    def production_journey():
        if busy:return
        win=tk.Toplevel(root);win.title('Crear videojuego · Guía de producción');win.transient(root);win.geometry('780x700');win.minsize(650,620)
        frame=ttk.Frame(win,padding=18);frame.pack(fill='both',expand=True)
        phases=(
            ('Idea','Describe el juego, su público y objetivo.','Una idea revisada por ti.', 'Game Director'),
            ('Diseño','Define mecánicas, perspectiva y duración.','Documento de diseño revisado.', 'Game Designer'),
            ('Tecnología','Comprueba requisitos y crea una plantilla local.','Plantilla abierta y comprobada.', 'Godot Center'),
            ('Arte','Define estilo, personajes y recursos.','Recursos exportados y revisados.', 'Creative Engine'),
            ('Narrativa y mundo','Diseña mapas, misiones y progresión.','Mapa y campaña revisados.', 'World Builder'),
            ('Prototipo','Construye una primera experiencia jugable.','Prototipo local probado.', 'Game Factory'),
            ('Producción','Amplía contenido y coordina las tareas.','Entregas integradas y revisadas.', 'Agent Engine'),
            ('Pruebas','Ejecuta pruebas y corrige errores.','Evidencias actuales y bloqueos resueltos.', 'Quality Gate'),
            ('Publicación','Revisa versión, permisos y evidencias.','Plan aprobado; publicar requiere autorización.', 'GitHub Publisher'),
        )
        project=active
        try:initial=guided_progress.load(project) if project else 0
        except (ValueError,OSError) as exc:
            win.destroy();messagebox.showerror('Progreso no legible',str(exc),parent=root);return
        position=tk.IntVar(value=initial);heading=tk.StringVar();instructions=tk.StringVar();expected=tk.StringVar()
        ttk.Label(frame,text='Proyecto: '+(project or 'Sin seleccionar · recorrido temporal'),wraplength=580).pack(anchor='w')
        ttk.Label(frame,textvariable=heading,style='Section.TLabel',wraplength=580).pack(anchor='w',pady=12)
        ttk.Label(frame,textvariable=instructions,wraplength=580,justify='left').pack(anchor='w',pady=8)
        ttk.Label(frame,textvariable=expected,wraplength=580,justify='left').pack(anchor='w',pady=8)
        delivery_status=tk.StringVar()
        ttk.Label(frame,textvariable=delivery_status,wraplength=620,style='Muted.TLabel').pack(anchor='w')
        ttk.Label(frame,text='Entrega de esta fase (resumen, resultado o referencias de archivos):').pack(anchor='w',pady=(6,2))
        delivery=tk.Text(frame,height=6,wrap='word',undo=True)
        delivery.pack(fill='both',expand=True)
        def save_delivery():
            if busy or active!=project or not project:return
            try:
                guided_handoff.save(project,position.get(),delivery.get('1.0','end-1c'))
                delivery_status.set(guided_handoff.status(project,position.get())+' · Guardado local; no es una aprobación.')
            except (ValueError,OSError) as exc:messagebox.showerror('Entrega',str(exc),parent=win)
        def previous_delivery():
            if not project or active!=project or position.get()==0:return
            try:r=guided_handoff.load(project,position.get()-1)
            except (ValueError,OSError) as exc:messagebox.showerror('Entrega',str(exc),parent=win);return
            if not r:messagebox.showinfo('Entrega anterior','Todavía no hay una entrega anterior.',parent=win);return
            popup=tk.Toplevel(win);popup.title('Entrega anterior · '+project);popup.geometry('650x420')
            t=tk.Text(popup,wrap='word');t.pack(fill='both',expand=True);t.insert('1.0',r['text']);t.configure(state='disabled')
            def copy():
                root.clipboard_clear();root.clipboard_append(r['text'])
            ttk.Button(popup,text='Copiar entrega anterior',command=copy).pack(fill='x')
        delivery_actions=ttk.Frame(frame);delivery_actions.pack(fill='x')
        save_button=ttk.Button(delivery_actions,text='Guardar entrega',command=save_delivery);save_button.pack(side='left')
        previous_button=ttk.Button(delivery_actions,text='Ver entrega anterior',command=previous_delivery);previous_button.pack(side='left')
        def paste_result():
            if busy or active!=project or result_scope!=project or not project:return
            delivery.insert('end',output.get('1.0','end-1c'))
        paste_button=ttk.Button(delivery_actions,text='Traer último resultado',command=paste_result);paste_button.pack(side='left')
        ttk.Label(frame,text='Registrar una entrega no verifica su calidad ni autoriza publicar.',wraplength=620,style='Muted.TLabel').pack(anchor='w')
        def leave_changes():
            if not project or delivery.cget('state')!='normal':return True
            try:r=guided_handoff.load(project,position.get())
            except (ValueError,OSError) as exc:messagebox.showerror('Entrega',str(exc),parent=win);return False
            return delivery.get('1.0','end-1c')==(r['text'] if r else '') or messagebox.askyesno('Cambios sin guardar','¿Salir de esta fase sin guardar los cambios?',parent=win)
        def launch():
            if busy or not leave_changes():return
            if active!=project:
                messagebox.showwarning('Proyecto cambiado','Cierra y vuelve a abrir la guía para el proyecto activo.',parent=win);return
            if position.get()==2:
                start_wizard();return
            try:selected()
            except ValueError as exc:messagebox.showwarning('Selecciona un proyecto',str(exc),parent=win);return
            if position.get()==5:
                try:idea=guided_handoff.load(project,0)
                except (ValueError,OSError) as exc:messagebox.showerror('Idea',str(exc),parent=win);return
                open_module('Game Factory');win.destroy()
                if idea:creator_new(prefill=idea['text'])
                return
            open_module(phases[position.get()][3]);win.destroy()
        ttk.Button(frame,text='Abrir herramienta de esta fase',command=launch,style='Accent.TButton').pack(fill='x',pady=8)
        controls=ttk.Frame(frame);controls.pack(fill='x',side='bottom')
        def render():
            i=position.get();title,body,result,_=phases[i]
            heading.set(f'{i+1}/9 · {title}');instructions.set(body);expected.set('Resultado esperado: '+result)
            delivery.configure(state='normal');delivery.delete('1.0','end')
            try:
                record=guided_handoff.load(project,i) if project else None
                if record:delivery.insert('1.0',record['text'])
                delivery_status.set(guided_handoff.status(project,i) if project else 'Crea o selecciona un proyecto para guardar entregas.')
            except (ValueError,OSError) as exc:
                delivery_status.set('Entrega no legible: '+str(exc));delivery.configure(state='disabled')
            if not project:delivery.configure(state='disabled')
            save_button.state(['!disabled'] if project else ['disabled'])
            previous_button.state(['!disabled'] if project and i else ['disabled'])
            paste_button.state(['!disabled'] if project and result_scope==project else ['disabled'])
            prev.state(['disabled'] if i==0 else ['!disabled']);nxt.state(['disabled'] if i==8 else ['!disabled'])
        def move(delta):
            if not leave_changes():return
            target=max(0,min(8,position.get()+delta))
            try:
                if project:guided_progress.save(project,target)
            except (ValueError,OSError) as exc:
                messagebox.showerror('No se pudo guardar',str(exc),parent=win);return
            position.set(target);render()
        prev=ttk.Button(controls,text='Anterior',command=lambda:move(-1));prev.pack(side='left')
        nxt=ttk.Button(controls,text='Siguiente',command=lambda:move(1));nxt.pack(side='right')
        def close_guide():
            if leave_changes():win.destroy()
        win.protocol('WM_DELETE_WINDOW',close_guide)
        ttk.Button(frame,text='Cerrar guía',command=close_guide).pack(anchor='e',pady=8)
        render()
        win.journey_position=position
        return win
    def guided_setup():
        if busy:return
        win=tk.Toplevel(root);win.title('Configuración inicial · Guided Creator');win.transient(root);win.geometry('680x520');win.minsize(580,450)
        frame=ttk.Frame(win,padding=16);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='Prepara solo lo que necesitas',style='Section.TLabel').pack(anchor='w')
        ttk.Label(frame,text='Selecciona tu objetivo. La detección no instala programas ni comprueba cuentas.',wraplength=580).pack(anchor='w',pady=8)
        choice=tk.StringVar(value='Godot')
        ttk.Combobox(frame,textvariable=choice,values=('Godot','Web','IA opcional'),state='readonly').pack(fill='x')
        result=tk.Text(frame,height=12,wrap='word',state='disabled');result.pack(fill='both',expand=True,pady=8)
        def scan():
            try:
                report=smart_setup.scan()
                import shutil
                if choice.get()=='Godot':
                    found=any(shutil.which(n) for n in ('godot','godot4','godot.exe','Godot.exe'))
                    lines=['Godot 4: '+('detectado en PATH; versión sin comprobar' if found else 'no detectado en PATH; puede estar instalado en otra carpeta'),
                           'Abre Godot Command Center para comprobar el motor y crear una plantilla.',
                           'Git: '+report['tools']['git']['status']+' (opcional para empezar; necesario para flujos Git).']
                elif choice.get()=='Web':
                    lines=['Playwright: '+report['packages']['playwright']+' (necesario para QA automatizado, no para abrir un HTML).',
                           'Chromium: '+report['browser']['status'],
                           'Node: '+report['tools']['node']['status']+' (necesario solo para herramientas que lo requieran).',
                           'Abre Producción de juegos para preparar un prototipo web.']
                else:
                    lines=['Codex: '+report['tools']['codex']['status'],
                           'REA MCP: '+report['rea_mcp']['status'],
                           'OhMyGame MCP: '+report['ohmygame_mcp']['status'],
                           'Todos son opcionales para empezar. Comprueba cuentas y autoriza cada ejecución por separado.']
                body='\\n\\n'.join(lines)
            except (OSError,ValueError) as exc:body='No se pudo completar la detección: '+str(exc)
            result.configure(state='normal');result.delete('1.0','end');result.insert('end',body);result.configure(state='disabled')
        def go():
            if busy:return
            route={'Godot':'Godot Center','Web':'Game Factory','IA opcional':'Configuración'}[choice.get()]
            win.destroy();open_module(route)
        ttk.Button(frame,text='Comprobar requisitos',command=scan).pack(fill='x',pady=3)
        ttk.Button(frame,text='Abrir herramienta correspondiente',command=go,style='Accent.TButton').pack(fill='x',pady=3)
        choice.trace_add('write',lambda *_:scan())
        scan()
        return win
    def creator_manual():
        from pathlib import Path
        path=Path(__file__).resolve().parent/'GUIDED-CREATOR-404.md'
        if not path.is_file():
            messagebox.showwarning('Manual no incluido','Consulta GUIDED-CREATOR-404.md en el repositorio de esta versión.',parent=root);return
        try:body=path.read_text(encoding='utf-8')
        except (OSError,UnicodeError) as exc:
            messagebox.showerror('Manual',str(exc),parent=root);return
        win=tk.Toplevel(root);win.title('Manual · Guided Creator');win.geometry('780x620')
        frame=ttk.Frame(win,padding=12);frame.pack(fill='both',expand=True)
        view=tk.Text(frame,wrap='word',padx=12,pady=12);view.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(frame,command=view.yview);scroll.pack(side='right',fill='y');view.configure(yscrollcommand=scroll.set)
        view.insert('1.0',body);view.configure(state='disabled')
        return win
    def home_action(m):
        if busy:return
        if m=='wizard':
            name=simpledialog.askstring('Nuevo videojuego','Nombre del proyecto (letras, números, guiones; no requiere GitHub):',parent=root)
            if not name:return
            try:
                studio.register_local(name);query.set('');state_filter.set('Todos');refresh();pick_project(name)
            except (ValueError,OSError) as exc:messagebox.showerror('Nuevo videojuego',str(exc),parent=root);return
            return production_journey()
        if m=='Proyectos' and active:return production_journey()
        if m=='Configuración':return guided_setup()
        if m=='academy':
            from pathlib import Path
            tutorial=Path(__file__).resolve().parent/'docs'/'black-signal-tutorial.html'
            if not tutorial.is_file():
                messagebox.showwarning('Tutorial no incluido','Esta instalación no contiene BLACK SIGNAL. Abriendo la academia existente.',parent=root)
                return experience_ui.academy(root)
            if not studio.webbrowser.open(tutorial.as_uri()):
                messagebox.showerror('Navegador','No se pudo abrir el tutorial local.',parent=root)
            return
        if m=='advanced':
            work_mode.set('Profesional');apply_mode();return
        open_module(m)
    for i,(m,label,hint) in enumerate(creator_home):
        shortcuts.columnconfigure(i%3,weight=1,uniform='quick');ttk.Button(shortcuts,text=label,command=lambda m=m:home_action(m),style='Accent.TButton' if m=='wizard' else 'TButton').grid(row=i//3,column=i%3,sticky='ew',padx=3,pady=3)
    ttk.Label(home_panel,text='Empieza por Nuevo videojuego o continúa uno existente. Las herramientas avanzadas son opcionales.',wraplength=620,style='Muted.TLabel').pack(anchor='w',pady=(0,4))
    tools_status=tk.StringVar(value='');tools_label=ttk.Label(home_panel,textvariable=tools_status,style='Muted.TLabel',wraplength=650);tools_label.pack(anchor='w',pady=(4,0))
    # Allocate bottom controls before the flexible table so compact windows do not clip them.
    tools_label.pack_configure(side='bottom',before=home_tree.master,fill='x');shortcuts.pack_configure(side='bottom',before=home_tree.master);home_note.pack_configure(side='bottom',before=home_tree.master,fill='x')
    output_area=ttk.Frame(right)
    result_header=ttk.Frame(output_area);result_header.pack(fill='x',pady=(0,5));result_title=tk.StringVar(value='Resultados de operaciones');ttk.Label(result_header,textvariable=result_title,style='Brand.TLabel',wraplength=570).pack(side='left',anchor='w')
    output_body=ttk.Frame(output_area);output_body.pack(fill='both',expand=True)
    output=tk.Text(output_body,bg=palette['bg'],fg=palette['text'],insertbackground='white',wrap='word',font=('Consolas',10),state='disabled',relief='flat',padx=10,pady=8,highlightthickness=1,highlightbackground=palette['border'],highlightcolor=palette['accent']);output.pack(side='left',fill='both',expand=True)
    oscr=ttk.Scrollbar(output_body,command=output.yview); oscr.pack(side='right',fill='y'); output.configure(yscrollcommand=oscr.set)
    def copy_output():
        root.clipboard_clear();root.clipboard_append(output.get('1.0','end-1c'))
    ttk.Button(result_header,text='Copiar resultado',command=copy_output).pack(side='right')
    footer=ttk.Frame(shell);footer.pack(fill='x',pady=(8,0));status=tk.StringVar(value='Preparado');ttk.Label(footer,textvariable=status,style='Muted.TLabel').pack(side='left');progress=ttk.Progressbar(footer,mode='indeterminate',length=100);ttk.Label(footer,text='Local · Publicación bajo autorización',style='Muted.TLabel').pack(side='right',padx=10)
    q=queue.Queue(); buttons=list(shortcuts.winfo_children()); busy=False; data={'projects':[],'registered':0,'local':0}; active=None; syncing=False; result_scope=None
    def show(s,keep_scope=False):
        nonlocal result_scope
        if not keep_scope:result_scope=None
        output.configure(state='normal'); output.delete('1.0','end'); output.insert('end',s); output.configure(state='disabled')
    def display_actions():
        m=section.get()
        toggle_actions.pack_forget()
        if m not in panels:return
        bs=action_index[m];labels=[b.cget('text') for b in bs]
        visible=ux.visible_actions(m,labels,work_mode.get(),expand_actions)
        for b in bs:b.grid_remove()
        for i,b in enumerate(b for b in bs if b.cget('text') in visible):
            b.grid(row=i//layout_cols,column=i%layout_cols,sticky='ew',padx=3,pady=3)
        if work_mode.get()=='Guiado' and m!='Inicio' and len(ux.visible_actions(m,labels,'Guiado'))<len(labels):
            toggle_actions.configure(text='Mostrar solo opciones recomendadas' if expand_actions else 'Ver todas las opciones de esta pantalla')
            toggle_actions.pack(fill='x',before=tool_panel,pady=(0,4))
    def toggle_action_visibility():
        nonlocal expand_actions
        expand_actions=not expand_actions
        display_actions()
    def apply_mode(event=None):
        nonlocal expand_actions
        expand_actions=False
        mode=work_mode.get()
        if mode not in ux.MODES:
            work_mode.set('Guiado');mode='Guiado'
        if mode=='Guiado':
            nav_frame.pack_forget();nav_heading.pack_forget()
        else:
            nav_heading.pack(anchor='w');nav_frame.pack(fill='both',expand=True,pady=4)
            for gid in nav.get_children():nav.item(gid,open=mode=='Experto')
            if section.get() in modules:nav.see(section.get())
        if mode=='Experto':
            tools_label.pack(side='bottom',before=home_tree.master,fill='x')
        else:tools_label.pack_forget()
        if section.get() in modules:description.set(ux.guidance(section.get())[0]+' · Consulta ¿Cómo funciona? para ver los pasos.' if mode=='Guiado' else shell_model.MODULES[section.get()][1])
        display_actions()
    mode_picker.bind('<<ComboboxSelected>>',apply_mode)
    def navigate(event=None):
        nonlocal expand_actions
        items=nav.selection()
        if not items or items[0] not in modules:return
        m=items[0]
        if m!=section.get():expand_actions=False
        section.set(m);section_label.set(shell_model.MODULES[m][0]);description.set(ux.guidance(m)[0]+' · Consulta ¿Cómo funciona? para ver los pasos.' if work_mode.get()=='Guiado' else shell_model.MODULES[m][1])
        for p in panels.values():p.pack_forget()
        home_panel.pack_forget();output_area.pack_forget()
        panels[m].pack(fill='x')
        if m=='Inicio':home_panel.pack(fill='both',expand=True)
        else:output_area.pack(fill='both',expand=True,pady=(10,0))
        display_actions()
    def open_module(m):
        nav.selection_set(m);nav.see(m);navigate()
    nav.bind('<<TreeviewSelect>>',navigate)
    def help_dialog(module):
        title,steps,related=ux.guidance(module)
        win=tk.Toplevel(root);win.title('Ayuda · '+shell_model.MODULES[module][0]);win.transient(root);win.geometry('660x490');win.minsize(480,360)
        frame=ttk.Frame(win,padding=16);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text=title,style='Section.TLabel',wraplength=570).pack(anchor='w',pady=(0,10))
        for i,line in enumerate(steps,1):
            ttk.Label(frame,text=f'{i}. {line}',wraplength=570,justify='left').pack(anchor='w',pady=5)
        ttk.Label(frame,text='Herramientas relacionadas',style='Brand.TLabel').pack(anchor='w',pady=(12,3))
        def go(m):
            win.destroy();open_module(m)
        for m in related:
            ttk.Button(frame,text=shell_model.MODULES[m][0],command=lambda m=m:go(m)).pack(fill='x',pady=2)
        ttk.Button(frame,text='Recorrido paso a paso',command=lambda:(win.destroy(),walkthrough_dialog(module)),style='Accent.TButton').pack(fill='x',pady=(8,0))
        ttk.Button(frame,text='Cerrar',command=win.destroy).pack(anchor='e',pady=8)
        win.bind('<Escape>',lambda e:win.destroy())
        return win
    def walkthrough_dialog(module):
        win=tk.Toplevel(root);win.title('Recorrido paso a paso · 404');win.transient(root);win.geometry('680x500');win.minsize(580,450)
        frame=ttk.Frame(win,padding=16);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='Aprende haciendo',style='Section.TLabel').pack(anchor='w')
        ttk.Label(frame,textvariable=context,wraplength=550).pack(anchor='w',pady=(4,4))
        names=list(ux.TOURS)
        current_label='Ayuda de esta herramienta'
        if module!='Inicio':names.insert(0,current_label)
        default=next((label for route,label,_ in ux.HOME if route==module and route!='wizard'),names[0])
        choice=tk.StringVar(value=default)
        ttk.Combobox(frame,textvariable=choice,values=names,state='readonly').pack(fill='x',pady=(4,8))
        position=0;number=tk.StringVar();title=tk.StringVar();instructions=tk.StringVar();expected=tk.StringVar()
        ttk.Label(frame,textvariable=number,style='Brand.TLabel').pack(anchor='w')
        ttk.Label(frame,textvariable=title,style='Section.TLabel',wraplength=550).pack(anchor='w',pady=5)
        ttk.Label(frame,textvariable=instructions,wraplength=540,justify='left').pack(anchor='w',pady=8)
        ttk.Label(frame,text='Qué debes comprobar',style='Brand.TLabel').pack(anchor='w',pady=(8,2))
        ttk.Label(frame,textvariable=expected,wraplength=540,justify='left').pack(anchor='w')
        ttk.Label(frame,text='Avanzar no verifica resultados ni completa tareas. Comprueba el resultado en la pantalla original.',style='Muted.TLabel',wraplength=540).pack(anchor='w',pady=(10,6))
        def steps():
            if choice.get()==current_label:
                name,lines,_=ux.guidance(module)
                return tuple((module,name,line,'Comprueba el resultado antes de continuar.') for line in lines)
            return ux.walkthrough(choice.get())
        def render():
            seq=steps();route,t,i,e=seq[position];number.set(f'Paso {position+1} de {len(seq)}');title.set(t);instructions.set(i);expected.set(e)
            prev.state(['disabled'] if position==0 else ['!disabled'])
            nxt.state(['disabled'] if position==len(seq)-1 else ['!disabled'])
            jump.configure(text='Abrir asistente de creación' if route=='wizard' else 'Ir a '+shell_model.MODULES[route][0])
        def advance(delta):
            nonlocal position
            position=ux.move_step(position,delta,len(steps()));render()
        def reset(*_):
            nonlocal position
            position=0;render()
        def go():
            if busy:
                messagebox.showinfo('Operación activa','Termina la operación actual antes de abrir otra pantalla.',parent=win);return
            route=steps()[position][0]
            if route=='wizard':
                child=start_wizard()
                if child:win.withdraw();child.bind('<Destroy>',lambda e:win.deiconify() if e.widget==child and win.winfo_exists() else None,add='+')
            else:
                open_module(route);root.lift()
        jump=ttk.Button(frame,command=go,style='Accent.TButton');jump.pack(fill='x',pady=(5,10))
        bar=ttk.Frame(frame);bar.pack(fill='x')
        prev=ttk.Button(bar,text='Anterior',command=lambda:advance(-1));prev.pack(side='left')
        nxt=ttk.Button(bar,text='Siguiente',command=lambda:advance(1));nxt.pack(side='left',padx=5)
        ttk.Button(bar,text='Cerrar',command=win.destroy).pack(side='right')
        choice.trace_add('write',reset);win.bind('<Escape>',lambda e:win.destroy())
        win.tour_fields={'choice':choice,'number':number,'prev':prev,'next':nxt,'jump':jump}
        render();return win
    def assistant_dialog():
        win=tk.Toplevel(root);win.title('Asistente de estudio · 404');win.transient(root);win.geometry('680x570');win.minsize(480,400)
        frame=ttk.Frame(win,padding=16);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='¿Qué quieres conseguir?',style='Section.TLabel').pack(anchor='w')
        ttk.Label(frame,text='Orientador local por reglas. Sugiere herramientas; no ejecuta agentes, no cambia archivos ni publica.',style='Muted.TLabel',wraplength=600).pack(anchor='w',pady=6)
        ttk.Label(frame,textvariable=context,wraplength=600).pack(anchor='w')
        goal=tk.Text(frame,height=4,wrap='word',bg=palette['bg'],fg=palette['text'],insertbackground='white');goal.pack(fill='x',pady=8)
        result=ttk.Frame(frame);result.pack(fill='both',expand=True)
        error=tk.StringVar();ttk.Label(frame,textvariable=error,wraplength=600).pack(anchor='w')
        def go(m):
            win.destroy();open_module(m)
        def plan():
            for child in result.winfo_children():child.destroy()
            try:routes=ux.recommend(goal.get('1.0','end-1c'))
            except ValueError as e:error.set(str(e));return
            error.set('Revisa la sugerencia y elige una herramienta.')
            for m in routes:
                title,steps,_=ux.guidance(m)
                ttk.Label(result,text=title,style='Brand.TLabel',wraplength=600).pack(anchor='w',pady=(5,0))
                ttk.Label(result,text=' · '.join(steps),wraplength=600,justify='left').pack(anchor='w')
                ttk.Button(result,text='Ir a '+shell_model.MODULES[m][0],command=lambda m=m:go(m)).pack(anchor='w',pady=3)
        ttk.Button(frame,text='Preparar orientación',command=plan,style='Accent.TButton').pack(anchor='w',before=result)
        win.bind('<Escape>',lambda e:win.destroy());goal.focus_set()
        win.ux_fields={'goal':goal,'plan':plan,'result':result,'error':error}
        return win
    def context_update():
        record=next((p for p in data['projects'] if p['project']==active),None)
        context.set('Proyecto: '+active+'  ·  '+shell_model.STATUS_LABELS.get(record['status'],record['status']) if record else 'Ningún proyecto seleccionado')
    def display_projects(*args):
        nonlocal active,syncing
        if busy:return
        visible=shell_model.filtered_projects(data,query.get(),state_filter.get())
        syncing=True
        try:
            box.delete(0,'end');home_tree.delete(*home_tree.get_children())
            if active not in {p['project'] for p in visible}:active=None
            for i,p in enumerate(visible):
                n=p['project'];box.insert('end',n);home_tree.insert('','end',iid=n,values=(n,shell_model.STATUS_LABELS.get(p['status'],p['status']),p.get('url','')),tags=(premium.status_tag(p['status']),))
                if n==active:box.selection_set(i);box.see(i);home_tree.selection_set(n)
            summary.set(f"{len(visible)} visibles / {data['registered']} registrados")
            context_update()
        finally:syncing=False
    def pick_project(name):
        nonlocal active,syncing
        if busy or syncing or name==active:return
        active=name;syncing=True
        try:
            box.selection_clear(0,'end')
            if name in box.get(0,'end'):
                i=box.get(0,'end').index(name);box.selection_set(i);box.see(i)
            if name and home_tree.exists(name):home_tree.selection_set(name);home_tree.see(name)
            else:home_tree.selection_remove(*home_tree.selection())
            context_update()
        finally:syncing=False
    def from_list(event=None):
        if syncing or not box.curselection():return
        pick_project(box.get(box.curselection()[0]))
    def from_table(event=None):
        if syncing or not home_tree.selection():return
        pick_project(home_tree.selection()[0])
    box.bind('<<ListboxSelect>>',from_list);home_tree.bind('<<TreeviewSelect>>',from_table)
    query.trace_add('write',display_projects);state_filter.trace_add('write',display_projects)
    def refresh():
        nonlocal data
        data=desktop.dashboard();urls=studio.catalog()
        for p in data['projects']:p['url']=urls.get(p['project'],'').removeprefix('https://github.com/') or 'Solo local'
        for var,value in zip(metrics,(data['registered'],data['local'],data['registered']-data['local'])):var.set(str(value))
        try:
            diag=desktop.diagnostics();e=diag['executables']
            tools_status.set('Disponibilidad local (sin validar conexión):  '+'  ·  '.join(f"{n}: {'detectado' if e[n] else 'no detectado'}" for n in ('git','codex','rea'))+'  ·  MCP: '+('ruta existente' if diag['mcp_config_exists'] else 'sin configurar'))
        except (ValueError,OSError) as exc:tools_status.set('Configuración no legible: '+str(exc))
        display_projects()
    def selected():
        if active is None or active not in box.get(0,'end'):raise ValueError('Selecciona un proyecto visible en el panel lateral.')
        return active
    def task(label,fn,*,scope=None):
        nonlocal busy,result_scope
        if busy:return
        result_scope=scope or active
        busy=True;status.set(label);result_title.set(label+' · '+(scope or active or 'Sin proyecto activo'));show('Operación en curso…',keep_scope=True);progress.pack(side='right');progress.start(12)
        for b in buttons:b.state(['disabled'])
        search.state(['disabled']);filters.state(['disabled']);box.configure(state='disabled');home_tree.state(['disabled'])
        def worker():
            try:q.put((True,str(fn())))
            except Exception as e:q.put((False,str(e)))
        threading.Thread(target=worker,daemon=True).start()
    def poll():
        nonlocal busy,result_scope
        try:
            ok,s=q.get_nowait();show(s,keep_scope=True);
            if not ok:result_scope=None
            status.set('Operación finalizada; consulta el resultado' if ok else 'Error: consulta el resultado');busy=False;progress.stop();progress.pack_forget()
            for b in buttons:b.state(['!disabled'])
            search.state(['!disabled']);filters.state(['!disabled']);box.configure(state='normal');home_tree.state(['!disabled'])
            if section.get()=='Inicio':open_module('Proyectos')
            try:refresh()
            except Exception as e:status.set('Error de catálogo: '+str(e))
        except queue.Empty:pass
        root.after(100,poll)
    def refresh_safe():
        if busy:return
        try:refresh();status.set('Cartera actualizada')
        except Exception as e:status.set('Error de catálogo: '+str(e))
    ttk.Button(header,text='Actualizar cartera',command=refresh_safe).pack(side='right',padx=5)
    root.bind('<Control-f>',lambda e:search.focus_set() if not busy else None)
    root.bind('<F5>',lambda e:refresh_safe())
    def reflow(event=None):
        nonlocal layout_cols
        width=right.winfo_width()
        if width<=1:return
        cols=premium.action_columns(width)
        if cols==layout_cols:return
        layout_cols=cols
        for m,panel in panels.items():
            for i in range(3):panel.columnconfigure(i,weight=1 if i<cols else 0,uniform='actions' if i<cols else '')
        display_actions()
    right.bind('<Configure>',reflow,add='+')
    def tool_finder():
        win=tk.Toplevel(root);win.title('Buscar herramientas · 404');win.transient(root);win.grab_set();win.geometry('640x440');win.minsize(480,320)
        frame=ttk.Frame(win,padding=16);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='Buscar herramientas',style='Section.TLabel').pack(anchor='w')
        ttk.Label(frame,text='Navega hasta una herramienta. No ejecuta operaciones.',style='Muted.TLabel').pack(anchor='w',pady=(4,8))
        term=tk.StringVar();entry=ttk.Entry(frame,textvariable=term);entry.pack(fill='x',pady=(0,8))
        listing=tk.Listbox(frame,bg=palette['bg'],fg=palette['text'],selectbackground=palette['select'],exportselection=False,highlightthickness=1,highlightcolor=palette['accent']);listing.pack(fill='both',expand=True)
        matches=[]
        def update(*_):
            matches[:]=premium.find_tools(term.get(),shell_model.MODULES,{m:[b.cget('text') for b in bs] for m,bs in action_index.items()});listing.delete(0,'end')
            for _,_,label in matches:listing.insert('end',label)
            if matches:listing.selection_set(0)
        def go(event=None):
            nonlocal expand_actions
            sel=listing.curselection()
            if not sel:return
            m,action,_=matches[sel[0]];win.destroy();open_module(m)
            if action:
                expand_actions=True;display_actions()
                for b in action_index[m]:
                    if b.cget('text')==action:b.focus_set();break
        def down(event):
            if listing.size():listing.focus_set()
            return 'break'
        ttk.Button(frame,text='Ir a herramienta',command=go,style='Accent.TButton').pack(anchor='e',pady=(8,0))
        term.trace_add('write',update);entry.bind('<Down>',down);entry.bind('<Return>',go);listing.bind('<Return>',go);listing.bind('<Double-Button-1>',go);win.bind('<Escape>',lambda e:win.destroy());update();entry.focus_set();return win
    ttk.Button(header,text='Buscar herramientas  Ctrl+K',command=tool_finder,style='Accent.TButton').pack(side='right',padx=5)
    root.bind('<Control-k>',lambda e:tool_finder())
    def project_task(action,fn):
        try:n=selected(); task(action,lambda:fn(n))
        except ValueError as e:messagebox.showerror('Proyecto',str(e))
    def add():
        n=simpledialog.askstring('Proyecto','Nombre:',parent=root)
        if not n:return
        u=simpledialog.askstring('Proyecto','URL HTTPS de GitHub:',parent=root)
        if not u:return
        if studio.catalog().get(n)=='' and messagebox.askyesno('Vincular repositorio','¿Vincular este proyecto local a la URL indicada? No se clona ni publica.',parent=root):
            try:studio.attach_remote(n,u);refresh()
            except (ValueError,OSError) as exc:messagebox.showerror('Proyecto',str(exc),parent=root)
            return
        if studio.main(['add',n,u])==0:refresh()
        else:messagebox.showerror('Proyecto','Nombre o URL no válidos o duplicados.')
    def confirmed(label,fn):
        if messagebox.askyesno('Ejecutar código externo', 'Se ejecutará código del motor OhMyGame en tu equipo. Solo continúa si confías en el código y sus dependencias. ¿Continuar?'):task(label,fn)
    def button(parent,label,fn):
        groups={
            'Godot Center':godot_center.ACTIONS,
            'OMEGA Lab':('Arena · piloto','Bug Hunter · piloto','Balance · piloto','Auditar arte del proyecto','Inspeccionar JSON Game-Anything','Ejecutar Game-Anything (Linux/WSL)','Catálogo OpenGame','Configurar OpenGame MCP','Descubrir OpenGame MCP','Lean · plan de contexto','Lean · fragmento de código','Tema de resultados'),
            'Proyectos':('Inventario ecosistema 404','Exportar inventario 404','Importar repositorios','Estado Git local','Crear rama local','Consultar GitHub remoto','Añadir repositorio','Clonar copia local','Auditar / inventario','Abrir GitHub','Ver dashboard'),
            'Creative Engine':('Abrir estudio artístico','Crear brief artístico','Instalar motor OhMyGame','Abrir motor OhMyGame','Comprobar MCP OhMyGame','MCP: proyectos y herramientas','OhMyGame: integración RC12','Premium Multimedia Studio'),
            'Creative Canvas':('Abrir Creative Canvas 404',),
            'Agent Engine':('TEAM-404 Command Center','Visor de tareas y planes','Nueva tarea de agente','Cola de agentes','Cambiar estado de tarea','Preparar prompt para Codex','Diagnóstico de agentes','Ejecutar tarea Codex','Multi-Agent Intelligence 404','Intercambio SWARM-404'),
            'Asset Studio':('Importar recurso a revisión','Biblioteca / integridad','Asset Studio 404','Animar spritesheet','Multimedia Engine 404'),
            'Playtest':('Playtest web','GAME USE 404: escenario MCP','Historial de pruebas'),'Quality Gate':('Production Readiness Center','Quality Gate 404','Historial de calidad'),'GitHub Publisher':('GitHub Publisher 404','Historial de versiones'),
            'Game Factory':('Abrir Game Factory','AI Game Creator 404','Abrir prototipo creado','Plan IA del prototipo'),
            'Game Designer':('Abrir Game Designer',),
            'World Builder':('Abrir Visual World Builder',),
            'Combat Intelligence':('Abrir Combat Intelligence',),
            'Audio & Atmosphere':('Abrir Audio & Atmosphere',),
            'Game Runtime':('Abrir Game Runtime',),
            'Game Director':('Abrir Game Director',),
            'Configuración':('Comprobar actualizaciones','Descargar actualización','Instalar actualización','Smart Setup 404','Probar navegador aislado','Probar conexión MCP','Exportar diagnóstico','Comprobar requisitos','Diagnóstico de escritorio','Configurar launcher MCP','Quitar launcher MCP','Copia de configuración','Abrir carpeta de datos')}
        group=next(g for g,labels in groups.items() if label in labels)
        index=len(action_index[group]);b=ttk.Button(panels[group],text=label,command=fn);b.grid(row=index//layout_cols,column=index%layout_cols,sticky='ew',padx=3,pady=3);buttons.append(b);action_index[group].append(b)
    center=godot_center.Center(root,task)
    def start_wizard():
        if busy:return None
        def submit(args,plan):
            if busy:return False
            center.suggested_project=plan['project']
            open_module('Godot Center')
            task('Crear proyecto guiado',lambda:godot_center.render(experience.create_project(*args)),scope=plan['name'])
            return True
        return experience_ui.wizard(root,submit)
    ttk.Button(header,text='404 Academy',command=lambda:experience_ui.academy(root)).pack(side='right',padx=4)
    for action in godot_center.ACTIONS:
        button(tool_panel,action,lambda action=action:center.invoke(action))
    def ecosystem_inventory():
        import ecosystem404
        task('Ecosistema 404 · Inventario local',lambda:json.dumps(ecosystem404.inventory(),ensure_ascii=False,indent=2),scope='Cartera local')
    def ecosystem_snapshot():
        import ecosystem404
        path=filedialog.asksaveasfilename(parent=root,title='Exportar inventario local (JSON nuevo)',defaultextension='.json',filetypes=[('JSON','*.json')],initialfile='ecosystem-404.json')
        if path:
            task('Ecosistema 404 · Exportar inventario',lambda:json.dumps(ecosystem404.export_snapshot(path),ensure_ascii=False,indent=2),scope='Cartera local')
    button(tool_panel,'Inventario ecosistema 404',ecosystem_inventory)
    button(tool_panel,'Exportar inventario 404',ecosystem_snapshot)
    # OMEGA: fixed pilot commands and opt-in integrations; reuse the existing worker queue.
    def omega_pilot(action):
        import omega_console
        task('OMEGA · '+action+' (piloto)',lambda:omega_console.summarize(omega_console.pilot(action)),scope='Grid Pilot')
    def omega_art():
        try:n=selected()
        except ValueError as e:messagebox.showerror('OMEGA',str(e),parent=root);return
        from art_director import run as audit_art
        from omega_console import render
        profile=filedialog.askopenfilename(parent=root,title='Perfil artístico opcional (Cancelar = sin perfil)',filetypes=[('JSON','*.json')])
        task('OMEGA · Auditoría raster',lambda:render(audit_art(n,profile or None)))
    def omega_ga_inspect():
        from game_anything_bridge import inspect
        from omega_console import render
        p=filedialog.askopenfilename(parent=root,title='Informe Game-Anything completo',filetypes=[('JSON','*.json')])
        if p:task('OMEGA · Informe externo no autenticado',lambda:render(inspect(p)))
    def omega_ga_run():
        try:n=selected()
        except ValueError as e:messagebox.showerror('OMEGA',str(e),parent=root);return
        if not __import__('sys').platform.startswith('linux'):
            messagebox.showinfo('OMEGA','Ejecuta Game-Anything en Linux/WSL. Aquí puedes inspeccionar su JSON.',parent=root);return
        harness=filedialog.askdirectory(parent=root,title='Checkout Game-Anything fijado')
        if not harness:return
        dest=filedialog.askdirectory(parent=root,title='Carpeta PADRE de las nuevas evidencias')
        if not dest:return
        if not messagebox.askyesno('Ejecución externa','¿Confías en el juego, harness y dependencias? Se ejecutan con permisos locales; no es un sandbox.',parent=root):return
        from pathlib import Path
        import uuid
        from game_anything_bridge import run
        from omega_console import render
        output=Path(dest)/('omega-ga-'+uuid.uuid4().hex)
        task('OMEGA · Game-Anything',lambda:str(output)+'\n'+render(run(n,harness,output,trusted=True)))
    def omega_opengame(action):
        from opengame_bridge import catalogue,connection,discover
        from omega_console import render
        engine=filedialog.askdirectory(parent=root,title='Checkout OpenGame fijado')
        if not engine:return
        if action=='catalogue':
            term=simpledialog.askstring('OpenGame','Filtrar ID (vacío = todos):',parent=root)
            if term is None:return
            task('OMEGA · Catálogo OpenGame',lambda:render(catalogue(engine,term)));return
        workspace=filedialog.askdirectory(parent=root,title='Workspace independiente OpenGame')
        if not workspace:return
        if action=='config':
            task('OMEGA · Configuración MCP (no instalada)',lambda:render({'mcpServers':{'opengame':connection(engine,workspace)}}));return
        if messagebox.askyesno('Proveedor externo','¿Autorizas iniciar el MCP local de OpenGame para descubrir su workspace? No se solicita generación ni publicación.',parent=root):
            task('OMEGA · Descubrimiento OpenGame',lambda:render(discover(engine,workspace,trust=True)))
    def omega_lean(action):
        try:n=selected()
        except ValueError as e:messagebox.showerror('OMEGA',str(e),parent=root);return
        from lean_context import plan,excerpt
        from omega_console import render
        if action=='plan':
            ident=simpledialog.askstring('Lean Context','ID de tarea aprobada:',parent=root)
            if not ident:return
            terms=simpledialog.askstring('Lean Context','Términos de rutas separados por espacios (opcional):',parent=root)
            if terms is None:return
            task('OMEGA · Contexto focalizado',lambda:render(plan(n,ident.strip(),terms.split())));return
        path=simpledialog.askstring('Lean Context','Ruta Git relativa exacta:',parent=root)
        if not path:return
        start=simpledialog.askinteger('Lean Context','Primera línea:',minvalue=1,maxvalue=1000000,parent=root)
        if start is None:return
        end=simpledialog.askinteger('Lean Context','Última línea (hasta 100 líneas):',minvalue=start,maxvalue=min(start+99,1000000),parent=root)
        if end is None:return
        task('OMEGA · Fragmento local no revisado',lambda:render(excerpt(n,path,start,end)))
    def omega_theme():
        name=simpledialog.askstring('Tema de resultados OMEGA','Escribe Océano, Amatista o Grafito:',initialvalue='Océano',parent=root)
        if name is None:return
        colors={'océano':('#101b28','#d9f5ff','#317b99'),'amatista':('#21192c','#f0e2ff','#9368c0'),'grafito':('#191b1d','#eeeeee','#696f78')}
        chosen=colors.get(name.strip().casefold())
        if not chosen:messagebox.showinfo('OMEGA','Tema no reconocido.',parent=root);return
        bg,fg,border=chosen;output.configure(bg=bg,fg=fg,insertbackground=fg,highlightbackground=border,highlightcolor=border)
    for label,fn in (
        ('Arena · piloto',lambda:omega_pilot('arena')),
        ('Bug Hunter · piloto',lambda:omega_pilot('bugs')),
        ('Balance · piloto',lambda:omega_pilot('balance')),
        ('Auditar arte del proyecto',omega_art),
        ('Inspeccionar JSON Game-Anything',omega_ga_inspect),
        ('Ejecutar Game-Anything (Linux/WSL)',omega_ga_run),
        ('Catálogo OpenGame',lambda:omega_opengame('catalogue')),
        ('Configurar OpenGame MCP',lambda:omega_opengame('config')),
        ('Descubrir OpenGame MCP',lambda:omega_opengame('discover')),
        ('Lean · plan de contexto',lambda:omega_lean('plan')),
        ('Lean · fragmento de código',lambda:omega_lean('slice')),
        ('Tema de resultados',omega_theme)):
        button(tool_panel,label,fn)
    def import_repos():
        raw=simpledialog.askstring('Importar repositorios','Pega URL HTTPS de GitHub separadas por espacios o punto y coma:',parent=root)
        if not raw:return
        try: plan=project_manager.plan_import(raw)
        except (ValueError,OSError) as e:messagebox.showerror('Importación',str(e),parent=root);return
        summary='\n'.join(plan['additions']) or 'Ningún repositorio nuevo'
        if messagebox.askyesno('Confirmar catálogo',f"Registrar {len(plan['additions'])} repositorios; omitidos {len(plan['skipped'])}. No se clona ni publica.\n\n{summary[:2500]}",parent=root):
            task('Importando catálogo…',lambda:json.dumps(project_manager.import_urls(raw,approved=True,expected=plan),ensure_ascii=False,indent=2))
    def local_git():
        if messagebox.askyesno('Git local','¿Confías en la configuración Git del proyecto seleccionado? Solo se inspeccionará la copia local.',parent=root):
            project_task('Inspeccionando Git…',lambda n:json.dumps(project_manager.inspect_local(n,trusted=True),ensure_ascii=False,indent=2))
    def local_branch():
        try:n=selected()
        except ValueError as e:messagebox.showerror('Git',str(e),parent=root);return
        branch=simpledialog.askstring('Rama local','Nombre de la nueva rama (no se cambiará de rama):',parent=root)
        if not branch:return
        sha=simpledialog.askstring('Commit','Pega el SHA completo de HEAD mostrado en Estado Git local:',parent=root)
        if sha and messagebox.askyesno('Crear rama','¿Crear esta rama local desde el SHA indicado? No se realizará push ni checkout.',parent=root):
            task('Creando rama local…',lambda:json.dumps(project_manager.create_branch(n,branch,sha,approved=True),ensure_ascii=False,indent=2))
    def remote_git():
        if messagebox.askyesno('GitHub','¿Consultar GitHub con tu sesión local de gh? Solo consultas GET, sin modificar repositorios.',parent=root):
            project_task('Consultando GitHub…',lambda n:json.dumps(project_manager.remote_status(n,approved=True),ensure_ascii=False,indent=2))
    button(tool_panel,'Importar repositorios',import_repos)
    button(tool_panel,'Estado Git local',local_git)
    button(tool_panel,'Crear rama local',local_branch)
    button(tool_panel,'Consultar GitHub remoto',remote_git)
    button(tool_panel,'Añadir repositorio',add); button(tool_panel,'Clonar copia local',lambda:project_task('Clonando…',studio.clone)); button(tool_panel,'Auditar / inventario',lambda:project_task('Auditando…',lambda n:json.dumps(studio.audit(n)[0],ensure_ascii=False,indent=2))); button(tool_panel,'Abrir GitHub',lambda:project_task('Abriendo GitHub…',lambda n:studio.webbrowser.open(studio.repo_url(studio.catalog()[n]))))
    def mcp_tools():
        cfg=desktop.preferences()['mcp_config']
        if not cfg: messagebox.showerror('MCP','Configura primero el launcher MCP.'); return
        if messagebox.askyesno('MCP','¿Confías en el launcher configurado?'):
            from mcp_session import execute
            task('Consultando proyectos MCP…',lambda:json.dumps(execute(cfg,'list_projects',trust=True),ensure_ascii=False,indent=2))
    def run_agent():
        try:n=selected()
        except ValueError as e:messagebox.showerror('Proyecto',str(e));return
        ident=simpledialog.askstring('Codex','ID de tarea aprobada:',parent=root)
        if ident and messagebox.askyesno('Ejecutar Codex','Se ejecutará Codex con tu configuración local y posibles costes en una copia independiente. Revisa los MCP configurados; no se garantiza que sean inocuos. ¿Continuar?'):
            from agent_runner import run
            task('Ejecutando Codex…',lambda:json.dumps(run(n,ident,trusted=True),ensure_ascii=False,indent=2))
    def animate_asset():
        try:n=selected()
        except ValueError as e:messagebox.showerror('Proyecto',str(e));return
        ident=simpledialog.askstring('Animación','ID del spritesheet importado:',parent=root)
        if not ident:return
        cols=simpledialog.askinteger('Animación','Columnas:',minvalue=1,maxvalue=64,parent=root)
        if cols is None:return
        rows=simpledialog.askinteger('Animación','Filas:',minvalue=1,maxvalue=64,parent=root)
        if rows is None:return
        fps=simpledialog.askinteger('Animación','FPS:',minvalue=1,maxvalue=30,initialvalue=12,parent=root)
        if fps is not None:
            from animation import export
            task('Exportando APNG…',lambda:export(n,ident,cols,rows,fps=fps))
    button(tool_panel,'MCP: proyectos y herramientas',mcp_tools)
    def bridge_menu():
        import ohmygame_bridge as bridge
        try: n=selected(); cfg=desktop.preferences()['mcp_config']
        except (ValueError,OSError) as e: messagebox.showerror('OhMyGame',str(e)); return
        action=views.choose(root,'OhMyGame RC12','Selecciona una operación:',('descubrir','modelos','generar','recuperar','historial','recibo','importar'))
        if not action:return
        if action=='historial':task('Consultando historial…',lambda:json.dumps(bridge.history(n),ensure_ascii=False,indent=2));return
        if action=='recibo':
            ident=simpledialog.askstring('Recibo','ID de recibo:',parent=root)
            if ident:task('Abriendo recibo…',lambda:json.dumps(bridge.load(n,ident),ensure_ascii=False,indent=2))
            return
        if action=='importar':
            ident=simpledialog.askstring('Recibo','ID de recibo:',parent=root)
            if not ident:return
            rel=simpledialog.askstring('Recurso','Ruta relativa que devuelve OhMyGame:',parent=root)
            if not rel:return
            rights=simpledialog.askstring('Derechos','Licencia o condiciones del proveedor:',parent=root)
            if rights:task('Importando a revisión…',lambda:bridge.import_asset(n,ident,rel,rights))
            return
        if action not in ('descubrir','modelos','generar','recuperar'):messagebox.showerror('OhMyGame','Operación no reconocida.');return
        if not cfg:messagebox.showerror('OhMyGame','Configura antes el launcher en Configuración.');return
        if not messagebox.askyesno('Launcher MCP','¿Confías en el ejecutable y en su configuración local?',parent=root):return
        def output(fn):return lambda:json.dumps(fn(),ensure_ascii=False,indent=2)
        if action=='descubrir':task('Consultando contrato y proyectos…',output(lambda:bridge.discovery(cfg,trust=True)));return
        if action=='recuperar':
            ident=simpledialog.askstring('Recibo','ID de recibo pendiente:',parent=root)
            if ident:task('Consultando trabajo sin reenviar…',output(lambda:bridge.recover(cfg,n,ident,trust=True)))
            return
        ident=simpledialog.askstring('Proyecto OhMyGame','ID exacto obtenido en descubrir:',parent=root)
        if not ident:return
        workspace=filedialog.askdirectory(parent=root,title='Workspace creativo independiente (sin Git)')
        if not workspace:return
        tool=None
        if action=='generar':
            tool=views.choose(root,'Generación','Selecciona herramienta:',sorted(bridge.GEN))
            if not tool:return
        args_file=filedialog.askopenfilename(parent=root,title='JSON de argumentos según schema descubierto',filetypes=[('JSON','*.json')])
        if not args_file:return
        try:
            from pathlib import Path
            args=json.loads(Path(args_file).read_text(encoding='utf-8'))
        except (ValueError,OSError) as e:messagebox.showerror('Argumentos',str(e));return
        if action=='modelos':task('Consultando modelos…',output(lambda:bridge.inspect(cfg,ident,workspace,args,trust=True)));return
        if messagebox.askyesno('Generación de pago','Comprueba modelo, argumentos y costes. Se enviará una sola solicitud; un error puede seguir implicando un cargo. ¿Autorizar?',parent=root):
            task('Generando y guardando recibo…',output(lambda:bridge.generate(cfg,n,ident,workspace,tool,args,trust=True,paid=True)))
    button(tool_panel,'OhMyGame: integración RC12',bridge_menu)
    def multimedia_menu():
        import multimedia as mm
        from pathlib import Path
        try: n=selected()
        except ValueError as e: messagebox.showerror('Multimedia',str(e));return
        action=views.choose(root,'Premium Multimedia Studio','Selecciona una operación:',('plan','generar','revisar'))
        if action=='plan':
            profile=views.choose(root,'Perfil','Selecciona perfil de producción:',mm.PROFILES)
            if not profile:return
            description=simpledialog.askstring('Dirección artística','Describe el recurso original:',parent=root)
            if description:task('Preparando plan…',lambda:mm.create(n,profile,description))
        elif action in ('generar','revisar'):
            ident=simpledialog.askstring('Plan','ID de carpeta del plan:',parent=root)
            if not ident:return
            if action=='revisar':
                asset=simpledialog.askstring('Recurso','ID del recurso en Asset Studio:',parent=root)
                if asset:task('Revisión técnica…',lambda:json.dumps(mm.review(n,ident,asset),ensure_ascii=False,indent=2))
                return
            try:
                plan=mm.load(n,ident);cfg=desktop.preferences()['mcp_config']
                if not cfg:raise ValueError('Configura primero el launcher MCP.')
            except (ValueError,OSError) as e:messagebox.showerror('Plan',str(e));return
            pid=simpledialog.askstring('OhMyGame','ID exacto del proyecto creativo:',parent=root)
            if not pid:return
            work=filedialog.askdirectory(parent=root,title='Workspace independiente sin Git')
            if not work:return
            settings={}
            if messagebox.askyesno('Modelo','¿Cargar ajustes de modelo JSON revisados según inspect_media_models?',parent=root):
                path=filedialog.askopenfilename(parent=root,filetypes=[('JSON','*.json')])
                if not path:return
                try:settings=json.loads(Path(path).read_text(encoding='utf-8'))
                except (ValueError,OSError) as e:messagebox.showerror('Ajustes',str(e));return
            if not messagebox.askyesno('Launcher y costes',f"Herramienta: {plan['tool']}\n{json.dumps(plan['args'],ensure_ascii=False)}\nAjustes: {json.dumps(settings,ensure_ascii=False)}\n¿Confías en el launcher y autorizas una solicitud con posibles cargos?",parent=root):return
            task('Generación única con recibo…',lambda:json.dumps(mm.submit(cfg,n,ident,pid,work,settings,trust=True,paid=True),ensure_ascii=False,indent=2))
    def open_art_studio():
        if busy:return
        try:
            issues=art.issues()
            if issues:
                messagebox.showwarning('Estudio artístico','Faltan componentes gráficos locales.\n\n'+'\n'.join(issues)+'\n\nUsa el instalador candidato con recursos incluidos o prepara los paquetes fijados según MANUAL-INTEGRACION-UX-ARTE.md. No se instalará nada automáticamente.',parent=root)
                return
            project=selected() if active is not None else None
            if project is None and not messagebox.askyesno('Estudio artístico','No hay proyecto activo. ¿Abrir el estudio sin seleccionar un juego?',parent=root):return
            url=art.open(project)
            status.set('Estudio artístico abierto en navegador local · conserva el proyecto y exporta tus copias.')
            show('Estudio artístico local: '+url+'\nLos proyectos artísticos se seleccionan por nombre y no se crean ni se vinculan automáticamente. Cierra el estudio de escritorio solo después de guardar y exportar tus recursos.')
        except (ValueError,OSError,RuntimeError) as e:
            messagebox.showerror('Estudio artístico',str(e),parent=root)
    button(tool_panel,'Abrir estudio artístico',open_art_studio)
    button(tool_panel,'Premium Multimedia Studio',multimedia_menu)
    def canvas_window():
        try:
            from canvas_ui import open_canvas
            open_canvas(root,selected())
        except Exception as e:messagebox.showerror('Creative Canvas',str(e),parent=root)
    button(tool_panel,'Abrir Creative Canvas 404',canvas_window)


    button(tool_panel,'Ejecutar tarea Codex',run_agent)
    button(tool_panel,'Animar spritesheet',animate_asset)
    def new_brief():
        try: n=selected()
        except ValueError as e: messagebox.showerror('Proyecto',str(e)); return
        k=views.choose(root,'Categoría','Selecciona tipo de recurso:',creative.KINDS)
        if not k:return
        d=simpledialog.askstring('Dirección artística','Describe el recurso y sus requisitos:',parent=root)
        if d:task('Creando brief…',lambda:creative.brief(n,k,d))
    def stage_file():
        try: n=selected()
        except ValueError as e: messagebox.showerror('Proyecto',str(e)); return
        f=filedialog.askopenfilename(parent=root,title='Selecciona un recurso generado')
        if not f:return
        origin=simpledialog.askstring('Procedencia','Proveedor, modelo o autor:',parent=root)
        if not origin:return
        rights=simpledialog.askstring('Derechos','Licencia / condiciones (o desconocidas):',parent=root)
        if rights:task('Importando a revisión…',lambda:creative.stage(n,f,origin,rights))
    def discover_mcp():
        try: f=desktop.preferences()['mcp_config']
        except (ValueError,OSError) as e: messagebox.showerror('Configuración',str(e)); return
        if not f: f=filedialog.askopenfilename(parent=root,title='Configuración del launcher MCP',filetypes=[('JSON','*.json')])
        if f and messagebox.askyesno('Launcher externo','Se ejecutará el programa especificado en este JSON. ¿Has revisado el archivo y confías en el ejecutable?'):
            task('Descubriendo herramientas MCP…',lambda:json.dumps(mcp_probe.probe(f),ensure_ascii=False,indent=2))
    button(tool_panel,'Crear brief artístico',new_brief); button(tool_panel,'Importar recurso a revisión',stage_file); button(tool_panel,'Biblioteca / integridad',lambda:project_task('Verificando…',lambda n:json.dumps(creative.inventory(n),ensure_ascii=False,indent=2)))
    bar=tool_panel
    button(bar,'Comprobar requisitos',lambda:task('Diagnóstico…',lambda:json.dumps(studio.doctor(),indent=2))); button(bar,'Instalar motor OhMyGame',lambda:confirmed('Instalando motor…',studio.setup_engine)); button(bar,'Abrir motor OhMyGame',lambda:confirmed('Iniciando motor…',studio.start_engine))
    button(bar,'Comprobar MCP OhMyGame',discover_mcp)
    def swarm_exchange():
        import swarm_bridge as bridge
        try:n=selected()
        except ValueError as e:messagebox.showerror('Proyecto',str(e),parent=root);return
        action=views.choose(root,'Intercambio SWARM-404','Operación:',('Exportar solicitud de revisión','Importar auditoría como tarea pendiente'))
        if action=='Exportar solicitud de revisión':
            goal=simpledialog.askstring('Revisión SWARM','Objetivo de la revisión (máximo 3500 caracteres):',parent=root)
            if not goal:return
            path=filedialog.asksaveasfilename(parent=root,title='Exportar solicitud JSON (archivo nuevo)',defaultextension='.json',filetypes=[('JSON','*.json')],initialfile='game-studio-review-request.json')
            if path:
                def export_request():
                    packet=bridge.make_request(n,goal);bridge.save_request(path,packet)
                    return 'Solicitud exportada a '+path+'\\nImporta el JSON en SWARM Intelligence Studio. No se ha ejecutado ningún agente.'
                task('Exportando solicitud…',export_request)
        elif action=='Importar auditoría como tarea pendiente':
            path=filedialog.askopenfilename(parent=root,title='Selecciona intercambio JSON de SWARM',filetypes=[('JSON','*.json')])
            if not path:return
            try:
                packet=bridge.load_handoff(path);info=bridge.preview(n,packet)
            except Exception as e:messagebox.showerror('Importación rechazada',str(e),parent=root);return
            # Full goal is visible before a separate confirmation; no approval or execution.
            win=tk.Toplevel(root);win.title('Revisar intercambio SWARM-404');win.geometry('760x580');win.transient(root)
            ttk.Label(win,text='Proyecto: '+n+' · Commit: '+info['commit'],wraplength=700).pack(padx=12,pady=8,anchor='w')
            frame=ttk.Frame(win);frame.pack(fill='both',expand=True,padx=12,pady=8)
            box=tk.Text(frame,wrap='word',height=20);scroll=ttk.Scrollbar(frame,command=box.yview);box.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');box.pack(side='left',fill='both',expand=True);box.insert('1.0',info['goal']);box.configure(state='disabled')
            def pending():
                if not messagebox.askyesno('Crear tarea pendiente','¿Crear una tarea QA pendiente, sin aprobar ni ejecutar?',parent=win):return
                win.destroy();task('Importando tarea SWARM…',lambda:json.dumps(bridge.import_task(n,packet),ensure_ascii=False,indent=2))
            ttk.Button(win,text='Crear tarea pendiente',command=pending).pack(side='left',padx=12,pady=12);ttk.Button(win,text='Cancelar',command=win.destroy).pack(side='right',padx=12,pady=12)
    def agent_create():
        try: n=selected()
        except ValueError as e: messagebox.showerror('Proyecto',str(e)); return
        role=views.choose(root,'Rol','Selecciona especialista:',agents.ROLES)
        if not role:return
        goal=simpledialog.askstring('Objetivo','Describe la tarea:',parent=root)
        if goal:task('Creando tarea…',lambda:json.dumps(agents.create(n,role,goal),ensure_ascii=False,indent=2))
    def agent_action(export=False):
        try:n=selected()
        except ValueError as e:messagebox.showerror('Proyecto',str(e));return
        ident=simpledialog.askstring('Tarea','ID de tarea:',parent=root)
        if not ident:return
        if export:task('Preparando instrucciones…',lambda:agents.handoff(n,ident));return
        state=simpledialog.askstring('Estado',', '.join(agents.TRANSITIONS),parent=root)
        if not state:return
        note=simpledialog.askstring('Evidencia','Motivo o evidencia de revisión:',parent=root)
        if note:task('Actualizando tarea…',lambda:agents.transition(n,ident,state,note))
    button(tool_panel,'Intercambio SWARM-404',swarm_exchange)
    button(tool_panel,'Nueva tarea de agente',agent_create)
    button(tool_panel,'Cola de agentes',lambda:project_task('Consultando…',lambda n:json.dumps(agents.listing(n),ensure_ascii=False,indent=2)))
    button(bar,'Cambiar estado de tarea',agent_action)
    button(bar,'Preparar prompt para Codex',lambda:agent_action(True))
    button(bar,'Diagnóstico de agentes',lambda:task('Diagnóstico…',lambda:agents.doctor()))
    def multi_agent_menu():
        import multi_agent as ma
        try:n=selected()
        except ValueError as e:messagebox.showerror('Multi-Agent',str(e));return
        action=views.choose(root,'Multi-Agent RC16','Selecciona una operación:',('crear','listar','ver','despachar','entregar','revisar','diagnóstico'))
        if not action:return
        action=action.strip().lower()
        def output_json(label,fn):task(label,lambda:json.dumps(fn(),ensure_ascii=False,indent=2))
        if action=='diagnóstico':output_json('Diagnóstico…',ma.doctor);return
        if action=='listar':output_json('Consultando planes…',lambda:ma.listing(n));return
        if action=='crear':
            goal=simpledialog.askstring('Objetivo','Objetivo del equipo (máx. 2000 caracteres):',parent=root)
            if goal:output_json('Creando plan…',lambda:ma.create(n,goal))
            return
        if action not in ('ver','despachar','entregar','revisar'):
            messagebox.showerror('Multi-Agent','Operación desconocida.');return
        ident=simpledialog.askstring('Plan','ID del plan:',parent=root)
        if not ident:return
        if action=='ver':output_json('Consultando plan…',lambda:ma.load(n,ident));return
        role=views.choose(root,'Especialista','Selecciona rol del plan:',ma.STEPS)
        if not role:return
        if role not in ma.STEPS:messagebox.showerror('Multi-Agent','Rol desconocido.');return
        if action=='despachar':
            if messagebox.askyesno('Despachar','¿Crear o recuperar una tarea aprobada? No ejecutará Codex.',parent=root):output_json('Preparando tarea…',lambda:ma.dispatch(n,ident,role,approved=True))
        elif action=='entregar':
            evidence=simpledialog.askstring('Evidencia','Resumen verificable y limitaciones (máx. 1200 caracteres):',parent=root)
            if not evidence:return
            run_id=simpledialog.askstring('Informe','ID de ejecución Codex (opcional, vacío para evidencia manual):',parent=root)
            if run_id is not None:output_json('Guardando evidencia…',lambda:ma.submit(n,ident,role,evidence,run_id=run_id or None))
        elif action=='revisar':
            reviewer=ma.REVIEWER[role]
            note=simpledialog.askstring('Revisión','Rol revisor '+reviewer+'. Justificación de la revisión humana (máx. 600 caracteres):',parent=root)
            if not note:return
            decision=messagebox.askyesnocancel('Revisión humana','¿Aceptar la evidencia? No autoriza publicación. No = rechazar.',parent=root)
            if decision is not None:output_json('Guardando revisión…',lambda:ma.review(n,ident,role,reviewer,note,accept=decision))
    def team404_window():
        if busy:return None
        try:n=selected()
        except ValueError as exc:messagebox.showerror('Proyecto',str(exc));return None
        def submit(label,fn):
            if busy:return False
            open_module('Agent Engine');task(label,fn,scope=n);return True
        return team404_ui.window(root,n,submit)
    button(bar,'TEAM-404 Command Center',team404_window)
    button(bar,'Multi-Agent Intelligence 404',multi_agent_menu)
    def browse_agents():
        try:return views.agent_center(root,selected())
        except Exception as e:messagebox.showerror('Centro de agentes',str(e),parent=root)
    def browse_reports(kinds):
        try:return views.report_center(root,selected(),kinds)
        except Exception as e:messagebox.showerror('Evidencias locales',str(e),parent=root)
    button(bar,'Visor de tareas y planes',browse_agents)
    def asset_window():
        try:
            n=selected()
            import asset_studio as assets
            from PIL import ImageTk
        except (ValueError, ImportError) as e:
            messagebox.showerror('Biblioteca de recursos',str(e)); return
        win=tk.Toplevel(root);win.title('Biblioteca de recursos · '+n);win.geometry('1040x690');win.minsize(800,500);win.transient(root)
        frame=ttk.Frame(win,padding=14);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='Biblioteca de recursos · '+n,style='Section.TLabel').pack(anchor='w')
        ttk.Label(frame,text='Recursos en revisión. Las operaciones de imagen crean derivados; no modifican el juego.',style='Muted.TLabel',wraplength=790).pack(anchor='w',pady=(4,9))
        toolbar=ttk.Frame(frame);toolbar.pack(fill='x',pady=(0,8));search_asset=tk.StringVar();ttk.Label(toolbar,text='Buscar recurso:').pack(side='left');ttk.Entry(toolbar,textvariable=search_asset).pack(side='left',fill='x',expand=True,padx=8)
        body=ttk.Panedwindow(frame,orient='horizontal');body.pack(fill='both',expand=True);catalog_frame=ttk.Frame(body,padding=(0,0,8,0));preview_frame=ttk.Frame(body,padding=(8,0,0,0));body.add(catalog_frame,weight=1);body.add(preview_frame,weight=1)
        listing=views.table(catalog_frame,[('filename','Recurso',220),('type','Formato',75),('state','Integridad',90)],rows=10)
        filterbar=ttk.Frame(catalog_frame);filterbar.pack(fill='x',before=listing.master);asset_kind=tk.StringVar(value='Todos');asset_integrity=tk.StringVar(value='Todos');ttk.Combobox(filterbar,textvariable=asset_kind,values=('Todos','Imagen','Audio','Vídeo / 3D','Otros'),state='readonly',width=12).pack(side='left',padx=2,pady=(0,5));ttk.Combobox(filterbar,textvariable=asset_integrity,values=('Todos','Íntegro','Revisar'),state='readonly',width=10).pack(side='left',padx=2,pady=(0,5));records=[];visible={};count=tk.StringVar();ttk.Label(catalog_frame,textvariable=count,style='Muted.TLabel').pack(anchor='w',pady=6)
        preview=ttk.Label(preview_frame,text='Selecciona un recurso',anchor='center');preview.pack(fill='x',pady=8)
        info=views.detail(preview_frame)
        controls=ttk.Frame(frame);controls.pack(fill='x',pady=(10,0));edit_buttons=[]
        def current():
            selection=listing.selection()
            if not selection or selection[0] not in visible:raise ValueError('Selecciona un recurso.')
            return visible[selection[0]]
        def inspect(event=None):
            preview.image=None;preview.configure(image='',text='Sin vista previa')
            for b in edit_buttons:b.state(['disabled'])
            try:
                rec=current();ident=rec['id']
                is_raster=rec.get('integrity')=='OK' and rec.get('asset','').lower().endswith(tuple(assets.RASTER))
                if is_raster:
                    im,_=assets.load(n,ident);im.thumbnail((420,245));preview.image=ImageTk.PhotoImage(im);preview.configure(image=preview.image,text='')
                    report=assets.analyze(n,ident);info({'metadata':rec,'analisis':report});
                    for b in edit_buttons:b.state(['!disabled'])
                else:
                    preview.configure(text='Vista previa raster no disponible');info(rec)
            except Exception as e:info('No se pudo consultar el recurso: '+str(e))
        def display(*args):
            selected_id=listing.selection()[0] if listing.selection() else None
            term=search_asset.get().strip().casefold();listing.delete(*listing.get_children());visible.clear()
            for rec in records:
                filename=rec.get('filename',rec.get('id',''))
                fmt=rec.get('asset','').rsplit('.',1)[-1].upper() if rec.get('asset') else '—'
                if not premium.matches_asset(rec,term,asset_kind.get(),asset_integrity.get()):continue
                visible[rec['id']]=rec;listing.insert('','end',iid=rec['id'],values=(filename,fmt,rec.get('integrity','ERROR')))
            count.set(f'{len(visible)} de {len(records)} recursos')
            if selected_id in visible:listing.selection_set(selected_id);inspect()
            else:
                preview.image=None;preview.configure(image='',text='Selecciona un recurso');info('No hay recursos visibles.' if not visible else 'Selecciona un recurso para ver sus metadatos.')
                for b in edit_buttons:b.state(['disabled'])
        def reload():
            try:records[:]=creative.inventory(n);display()
            except Exception as e:messagebox.showerror('Biblioteca',str(e),parent=win)
        ttk.Button(toolbar,text='Actualizar',command=reload).pack(side='right')
        def edit(op):
            try:assets.derive(n,current()['id'],op);reload()
            except Exception as e:messagebox.showerror('Biblioteca',str(e),parent=win)
        def grid_check():
            try:
                c=simpledialog.askinteger('Spritesheet','Columnas',minvalue=1,maxvalue=64,parent=win)
                r=simpledialog.askinteger('Spritesheet','Filas',minvalue=1,maxvalue=64,parent=win)
                if c and r:info(assets.analyze(n,current()['id'],c,r))
            except Exception as e:messagebox.showerror('Biblioteca',str(e),parent=win)
        def share():
            target=views.choose(win,'Reutilizar','Proyecto destino registrado:',studio.catalog())
            if target:
                try:assets.reuse(n,current()['id'],target);messagebox.showinfo('Biblioteca','Copia en revisión; derechos sin modificar.',parent=win)
                except Exception as e:messagebox.showerror('Biblioteca',str(e),parent=win)
        for label,fn in [('Cuadrícula',grid_check),('Escalar x2',lambda:edit('scale')),('Recortar alpha',lambda:edit('trim')),('Voltear',lambda:edit('flip')),('Reutilizar',share)]:
            b=ttk.Button(controls,text=label,command=fn);b.pack(side='left',padx=(0,4));edit_buttons.append(b)
        listing.bind('<<TreeviewSelect>>',inspect);search_asset.trace_add('write',display);asset_kind.trace_add('write',display);asset_integrity.trace_add('write',display);reload();return win
    button(tool_panel,'Asset Studio 404',asset_window)
    def multimedia_window():
        try:
            import media_ui
            return media_ui.open_editor(root,selected())
        except (ValueError,OSError,RuntimeError,ImportError) as e:messagebox.showerror('Multimedia',str(e),parent=root)
    button(tool_panel,'Multimedia Engine 404',multimedia_window)
    def playtest_game():
        try: n=selected()
        except ValueError as e: messagebox.showerror('Proyecto',str(e)); return
        folder=simpledialog.askstring('Playtest','Carpeta web relativa (ej. dist o .):',initialvalue='.',parent=root)
        if folder is None:return
        if messagebox.askyesno('Ejecutar juego','¿Confías en el código local? Se ejecutará en Chromium con solicitudes externas bloqueadas.'):
            from playtest import run as test_game
            task('Playtest Chromium…',lambda: str(test_game(n,folder,trusted=True)))
    button(tool_panel,'Playtest web',playtest_game)
    def game_use_menu():
        from pathlib import Path
        import game_use
        try: n=selected()
        except ValueError as e: messagebox.showerror('GAME USE',str(e));return
        cfg=desktop.preferences()['mcp_config']
        if not cfg: messagebox.showerror('GAME USE','Configura el launcher MCP en Configuración.');return
        ident=simpledialog.askstring('GAME USE','ID exacto del proyecto OhMyGame:',parent=root)
        if not ident:return
        work=filedialog.askdirectory(title='Workspace independiente de OhMyGame',parent=root)
        if not work:return
        scenario=filedialog.askopenfilename(title='Escenario JSON revisado',filetypes=[('JSON','*.json')],parent=root)
        if not scenario:return
        try:
            plan=game_use.validate(json.loads(Path(scenario).read_text(encoding='utf-8')))
            game_use.bridge.workspace_path(work)
        except (ValueError,OSError) as e:messagebox.showerror('GAME USE',str(e));return
        if not messagebox.askyesno('Ejecutar escenario','¿Confías en el launcher, el juego y las acciones del escenario? OhMyGame abre una ventana real, puede ejecutar código y acceder a la red. Se guardarán capturas y estados privados. No es un sandbox.',parent=root):return
        def perform():
            f=game_use.run(cfg,n,ident,work,plan,trust=True,trust_game=True)
            r=json.loads((f/'report.json').read_text(encoding='utf-8'))
            return str(f)+'\n'+json.dumps(r,ensure_ascii=False,indent=2)
        task('GAME USE: ejecutando escenario…',perform)
    button(tool_panel,'GAME USE 404: escenario MCP',game_use_menu)
    def quality_window():
        try: n=selected()
        except ValueError as e: messagebox.showerror('Proyecto',str(e)); return
        from quality_gate import run as gate
        win=tk.Toplevel(root); win.transient(root); win.grab_set(); win.title('Quality Gate 404'); win.geometry('520x310')
        ttk.Label(win,text='Auditoría de '+n,style='Title.TLabel').pack(pady=12)
        ttk.Label(win,text='El análisis estático no modifica el repositorio.\nLas opciones adicionales requieren confianza en el proyecto.',wraplength=460).pack(pady=6)
        trust=tk.BooleanVar(value=False); network=tk.BooleanVar(value=False)
        ttk.Checkbutton(win,text='Ejecutar scripts npm test/build (código local)',variable=trust).pack(anchor='w',padx=20)
        ttk.Checkbutton(win,text='Consultar vulnerabilidades npm (envía metadatos)',variable=network).pack(anchor='w',padx=20)
        def go():
            t,b=trust.get(),network.get()
            if (t or b) and not messagebox.askyesno('Confirmar','Los scripts pueden modificar archivos o usar la red. npm audit transmite metadatos al registro configurado. ¿Continuar?',parent=win): return
            win.destroy()
            def report():
                r,p=gate(n,trusted=t,network=b)
                return str(p)+'\n'+json.dumps(r,ensure_ascii=False,indent=2)
            task('Quality Gate…',report)
        ttk.Button(win,text='Ejecutar auditoría',command=go).pack(pady=16)
    def production_window():
        if busy:return None
        try:n=selected()
        except ValueError as exc:messagebox.showerror('Proyecto',str(exc));return None
        def submit(label,fn):
            if busy:return False
            open_module('Quality Gate');task(label,fn,scope=n);return True
        return production_ui.window(root,n,submit)
    button(tool_panel,'Production Readiness Center',production_window)
    button(tool_panel,'Quality Gate 404',quality_window)
    def release_acceptance(parent):
        bundle=filedialog.askdirectory(parent=parent,title='Paquete de aceptación EVIDENCE-404')
        if not bundle:return None
        digest=simpledialog.askstring('RELEASE-GUARD','SHA-256 independiente del manifiesto:',parent=parent)
        if not digest:return None
        version=simpledialog.askstring('RELEASE-GUARD','Versión candidata (p. ej. 1.0.0-rc.1):',parent=parent)
        if not version:return None
        return {'bundle':bundle,'manifest_sha':digest.strip(),'version':version.strip()}

    def publisher_window():
        try: n=selected()
        except ValueError as e: messagebox.showerror('Proyecto',str(e)); return
        import publisher
        win=tk.Toplevel(root); win.transient(root); win.grab_set(); win.title('GitHub Publisher 404'); win.geometry('620x410')
        ttk.Label(win,text='Publicación controlada: '+n,style='Title.TLabel').pack(pady=12)
        ttk.Label(win,text='Consulta cambios, prepara un plan y confirma el SHA completo.\nNo se crean commits ni se modifica Pages automáticamente.',wraplength=460).pack(pady=10)
        def view(fn):
            win.destroy(); task('GitHub Publisher…',lambda:json.dumps(fn(n),ensure_ascii=False,indent=2))
        ttk.Button(win,text='Inspeccionar cambios locales',command=lambda:view(publisher.inspect)).pack(pady=5)
        ttk.Button(win,text='Consultar Actions / Pages (red)',command=lambda:view(publisher.remote_status)).pack(pady=5)
        def prepare_plan():
            qid=simpledialog.askstring('Quality Gate','ID del informe Quality Gate (carpeta UUID):',parent=win)
            if not qid:return
            pid=simpledialog.askstring('Playtest','ID del informe Playtest (carpeta UUID):',parent=win)
            if not pid:return
            acceptance=release_acceptance(win)
            if acceptance is None:return
            if not messagebox.askyesno('Revisión manual','¿Has revisado campaña, mandos, rendimiento, derechos, procedencia del build, historial saliente y controles no aplicables?',parent=win):return
            win.destroy()
            def prepare():
                plan,path=publisher.prepare(n,qid.strip(),pid.strip(),manual_review=True,**acceptance)
                return str(path)+'\n'+json.dumps(plan,ensure_ascii=False,indent=2)
            task('Preparando plan (red)…',prepare)
        def push_plan():
            plan=simpledialog.askstring('Plan','ID del plan de publicación (carpeta UUID):',parent=win)
            if not plan:return
            sha=simpledialog.askstring('Confirmación','Introduce el SHA completo del plan revisado:',parent=win)
            if not sha:return
            if not messagebox.askyesno('Publicar en main','Se intentará subir el commit exacto a main de '+n+'. ¿Autorizas el push?',parent=win):return
            win.destroy()
            def push():
                receipt,path=publisher.publish(n,plan.strip(),sha.strip())
                return str(path)+'\n'+json.dumps(receipt,ensure_ascii=False,indent=2)
            task('Publicación controlada…',push)
        ttk.Button(win,text='Preparar plan de publicación',command=prepare_plan).pack(pady=5)
        ttk.Button(win,text='Publicar plan aprobado',command=push_plan).pack(pady=5)
    button(tool_panel,'GitHub Publisher 404',publisher_window)
    button(tool_panel,'Historial de pruebas',lambda:browse_reports(('playtest','game-use')))
    button(tool_panel,'Historial de calidad',lambda:browse_reports(('quality',)))
    button(tool_panel,'Historial de versiones',lambda:browse_reports(('publish','receipt')))
    def factory_window():
        import factory
        try: n=selected(); records=factory.listing(n)
        except Exception as e: messagebox.showerror('Game Factory',str(e)); return
        win=tk.Toplevel(root); win.transient(root); win.grab_set(); win.title('Game Factory — '+n); win.geometry('790x660')
        ttk.Label(win,text='Producción asistida · '+n,style='Section.TLabel').pack(pady=8)
        ttk.Label(win,text='Cada etapa requiere evidencia. No hay merge, pago ni push automático.').pack()
        listing=tk.Listbox(win,exportselection=False,height=7); listing.pack(fill='x',padx=10,pady=8)
        for r in records: listing.insert('end',r['state']+' | '+r['goal'][:70]+' | '+r['id'][:8])
        view=tk.Text(win,height=10,wrap='word',state='disabled'); view.pack(fill='both',expand=True,padx=10)
        actions=ttk.Frame(win); actions.pack(fill='x',padx=10,pady=8)
        def display(event=None):
            if not listing.curselection(): return
            r=records[listing.curselection()[0]]
            view.configure(state='normal'); view.delete('1.0','end'); view.insert('end',json.dumps(r,ensure_ascii=False,indent=2)); view.configure(state='disabled')
        def create_campaign():
            goal=simpledialog.askstring('Campaña','Objetivo:',parent=win)
            if not goal:return
            criteria=simpledialog.askstring('Aceptación','Criterios verificables (incluye arte, controles y campaña):',parent=win)
            if not criteria:return
            role=simpledialog.askstring('Especialista','Rol: '+', '.join(agents.ROLES),initialvalue='codigo',parent=win)
            if not role:return
            win.destroy(); task('Creando campaña…',lambda:json.dumps(factory.create(n,goal,criteria,role),ensure_ascii=False,indent=2))
        def do(action):
            if not listing.curselection():messagebox.showwarning('Factory','Selecciona una campaña.',parent=win);return
            r=records[listing.curselection()[0]]; kw={}
            prompts={'approve':'Confirma el objetivo y criterios; se creará y aprobará la tarea.', 'candidate':'Describe la revisión del diff y la integración manual en main.', 'prepare':'Confirma la revisión manual de campaña, mandos, rendimiento, derechos, procedencia del build, historial saliente y controles no aplicables.', 'cancel':'Motivo de cancelación (no cancela procesos externos).','recover':'Verifica los efectos externos y anota la recuperación; no reintenta automáticamente.', 'brief':'Describe el recurso y sus requisitos.'}
            if action in prompts:
                note=simpledialog.askstring('Evidencia / autorización',prompts[action],parent=win)
                if not note:return
                kw['note']=note
            if action=='brief':
                k=simpledialog.askstring('Categoría',', '.join(creative.KINDS),parent=win)
                if not k:return
                kw['kind']=k
            if action=='quality':
                kw['trusted']=messagebox.askyesno('Scripts npm','¿Autorizar ejecución de scripts del proyecto?',parent=win)
                kw['network']=messagebox.askyesno('Red','¿Autorizar npm audit y envío de metadatos al registro?',parent=win)
            if action in ('run-agent','playtest'):
                if not messagebox.askyesno('Confianza','¿Confías en el código/configuración local? Codex puede usar servicios externos y créditos; Playtest ejecuta código del juego.',parent=win):return
                kw['trusted']=True
            if action=='playtest':
                f=simpledialog.askstring('Build','Carpeta web relativa:',initialvalue='.',parent=win)
                if f is None:return
                kw['folder_name']=f
            if action=='prepare':
                acceptance=release_acceptance(win)
                if acceptance is None:return
                kw.update(acceptance)
            if action=='publish':
                sha=simpledialog.askstring('Publicación','Introduce SHA completo del plan revisado:',parent=win)
                if not sha or not messagebox.askyesno('Push','¿Autorizas publicar este commit en main?',parent=win):return
                kw['confirmation']=sha.strip()
            if action in ('prepare','check-publication') and not messagebox.askyesno('GitHub','¿Autorizar consulta al remoto?',parent=win):return
            win.destroy(); task('Factory · '+action+'…',lambda:json.dumps(factory.advance(n,r['id'],action,**kw),ensure_ascii=False,indent=2))
        for i,(label,action) in enumerate([('Nueva campaña',None),('Aprobar plan','approve'),('Brief artístico','brief'),('Ejecutar Codex','run-agent'),('Registrar candidato','candidate'),('Auditar','quality'),('Playtest','playtest'),('Plan publicación','prepare'),('Publicar SHA','publish'),('Consultar remoto','check-publication'),('Recuperar','recover'),('Cancelar','cancel')]):
            ttk.Button(actions,text=label,command=create_campaign if action is None else lambda a=action:do(a)).grid(row=i//3,column=i%3,sticky='ew',padx=2,pady=2)
        for i in range(3):actions.columnconfigure(i,weight=1)
        listing.bind('<<ListboxSelect>>',display)
        if records: listing.selection_set(0); display()
    button(tool_panel,'Abrir Game Factory',factory_window)
    def creator_new(prefill=None):
        try: n=selected()
        except ValueError as e:messagebox.showerror('AI Game Creator',str(e),parent=root);return
        title=simpledialog.askstring('AI Game Creator','Título del nuevo prototipo:',parent=root)
        if not title:return
        description=simpledialog.askstring('Idea del juego','Describe el mundo, género y objetivo (máximo 1600 caracteres):',parent=root,initialvalue=(prefill or '')[:1600])
        if not description:return
        try: plan=ai_creator.suggest(title,description)
        except ValueError as e:messagebox.showerror('AI Game Creator',str(e),parent=root);return
        prompt='Perfil propuesto: '+plan['design']['genre']+'\nNiveles: '+', '.join(l['name'] for l in plan['design']['levels'])+'\n\n'+'\n'.join(plan['limitations'])+'\n\nSe guardarán nuevas revisiones aisladas en '+n+'. ¿Crear prototipo?'
        if messagebox.askyesno('Revisar propuesta',prompt,parent=root):
            task('Creando prototipo local…',lambda:ai_creator.render(ai_creator.create(n,title,description,approved=True,expected=ai_creator.digest(plan))))
    def creator_open():
        try:n=selected()
        except ValueError as e:messagebox.showerror('AI Game Creator',str(e),parent=root);return
        ident=simpledialog.askstring('Prototipo','ID de creación (aparece en el informe):',parent=root)
        if ident and messagebox.askyesno('Abrir juego','¿Confías en los archivos locales del prototipo y autorizas abrirlos en tu navegador?',parent=root):
            task('Abriendo prototipo…',lambda:studio.webbrowser.open(ai_creator.prototype_path(n,ident).resolve().as_uri()))
    def creator_agents():
        try:n=selected()
        except ValueError as e:messagebox.showerror('AI Game Creator',str(e),parent=root);return
        ident=simpledialog.askstring('Plan de especialistas','ID de creación:',parent=root)
        if ident and messagebox.askyesno('Plan IA','¿Preparar un plan para los once especialistas sobre la copia Git limpia? No ejecuta agentes ni publica.',parent=root):
            task('Preparando plan IA…',lambda:json.dumps(ai_creator.prepare_agents(n,ident,approved=True),ensure_ascii=False,indent=2))
    button(tool_panel,'AI Game Creator 404',creator_new)
    button(tool_panel,'Abrir prototipo creado',creator_open)
    button(tool_panel,'Plan IA del prototipo',creator_agents)
    def designer_window():
        try:
            from designer_ui import open_editor
            return open_editor(root,selected(),task)
        except (ValueError,OSError,RuntimeError,KeyError) as e: messagebox.showerror('Game Designer',str(e),parent=root)
    button(tool_panel,'Abrir Game Designer',designer_window)
    def world_window():
        try:
            from world_ui import open_editor
            return open_editor(root,selected())
        except (ValueError,OSError,RuntimeError,KeyError) as e: messagebox.showerror('World Builder',str(e),parent=root)
    button(tool_panel,'Abrir Visual World Builder',world_window)
    def combat_window():
        try:
            from combat_ui import open_editor
            return open_editor(root,selected())
        except (ValueError,OSError,RuntimeError,KeyError) as e: messagebox.showerror('Combat Intelligence',str(e),parent=root)
    button(tool_panel,'Abrir Combat Intelligence',combat_window)
    def atmosphere_window():
        try:
            from atmosphere_ui import open_editor
            return open_editor(root,selected())
        except (ValueError,OSError,RuntimeError,KeyError) as e: messagebox.showerror('Audio & Atmosphere',str(e),parent=root)
    button(tool_panel,'Abrir Audio & Atmosphere',atmosphere_window)
    def runtime_window():
        try:
            from runtime_ui import open_editor
            return open_editor(root,selected(),task)
        except (ValueError,OSError,RuntimeError,KeyError) as e: messagebox.showerror('Game Runtime',str(e),parent=root)
    button(tool_panel,'Abrir Game Runtime',runtime_window)
    def director_window():
        try:
            from director_ui import open_editor
            return open_editor(root,selected(),task)
        except (ValueError,OSError,RuntimeError,KeyError) as e: messagebox.showerror('Game Director',str(e),parent=root)
    button(tool_panel,'Abrir Game Director',director_window)
    def set_launcher():
        f=filedialog.askopenfilename(parent=root,title='Selecciona JSON MCP (solo se guarda la ruta)',filetypes=[('JSON','*.json')])
        if f: task('Validando ruta MCP…',lambda:smart_setup.configure_launcher(f))
    def clear_launcher():
        if messagebox.askyesno('Launcher MCP','¿Quitar la ruta guardada? No se elimina el archivo original.',parent=root):
            task('Quitando ruta MCP…',lambda:desktop.set_mcp_config(''))
    def smart_mcp():
        if messagebox.askyesno('Conexión MCP','Se ejecutará el launcher seleccionado con sus argumentos y entorno. Solo continúa si confías en él. Se solicita únicamente descubrimiento de herramientas; no se solicita generación ni pago.',parent=root):
            task('Descubrimiento MCP…',lambda:json.dumps(smart_setup.probe_mcp(trusted=True),ensure_ascii=False,indent=2))
    def smart_browser():
        if messagebox.askyesno('Chromium','¿Probar el navegador en un proyecto temporal aislado? No se modifican tus juegos.',parent=root):
            task('Probando navegador…',lambda:json.dumps(smart_setup.probe_browser(),ensure_ascii=False,indent=2))
    def open_data():
        studio.HOME.mkdir(parents=True,exist_ok=True)
        import os, subprocess, sys
        if os.name=='nt': os.startfile(str(studio.HOME))
        else: subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(studio.HOME)])
        return str(studio.HOME)
    button(bar,'Ver dashboard',lambda:task('Dashboard…',lambda:json.dumps(desktop.dashboard(),ensure_ascii=False,indent=2)))
    button(bar,'Diagnóstico de escritorio',lambda:task('Diagnóstico…',lambda:json.dumps(desktop.diagnostics(),ensure_ascii=False,indent=2)))
    updates={'candidate':None,'download':None}
    def update_check():
        def worker():
            updates.update(candidate=None,download=None)
            updates['candidate']=autoupdate.check()
            return autoupdate.describe(updates['candidate'])
        task('Consultando versiones oficiales…',worker)
    def update_download():
        candidate=updates['candidate']
        if candidate is None:messagebox.showinfo('AutoUpdate','Comprueba primero si hay una actualización.',parent=root);return
        if not messagebox.askyesno('AutoUpdate',f'¿Descargar {candidate.tag} desde GitHub? No se ejecutará.',parent=root):return
        def worker():
            updates['download']=None
            item=autoupdate.download(candidate);updates['download']=item
            return 'Descarga verificada: '+str(item.path)+'\nSHA-256: '+item.sha256+'\nSin firma digital. Usa Instalar actualización solo si confías en la publicación.'
        task('Descargando y verificando…',worker)
    def update_install():
        if busy:return
        item=updates['download']
        if item is None:messagebox.showinfo('AutoUpdate','Descarga primero la actualización verificada.',parent=root);return
        if not messagebox.askyesno('Instalar actualización',f'¿Abrir el instalador {item.candidate.tag}? No está firmado. SHA-256 verifica integridad, no identidad del editor. La aplicación se cerrará; el instalador pedirá confirmación. Guarda antes cualquier trabajo externo.',parent=root):return
        try:autoupdate.launch(item,approved=True)
        except (ValueError,OSError,RuntimeError) as e:messagebox.showerror('AutoUpdate',str(e),parent=root);return
        root.destroy()
    button(bar,'Comprobar actualizaciones',update_check)
    button(bar,'Descargar actualización',update_download)
    button(bar,'Instalar actualización',update_install)
    button(bar,'Smart Setup 404',lambda:task('Diagnóstico inicial…',lambda:smart_setup.render(smart_setup.scan())))
    button(bar,'Probar navegador aislado',smart_browser)
    button(bar,'Probar conexión MCP',smart_mcp)
    button(bar,'Exportar diagnóstico',lambda:task('Exportando diagnóstico…',smart_setup.export_report))
    button(bar,'Configurar launcher MCP',set_launcher)
    button(bar,'Quitar launcher MCP',clear_launcher)
    button(bar,'Copia de configuración',lambda:task('Copia local…',desktop.backup))
    button(bar,'Abrir carpeta de datos',lambda:task('Abriendo carpeta…',open_data))
    def close():
        if busy:
            messagebox.showwarning('Operación activa','Espera a que termine la operación antes de cerrar.',parent=root); return
        root.destroy()
    root.protocol('WM_DELETE_WINDOW',close)
    refresh_safe(); open_module('Inicio'); apply_mode(); show('Selecciona un módulo y una operación. Los resultados permanecerán aquí hasta la siguiente operación.'); poll()
    if smoke:
        root.update()
        assert work_mode.get()=='Guiado' and not nav_frame.winfo_ismapped()
        assert [b.cget('text') for b in shortcuts.winfo_children()]==['Nuevo videojuego','Continuar proyecto','Aprender con un ejemplo','Configuración inicial','Herramientas avanzadas']
        dialog=assistant_dialog();root.update()
        dialog.ux_fields['goal'].insert('1.0','Mejorar criaturas, niebla y escenarios')
        dialog.ux_fields['plan']();root.update()
        recommendation=next(b for b in dialog.ux_fields['result'].winfo_children() if isinstance(b,ttk.Button) and b.cget('text')=='Ir a Estudio multimedia')
        recommendation.invoke();root.update();assert section.get()=='Creative Engine' and not busy
        assert sum(b.winfo_ismapped() for b in action_index['Creative Engine'])==3
        toggle_actions.invoke();root.update();assert all(b.winfo_ismapped() for b in action_index['Creative Engine'])
        toggle_actions.invoke();root.update();assert sum(b.winfo_ismapped() for b in action_index['Creative Engine'])==3
        from unittest.mock import patch
        art_button=next(b for b in action_index['Creative Engine'] if b.cget('text')=='Abrir estudio artístico')
        with patch.object(art,'issues',return_value=[]),patch.object(art,'open',return_value='http://127.0.0.1:8765/visual-engine/unified/') as launch,patch.object(messagebox,'askyesno',return_value=True):
            art_button.invoke();launch.assert_called_once_with(active)
            assert not busy
        helpwin=help_dialog('Creative Engine');root.update();assert helpwin.winfo_ismapped()
        next(b for b in helpwin.winfo_children()[0].winfo_children() if isinstance(b,ttk.Button) and b.cget('text')=='Recorrido paso a paso').invoke();root.update()
        tour=next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel) and w.title().startswith('Recorrido paso a paso'))
        tf=tour.tour_fields;assert tf['number'].get()=='Paso 1 de 3' and tf['prev'].instate(['disabled'])
        tf['next'].invoke();root.update();assert tf['number'].get()=='Paso 2 de 3'
        tf['jump'].invoke();root.update();assert section.get()=='Asset Studio' and not busy
        tf['next'].invoke();assert tf['next'].instate(['disabled']);tf['prev'].invoke();assert tf['number'].get()=='Paso 2 de 3'
        tf['choice'].set('Publicar videojuego');assert tf['number'].get()=='Paso 1 de 3'
        tf['jump'].invoke();root.update();assert section.get()=='Proyectos' and not busy
        tour.destroy()
        work_mode.set('Profesional');apply_mode();root.update();assert nav_frame.winfo_ismapped()
        work_mode.set('Experto');apply_mode();root.update();assert all(nav.item(g,'open') for g in nav.get_children())
        # Exercise all navigation pages without running external commands.
        for m in modules:
            open_module(m);root.update_idletasks()
            assert section.get()==m and panels[m].winfo_ismapped()
        open_module('Inicio');root.update_idletasks()
        assert home_panel.winfo_ismapped() and int(metrics[0].get())==len(data['projects'])
        assert len(home_tree.get_children())==len(data['projects'])
        first=data['projects'][0]['project'];home_tree.selection_set(first);from_table();assert selected()==first
        query.set('___no_match___');assert not home_tree.get_children() and active is None
        query.set('');pick_project(first);assert selected()==first
        for m in modules:
            open_module(m);root.update_idletasks()
            for b in panels[m].winfo_children():assert b.winfo_ismapped(),(m,b.cget('text'))
        # Verify the actual home route before testing the existing modules.
        open_module('Inicio');root.update_idletasks()
        with patch.object(simpledialog,'askstring',return_value='Nuevo-Smoke'):
            next(b for b in shortcuts.winfo_children() if b.cget('text')=='Nuevo videojuego').invoke();root.update()
        assert active=='Nuevo-Smoke' and studio.catalog()[active]==''
        wizard_window=next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel) and w.title().startswith('Crear videojuego · Guía'))
        assert wizard_window.winfo_ismapped() and 0<=wizard_window.journey_position.get()<=8
        frame=wizard_window.winfo_children()[0]
        field=next(w for w in frame.winfo_children() if isinstance(w,tk.Text))
        field.insert('1.0','Idea de prueba local')
        actions=next(w for w in frame.winfo_children() if isinstance(w,ttk.Frame) and any(isinstance(b,ttk.Button) and b.cget('text')=='Guardar entrega' for b in w.winfo_children()))
        next(b for b in actions.winfo_children() if b.cget('text')=='Guardar entrega').invoke()
        assert guided_handoff.load('Nuevo-Smoke',0)['text']=='Idea de prueba local'
        wizard_window.destroy();pick_project(first)
        assert [b.cget('text') for b in shortcuts.winfo_children()]==[x[1] for x in creator_home]
        next(b for b in shortcuts.winfo_children() if b.cget('text')=='Herramientas avanzadas').invoke()
        assert work_mode.get()=='Profesional'
        # Exercise real command-center navigation and create callback without launching Godot.
        from unittest.mock import patch
        import tempfile
        from pathlib import Path
        import time
        open_module('Godot Center');root.update_idletasks()
        create_button=next(b for b in panels['Godot Center'].winfo_children() if b.cget('text')=='Crear proyecto con framework')
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(views,'choose',return_value='3d'),patch.object(filedialog,'askdirectory',return_value=tmp),patch.object(simpledialog,'askstring',return_value='Smoke Godot'):
                create_button.invoke()
            deadline=time.monotonic()+15
            while busy and time.monotonic()<deadline:
                root.update();time.sleep(.02)
            assert not busy and (Path(tmp)/'Smoke Godot'/'project.godot').is_file()
            assert 'CREATED' in output.get('1.0','end-1c')
        open_module('Configuración');root.update_idletasks()
        setup_button=next(b for b in panels['Configuración'].winfo_children() if b.cget('text')=='Smart Setup 404')
        setup_button.invoke()
        import time
        deadline=time.monotonic()+10
        while busy and time.monotonic()<deadline:
            root.update();time.sleep(.02)
        assert not busy and 'SMART SETUP 404' in output.get('1.0','end-1c')
        from unittest.mock import patch
        update_button=next(b for b in panels['Configuración'].winfo_children() if b.cget('text')=='Comprobar actualizaciones')
        with patch.object(autoupdate,'check',return_value=None):
            update_button.invoke()
            deadline=time.monotonic()+10
            while busy and time.monotonic()<deadline:
                root.update();time.sleep(.02)
        assert not busy and 'AUTOUPDATE 404' in output.get('1.0','end-1c')
        # Test the actual Project Manager button using a disposable Git repository.
        from unittest.mock import patch
        fixture=studio.project_path(first);fixture.mkdir(parents=True,exist_ok=True)
        studio.git(['init','-b','main'],fixture)
        (fixture/'rc22-fixture.txt').write_text('test',encoding='utf-8')
        studio.git(['add','rc22-fixture.txt'],fixture)
        studio.git(['-c','user.name=Smoke','-c','user.email=smoke@example.invalid','commit','-m','RC22 fixture'],fixture)
        open_module('Proyectos');root.update_idletasks()
        git_button=next(b for b in panels['Proyectos'].winfo_children() if b.cget('text')=='Estado Git local')
        with patch.object(messagebox,'askyesno',return_value=True):git_button.invoke()
        deadline=time.monotonic()+15
        while busy and time.monotonic()<deadline:
            root.update();time.sleep(.02)
        assert not busy and '"branch": "main"' in output.get('1.0','end-1c')
        open_module('OMEGA Lab');root.update_idletasks()
        arena_button=next(b for b in panels['OMEGA Lab'].winfo_children() if b.cget('text')=='Arena · piloto')
        arena_button.invoke()
        deadline=time.monotonic()+30
        while busy and time.monotonic()<deadline:
            root.update();time.sleep(.02)
        assert not busy and 'OMEGA 404  /  LABORATORIO LOCAL' in output.get('1.0','end-1c'),output.get('1.0','end-1c')
        assert 'INFORME JSON COMPLETO' in output.get('1.0','end-1c')
        open_module('Game Factory');root.update_idletasks()
        create_button=next(b for b in panels['Game Factory'].winfo_children() if b.cget('text')=='AI Game Creator 404')
        with patch.object(simpledialog,'askstring',side_effect=['El umbral','Terror cósmico en ruinas']),patch.object(messagebox,'askyesno',return_value=True):create_button.invoke()
        deadline=time.monotonic()+15
        while busy and time.monotonic()<deadline:
            root.update();time.sleep(.02)
        assert not busy and 'AI GAME CREATOR 404 — Prototipo exportado' in output.get('1.0','end-1c'),output.get('1.0','end-1c')
        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)
        for viewer in (browse_agents(),browse_reports(('quality','playtest','game-use','publish','receipt')),asset_window()):
            root.update_idletasks();assert viewer and viewer.winfo_ismapped()
            tree=next(w for w in descendants(viewer) if isinstance(w,ttk.Treeview))
            if tree.get_children():
                tree.selection_set(tree.get_children()[0]);tree.event_generate('<<TreeviewSelect>>');root.update()
                details=next(w for w in descendants(viewer) if isinstance(w,tk.Text)).get('1.0','end-1c')
                assert not details.startswith(('No se pudo','Selecciona')),details
                if viewer.title().startswith('Biblioteca') and tree.item(tree.get_children()[0],'values')[1] in ('PNG','JPG','JPEG','WEBP','GIF') and tree.item(tree.get_children()[0],'values')[2]=='OK':
                    assert any(isinstance(w,ttk.Label) and getattr(w,'image',None) for w in descendants(viewer))
            viewer.destroy()
        finder=tool_finder();root.update();entry=next(w for w in descendants(finder) if isinstance(w,ttk.Entry));entry.insert(0,'multimedia engine 404');root.update();lst=next(w for w in descendants(finder) if isinstance(w,tk.Listbox));assert lst.size()==1,lst.get(0,'end')
        next(w for w in descendants(finder) if isinstance(w,ttk.Button) and w.cget('text')=='Ir a herramienta').invoke();root.update();assert section.get()=='Asset Studio' and not busy and selected()==first
        root.geometry('1000x660');open_module('Inicio');root.update();assert shortcuts.winfo_height()>10 and home_tree.winfo_height()>25
        assert all(w.winfo_ismapped() and w.winfo_rooty()+w.winfo_height()<=root.winfo_rooty()+root.winfo_height() for w in shortcuts.winfo_children())
        open_module('Configuración');root.update();assert output.winfo_height()>50
        root.geometry('1500x900');root.update();assert layout_cols==3
        open_module('Inicio');root.update()
        root.geometry('1320x820');root.update();
        import os
        if os.environ.get('GS404_UI_SCREENSHOT'):
            from PIL import ImageGrab
            root.update();ImageGrab.grab(bbox=(root.winfo_rootx(),root.winfo_rooty(),root.winfo_rootx()+root.winfo_width(),root.winfo_rooty()+root.winfo_height())).save(os.environ['GS404_UI_SCREENSHOT'])
        factory_window(); root.update_idletasks()
        windows=[w for w in root.winfo_children() if isinstance(w,tk.Toplevel)]
        assert len(windows)==1 and windows[0].winfo_ismapped()
        windows[0].destroy()
        editor=designer_window(); root.update_idletasks(); assert editor and editor.winfo_ismapped(); editor.destroy()
        editor=world_window(); root.update_idletasks(); assert editor and editor.winfo_ismapped(); editor.destroy()
        editor=combat_window(); root.update_idletasks(); assert editor and editor.winfo_ismapped(); editor.destroy()
        editor=atmosphere_window(); root.update_idletasks(); assert editor and editor.winfo_ismapped(); editor.destroy()
        editor=runtime_window(); root.update_idletasks(); assert editor and editor.winfo_ismapped(); editor.destroy()
        editor=director_window(); root.update_idletasks(); assert editor and editor.winfo_ismapped(); editor.destroy()
        root.after(100,root.destroy)
    root.mainloop()
