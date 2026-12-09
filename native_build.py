"""Native build/export center. Explicitly trusted local code, not a sandbox."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import struct
import subprocess
import unicodedata
import uuid
from native_engine import Engine, _path, _existing_json, _linked

MAX_EXE=1024*1024*1024
MAX_BUNDLE=MAX_EXE+544*1024*1024
MAX_FILES=2048
RESOURCE=re.compile(r'(models/[A-Za-z0-9_-]{1,64}\.glb|textures/[A-Za-z0-9_-]{1,64}\.png|audio/(signal|abyss|last-light)\.wav)\Z')

def require(ok,msg):
    if not ok:raise ValueError(msg)

def authorized(trusted):
    require(trusted is True,'Se requiere autorización explícita para ejecutar código local')

def digest(path,limit):
    p=_path(path,file=True);size=p.stat().st_size
    require(0<size<=limit,'Archivo vacío o demasiado grande: '+p.name)
    h=hashlib.sha256();count=0
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):
            count+=len(b);require(count<=limit,'Archivo fuera del límite');h.update(b)
    require(count==size,'Archivo cambió durante lectura')
    return {'bytes':count,'sha256':h.hexdigest()}

def target():
    system=platform.system();machine=platform.machine().lower()
    arch={'amd64':'x86_64','x86_64':'x86_64','arm64':'aarch64','aarch64':'aarch64'}.get(machine)
    require(system in ('Windows','Linux') and arch is not None,'Plataforma nativa no admitida')
    return system,arch

def binary_info(path):
    p=_path(path,file=True);system,arch=target()
    with p.open('rb') as f:
        h=f.read(64)
        if system=='Windows':
            require(len(h)==64 and h[:2]==b'MZ','Cabecera PE ausente')
            offset=struct.unpack_from('<I',h,60)[0]
            require(64<=offset<=1024*1024,'Offset PE inválido')
            f.seek(offset);pe=f.read(26)
            require(len(pe)==26 and pe[:4]==b'PE\0\0','Firma PE inválida')
            machine=struct.unpack_from('<H',pe,4)[0]
            flags=struct.unpack_from('<H',pe,22)[0]
            require(machine=={'x86_64':0x8664,'aarch64':0xaa64}[arch] and flags&2 and not flags&0x2000 and pe[24:26]==b'\x0b\x02','PE no corresponde a ejecutable de esta arquitectura')
        else:
            require(len(h)==64 and h[:6]==b'\x7fELF\x02\x01','ELF 64 bits little-endian requerido')
            kind,machine=struct.unpack_from('<HH',h,16)
            require(kind in (2,3) and machine=={'x86_64':62,'aarch64':183}[arch] and os.access(p,os.X_OK),'ELF no corresponde a ejecutable de esta arquitectura')
    return {**digest(p,MAX_EXE),'platform':system,'architecture':arch,'scope':'header_and_hash_only'}

def settings(title,version,width,height,fullscreen=False,sound=True):
    require(isinstance(title,str) and bool(title.strip()) and len(title)<=80 and not any(unicodedata.category(c)=='Cc' for c in title),'Título inválido (1–80 caracteres)')
    require(isinstance(version,str) and re.fullmatch(r'[A-Za-z0-9.+-]{1,32}',version),'Versión inválida')
    require(type(width) is int and 640<=width<=3840 and type(height) is int and 360<=height<=2160,'Resolución inválida')
    require(type(fullscreen) is bool and type(sound) is bool,'Opciones booleanas requeridas')
    return dict(title=title,version=version,width=width,height=height,fullscreen=fullscreen,sound=sound)

def new_dir(raw,engine):
    p=Path(raw).expanduser().absolute()
    parent=_path(p.parent,directory=True)
    require(p.name not in ('','.','..'),'Nombre de carpeta inválido')
    p=parent/p.name
    require(not p.exists() and not _linked(p),'Destino existente: no se sobrescribe')
    require(not p.is_relative_to(engine.root),'Usa una carpeta fuera del árbol de Rust')
    return p

def evidence(parent,engine,kind):
    root=_path(parent,directory=True)
    require(not root.is_relative_to(engine.root),'Evidencias fuera del árbol de Rust')
    dest=root/(kind+'-'+uuid.uuid4().hex)
    dest.mkdir()
    return dest

def write_report(folder,report):
    report={**report,'evidence':str(folder),'release_ready':False,'native_verified':False}
    with (folder/'report.json').open('x',encoding='utf-8') as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    return report

def cargo_path():
    value=shutil.which('cargo')
    require(value is not None,'Cargo no disponible en PATH')
    # Preserve rustup proxy argv[0]; do not resolve a legitimate cargo symlink to rustup.
    p=Path(value).absolute()
    require(p.is_file() and (os.name!='nt' or p.suffix.lower()=='.exe'),'Cargo debe ser un ejecutable directo')
    return str(p)

def run_stage(engine,folder,label,cargo,args):
    log=folder/(label+'.log')
    result={'stage':label,'args':args,'status':'FAILED'}
    with log.open('xb') as f:
        try:
            r=subprocess.run([cargo,*args],cwd=engine.root,stdin=subprocess.DEVNULL,
                stdout=f,stderr=subprocess.STDOUT,shell=False,check=False,timeout=1800)
            result.update(exit_code=r.returncode,status='PASS' if r.returncode==0 else 'FAILED')
        except (OSError,subprocess.TimeoutExpired) as e:
            result.update(reason=type(e).__name__)
    result['log']=log.name
    if 0<log.stat().st_size<=64*1024*1024:
        result['log_digest']=digest(log,64*1024*1024)
    else:result['log_bytes']=log.stat().st_size
    return result

def generate_lock(engine,parent,*,trusted=False):
    authorized(trusted);folder=evidence(parent,engine,'lock')
    report={'schema':1,'kind':'native-lock','status':'BLOCKED','steps':[]}
    try:
        lock=engine.root/'Cargo.lock'
        require(not lock.exists() and not _linked(lock),'Cargo.lock existe: no se regenera')
        _path(engine.root/'Cargo.toml',file=True)
        s=run_stage(engine,folder,'generate-lockfile',cargo_path(),['generate-lockfile'])
        report['steps'].append(s)
        if s['status']=='PASS':
            report['lock']=digest(lock,16*1024*1024)
            report['status']='LOCK_GENERATED_REVIEW_REQUIRED'
        else:report['status']='FAILED'
    except (OSError,ValueError,RuntimeError) as e:report['reason']=str(e)
    return write_report(folder,report)

def build(engine,parent,profile='release',*,trusted=False):
    authorized(trusted);require(profile in ('debug','release'),'Perfil desconocido')
    folder=evidence(parent,engine,'build')
    report={'schema':1,'kind':'native-build','status':'BLOCKED','profile':profile,'steps':[]}
    try:
        target();cargo=cargo_path()
        lock=engine.root/'Cargo.lock';before=digest(lock,16*1024*1024)
        report['lock']=before
        report['manifest']=digest(engine.root/'Cargo.toml',1024*1024)
        out=engine.root/'target'
        if out.exists() or _linked(out):_path(out,directory=True)
        flags=['--locked','--target-dir',str(out)]+(['--release'] if profile=='release' else [])
        for label,args in (
            ('test-core',['test',*flags,'--no-default-features','--lib']),
            ('test-bridge',['test',*flags,'--no-default-features','--example','studio_bridge']),
            ('build-bridge',['build',*flags,'--no-default-features','--example','studio_bridge']),
            ('build-editor',['build',*flags,'--bin','rust-engine-404'])):
            s=run_stage(engine,folder,label,cargo,args);report['steps'].append(s)
            if s['status']!='PASS':
                report['status']='FAILED';return write_report(folder,report)
        require(digest(lock,16*1024*1024)==before,'Cargo.lock cambió durante compilación')
        selected=Engine(engine.root,profile=profile)
        report['editor']=binary_info(selected.editor)
        report['bridge']=binary_info(selected.bridge)
        report['handshake']=selected.connect(trusted=True)
        report['status']='BUILD_CHECKS_PASSED'
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as e:report['reason']=str(e)
    return write_report(folder,report)

# Exact launchers from Rust Studio 1.0 RC1 src/export.rs. Never execute them here.
LAUNCHERS={
    'Windows':b'@echo off\r\ncd /d "%~dp0"\r\ngame-404.exe\r\nexit /b %ERRORLEVEL%\r\n',
    'Linux':b'#!/usr/bin/env bash\nset -euo pipefail\ncd -- "$(dirname -- "$0")"\nexec ./game-404\n',
}
ASSET_LIMITS={'models':16*1024*1024,'textures':8*1024*1024,'audio':16*1024*1024}

def _preflight_bundle(root,system):
    """Check all paths and launcher before invoking the bridge on package inputs."""
    exe='game-404.exe' if system=='Windows' else 'game-404'
    launcher='PLAY.bat' if system=='Windows' else 'PLAY.sh'
    required={'game.json',exe,launcher,'README-PLAYER.txt'}
    directories={'assets','assets/models','assets/textures','assets/audio'}
    files=set()
    seen=set()
    total=0
    def fail(error):raise error
    for current,dirs,names in os.walk(root,followlinks=False,onerror=fail):
        for name in dirs:
            p=Path(current)/name;rel=p.relative_to(root).as_posix()
            require(rel in directories and not _linked(p),'Carpeta inesperada o enlazada: '+rel)
        for name in names:
            p=Path(current)/name;rel=p.relative_to(root).as_posix()
            asset=rel.startswith('assets/') and RESOURCE.fullmatch(rel[7:])
            require(rel in required or asset,'Archivo inesperado: '+rel)
            require(rel.casefold() not in seen,'Colisión de nombres sin distinción de mayúsculas')
            seen.add(rel.casefold())
            p=_path(p,file=True)
            limit=ASSET_LIMITS[rel.split('/')[1]] if asset else MAX_EXE if rel==exe else 16*1024*1024 if rel=='game.json' else 65536
            size=p.stat().st_size
            require(0<size<=limit,'Tamaño de archivo inválido: '+rel)
            total+=size;files.add(rel)
            require(total<=MAX_BUNDLE and len(files)<=MAX_FILES+len(required),'Paquete fuera de límites')
    require(required<=files,'Faltan archivos base del juego')
    _path(root/'assets',directory=True)
    with _path(root/launcher,file=True).open('rb') as f:
        require(f.read(65537)==LAUNCHERS[system],'Lanzador diferente del exportador Rust RC1')
    return files

def _bundle_inventory(engine,directory,*,trusted=False):
    authorized(trusted)
    root=_path(directory,directory=True);system,arch=target()
    exe='game-404.exe' if system=='Windows' else 'game-404'
    launcher='PLAY.bat' if system=='Windows' else 'PLAY.sh'
    preflight=_preflight_bundle(root,system)
    info=engine.validate_game(root/'game.json',trusted=True)['data']
    require(isinstance(info,dict) and info.get('scope')=='schema_and_referenced_assets_only' and info.get('playthrough_verified') is False,'Informe de validación incompatible')
    resources=info.get('resources')
    require(isinstance(resources,list) and len(resources)<=MAX_FILES and all(isinstance(s,str) and RESOURCE.fullmatch(s) and '..' not in s for s in resources),'Inventario de recursos inválido')
    require(len(resources)==len(set(resources)),'Recursos duplicados')
    expected={'game.json',exe,launcher,'README-PLAYER.txt'}|{'assets/'+s for s in resources}
    require(preflight==expected,'Recursos no coinciden con el manifiesto')
    allowed_dirs={'assets'}
    for rel in expected:
        allowed_dirs.update(p.as_posix() for p in Path(rel).parents if p!=Path('.'))
    # No symlink, junction, unexpected files or empty extra directories.
    found=set();files={};total=0
    for current,dirs,names in os.walk(root,followlinks=False):
        for name in dirs:
            p=Path(current)/name;rel=p.relative_to(root).as_posix()
            require(rel in allowed_dirs and not _linked(p),'Carpeta inesperada o enlazada: '+rel)
        for name in names:
            p=Path(current)/name;rel=p.relative_to(root).as_posix()
            require(rel in expected and not _linked(p),'Archivo inesperado o enlazado: '+rel)
            limit=MAX_EXE if rel==exe else (16*1024*1024 if rel=='game.json' else ASSET_LIMITS[rel.split('/')[1]] if rel.startswith('assets/') else 65536)
            files[rel]=digest(p,limit);total+=files[rel]['bytes'];found.add(rel)
            require(total<=MAX_BUNDLE,'Paquete demasiado grande')
    require(found==expected,'Inventario incompleto')
    require((root/'assets').is_dir() and not _linked(root/'assets'),'Directorio assets ausente')
    return {'files':files,'total_bytes':total,'executable':binary_info(root/exe),
            'bridge_validation':info,'platform':system,'architecture':arch}

def pack(engine,project,destination,parent,config,mode,*,trusted=False):
    authorized(trusted);require(mode in ('scene','campaign'),'Modo inválido')
    cfg=settings(**config);source=_existing_json(project);dest=new_dir(destination,engine)
    folder=evidence(parent,engine,'export')
    report={'schema':1,'kind':'native-export','status':'BLOCKED','mode':mode,'destination':str(dest),'settings':cfg}
    try:
        exe=binary_info(engine.editor);binary_info(engine.bridge)
        engine.connect(trusted=True)
        report['source']=digest(source,16*1024*1024)
        report['source_executable']=exe
        settings_file=folder/'settings.json'
        with settings_file.open('x',encoding='utf-8') as f:json.dump(cfg,f,ensure_ascii=False,indent=2)
        assets=_path(engine.root/'assets',directory=True)
        report['pack_result']=engine._invoke('pack',source,assets,engine.editor,settings_file,dest,mode,trusted=True)
        inv=_bundle_inventory(engine,dest,trusted=True)
        require(inv['executable']==exe,'Ejecutable copiado no coincide con el original')
        require(digest(source,16*1024*1024)==report['source'],'Proyecto cambió durante exportación')
        require(inv['bridge_validation'].get('settings')==cfg,'Ajustes del manifiesto distintos de los solicitados')
        for rel,meta in inv['files'].items():
            if rel.startswith('assets/'):
                require(digest(assets/rel[7:],ASSET_LIMITS[rel.split('/')[1]])==meta,'Recurso copiado diferente del original: '+rel)
        report['source_assets_compared']=True
        report['inventory']=inv;report['status']='PACKAGE_CHECKS_PASSED'
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as e:report['reason']=str(e)
    return write_report(folder,report)

def verify(engine,directory,receipt,*,trusted=False):
    authorized(trusted)
    p=_existing_json(receipt)
    with p.open('rb') as f:raw=f.read(4*1024*1024+1)
    require(len(raw)<=4*1024*1024,'Informe demasiado grande')
    r=json.loads(raw)
    require(isinstance(r,dict) and r.get('schema')==1 and r.get('kind')=='native-export' and r.get('status')=='PACKAGE_CHECKS_PASSED','Se requiere recibo de exportación correcto')
    expected=r.get('inventory')
    require(isinstance(expected,dict) and isinstance(expected.get('files'),dict),'Inventario ausente')
    binary_info(engine.bridge)
    current=_bundle_inventory(engine,directory,trusted=True)
    require(current['files']==expected['files'] and current['executable']==expected.get('executable'),'Paquete distinto del recibo')
    return {'status':'PACKAGE_HASHES_MATCH','inventory':current,'release_ready':False,'native_verified':False}
