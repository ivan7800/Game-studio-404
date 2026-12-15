"""Godot command center actions. Tk dialogs on main thread; work on existing queue."""
import json
from pathlib import Path
import re
from tkinter import filedialog, messagebox, simpledialog
import desktop_views as views
import godot_adapter
import godot_framework
import godot_build
import omega_evidence
import omega_regression

TITLE = "Godot Command Center"
ACTIONS = (
    "Detectar Godot", "Crear proyecto con framework", "Probar framework Godot",
    "Configurar exportaciones", "Comprobar plantillas", "Exportar juego",
    "Verificar compilación", "Comparar pruebas web", "Verificar evidencias", "Crear HORROR LAB", "Probar HORROR LAB", "Abrir editor Godot", "Ejecutar juego Godot",
)

def render(result):
    return json.dumps(result,ensure_ascii=False,indent=2)

def new_path(parent, name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,63}",name):
        raise ValueError("Nombre de carpeta inválido")
    if name.endswith(" ") or name.upper() in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}:
        raise ValueError("Nombre de carpeta reservado")
    return Path(parent)/name

class Center:
    def __init__(self, root, task):
        self.root=root
        self.task=task
        self.suggested_project=None

    def choose_dir(self,title):
        opts={"parent":self.root,"title":title}
        if self.suggested_project and title.lower().startswith(("proyecto godot","proyecto horror lab")):
            path=Path(self.suggested_project)
            if (path/"project.godot").is_file():
                opts["initialdir"]=str(path)
        return filedialog.askdirectory(**opts) or None

    def choose_file(self,title):
        return filedialog.askopenfilename(parent=self.root,title=title,filetypes=[("JSON","*.json")]) or None

    def executable(self):
        choice=views.choose(self.root,TITLE,"Selecciona cómo localizar Godot:",("Buscar en PATH","Elegir ejecutable"))
        if choice=="Buscar en PATH":
            return True,None
        if choice=="Elegir ejecutable":
            selected=filedialog.askopenfilename(parent=self.root,title="Ejecutable oficial de Godot")
            if selected:
                return True,selected
        return False,None

    def consent(self):
        return messagebox.askyesno(TITLE,"Godot ejecutará código local con tus permisos. Confirma que confías en el motor, proyecto y plantillas. No es un sandbox.",parent=self.root)

    def submit(self,label,fn):
        self.task(label,lambda:render(fn()),scope="Godot / OMEGA local")

    def detect(self):
        ok,exe=self.executable()
        if ok:
            self.submit("Detectar Godot",lambda:godot_adapter.detect(exe))

    def create(self):
        dimension=views.choose(self.root,TITLE,"Dimensión del nuevo proyecto:",("2d","3d"))
        if not dimension:
            return
        parent=self.choose_dir("Carpeta PADRE del nuevo proyecto")
        if not parent:
            return
        name=simpledialog.askstring(TITLE,"Nombre del nuevo proyecto y carpeta:",parent=self.root)
        if not name:
            return
        dest=new_path(parent,name)
        self.submit("Crear proyecto Godot",lambda:godot_framework.create(dest,name,dimension))

    def smoke(self):
        project=self.choose_dir("Proyecto Godot generado por el framework")
        if not project:
            return
        ok,exe=self.executable()
        if ok and self.consent():
            self.submit("Pruebas nativas Godot",lambda:godot_framework.smoke(project,exe,trusted=True))

    def configure(self):
        project=self.choose_dir("Proyecto Godot sin presets de exportación")
        if project:
            self.submit("Configurar exportaciones",lambda:godot_build.configure(project))

    def templates(self):
        project=self.choose_dir("Proyecto Godot")
        if not project:
            return
        ok,exe=self.executable()
        if ok and self.consent():
            self.submit("Comprobar plantillas",lambda:godot_build.template_status(project,exe,trusted=True))

    def export(self):
        project=self.choose_dir("Proyecto Godot con presets 404")
        if not project:
            return
        target=views.choose(self.root,TITLE,"Plataforma de exportación:",tuple(godot_build.TARGETS))
        if not target:
            return
        parent=self.choose_dir("Carpeta PADRE de la nueva exportación (fuera del proyecto)")
        if not parent:
            return
        name=simpledialog.askstring(TITLE,"Nombre de la nueva carpeta de salida:",parent=self.root)
        if not name:
            return
        dest=new_path(parent,name)
        ok,exe=self.executable()
        if ok and self.consent():
            self.submit("Exportar "+target,lambda:godot_build.export(project,dest,target,exe,trusted=True))

    def verify_build(self):
        output=self.choose_dir("Carpeta exportada con build-report.json")
        if output:
            self.submit("Verificar compilación",lambda:godot_build.verify(output))

    def compare(self):
        old=self.choose_file("Informe Playtest web de referencia")
        if not old:
            return
        new=self.choose_file("Informe Playtest web candidato")
        if new:
            self.submit("Comparar pruebas web",lambda:omega_regression.compare(omega_regression.read(old),omega_regression.read(new)))

    def verify_evidence(self):
        bundle=self.choose_dir("Paquete EVIDENCE-404")
        if not bundle:
            return
        digest=simpledialog.askstring(TITLE,"SHA-256 del manifiesto guardado independientemente (vacío = coherencia local):",parent=self.root)
        if digest is not None:
            self.submit("Verificar evidencias",lambda:omega_evidence.verify(bundle,digest.strip() or None))

    def create_lab(self):
        parent=self.choose_dir("Carpeta PADRE del nuevo HORROR LAB")
        if not parent:return
        name=simpledialog.askstring(TITLE,"Nombre del nuevo proyecto:",parent=self.root,initialvalue="Horror Lab 404")
        if name:
            dest=new_path(parent,name)
            self.submit("Crear HORROR LAB",lambda:godot_framework.create_lab(dest,name))

    def smoke_lab(self):
        project=self.choose_dir("Proyecto HORROR LAB generado")
        if not project:return
        ok,exe=self.executable()
        if ok and self.consent():
            self.submit("Probar HORROR LAB",lambda:godot_framework.lab_smoke(project,exe,trusted=True))

    def launch(self,mode):
        project=self.choose_dir("Proyecto Godot de confianza")
        if not project:return
        ok,exe=self.executable()
        if ok and self.consent():
            self.submit("Abrir editor Godot" if mode=="editor" else "Ejecutar juego Godot",
                        lambda:godot_adapter.launch(project,exe,mode=mode,trusted=True))

    def invoke(self, action):
        handlers=dict(zip(ACTIONS,(self.detect,self.create,self.smoke,self.configure,self.templates,self.export,
                                  self.verify_build,self.compare,self.verify_evidence,self.create_lab,self.smoke_lab,lambda:self.launch("editor"),lambda:self.launch("game"))))
        try:
            handlers[action]()
        except (ValueError,OSError) as exc:
            messagebox.showerror(TITLE,str(exc),parent=self.root)
