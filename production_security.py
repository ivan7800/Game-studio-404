"""Read-only resource provenance and static security review for trusted clean checkouts.

Reuses Quality Gate. No npm execution, network, legal opinion or release permission.
The tracked source asset inventory does not include embedded or generated assets.
"""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import build_identity
import omega_evidence as evidence
import omega_qa
import quality_gate
import studio

LEDGER="ASSET-RIGHTS-404.json"
EXTENSIONS=studio.MEDIA | {".ttf",".otf",".woff",".woff2",".flac",".m4a",".aac",".bmp",".avif",".tga",".dds",".ktx",".ktx2",".blend",".aseprite",".ase",".psd",".hdr",".exr",".stl",".dae",".3ds",".ogg",".opus"}
MAX_ASSETS=1500
MAX_ASSET_BYTES=128*1024*1024
MAX_TOTAL=512*1024*1024
MAX_LEDGER=2*1024*1024

def require(ok,message):
    if not ok:raise ValueError(message)

def relative(value):
    require(isinstance(value,str) and 0<len(value)<=240 and "\\" not in value and ":" not in value
            and all(x not in ("",".","..") for x in value.split("/"))
            and not any(ord(c)<32 for c in value),"Ruta relativa inválida")
    return value

def clean_text(value,label,limit=250):
    require(isinstance(value,str) and 0<len(value.strip())<=limit and len(value)<=limit
            and not any(ord(c)<32 for c in value),label+" inválido")
    return value.strip()

def safe(root,name,tracked):
    relative(name)
    require(name in tracked,"Archivo no versionado")
    p=root
    for part in PurePosixPath(name).parts:
        p=p/part
        require(not studio.linked(p),"Enlace no permitido")
    require(p.is_file() and p.resolve().is_relative_to(root),"Archivo no regular")
    return p

def digest(path,limit):
    h=hashlib.sha256();size=0
    with path.open("rb") as stream:
        while True:
            chunk=stream.read(1024*1024)
            if not chunk:break
            size+=len(chunk)
            require(size<=limit,"Límite de inventario excedido")
            h.update(chunk)
    return size,h.hexdigest()

def ledger(root,tracked,project):
    if LEDGER not in tracked:return {}
    p=safe(root,LEDGER,tracked)
    with p.open("rb") as stream:raw=stream.read(MAX_LEDGER+1)
    require(0<len(raw)<=MAX_LEDGER,"Registro de derechos demasiado grande")
    data=json.loads(raw)
    require(isinstance(data,dict) and set(data)=={"schema","project","assets"} and type(data["schema"]) is int
            and data["schema"]==1 and data["project"]==project,"Registro de derechos incompatible")
    require(isinstance(data["assets"],list) and len(data["assets"])<=MAX_ASSETS,"Inventario de derechos inválido")
    rows={}
    for row in data["assets"]:
        require(isinstance(row,dict) and set(row)=={"path","sha256","source","author","license","redistribution","commercial","attribution","proof"},"Entrada de derechos inválida")
        name=relative(row["path"])
        require(name not in rows and omega_qa.hex_digest(row["sha256"],64),"Recurso duplicado o hash inválido")
        for field in ("source","author","license","attribution"):clean_text(row[field],field,500)
        for field in ("redistribution","commercial"):
            require(isinstance(row[field],str) and row[field] in {"allowed","denied","unknown"},"Permiso declarado inválido")
        proof=row["proof"]
        require(isinstance(proof,list) and len(proof)<=4,"Referencias de derechos inválidas")
        seen=set()
        for item in proof:
            require(isinstance(item,dict) and set(item)=={"path","sha256"} and omega_qa.hex_digest(item["sha256"],64),"Documento de derechos inválido")
            ref=relative(item["path"])
            require(ref not in seen and ref!=LEDGER and ref!=name and Path(ref).suffix.lower() in {".txt",".md",".pdf",".json"},"Referencia de derechos no permitida")
            seen.add(ref)
        rows[name]=row
    return rows

def audit(project,expected_commit,*,home=studio.HOME):
    studio.valid_name(project)
    require(omega_qa.hex_digest(expected_commit,40),"Commit esperado inválido")
    root=evidence.directory(studio.project_path(project,Path(home)))
    def check():
        require(studio.git(["rev-parse","HEAD"],root)==expected_commit and
                not studio.git(["status","--porcelain","--untracked-files=all"],root),"Checkout modificado o sucio")
    check()
    tracked=set(studio.git_file_names(root))
    require(len(tracked)<=quality_gate.MAX_FILES,"Inventario Git demasiado grande")
    # Existing static scan detects likely secrets without returning their values.
    findings,coverage=quality_gate.static_scan(root)
    _,extra,npm=quality_gate.npm_metadata(root)
    findings+=extra
    security_status="BLOCKED" if any(f["level"]=="block" for f in findings) else (
        "REVIEW_REQUIRED" if coverage.get("coverage")!="bounded" or any(f["level"]=="review" for f in findings)
        else "STATIC_SCOPE_CLEAR")
    entries=ledger(root,tracked,project)
    candidates=sorted(n for n in tracked if Path(n).suffix.lower() in EXTENSIONS)
    require(len(candidates)<=MAX_ASSETS,"Demasiados recursos; se requiere revisión segmentada")
    results=[];total=0;proof_cache={}
    for name in candidates:
        size,sha=digest(safe(root,name,tracked),min(MAX_ASSET_BYTES,MAX_TOTAL-total))
        total+=size
        row=entries.get(name)
        item={"path":name,"bytes":size,"sha256":sha,"status":"UNKNOWN_RIGHTS","reasons":[]}
        if size==0:item["reasons"].append("EMPTY_ASSET")
        if row is None:item["reasons"].append("NO_DECLARATION")
        else:
            # Do not export arbitrary origin strings or proof contents in the summary.
            item["declaration"]={"redistribution":row["redistribution"],"commercial":row["commercial"],
                                 "proof_count":len(row["proof"])}
            if row["sha256"]!=sha:item["reasons"].append("ASSET_HASH_CHANGED")
            if row["redistribution"]!="allowed":item["reasons"].append("REDISTRIBUTION_NOT_CLEARED")
            if row["commercial"]!="allowed":item["reasons"].append("COMMERCIAL_NOT_CLEARED")
            if not row["proof"]:item["reasons"].append("NO_RIGHTS_DOCUMENT")
            for ref in row["proof"]:
                try:
                    if ref["path"] not in proof_cache:
                        require(len(proof_cache)<MAX_ASSETS*2,"Demasiados documentos")
                        n,h=digest(safe(root,ref["path"],tracked),min(omega_qa.MAX_BYTES,MAX_TOTAL-total))
                        total+=n
                        require(n>0,"Documento vacío")
                        proof_cache[ref["path"]]=h
                    if proof_cache[ref["path"]]!=ref["sha256"]:item["reasons"].append("RIGHTS_DOCUMENT_HASH_CHANGED")
                except (ValueError,OSError):
                    item["reasons"].append("RIGHTS_DOCUMENT_UNAVAILABLE")
            if not item["reasons"]:item["status"]="DECLARATION_DOCUMENTED"
            elif row["redistribution"]=="denied" or row["commercial"]=="denied":item["status"]="DENIED_DECLARED"
            else:item["status"]="REVIEW_REQUIRED"
        results.append(item)
    stale=sorted(set(entries)-set(candidates))
    unresolved=sum(x["status"]!="DECLARATION_DOCUMENTED" for x in results)
    check()
    return {"schema":1,"project":project,"commit":expected_commit,
            "security":{"status":security_status,"coverage":coverage,"findings":findings,"npm_metadata":npm,
                        "dependency_vulnerability_audit":"NOT_RUN"},
            "licenses":{"status":"REVIEW_REQUIRED" if unresolved or stale else "DOCUMENTED_SCOPE_ONLY",
                        "ledger_present":LEDGER in tracked,"asset_count":len(results),"unresolved":unresolved,
                        "stale_entries":stale,"assets":results,"inventory_bytes_read":total,
                        "commercial_distribution":"NOT_AUTHORIZED"},
            "status":"BLOCKED" if security_status!="STATIC_SCOPE_CLEAR" or unresolved or stale else "PENDING_EVALUATION",
            "publish_authorized":False,"gold_certified":False,
            "limitations":["Escaneo estático acotado y heurístico; no analiza historial, binarios ni todas las vulnerabilidades.",
                           "No ejecuta npm audit ni consulta servicios de red.",
                           "Inventario de extensiones de recursos versionados: no cubre contenidos incrustados, archivos ignorados o builds generados.",
                           "Las declaraciones y hashes de documentos no prueban derechos, cumplimiento de licencia ni permiso comercial.",
                           "El perfil exige declaraciones favorables de redistribución y uso comercial; no concede licencia ni revisa términos."]}
