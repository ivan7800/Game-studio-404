"""BUILD-404: explicit Godot 4.6 export, no deployment or release certification."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import godot_adapter as godot
import omega_evidence as evidence

TARGETS = {
    "windows": ("Windows Desktop", "Game.exe", "windows_release_x86_64.exe"),
    "linux": ("Linux", "Game.x86_64", "linux_release.x86_64"),
    "web": ("Web", "index.html", "web_nothreads_release.zip"),
}
REQUIRED = {
    "windows": {"Game.exe", "Game.pck"},
    "linux": {"Game.x86_64", "Game.pck"},
    "web": {"index.html", "index.js", "index.wasm", "index.pck"},
}
MAX_FILES = 4000
MAX_BYTES = 2 * 1024**3

def require(ok, message):
    if not ok:
        raise ValueError(message)

def project_root(project):
    root = evidence.directory(project)
    require((root/"project.godot").is_file() and not evidence.linked(root/"project.godot"),
            "Falta project.godot regular")
    return root

def presets():
    blocks = []
    for i, (target, (platform, filename, _)) in enumerate(TARGETS.items()):
        lines = [f"[preset.{i}]", f'name="404 {target}"', f'platform="{platform}"',
                 "runnable=true", "dedicated_server=false", 'custom_features=""',
                 'export_filter="all_resources"', 'include_filter=""',
                 'exclude_filter=""', 'export_path=""', "script_export_mode=2",
                 "", f"[preset.{i}.options]", 'custom_template/debug=""',
                 'custom_template/release=""']
        if target == "web":
            lines += ["variant/extensions_support=false", "variant/thread_support=false",
                      "vram_texture_compression/for_desktop=true",
                      "vram_texture_compression/for_mobile=false",
                      "progressive_web_app/enabled=false"]
        else:
            lines += ['binary_format/architecture="x86_64"', "binary_format/embed_pck=false"]
            if target == "windows":
                lines += ["application/modify_resources=false", "codesign/enable=false",
                          "application/export_angle=0", "application/export_d3d12=0"]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)+"\n"

def configure(project):
    root = project_root(project)
    path = root/"export_presets.cfg"
    require(not path.exists() and not path.is_symlink(), "Ya existen presets; no se sobrescriben")
    with path.open("x", encoding="utf-8", newline="\n") as out:
        out.write(presets())
    return {"status":"CONFIGURED","path":str(path),"targets":list(TARGETS)}

def version(executable, root):
    d = godot.detect(executable)
    require(d["status"]=="DETECTED","Godot no detectado")
    exe = d["executable"]
    run = godot.run_command(exe,["--version"],root,15)
    require(run["exit_code"]==0 and not run["truncated"],"No se pudo consultar Godot")
    match = re.search(r"(?m)^(4\.6(?:\.\d+)?\.stable)(?:\.|$)",run["log"])
    require(match is not None, "Perfil inicial compatible con Godot 4.6 estable")
    return exe,match.group(1),run["log"].strip()

def template_dir(engine):
    if sys.platform=="win32":
        require(bool(os.getenv("APPDATA")),"APPDATA no disponible")
        root=Path(os.environ["APPDATA"])/"Godot"
    elif sys.platform=="linux":
        root=Path(os.getenv("XDG_DATA_HOME") or Path.home()/".local/share")/"godot"
    elif sys.platform=="darwin":
        root=Path.home()/"Library/Application Support/Godot"
    else:
        raise ValueError("Sistema no soportado")
    return root/"export_templates"/engine

def template_status(project, executable=None, *, trusted=False):
    require(trusted is True, "Autoriza la ejecución de Godot")
    root=project_root(project)
    _,engine,full=version(executable,root)
    path=template_dir(engine)
    items={}
    for target,(_,_,filename) in TARGETS.items():
        p=path/filename
        items[target]={"file":str(p),"present":p.is_file() and p.stat().st_size>0}
    return {"status":"DETECTED","engine":full,"templates":items,
            "note":"Presencia en ruta estándar; no autentica plantillas ni detecta configuración portátil."}

def inventory(root, *, source=False):
    records=[]
    total=0
    for folder,dirs,files in os.walk(root,followlinks=False):
        base=Path(folder)
        if source:
            dirs[:]=sorted(d for d in dirs if d not in {".git",".godot"})
            files=[n for n in files if n not in {".git",".DS_Store"}]
        for name in dirs:
            require(not evidence.linked(base/name),"Directorio enlazado")
        for name in sorted(files):
            p=base/name
            require(not evidence.linked(p) and p.is_file(),"Archivo no regular")
            require(len(records)<MAX_FILES,"Demasiados archivos")
            digest=hashlib.sha256()
            size=0
            with p.open("rb") as stream:
                for chunk in iter(lambda:stream.read(1024*1024),b""):
                    size+=len(chunk)
                    total+=len(chunk)
                    require(total<=MAX_BYTES,"Límite de 2 GiB excedido")
                    digest.update(chunk)
            records.append({"path":p.relative_to(root).as_posix(),"bytes":size,"sha256":digest.hexdigest()})
    return sorted(records,key=lambda item:item["path"])

def source_digest(root):
    return hashlib.sha256(evidence.canonical(inventory(root,source=True))).hexdigest()

def validate_output(root,target,records):
    names={x["path"] for x in records if x["bytes"]>0}
    require(REQUIRED[target]<=names,"Faltan artefactos: "+", ".join(sorted(REQUIRED[target]-names)))
    magic={"windows":b"MZ","linux":b"\x7fELF","web":b"\x00asm"}[target]
    filename={"windows":"Game.exe","linux":"Game.x86_64","web":"index.wasm"}[target]
    with (root/filename).open("rb") as stream:
        require(stream.read(len(magic))==magic,"Cabecera del artefacto incorrecta")

def export(project,destination,target,executable=None,*,trusted=False):
    require(trusted is True,"Autoriza explícitamente el motor y el proyecto")
    require(target in TARGETS,"Destino desconocido")
    root=project_root(project)
    path=Path(destination).absolute()
    parent=evidence.directory(path.parent)
    path=parent/path.name
    require(not path.exists() and not path.is_symlink(),"Destino existente")
    require(not path.is_relative_to(root) and not root.is_relative_to(path),"Destino fuera del proyecto requerido")
    preset=root/"export_presets.cfg"
    require(preset.is_file() and not evidence.linked(preset),"Configura presets primero")
    exe,engine,full=version(executable,root)
    template=template_dir(engine)/TARGETS[target][2]
    require(template.is_file() and template.stat().st_size>0,"Falta plantilla de exportación: "+str(template))
    # Import first: Godot may generate .uid and import metadata on a new project.
    imported=godot.run_command(exe,["--headless","--path",str(root),"--editor","--import"],root,180)
    report={"schema":1,"status":"FAIL","target":target,"engine":full,
            "timestamp":dt.datetime.now(dt.timezone.utc).isoformat(),"import":imported,
            "release_certified":False}
    if imported["exit_code"]!=0 or imported["truncated"] or godot.ERROR.search(imported["log"]):
        return report
    before=source_digest(root)
    path.mkdir()
    report["source_sha256"]=before
    report["output"]=str(path)
    try:
        run=godot.run_command(exe,["--headless","--path",str(root),"--export-release",
                                    "404 "+target,str(path/TARGETS[target][1])],root,240)
        report["export"]=run
        if run["exit_code"]==0 and not run["truncated"] and not godot.ERROR.search(run["log"]):
            if source_digest(root)!=before:
                raise ValueError("Código fuente cambiado durante exportación")
            records=inventory(path)
            validate_output(path,target,records)
            if target=="linux" and os.name!="nt":
                launcher=path/"Game.x86_64"
                launcher.chmod(launcher.stat().st_mode | stat.S_IXUSR)
            report["files"]=records
            report["status"]="EXPORTED"
    except (ValueError,OSError) as exc:
        report["error"]=str(exc)
    # Failed directories are retained for diagnosis, never reported as a successful build.
    (path/"build-report.json").write_text(json.dumps(report,indent=2,ensure_ascii=True),encoding="utf-8")
    return report

def verify(destination):
    root=evidence.directory(destination)
    raw=evidence.file_bytes(root,"build-report.json",16*1024*1024)
    report=json.loads(raw)
    require(isinstance(report,dict) and report.get("status")=="EXPORTED" and report.get("target") in TARGETS,
            "No existe exportación válida")
    actual=[x for x in inventory(root) if x["path"]!="build-report.json"]
    require(report.get("files")==actual,"Artefactos modificados, ausentes o adicionales")
    validate_output(root,report["target"],actual)
    return {"status":"SELF_CONSISTENT","target":report["target"],"files":len(actual),
            "report_sha256":hashlib.sha256(raw).hexdigest(),
            "note":"Integridad local; no acredita ejecución, firma ni publicación."}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    c=sub.add_parser("configure");c.add_argument("project")
    t=sub.add_parser("templates");t.add_argument("project");t.add_argument("--exe");t.add_argument("--trust-game",action="store_true")
    x=sub.add_parser("export");x.add_argument("project");x.add_argument("destination");x.add_argument("target",choices=TARGETS)
    x.add_argument("--exe");x.add_argument("--trust-game",action="store_true")
    v=sub.add_parser("verify");v.add_argument("destination")
    a=p.parse_args(argv)
    try:
        if a.action=="configure": result=configure(a.project)
        elif a.action=="templates": result=template_status(a.project,a.exe,trusted=a.trust_game)
        elif a.action=="export": result=export(a.project,a.destination,a.target,a.exe,trusted=a.trust_game)
        else: result=verify(a.destination)
    except (ValueError,OSError,RuntimeError,TypeError,RecursionError) as exc:
        print(json.dumps({"status":"ERROR","error":str(exc)},ensure_ascii=True))
        return 2
    print(json.dumps(result,indent=2,ensure_ascii=True))
    return 0 if result["status"] in {"CONFIGURED","DETECTED","EXPORTED","SELF_CONSISTENT"} else 1

if __name__=="__main__":
    sys.exit(main())
