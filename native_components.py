"""Optional Rust component manager: pinned local source ZIP, immutable registrations.
Never downloads, executes, replaces or deletes an engine installation.
"""
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import uuid
import zipfile
import studio
from native_engine import Engine, _path, _linked
from native_quality import source_identity, inspect, _read_json
from native_build import require

# This is the exact locally supplied Studio RC1 source archive, not a signature.
PINNED_ZIP='0fc1fedbf3f6d074978b5ce3802bd20a0d4524688062fcf4c2e38198660df8b9'
PINNED_VERSION='1.0.0-rc.1'
MAX_ZIP=64*1024*1024
MAX_EXPANDED=128*1024*1024
MAX_FILE=32*1024*1024
MAX_ENTRIES=512
MAX_RECORDS=128
IDENT=re.compile(r'[a-f0-9]{32}\Z')
HASH=re.compile(r'[a-f0-9]{64}\Z')
SAFE_PART=re.compile(r'[A-Za-z0-9_.-]{1,120}\Z')
RESERVED={'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}

def _read_zip(path):
    with _path(path,file=True).open('rb') as f:raw=f.read(MAX_ZIP+1)
    require(0<len(raw)<=MAX_ZIP,'ZIP fuera del límite')
    require(hashlib.sha256(raw).hexdigest()==PINNED_ZIP,'ZIP distinto de la candidata RC1 fijada')
    return raw

def _entries(z):
    infos=z.infolist()
    require(0<len(infos)<=MAX_ENTRIES,'Cantidad de entradas ZIP fuera del límite')
    seen=set();total=0;files=[]
    for i in infos:
        n=i.orig_filename;parts=n.split('/')
        require(not i.is_dir() and len(parts)>=2 and parts[0]=='RUST-ENGINE-404','Estructura ZIP inesperada')
        require(all(SAFE_PART.fullmatch(p) and p not in ('.','..') and not p.endswith('.') and p.split('.')[0].upper() not in RESERVED for p in parts),'Ruta ZIP no segura')
        key='/'.join(parts[1:]).casefold()
        require(key not in seen and not any(key.startswith(k+'/') or k.startswith(key+'/') for k in seen),'Ruta ZIP duplicada o conflictiva')
        seen.add(key)
        mode=(i.external_attr>>16)&0xffff
        require(stat.S_IFMT(mode) in (0,stat.S_IFREG) and not i.flag_bits&1 and not i.external_attr&0x400,'Entrada ZIP no regular o cifrada')
        require(0<=i.file_size<=MAX_FILE and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),'Entrada ZIP fuera de límites')
        total+=i.file_size;require(total<=MAX_EXPANDED,'ZIP expandido demasiado grande')
        rel=PurePosixPath(*parts[1:])
        require(rel.parts[0] not in ('target','workspace','.git','.venv'),'ZIP no es una distribución de fuentes limpia')
        require(rel.suffix.lower() not in ('.exe','.dll','.so','.dylib','.msi','.scr','.com','.lnk'),'Binario no permitido en ZIP de fuentes')
        files.append((i,rel))
    require({'cargo.toml','integration/capabilities.json','src/lib.rs'}<=seen,'Faltan archivos de motor')
    return files

def stage_zip(path,parent):
    raw=_read_zip(path);parent=_path(parent,directory=True)
    # Unique directory, no overwrite or replacement of existing installations.
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=_entries(z)
        dest=parent/('rust-engine-404-'+PINNED_VERSION+'-'+uuid.uuid4().hex)
        dest.mkdir()
        # If interrupted, the new directory remains for explicit review; never delete user files.
        for i,rel in entries:
            target=dest.joinpath(*rel.parts);target.parent.mkdir(parents=True,exist_ok=True)
            data=z.read(i);require(len(data)==i.file_size,'Entrada ZIP incompleta')
            with target.open('xb') as f:f.write(data)
            if os.name!='nt' and rel.suffix=='.sh':target.chmod(0o755)
    engine=Engine(dest)
    require(engine.manifest['engine_version']==PINNED_VERSION,'Versión interna inesperada')
    return engine

def _registry(home):
    home=Path(home).expanduser().absolute()
    for p in (home,*home.parents):
        require(not _linked(p),'Ruta de configuración enlazada')
    home.mkdir(parents=True,exist_ok=True)
    root=_path(home,directory=True)/'native-components'
    root.mkdir(exist_ok=True)
    return _path(root,directory=True)

def _record(path):
    r=_read_json(path,64*1024)
    require(isinstance(r,dict) and set(r)=={'schema','id','root','version','source_sha256','lock_sha256','created','archive_sha256'},'Registro incompatible')
    require(type(r['schema']) is int and r['schema']==1 and r['id']==path.stem and IDENT.fullmatch(r['id']),'Identidad de registro inválida')
    require(isinstance(r['root'],str) and Path(r['root']).is_absolute() and len(r['root'])<=4096,'Ruta registrada inválida')
    require(isinstance(r['version'],str) and 1<=len(r['version'])<=128 and isinstance(r['created'],str),'Versión o fecha inválida')
    for k in ('source_sha256','lock_sha256','archive_sha256'):
        v=r[k];require((v is None and k!='source_sha256') or (isinstance(v,str) and HASH.fullmatch(v)),'Huella registrada inválida')
    return r

def list_profiles(home=studio.HOME):
    root=_registry(home);paths=sorted(root.glob('*.json'))
    require(len(paths)<=MAX_RECORDS,'Demasiados registros')
    result=[]
    for p in paths:
        try:result.append({**_record(p),'status':'REGISTERED_NOT_REVALIDATED'})
        except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:
            result.append({'id':p.stem,'status':'INVALID_RECORD','reason':str(e)})
    return result

def register(engine,home=studio.HOME,*,archive_sha256=None):
    if archive_sha256 is not None:require(archive_sha256==PINNED_ZIP,'Huella de archivo no reconocida')
    identity=source_identity(engine.root)
    version=engine.manifest['engine_version']
    require(isinstance(version,str) and 1<=len(version)<=128,'Versión inválida')
    root=_registry(home)
    require(len(list(root.glob('*.json')))<MAX_RECORDS,'Límite de registros')
    # Preserve old profiles; same directory can have a new reviewed snapshot after edits.
    ident=uuid.uuid4().hex
    rec={'schema':1,'id':ident,'root':str(engine.root),'version':version,
         'source_sha256':identity['source_sha256'],'lock_sha256':identity['lock_sha256'],
         'created':dt.datetime.now(dt.timezone.utc).isoformat(),'archive_sha256':archive_sha256}
    # Atomic publication of an immutable record via exclusive destination hard link.
    # Avoid replacing records; tmp remains unselected if publication is interrupted.
    tmp=root/('.'+ident+'.tmp')
    try:
        with tmp.open('x',encoding='utf-8') as f:
            json.dump(rec,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
        # Windows/POSIX local filesystems support exclusive hard link; fail closed otherwise.
        os.link(tmp,root/(ident+'.json'))
    finally:
        tmp.unlink(missing_ok=True)
    return {**rec,'status':'REGISTERED_SOURCE_CANDIDATE','native_verified':False}

def install_local(path,parent,home=studio.HOME,*,approved=False):
    require(approved is True,'Autoriza extracción local de fuentes')
    # Check registry limit before creating a new installation.
    require(len(list_profiles(home))<MAX_RECORDS,'Límite de registros')
    engine=stage_zip(path,parent)
    return register(engine,home,archive_sha256=PINNED_ZIP)

def select_profile(ident,home=studio.HOME):
    require(isinstance(ident,str) and IDENT.fullmatch(ident),'ID de registro inválido')
    r=_record(_registry(home)/(ident+'.json'))
    engine=Engine(r['root']);current=source_identity(engine.root)
    require(engine.manifest['engine_version']==r['version'] and current['source_sha256']==r['source_sha256'] and current['lock_sha256']==r['lock_sha256'],
            'La instalación cambió desde el registro; revisa y registra una nueva instantánea')
    return engine

def requirements(engine=None):
    import sys
    import shutil
    # platform.system() may execute cmd /c ver on Windows Python 3.11.
    # This static diagnostic must not spawn even operating-system probes.
    system={'win32':'Windows','linux':'Linux','darwin':'Darwin'}.get(sys.platform,sys.platform)
    return {'web_engine':'unchanged','rust_optional':True,'platform':system,
            'cargo_present':bool(shutil.which('cargo')),'rustc_present':bool(shutil.which('rustc')),
            'codex_present':bool(shutil.which('codex')),'selected':engine.diagnostics() if engine else None,
            'note':'Presencia, no instalación ni verificación de compiladores, dependencias o GPU.',
            'native_verified':False,'release_ready':False}
