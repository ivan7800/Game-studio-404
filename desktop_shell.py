"""RC17 desktop presentation metadata and read-only local evidence browser.
No external execution, credentials, publication or implicit provider calls.
"""
import json
import re
from pathlib import Path
import studio

# Stable internal module identifiers preserve RC16 routes and callback bindings.
MODULES = {
    'Inicio': ('Inicio', 'Inicio guiado: crea un juego, continúa un proyecto o abre las herramientas avanzadas.'),
    'Proyectos': ('Proyectos', 'Importación asistida, estado Git, ramas locales y consultas GitHub; selecciona el juego activo.'),
    'Game Director': ('Dirección de juego', 'Objetivos, decisiones y coherencia de la experiencia.'),
    'Game Factory': ('Producción de juegos', 'AI Game Creator: prototipos locales y campañas con evidencia y revisión.'),
    'Game Designer': ('Diseño de juego', 'Mecánicas, documentación de diseño y estructura de campaña.'),
    'World Builder': ('Diseño de mundos', 'Visual Level Editor 404: habitaciones, relleno, entidades, capas, historial y revisiones.'),
    'Combat Intelligence': ('Combate e IA', 'Diseño y simulación de enemigos y jefes.'),
    'Godot Center': ('Godot Command Center', 'Crear proyectos 2D/3D, probar el framework, exportar Windows/Linux/Web y verificar evidencias locales.'),
    'Game Runtime': ('Motor de juego', 'Prototipos 2D y exportaciones web verificables.'),
    'Creative Engine': ('Estudio multimedia', 'Departamento artístico local, recursos y generación OhMyGame bajo autorización.'),
    'Creative Canvas': ('Tablero creativo', 'Organiza y relaciona recursos del proyecto.'),
    'Asset Studio': ('Biblioteca de recursos', 'Importa, verifica y previsualiza imágenes y otros recursos.'),
    'Audio & Atmosphere': ('Audio y atmósfera', 'Perfiles sonoros y ambientación de la experiencia.'),
    'Agent Engine': ('Centro de agentes', 'TEAM-404, tareas Codex, planes de especialistas y revisión de evidencias.'),
    'Playtest': ('Pruebas de juego', 'Playtest Chromium y escenarios interactivos GAME USE.'),
    'OMEGA Lab': ('OMEGA Lab', 'Laboratorio de pruebas, auditoría gráfica, proveedores y contexto. Arena, Bug Hunter y Balance ejecutan el piloto, no el juego seleccionado.'),
    'Quality Gate': ('Control de calidad', 'Production Readiness, auditorías y evidencias locales. No certifica publicación.'),
    'GitHub Publisher': ('Versiones y GitHub', 'Inspección de cambios, planes y publicación autorizada.'),
    'Configuración': ('Configuración', 'Smart Setup 404, diagnóstico de herramientas, launcher MCP y copia de configuración.'),
}
GROUPS = (
    ('ESPACIO DE TRABAJO', ('Inicio', 'Proyectos')),
    ('DISEÑO Y PRODUCCIÓN', ('Game Director','Game Factory','Game Designer','World Builder','Combat Intelligence','Game Runtime','Godot Center')),
    ('ARTE Y SONIDO', ('Creative Engine','Creative Canvas','Asset Studio','Audio & Atmosphere')),
    ('INTELIGENCIA Y CALIDAD', ('Agent Engine','Playtest','OMEGA Lab','Quality Gate','GitHub Publisher')),
    ('SISTEMA', ('Configuración',)),
)
STATUS_LABELS = {'SOLO LOCAL':'Proyecto sin remoto','LOCAL':'Copia local','DIRECTORIO EXISTENTE':'Carpeta sin Git','SIN CLONAR':'Sin clonar','RUTA INSEGURA':'Ruta insegura'}
REPORT_KINDS = {
    'quality': ('Control de calidad', ('quality',), 'report.json'),
    'playtest': ('Playtest web', ('playtests',), 'report.json'),
    'game-use': ('GAME USE', ('creative',), 'report.json'),
    'publish': ('Plan de publicación', ('publish',), 'report.json'),
    'receipt': ('Recibo de publicación', ('publish',), 'receipt.json'),
}
ID = re.compile(r'[a-f0-9]{32}')
MAX_REPORT = 8*1024*1024
MAX_RECORDS = 300


def filtered_projects(data, query='', state='Todos'):
    term=query.strip().casefold()
    return [p for p in data['projects'] if term in p['project'].casefold() and (state=='Todos' or STATUS_LABELS.get(p['status'])==state)]


def _base(project, kind, home):
    studio.valid_name(project)
    if project not in studio.catalog(home): raise ValueError('Proyecto desconocido')
    if kind not in REPORT_KINDS: raise ValueError('Tipo de informe desconocido')
    parts=REPORT_KINDS[kind][1]+(project,)
    if kind=='game-use': parts+=('game-use',)
    base=Path(home)
    for component in parts:
        base=base/component
        if base.is_symlink() or getattr(base,'is_junction',lambda:False)(): raise ValueError('Ruta de informes enlazada')
    return base


def report_detail(project,kind,ident,home=studio.HOME):
    base=_base(project,kind,home)
    if not isinstance(ident,str) or not ID.fullmatch(ident): raise ValueError('ID de informe inválido')
    folder=base/ident; path=folder/REPORT_KINDS[kind][2]
    for p in (folder,path):
        if p.is_symlink() or getattr(p,'is_junction',lambda:False)(): raise ValueError('Informe enlazado')
    if not path.is_file() or path.stat().st_size>MAX_REPORT: raise ValueError('Informe ausente o demasiado grande')
    with path.open('rb') as f: raw=f.read(MAX_REPORT+1)
    if len(raw)>MAX_REPORT: raise ValueError('Informe demasiado grande')
    result=json.loads(raw)
    if not isinstance(result,dict) or result.get('project')!=project: raise ValueError('Identidad del informe incorrecta')
    return result


def reports(project, kinds, home=studio.HOME):
    """List a bounded slice of existing reports. Never interpret as release approval."""
    rows=[]; truncated=False
    for kind in kinds:
        base=_base(project,kind,home)
        if not base.exists(): continue
        if not base.is_dir(): raise ValueError('Ruta de informes no es una carpeta')
        count=0
        for folder in base.iterdir():
            if not ID.fullmatch(folder.name): continue
            count+=1
            if count>MAX_RECORDS:
                truncated=True; break
            if folder.is_symlink() or getattr(folder,'is_junction',lambda:False)(): continue
            path=folder/REPORT_KINDS[kind][2]
            if not path.exists() and not path.is_symlink(): continue
            try:
                r=report_detail(project,kind,folder.name,home)
                status=r.get('status','PLAN GUARDADO' if kind=='publish' else 'SIN ESTADO')
                rows.append({'kind':kind,'id':folder.name,'type':REPORT_KINDS[kind][0],'status':str(status)[:100],'commit':str(r.get('commit') or '')[:40], 'date':str(r.get('timestamp') or r.get('created') or '')[:40]})
            except (OSError,ValueError,TypeError,RecursionError):
                rows.append({'kind':kind,'id':folder.name,'type':REPORT_KINDS[kind][0],'status':'NO LEGIBLE','commit':'','date':''})
    return {'rows':sorted(rows,key=lambda r:(r['date'],r['id']),reverse=True),'truncated':truncated}
