"""Local native-to-art bridge. Reuses the accepted loopback server and browser storage."""
import functools
import http.server
import importlib.util
import pathlib
import re
import threading
import urllib.parse
import webbrowser

ROOT = pathlib.Path(__file__).resolve().parent
ART = ROOT / "docs" / "visual-prompt-engine"
RELEASE = ART / "visual-engine" / "release"
PORT = 8765

def art_module():
    path=RELEASE/"launch.py"
    if not path.is_file():
        raise ValueError("Departamento artístico no incluido en esta instalación.")
    spec=importlib.util.spec_from_file_location("gs404_art_launch",path)
    if spec is None or spec.loader is None:
        raise ValueError("No se pudo cargar el lanzador artístico.")
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def project_url(project=None,port=PORT):
    if project is not None and (not isinstance(project,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}",project)):
        raise ValueError("Proyecto de escritorio inválido.")
    return f"http://127.0.0.1:{port}/visual-engine/unified/"+("?" + urllib.parse.urlencode({"project":project}) if project else "")

class ArtBridge:
    def __init__(self, port=PORT):
        self.port=port
        self.server=None
        self.thread=None

    def issues(self):
        return art_module().check()

    def start(self):
        if self.server is not None:
            return self.server.server_port
        module=art_module()
        issues=module.check()
        if issues:
            raise ValueError("Faltan dependencias artísticas. Prepara los paquetes fijados antes de abrir.\n"+"\n".join(issues))
        handler=functools.partial(module.Handler,directory=str(module.ART))
        try:
            server=http.server.ThreadingHTTPServer(("127.0.0.1",self.port),handler)
        except OSError as exc:
            raise ValueError("Puerto artístico ocupado. Cierra el otro lanzador local; no se abrirá un servidor ajeno ni se cambiará el origen de almacenamiento.") from exc
        thread=threading.Thread(target=server.serve_forever,daemon=True,name="GS404-Art")
        try:
            thread.start()
        except BaseException:
            server.server_close()
            raise
        self.server=server;self.thread=thread
        return server.server_port

    def open(self,project=None):
        # Validate before opening a listener. No project writes or provider calls.
        project_url(project,self.port)
        port=self.start()
        url=project_url(project,port)
        if not webbrowser.open(url):
            raise RuntimeError("No se pudo abrir el navegador. Abre manualmente: "+url)
        return url

    def close(self):
        server=self.server;thread=self.thread
        if server is None:return
        self.server=None;self.thread=None
        server.shutdown();server.server_close()
        if thread:thread.join(timeout=3)
