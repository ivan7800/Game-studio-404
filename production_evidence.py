"""Read candidate-bound declarations from existing EVIDENCE-404 bundles.

Integrity is not proof of execution or identity of the tester. No release authorization.
"""
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
import omega_evidence as evidence
import omega_qa

REVIEW_FILE="production-review.json"
MAX_REVIEW=256*1024
SOURCES={"human","automated","simulated"}
ENVIRONMENTS={"physical","virtual","emulated","unknown"}

def require(ok,message):
    if not ok:raise ValueError(message)

def text(value,label,limit=500):
    require(isinstance(value,str) and 0<len(value.strip())<=limit and len(value)<=limit
            and not any(ord(c)<32 for c in value),label+" inválido")
    return value.strip()

def timestamp(value):
    value=text(value,"Fecha",40)
    date=dt.datetime.fromisoformat(value)
    require(date.tzinfo is not None and date.utcoffset() is not None,"Fecha sin zona horaria")
    return date.isoformat()

def refs(values,names,mandatory=False):
    require(isinstance(values,list) and len(values)<=8 and all(isinstance(v,str) for v in values)
            and len(set(values))==len(values),"Referencias de evidencia inválidas")
    require(not mandatory or bool(values),"Falta evidencia del resultado declarado")
    require(all(v in names and v!=REVIEW_FILE for v in values),"Evidencia no incluida en el manifiesto")
    return [dict(names[v]) for v in values]

def load(bundle,manifest_sha,project,commit,build,version,protocol_ids):
    require(omega_qa.hex_digest(manifest_sha,64),"Hash independiente del manifiesto obligatorio")
    evidence.identity(project,commit,build,"manual")
    checked=evidence.verify(bundle,manifest_sha)
    m=checked["manifest"]
    require(checked["status"]=="REFERENCE_MATCH" and m["kind"] in {"manual","acceptance"},
            "Se requiere un paquete de revisión manual o aceptación")
    require((m["project"],m["commit"],m["build_sha256"])==(project,commit,build),
            "Paquete de otro candidato")
    names={x["path"]:x for x in m["files"]}
    require(REVIEW_FILE in names,"Falta production-review.json")
    root=evidence.directory(bundle)
    raw=evidence.file_bytes(root,REVIEW_FILE,MAX_REVIEW)
    require(hashlib.sha256(raw).hexdigest()==names[REVIEW_FILE]["sha256"],"Revisión modificada")
    data=json.loads(raw)
    require(isinstance(data,dict) and set(data)=={"schema","project","commit","build_sha256","version","records","issues"}
            and type(data["schema"]) is int and data["schema"]==1,"Esquema de revisión inválido")
    require((data["project"],data["commit"],data["build_sha256"],data["version"])==(project,commit,build,version),
            "Declaraciones de otro candidato o versión")
    records=data["records"]
    require(isinstance(records,list) and len(records)<=len(protocol_ids),"Lista de protocolos inválida")
    by_id={}
    for row in records:
        require(isinstance(row,dict) and set(row)=={"id","status","source","environment","reviewer","date","scope","os","device","tool","command","duration_ms","reason","artifacts"},"Registro de protocolo inválido")
        key=row["id"]
        require(isinstance(key,str) and key in protocol_ids and key not in by_id,"Protocolo desconocido o duplicado")
        status=row["status"]
        require(isinstance(status,str) and status in omega_qa.STATES,"Estado inválido")
        require(isinstance(row["source"],str) and row["source"] in SOURCES,"Origen inválido")
        require(isinstance(row["environment"],str) and row["environment"] in ENVIRONMENTS,"Entorno inválido")
        require(not (row["source"]=="simulated" and row["environment"]=="physical"),"Una simulación no acredita dispositivo físico")
        duration=row["duration_ms"]
        require(type(duration) is int and 0<=duration<=7*24*3600*1000,"Duración inválida")
        command=row["command"]
        require(isinstance(command,str) and len(command)<=1000 and not any(ord(c)<32 for c in command),"Comando inválido")
        require(row["source"]!="automated" or bool(command.strip()),"Falta comando de prueba automatizada")
        artifacts=refs(row["artifacts"],names,status in {"VERIFICADO","FALLIDO"})
        by_id[key]={"declared_status":status,"source":row["source"],"environment":row["environment"],
                    "reviewer":text(row["reviewer"],"Revisor",120),"date":timestamp(row["date"]),
                    "scope":text(row["scope"],"Alcance",1000),"os":text(row["os"],"Sistema",120),
                    "device":text(row["device"],"Dispositivo",120),"tool":text(row["tool"],"Herramienta",120),
                    "command":command,"duration_ms":duration,"reason":text(row["reason"],"Justificación",1000),
                    "artifacts":artifacts,"assessment":"DECLARATION_ONLY"}
    issues=data["issues"]
    require(isinstance(issues,list) and len(issues)<=100,"Inventario de incidencias inválido")
    normalized=[]
    seen=set()
    for issue in issues:
        require(isinstance(issue,dict) and set(issue)=={"id","severity","state","summary","artifacts"},"Incidencia inválida")
        ident=issue["id"]
        require(isinstance(ident,str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}",ident) and ident not in seen,"ID de incidencia inválido o duplicado")
        severity=issue["severity"];state=issue["state"]
        require(isinstance(severity,str) and severity in {"critical","high","medium","low"} and isinstance(state,str) and state in {"open","resolved"},"Clasificación inválida")
        seen.add(ident)
        normalized.append({"id":ident,"severity":severity,"state":state,
                           "summary":text(issue["summary"],"Descripción",1000),
                           "artifacts":refs(issue["artifacts"],names,state=="resolved"),
                           "assessment":"DECLARATION_ONLY"})
    # Detect a changed bundle before returning. Existing store requires no concurrent writers.
    require(evidence.verify(root,manifest_sha)["status"]=="REFERENCE_MATCH","Paquete modificado")
    return {"manifest_sha256":manifest_sha,"bundle":m["bundle"],"integrity":"REFERENCE_MATCH",
            "records":by_id,"issues":normalized,"assessment":"DECLARATION_ONLY"}
