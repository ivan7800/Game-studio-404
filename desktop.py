"""Desktop preferences, diagnostics and non-secret configuration snapshots."""
import datetime as dt
import importlib.metadata
import json
from pathlib import Path
import shutil
import sys
import uuid
import studio


def settings_path(home):
    p=home/'desktop.json'
    if p.is_symlink(): raise ValueError('Configuración enlazada: no permitida')
    return p


def preferences(home=studio.HOME):
    p=settings_path(home)
    data=json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    if not isinstance(data,dict) or set(data)-{'mcp_config'} or not isinstance(data.get('mcp_config',''),str):
        raise ValueError('Configuración de escritorio inválida; no se ha sobrescrito')
    return {'mcp_config':data.get('mcp_config','')}


def set_mcp_config(path,home=studio.HOME):
    preferences(home)
    p=Path(path).expanduser().resolve() if path else None
    if p is not None and (not p.is_file() or p.suffix.lower()!='.json'):
        raise ValueError('Selecciona el JSON de configuración MCP existente')
    # Store only a path, not launcher arguments, environment or credentials.
    data={'mcp_config':str(p) if p else ''}
    studio.write_json(settings_path(home),data)
    return data


def dashboard(home=studio.HOME):
    projects=[]
    catalog=studio.catalog(home)
    for name in catalog:
        try:
            p=studio.project_path(name,home)
            status='LOCAL' if (p/'.git').exists() else ('SOLO LOCAL' if not catalog[name] else ('DIRECTORIO EXISTENTE' if p.exists() else 'SIN CLONAR'))
        except ValueError: status='RUTA INSEGURA'
        projects.append({'project':name,'status':status})
    return {'version':studio.VERSION,'home':str(home),'registered':len(projects),'local':sum(p['status']=='LOCAL' for p in projects),'projects':projects}


def diagnostics(home=studio.HOME):
    versions={}
    for name in ('Pillow','playwright'):
        try: versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: versions[name]='NO INSTALADO'
    try:
        import tkinter
        tk_version=str(tkinter.TkVersion)
    except ImportError: tk_version='NO INSTALADO'
    cfg=preferences(home)['mcp_config']
    return {'version':studio.VERSION,'python':sys.version.split()[0],'venv':sys.prefix!=sys.base_prefix,'tk':tk_version,'packages':versions,
            'executables':{n:bool(shutil.which(n)) for n in ('git','node','bun','codex','rea','gh')},
            'mcp_config_exists':bool(cfg and Path(cfg).is_file()),'engine_marker_exists':(home/'engine'/'installed.json').is_file(),
            'note':'Presencia de herramientas, no validación de autenticación, modelos, navegador ni MCP. REA puede estar disponible solo como servidor MCP.'}


def backup(home=studio.HOME):
    # Explicit allowlist; never read MCP launcher files or provider configurations.
    p=home/'backups'
    if p.is_symlink(): raise ValueError('Directorio de copias enlazado')
    snapshot={'schema':1,'created':dt.datetime.now(dt.timezone.utc).isoformat(),'catalog':studio.catalog(home),'desktop':preferences(home)}
    dest=p/f'config-{uuid.uuid4().hex}.json'
    studio.write_json(dest,snapshot)
    return dest
