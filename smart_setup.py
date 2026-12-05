"""RC21: local, read-only setup diagnostics; execution requires explicit consent."""
import argparse
import datetime as dt
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import tomllib
import uuid

import desktop
import studio

MAX_CONFIG = 1024 * 1024
TOOLS = ('git', 'node', 'bun', 'codex', 'rea', 'gh')


def linked(path):
    return path.is_symlink() or getattr(path, 'is_junction', lambda: False)()


def bounded(path):
    path = Path(path).expanduser().absolute()
    if any(linked(p) for p in (path, *path.parents)) or not path.is_file():
        raise ValueError('Archivo no regular o enlazado')
    with path.open('rb') as f:
        data = f.read(MAX_CONFIG + 1)
    if len(data) > MAX_CONFIG:
        raise ValueError('Configuración demasiado grande')
    return data.decode('utf-8-sig')


def tool_status(name):
    if name not in TOOLS:
        raise ValueError('Herramienta desconocida')
    exe = (shutil.which('codex.exe') or shutil.which('codex')) if name == 'codex' else shutil.which(name)
    if not exe:
        return {'status': 'NO_DETECTADO', 'next': 'Instala la herramienta desde su fuente oficial si la necesitas.'}
    if Path(exe).suffix.lower() in {'.cmd', '.bat', '.ps1'}:
        return {'status': 'SHIM_DETECTADO', 'next': 'Usa el ejecutable directo; para Codex puedes usar el prompt manual.'}
    return {'status': 'DETECTADO', 'next': 'Comprueba autenticación y versión antes de usarlo; no se ha ejecutado.'}


def rea_status(codex_home=None):
    base = Path(codex_home) if codex_home is not None else Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')
    path = base/'config.toml'
    if not path.exists() and not linked(path):
        return {'status': 'NO_CONFIG_DETECTADA', 'next': 'Comprueba codex mcp list en tu terminal.'}
    try:
        config = tomllib.loads(bounded(path))
        servers = config.get('mcp_servers', {})
        if not isinstance(servers, dict):
            raise ValueError('Tabla inválida')
        matches = [v for k, v in servers.items() if k.casefold() == 'rea']
        if not matches:
            return {'status': 'NO_CONFIG_DETECTADA', 'next': 'REA no figura con el nombre rea en este archivo; comprueba codex mcp list.'}
        if len(matches) != 1 or not isinstance(matches[0], dict):
            raise ValueError('Entrada inválida')
        return {'status': 'DESHABILITADO' if matches[0].get('enabled') is False else 'CONFIGURADO',
                'next': 'Presencia de configuración, no prueba de ejecución ni de autenticación.'}
    except (OSError, ValueError, UnicodeError, RecursionError):
        return {'status': 'NO_LEGIBLE', 'next': 'Revisa config.toml manualmente; no se ha modificado.'}


def launcher_status(path):
    if not path:
        return {'status': 'SIN_CONFIGURAR', 'next': 'Selecciona el JSON de launcher stdio de OhMyGame.'}
    try:
        obj = json.loads(bounded(path))
        if not isinstance(obj, dict) or set(obj)-{'command','args','env'}:
            raise ValueError('Formato inválido')
        cmd, args, env = obj.get('command'), obj.get('args', []), obj.get('env', {})
        if not isinstance(cmd,str) or not cmd.strip() or '\0' in cmd or not isinstance(args,list) or not all(isinstance(a,str) and '\0' not in a for a in args) or not isinstance(env,dict) or not all(isinstance(k,str) and k and '=' not in k and '\0' not in k and isinstance(v,str) and '\0' not in v for k,v in env.items()):
            raise ValueError('Formato inválido')
        exe = shutil.which(cmd)
        if not exe:
            return {'status':'LAUNCHER_NO_DETECTADO','next':'Comprueba el ejecutable indicado en el JSON.'}
        if Path(exe).suffix.lower() in {'.cmd','.bat','.ps1'}:
            return {'status':'SHIM_NO_COMPATIBLE','next':'Selecciona un ejecutable directo para MCP stdio.'}
        return {'status':'CONFIGURADO','next':'Prueba el descubrimiento MCP solo si confías en el launcher y sus argumentos.'}
    except (OSError, ValueError, UnicodeError, RecursionError):
        return {'status':'CONFIG_INVALIDA','next':'Revisa el JSON; debe contener command y, opcionalmente, args y env.'}


def configure_launcher(path, home=studio.HOME):
    info = launcher_status(path)
    if info['status'] != 'CONFIGURADO':
        raise ValueError(info['next'])
    if Path(path).suffix.lower() != '.json':
        raise ValueError('Selecciona un archivo JSON')
    if any(linked(p) for p in (home, *home.parents)) or linked(home/'desktop.json'):
        raise ValueError('Ruta de configuración enlazada')
    desktop.set_mcp_config(path, home)
    return 'Launcher validado y ruta guardada. No se ha ejecutado.'


def scan(home=studio.HOME, codex_home=None):
    try:
        cfg = desktop.preferences(home)['mcp_config']
        mcp = launcher_status(cfg)
    except (ValueError, OSError, UnicodeError):
        mcp = {'status':'CONFIG_INVALIDA','next':'Revisa la configuración existente; no se ha sobrescrito.'}
    packages = {}
    for name in ('Pillow','playwright'):
        try: packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: packages[name] = 'NO_INSTALADO'
    return {'schema':1,'version':studio.VERSION,'created':dt.datetime.now(dt.timezone.utc).isoformat(),
            'platform':sys.platform,'python':sys.version.split()[0], 'venv':sys.prefix!=sys.base_prefix,
            'packages':packages,'tools':{name:tool_status(name) for name in TOOLS},
            'rea_mcp':rea_status(codex_home),'ohmygame_mcp':mcp,
            'browser':{'status':'NO_PROBADO','next':'Ejecuta la prueba aislada de navegador.'},
            'scope':'Detección pasiva. No autentica, instala, ejecuta proveedores ni concede permisos.'}


def probe_mcp(home=studio.HOME, *, trusted=False):
    if not trusted:
        return {'status':'NO_EJECUTADO','reason':'Consentimiento explícito requerido.'}
    try:
        path = desktop.preferences(home)['mcp_config']
        info = launcher_status(path)
        if info['status'] != 'CONFIGURADO':
            return info
        import final_acceptance
        return final_acceptance.mcp(path, True)
    except Exception:
        return {'status':'FAIL','reason':'No se pudo completar el descubrimiento; revisa la configuración local.'}


def probe_browser():
    import final_acceptance
    with tempfile.TemporaryDirectory(prefix='gs404-setup-') as tmp:
        report = final_acceptance.browser(Path(tmp))
        report.pop('evidence', None)
        report['scope'] = 'Proyecto temporal; captura y archivos eliminados al terminar.'
        return report


def export_report(home=studio.HOME, codex_home=None):
    folder = home/'setup-reports'
    if any(linked(p) for p in (folder,*folder.parents)):
        raise ValueError('Directorio de informes enlazado')
    folder.mkdir(parents=True, exist_ok=True)
    target = folder/f'setup-{uuid.uuid4().hex}.json'
    with target.open('x',encoding='utf-8') as f:
        json.dump(scan(home,codex_home),f,ensure_ascii=False,indent=2)
    return target


def render(report):
    rows = ['SMART SETUP 404 — Diagnóstico local', '', 'Python: '+report['python']+'  |  Entorno virtual: '+('Sí' if report['venv'] else 'No'), 'Dependencias: '+', '.join(k+' '+v for k,v in report['packages'].items()), '']
    for name, info in {**report['tools'],'REA / MCP':report['rea_mcp'],'OhMyGame / MCP':report['ohmygame_mcp'],'Chromium':report['browser']}.items():
        rows.extend([name+' — '+info['status'], '  '+info['next'], ''])
    rows.append(report['scope'])
    return '\n'.join(rows)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--export',action='store_true')
    args=p.parse_args(argv)
    print(export_report() if args.export else render(scan()))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
