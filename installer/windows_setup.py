"""Per-user installer backend. Program and workspace are deliberately separate."""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
VERSION = '3.1.0-alpha.2'
OWNER = 'GAME-STUDIO-404-PRO-managed-v1'
KEY = r'Software\Microsoft\Windows\CurrentVersion\Uninstall\GAME-STUDIO-404-PRO'
MARKER = '.studio-install.json'
LINK = 'GAME STUDIO 404 PRO.lnk'


def linked(path):
    p = Path(path)
    if p.is_symlink() or getattr(p, 'is_junction', lambda: False)():
        return True
    try:
        return bool(getattr(p.lstat(), 'st_file_attributes', 0) & 0x400)
    except FileNotFoundError:
        return False


def safe_root(base, home):
    base, home = Path(base).absolute(), Path(home).absolute()
    if any(linked(p) for p in (base, *base.parents)):
        raise ValueError('Ruta de instalación enlazada; no se modifica.')
    if base.resolve().is_relative_to(home.resolve()) or home.resolve().is_relative_to(base.resolve()):
        raise ValueError('El directorio de datos y el de programa deben ser independientes.')
    return base


def data_home():
    return Path(os.environ.get('GAME_STUDIO_HOME', str(Path.home() / 'GAME-STUDIO-404'))).expanduser().resolve()


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def marker(folder):
    p = folder / MARKER
    if linked(folder) or linked(p) or not p.is_file():
        return None
    try:
        obj = json.loads(p.read_text(encoding='utf-8'))
        if obj.get('owner') != OWNER or obj.get('folder') != folder.name or not isinstance(obj.get('files'), dict):
            return None
        return obj
    except (OSError, ValueError, AttributeError):
        return None


def stage_release(base, source=ROOT):
    releases = base / 'releases'
    if linked(releases):
        raise ValueError('Directorio releases enlazado.')
    releases.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=VERSION+'-', dir=releases))
    files = {}
    for p in sorted(source.rglob('*')):
        rel = p.relative_to(source)
        if any(s in ('.venv','__pycache__','acceptance-results','payload.zip') for s in rel.parts):
            continue
        if linked(p):
            raise ValueError('Recurso de instalación enlazado.')
        if p.is_file():
            dest = folder / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p,dest)
            files[rel.as_posix()] = digest(dest)
    (folder/MARKER).write_text(json.dumps({'owner':OWNER,'folder':folder.name,'version':VERSION,'files':files},indent=2),encoding='utf-8')
    return folder


def removal_plan(folder):
    """Read-only validation of managed files before any uninstall mutation."""
    info=marker(folder)
    if not info:
        return False
    entries=[]
    for rel, expected in info['files'].items():
        p=Path(rel)
        if p.is_absolute() or '..' in p.parts or '\\' in rel or ':' in rel or not p.parts or p.as_posix()!=rel or p.parts[0] in (MARKER,'.venv') or not isinstance(expected,str) or not re.fullmatch(r'[0-9a-f]{64}',expected):
            raise ValueError('Manifiesto no válido')
        dest=folder/p
        if not dest.resolve().is_relative_to(folder.resolve()) or any(linked(q) for q in (dest,*dest.parents) if q.is_relative_to(folder)):
            raise ValueError('Recurso enlazado; desinstalación detenida')
        entries.append((dest,expected))
    env=folder/'.venv'
    if linked(env):
        raise ValueError('Entorno virtual enlazado; no se elimina')
    if env.is_dir() and any(linked(p) for p in env.rglob('*')):
        raise ValueError('Entorno virtual con enlaces; revisión manual antes de eliminar')
    return entries


def remove_release(folder):
    """Only remove manifest-owned, unchanged files; preserve unexpected user content."""
    entries=removal_plan(folder)
    if entries is False: return False
    env=folder/'.venv'
    if env.is_dir(): shutil.rmtree(env)
    for dest,expected in entries:
        if dest.is_file() and digest(dest)==expected:
            dest.unlink()
    (folder/MARKER).unlink()
    for d in sorted((p for p in folder.rglob('*') if p.is_dir() and not linked(p)),key=lambda p:len(p.parts),reverse=True):
        try:d.rmdir()
        except OSError:pass
    try:folder.rmdir()
    except OSError:pass
    return True


def powershell(script, env):
    exe=Path(os.environ['SystemRoot'])/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
    subprocess.run([str(exe),'-NoLogo','-NoProfile','-NonInteractive','-Command',script],env={**os.environ,**env},check=True)


def shortcuts(folder, base, remove=False):
    # No interpolation of paths in script; standard shell folders support redirected desktops.
    script=r'''$ErrorActionPreference='Stop'; $s=New-Object -ComObject WScript.Shell
$items=@()
foreach($kind in @('Desktop','Programs')) {
 $dir=$s.SpecialFolders.Item($kind); if(-not $dir){throw 'Carpeta de accesos directos no disponible'}
 $p=Join-Path $dir 'GAME STUDIO 404 PRO.lnk'; $oldBytes=$null
 if(Test-Path -LiteralPath $p){$old=$s.CreateShortcut($p); if(-not $old.TargetPath.StartsWith($env:GS_BASE+'\releases\',[StringComparison]::OrdinalIgnoreCase)){throw ('Acceso directo ajeno: '+$p)}; $oldBytes=[IO.File]::ReadAllBytes($p)}
 $items+=@{Path=$p;Bytes=$oldBytes}
}
try {
 foreach($item in $items){
  $p=$item.Path
  if($env:GS_REMOVE -eq '1'){if(Test-Path -LiteralPath $p){Remove-Item -LiteralPath $p}; continue}
  $l=$s.CreateShortcut($p); $l.TargetPath=$env:GS_PYTHONW; $l.Arguments='"'+$env:GS_SCRIPT+'" gui'; $l.WorkingDirectory=$env:GS_FOLDER; $l.Description='GAME STUDIO 404 PRO'; $l.IconLocation=$env:GS_ICON+',0'; $l.Save()
 }
} catch {
 foreach($item in $items){if($null -ne $item.Bytes){[IO.File]::WriteAllBytes($item.Path,$item.Bytes)}elseif(Test-Path -LiteralPath $item.Path){Remove-Item -LiteralPath $item.Path}}
 throw
}'''
    powershell(script,{'GS_BASE':str(base),'GS_REMOVE':'1' if remove else '0','GS_PYTHONW':str(folder/'.venv'/'Scripts'/'pythonw.exe'),'GS_SCRIPT':str(folder/'studio.py'),'GS_FOLDER':str(folder),'GS_ICON':str(folder/'installer'/'studio.ico')})


def register(base, folder, setup):
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,KEY,0,winreg.KEY_SET_VALUE) as k:
        for name,value in {'DisplayName':'GAME STUDIO 404 PRO','DisplayVersion':VERSION,'Publisher':'GAME STUDIO 404','InstallLocation':str(folder),'UninstallString':f'"{setup}" --uninstall','DisplayIcon':str(folder/'installer'/'studio.ico')}.items():
            winreg.SetValueEx(k,name,0,winreg.REG_SZ,value)
        for name in ('NoModify','NoRepair'):winreg.SetValueEx(k,name,0,winreg.REG_DWORD,1)


REG_VALUES=('DisplayName','DisplayVersion','Publisher','InstallLocation','UninstallString','DisplayIcon','NoModify','NoRepair')


def registry_snapshot():
    """Only read the values owned by this installer; preserve unrelated values."""
    import winreg
    try: key=winreg.OpenKey(winreg.HKEY_CURRENT_USER,KEY,0,winreg.KEY_QUERY_VALUE)
    except FileNotFoundError: return None
    with key:
        values={}
        for name in REG_VALUES:
            try: values[name]=winreg.QueryValueEx(key,name)
            except FileNotFoundError: pass
        return values


def restore_registry(snapshot):
    import winreg
    if snapshot is None:
        try: winreg.DeleteKey(winreg.HKEY_CURRENT_USER,KEY)
        except FileNotFoundError: pass
        return
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,KEY,0,winreg.KEY_SET_VALUE) as key:
        for name in REG_VALUES:
            if name in snapshot:
                value,kind=snapshot[name];winreg.SetValueEx(key,name,0,kind,value)
            else:
                try: winreg.DeleteValue(key,name)
                except FileNotFoundError: pass


def activate(base,folder,setup):
    """Registry first; shortcut creation already rolls its own mutations back."""
    previous=registry_snapshot()
    try:
        register(base,folder,setup)
        shortcuts(folder,base)
    except Exception:
        try: restore_registry(previous)
        except Exception as rollback:
            raise RuntimeError('No se pudo restaurar el registro. Conserva los logs y revisa la instalación anterior.') from rollback
        raise


def uninstall(base, home):
    import winreg
    safe_root(base,home)
    releases=base/'releases'
    if linked(releases):raise ValueError('Directorio releases enlazado')
    folders=[]
    if releases.is_dir():
        for folder in sorted(releases.iterdir()):
            if folder.is_dir() and not linked(folder) and removal_plan(folder) is not False:
                folders.append(folder)
    # All managed releases validated before removing any shortcut or program file.
    shortcuts(base,base,remove=True)
    for folder in folders: remove_release(folder)
    try:winreg.DeleteKey(winreg.HKEY_CURRENT_USER,KEY)
    except FileNotFoundError:pass
    print('Desinstalación finalizada. Datos conservados:',home)
    print('Se conservan logs, instalador y archivos ajenos/modificados en:',base)


def console_line(line):
    """Preserve UTF-8 logs even when redirected console encoding is limited."""
    try: print(line,end="",flush=True)
    except UnicodeEncodeError:
        encoding=getattr(sys.stdout,"encoding",None) or "ascii"
        print(line.encode(encoding,errors="backslashreplace").decode(encoding),end="",flush=True)


def install(base,home,bootstrap,browser=True):
    safe_root(base,home)
    base.mkdir(parents=True,exist_ok=True)
    folder=stage_release(base)
    log=base/f'install-{uuid.uuid4().hex}.log'
    print('Instalando en:',folder,flush=True)
    print('Registro:',log,flush=True)
    cmd=[sys.executable,'-I','-X','utf8',str(folder/'install.py')]+([] if browser else ['--no-browser'])
    with log.open('w',encoding='utf-8') as out:
        proc=subprocess.Popen(cmd,cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',env={**os.environ,'PYTHONIOENCODING':'utf-8'})
        for line in proc.stdout:
            out.write(line);out.flush();console_line(line)
        if proc.wait():raise RuntimeError('Dependencias incompletas; se conserva la instalación anterior. Consulta '+str(log))
    pyw=folder/'.venv'/'Scripts'/'pythonw.exe'
    if not pyw.is_file():raise RuntimeError('Python gráfico no disponible')
    # Keep a version-specific bootstrap, so replacing an installer does not overwrite a running EXE.
    setup=base/f'Setup-{VERSION}-{uuid.uuid4().hex[:8]}.exe'
    shutil.copyfile(bootstrap,setup)
    activate(base,folder,setup)
    print('Instalación completada. Abre GAME STUDIO 404 PRO desde el escritorio o Inicio.')
    print('Datos existentes:',home)
    print('Chromium:', 'descarga ejecutada; pendiente prueba real' if browser else 'omitido; Playtest pendiente')
    print('Comprobación inicial (presencia, no autenticación):')
    for tool in ('git','node','bun','codex','rea','gh'):
        print('  '+tool+': '+('disponible' if shutil.which(tool) else 'no detectado'))
    print('En Configuración selecciona el launcher MCP de OhMyGame y revisa los servicios. No se instalaron automáticamente.')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--bootstrap',type=Path,required=True);parser.add_argument('--no-browser',action='store_true');parser.add_argument('--uninstall',action='store_true');args=parser.parse_args()
    if os.name!='nt':raise RuntimeError('Este instalador requiere Windows.')
    base=Path(os.environ['LOCALAPPDATA'])/'GAME-STUDIO-404-PRO';home=data_home()
    safe_root(base,home)
    if args.uninstall and not base.is_dir():raise RuntimeError('No se encontró una instalación administrada.')
    base.mkdir(parents=True,exist_ok=True)
    lock=base/'setup.lock'
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError:raise RuntimeError('Otro instalador está activo o hay un bloqueo pendiente. Consulta el manual.')
    try:
        os.close(fd)
        if args.uninstall:uninstall(base,home)
        else:install(base,home,args.bootstrap,not args.no_browser)
    finally:lock.unlink(missing_ok=True)

if __name__=='__main__':main()
