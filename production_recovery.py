"""RECOVERY-404: local, bounded source snapshots and non-destructive restoration.

Trusted directories, no concurrent writers. No encryption, network, automatic scheduling,
Git history, ignored files, user saves, permission restoration or release authorization.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import time
import unicodedata
import ecosystem404
import omega_evidence as evidence
import omega_qa
import studio

MAX_FILES=3000
MAX_FILE=128*1024*1024
MAX_TOTAL=512*1024*1024
MAX_MANIFEST=2*1024*1024
MANIFEST="source-snapshot.json"
FORMAT="404-source-snapshot-v1"
RESERVED=evidence.RESERVED | {"CONIN$","CONOUT$","COM¹","COM²","COM³","LPT¹","LPT²","LPT³"}

def require(ok,message):
    if not ok:raise ValueError(message)

def portable(name):
    require(isinstance(name,str) and 0<len(name)<=240 and "\\" not in name
            and not any(ord(c)<32 or c in '<>:"|?*' for c in name),"Ruta no portable")
    parts=name.split("/")
    require(all(p not in ("",".","..") and p.casefold()!=".git" and p[-1] not in (" ",".")
                and p.split(".")[0].rstrip(" ").upper() not in RESERVED
                and unicodedata.normalize("NFC",p)==p for p in parts),"Ruta no portable")
    return name

def paths_ok(names):
    require(isinstance(names,list) and 0<len(names)<=MAX_FILES,"Inventario fuera de límite o vacío")
    files=set();prefixes={}
    for name in names:
        portable(name)
        parts=name.split("/")
        for i in range(1,len(parts)+1):
            original="/".join(parts[:i]);key=original.casefold()
            require(key not in prefixes or prefixes[key]==original,"Colisión de rutas entre plataformas")
            prefixes[key]=original
        key=name.casefold()
        require(key not in files,"Archivo duplicado")
        files.add(key)
    require(not any("/".join(name.split("/")[:i]).casefold() in files
                    for name in names for i in range(1,len(name.split("/")))),"Colisión archivo/directorio")

def regular(root,name):
    p=root
    for part in PurePosixPath(portable(name)).parts:
        p=p/part
        require(not studio.linked(p),"Enlace o punto de reanálisis no permitido")
    require(p.is_file() and p.resolve().is_relative_to(root),"Archivo ausente o no regular")
    return p

def stream_file(src,limit,dest=None):
    """Hash bytes as copied; exclusively create output files."""
    require(limit>=0,"Presupuesto de lectura excedido")
    h=hashlib.sha256();size=0
    def read_write(output):
        nonlocal size
        with src.open("rb") as stream:
            for chunk in iter(lambda:stream.read(1024*1024),b""):
                size+=len(chunk)
                require(size<=limit,"Tamaño de copia fuera de límite")
                h.update(chunk)
                if output is not None:output.write(chunk)
    if dest is None:read_write(None)
    else:
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open("xb") as output:read_write(output)
    return {"bytes":size,"sha256":h.hexdigest()}

def inventory(root,rows):
    names=[x["path"] for x in rows]
    paths_ok(names)
    total=0
    for row in rows:
        require(isinstance(row,dict) and set(row)=={"path","bytes","sha256"}
                and type(row["bytes"]) is int and 0<=row["bytes"]<=MAX_FILE
                and omega_qa.hex_digest(row["sha256"],64),"Entrada de manifiesto inválida")
        p=regular(root,row["path"])
        got=stream_file(p,min(MAX_FILE,MAX_TOTAL-total))
        total+=got["bytes"]
        require(got=={"bytes":row["bytes"],"sha256":row["sha256"]},"Contenido no coincide: "+row["path"])
    # Exact tree, including rejection of extra empty directories, links and special files.
    expected=set(names)
    expected_dirs={str(PurePosixPath(n).parent) for n in names}
    expected_dirs.discard(".")
    for folder in list(expected_dirs):
        expected_dirs.update(str(p) for p in PurePosixPath(folder).parents if str(p)!=".")
    files=set();dirs=set()
    for current,subdirs,filenames in os.walk(root,followlinks=False):
        for name in subdirs:
            p=Path(current)/name
            require(not studio.linked(p) and p.is_dir(),"Directorio enlazado o inválido")
            rel=p.relative_to(root).as_posix()
            require(rel in expected_dirs,"Directorio extra en copia")
            dirs.add(rel)
        for name in filenames:
            p=Path(current)/name
            require(not studio.linked(p) and p.is_file(),"Entrada no regular")
            rel=p.relative_to(root).as_posix()
            require(rel in expected,"Archivo extra en copia")
            files.add(rel)
    require(files==expected and dirs==expected_dirs,"Inventario de copia incompleto")
    return total

def destination(output,home,other=None):
    output=Path(output).absolute()
    parent=evidence.directory(output.parent)
    portable(output.name)
    dest=parent/output.name
    managed=(Path(home).resolve()/"projects").resolve()
    require(not dest.is_relative_to(managed) and not managed.is_relative_to(dest),
            "Selecciona un destino fuera de los repositorios administrados")
    require(not dest.exists() and not dest.is_symlink(),"El destino ya existe; no se sobrescribe")
    if other is not None:
        other=Path(other).resolve()
        require(not dest.is_relative_to(other) and not other.is_relative_to(dest),"Origen y destino deben estar separados")
    return dest

def local_source(project,home):
    studio.valid_name(project)
    catalog=studio.catalog(home)
    require(project in catalog,"Proyecto no registrado")
    row=ecosystem404.local_inventory(project,catalog[project],home)
    require(row["local"]=="CLEAN" and row["dirty"] is False and row["origin_matches"] is True
            and omega_qa.hex_digest(row["commit"],40),"Se requiere checkout limpio y origen coincidente")
    return evidence.directory(studio.project_path(project,home)),row["commit"]

def capture(project,output,*,home=studio.HOME,trusted=False,private_copy=False):
    require(trusted is True and private_copy is True,"Confirma checkout de confianza y copia privada no cifrada")
    home=Path(home)
    start=time.monotonic()
    root,commit=local_source(project,home)
    names=studio.git_file_names(root)
    paths_ok(names)
    dest=destination(output,home,root)
    # Validate all names and source file types before creating any copy.
    sources=[(n,regular(root,n)) for n in names]
    dest.mkdir(mode=0o700)
    data=dest/"files";data.mkdir(mode=0o700)
    rows=[];total=0
    # Incomplete directories are intentionally preserved on failure, never used as valid snapshots.
    for name,src in sources:
        item=stream_file(src,min(MAX_FILE,MAX_TOTAL-total),data/name)
        total+=item["bytes"]
        rows.append({"path":name,**item})
    require(local_source(project,home)==(root,commit) and studio.git_file_names(root)==names,
            "Checkout modificado durante la copia")
    # Compare original bytes again, not just Git status or file names.
    for row in rows:
        require(stream_file(regular(root,row["path"]),MAX_FILE)=={"bytes":row["bytes"],"sha256":row["sha256"]},
                "Fuente modificada durante la copia")
    require(inventory(data,rows)==total,"Copia incoherente")
    manifest={"schema":1,"format":FORMAT,"project":project,"commit":commit,
              "created_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"files":rows}
    raw=evidence.canonical(manifest)
    require(len(raw)<=MAX_MANIFEST,"Manifiesto demasiado grande")
    with (dest/MANIFEST).open("xb") as stream:stream.write(raw)
    ref=hashlib.sha256(raw).hexdigest()
    result=verify(dest,ref)
    return {**result,"status":"SNAPSHOT_CREATED","path":str(dest),"duration_ms":round((time.monotonic()-start)*1000)}

def read_manifest(bundle,manifest_sha):
    require(omega_qa.hex_digest(manifest_sha,64),"Referencia externa SHA-256 obligatoria")
    root=evidence.directory(bundle)
    require({x.name for x in root.iterdir()}=={MANIFEST,"files"},"Inventario de paquete inválido")
    raw=evidence.file_bytes(root,MANIFEST,MAX_MANIFEST)
    require(hashlib.sha256(raw).hexdigest()==manifest_sha,"Manifiesto no coincide con referencia")
    m=json.loads(raw)
    require(isinstance(m,dict) and set(m)=={"schema","format","project","commit","created_utc","files"}
            and type(m["schema"]) is int and m["schema"]==1 and m["format"]==FORMAT
            and omega_qa.hex_digest(m["commit"],40) and isinstance(m["created_utc"],str),"Manifiesto inválido")
    studio.valid_name(m["project"])
    require(isinstance(m["files"],list) and 0<len(m["files"])<=MAX_FILES
            and all(isinstance(row,dict) and "path" in row for row in m["files"]),"Inventario inválido")
    data=evidence.directory(root/"files")
    total=inventory(data,m["files"])
    return root,data,m,total

def receipt(status,m,manifest_sha,total,start):
    return {"schema":1,"format":FORMAT,"status":status,"project":m["project"],"commit":m["commit"],
            "manifest_sha256":manifest_sha,"file_count":len(m["files"]),"bytes":total,
            "duration_ms":round((time.monotonic()-start)*1000),
            "scope":"TRACKED_WORKTREE_BYTES_ONLY","network":"NOT_USED",
            "publish_authorized":False,"gold_certified":False,
            "limitations":["No historial Git, archivos ignorados, guardados personales ni metadatos de permisos.",
                           "Copia sin cifrar; puede contener información privada. No subir ni compartir automáticamente.",
                           "Integridad local no autentica origen, no prueba recuperación de un juego ejecutable."]}

def verify(bundle,manifest_sha):
    start=time.monotonic()
    _,_,m,total=read_manifest(bundle,manifest_sha)
    return receipt("SNAPSHOT_INTEGRITY_MATCH",m,manifest_sha,total,start)

def restore(bundle,manifest_sha,output,*,home=studio.HOME,private_copy=False):
    require(private_copy is True,"Confirma copia privada no cifrada")
    start=time.monotonic()
    root,data,m,total=read_manifest(bundle,manifest_sha)
    dest=destination(output,home,root)
    dest.mkdir(mode=0o700)
    for row in m["files"]:
        got=stream_file(regular(data,row["path"]),row["bytes"],dest/row["path"])
        require(got=={"bytes":row["bytes"],"sha256":row["sha256"]},"Copia modificada durante restauración")
    require(inventory(dest,m["files"])==total,"Restauración incoherente")
    require(read_manifest(root,manifest_sha)[2]==m,"Paquete cambiado durante restauración")
    return {**receipt("RESTORED_BYTES_MATCH",m,manifest_sha,total,start),"path":str(dest)}

def verify_restored(bundle,manifest_sha,restored,*,home=studio.HOME):
    start=time.monotonic()
    root,_,m,total=read_manifest(bundle,manifest_sha)
    dest=evidence.directory(restored)
    managed=(Path(home).resolve()/"projects").resolve()
    require(not dest.is_relative_to(root) and not root.is_relative_to(dest)
            and not dest.is_relative_to(managed) and not managed.is_relative_to(dest),"Se requiere restauración separada")
    require(inventory(dest,m["files"])==total,"Restauración incoherente")
    return receipt("RESTORED_BYTES_MATCH",m,manifest_sha,total,start)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    b=sub.add_parser("capture");b.add_argument("project");b.add_argument("output")
    b.add_argument("--trust-checkout",action="store_true");b.add_argument("--confirm-private-copy",action="store_true")
    for action in ("verify","restore","verify-restored"):
        q=sub.add_parser(action);q.add_argument("bundle");q.add_argument("manifest_sha256")
        if action in ("restore","verify-restored"):q.add_argument("output")
        if action=="restore":q.add_argument("--confirm-private-copy",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.action=="capture":result=capture(a.project,a.output,trusted=a.trust_checkout,private_copy=a.confirm_private_copy)
        elif a.action=="verify":result=verify(a.bundle,a.manifest_sha256)
        elif a.action=="restore":result=restore(a.bundle,a.manifest_sha256,a.output,private_copy=a.confirm_private_copy)
        else:result=verify_restored(a.bundle,a.manifest_sha256,a.output)
        print(json.dumps(result,indent=2,ensure_ascii=True));return 0
    except (ValueError,OSError,RuntimeError,TypeError,KeyError,RecursionError) as exc:
        print(json.dumps({"status":"INVALID","error":str(exc),"publish_authorized":False},ensure_ascii=True));return 2

if __name__=="__main__":
    sys.exit(main())
