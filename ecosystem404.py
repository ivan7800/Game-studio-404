"""Read-only ecosystem inventory and data-only local handoff for 404 projects."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import studio
import swarm_bridge
import omega_evidence as evidence

# Expected integration roles, not proof of installation or operational connectivity.
SERVICES = (
    ("Game-studio-404","studio","Native Godot and web workflows","LOCAL_STUDIO"),
    ("SWARM-404-ENGINE","review","Review request / pending QA task","EXISTING_DATA_BRIDGE"),
    ("Portal-Apps-404","catalogue","Catalogue snapshot for manual review","EXPORT_ONLY"),
    ("RUST-ENGINE-404","engine","Optional Rust adapter","NOT_IMPLEMENTED"),
    ("RELEASE-GUARD-404","release","External release adapter","NOT_IMPLEMENTED"),
    ("WORLD-ENGINE-404","world","External world adapter","NOT_IMPLEMENTED"),
)
MAX_PROJECTS = 1000
MAX_PACKET = 2*1024*1024

def require(ok, message):
    if not ok:
        raise ValueError(message)

def canonical(url):
    return swarm_bridge.canonical(url).casefold()

def local_inventory(name, url, home):
    row = {"project":name,"repository":studio.repo_url(url) if url else None,"local":"NOT_CLONED" if url else "LOCAL_ONLY",
           "commit":None,"dirty":None,"origin_matches":None,"engines":[]}
    try:
        root=studio.project_path(name,home)
        if not root.exists():
            return row
        evidence.directory(root)
        row["local"]="DIRECTORY_ONLY"
        if not root.is_dir():
            row["local"]="INVALID"
            return row
        for filename,engine in (("project.godot","GODOT"),("Cargo.toml","RUST"),
                                ("index.html","WEB"),("package.json","NODE")):
            p=root/filename
            if p.is_file() and not studio.linked(p):
                row["engines"].append(engine)
        if not (root/".git").is_dir() or studio.linked(root/".git"):
            return row
        if not url:
            row["local"]="LOCAL_ONLY"
            return row
        origin=studio.git(["config","--local","--get","remote.origin.url"],root,timeout=10)
        row["origin_matches"]=canonical(origin)==canonical(url)
        if not row["origin_matches"]:
            row["local"]="ORIGIN_MISMATCH"
            return row
        row["commit"]=swarm_bridge.checked_commit(studio.git(["rev-parse","HEAD"],root,timeout=10))
        row["dirty"]=bool(studio.git(["status","--porcelain","--untracked-files=all"],root,timeout=15))
        row["local"]="DIRTY" if row["dirty"] else "CLEAN"
    except (ValueError,OSError,RuntimeError,subprocess.TimeoutExpired):
        row["local"]="REVIEW_REQUIRED"
    return row

def inventory(home=studio.HOME):
    home=Path(home)
    catalog=studio.catalog(home)
    require(len(catalog)<=MAX_PROJECTS,"Catálogo demasiado grande")
    projects=[local_inventory(name,url,home) for name,url in sorted(catalog.items(),key=lambda x:x[0].casefold())]
    services=[]
    for name,role,capability,adapter in SERVICES:
        repo="https://github.com/ivan7800/"+name
        matches=[row["project"] for row in projects if row["repository"] and canonical(row["repository"])==canonical(repo)]
        services.append({"repository":repo,"role":role,"capability":capability,"adapter":adapter,
                         "registered_projects":matches,"remote_status":"NOT_CHECKED"})
    return {"schema":1,"format":"404-ecosystem-inventory-v1",
            "created_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
            "projects":projects,"services":services,
            "note":"Local inspection only. File markers are not engine verification. No remote or release certification."}

def export_snapshot(path,home=studio.HOME):
    data=inventory(home)
    raw=evidence.canonical(data)
    require(len(raw)<=MAX_PACKET,"Inventario demasiado grande")
    dest=Path(path).absolute()
    evidence.directory(dest.parent)
    require(dest.suffix.lower()==".json" and not dest.exists() and not dest.is_symlink(),
            "Selecciona un JSON nuevo")
    with dest.open("xb") as stream:
        stream.write(raw)
    return {"status":"EXPORTED_FOR_REVIEW","path":str(dest),"projects":len(data["projects"]),
            "sha256":hashlib.sha256(raw).hexdigest(),
            "note":"No modifica el catálogo Portal ni publica ningún proyecto."}

def request_review(project,goal,path,home=studio.HOME):
    # Reuse the existing SWARM exchange protocol, including clean Git identity.
    packet=swarm_bridge.make_request(project,goal,home)
    dest=Path(path).absolute()
    evidence.directory(dest.parent)
    require(dest.suffix.lower()==".json","Selecciona un JSON nuevo")
    swarm_bridge.save_request(dest,packet)
    return {"status":"REVIEW_REQUEST_EXPORTED","repository":packet["repository"],
            "commit":packet["commit"],"path":str(dest),
            "note":"Importación y ejecución en SWARM requieren revisión manual."}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("inventory")
    s=sub.add_parser("snapshot");s.add_argument("output")
    q=sub.add_parser("review");q.add_argument("project");q.add_argument("goal");q.add_argument("output")
    a=p.parse_args(argv)
    try:
        if a.action=="inventory": result=inventory()
        elif a.action=="snapshot": result=export_snapshot(a.output)
        else: result=request_review(a.project,a.goal,a.output)
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired,RecursionError) as exc:
        print(json.dumps({"status":"ERROR","error":str(exc)},ensure_ascii=True))
        return 2
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return 0

if __name__=="__main__":
    sys.exit(main())
