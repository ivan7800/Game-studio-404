"""Experience 404: guided local Godot creation, no engine execution or remote writes."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata
import godot_framework
import godot_build
import omega_evidence

ROOT=Path(__file__).resolve().parent
PROFILES={"2d":"Plantilla 2D","3d":"Plantilla 3D básica","horror":"HORROR LAB 3D"}
GENRES={"terror":"Terror / survival horror","rpg":"RPG / aventura","accion":"Acción / plataformas","conduccion":"Conducción","otro":"Otro / experimental"}
DURATIONS={"short":"30–60 minutos","medium":"2–4 horas","long":"5–8 horas","extended":"10–20 horas"}
PLATFORMS={"windows":"Windows","linux":"Linux","web":"Web","steamdeck":"Steam Deck (objetivo Linux)"}
RESERVED={"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}

def plan(parent,name,profile,genre,duration,platforms):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,63}",name) or name.endswith(" ") or name.upper() in RESERVED:
        raise ValueError("Nombre de carpeta inválido: usa letras ASCII, números, espacios, guion o guion bajo.")
    if profile not in PROFILES or genre not in GENRES or duration not in DURATIONS:
        raise ValueError("Plantilla, género o alcance no válido.")
    if not isinstance(platforms,(tuple,list)) or not platforms or any(not isinstance(p,str) or p not in PLATFORMS for p in platforms) or len(set(platforms))!=len(platforms):
        raise ValueError("Selecciona al menos una plataforma válida, sin duplicados.")
    root=omega_evidence.directory(parent)
    dest=root/name
    if dest.exists() or dest.is_symlink():
        raise ValueError("La carpeta de destino ya existe; no se sobrescribe.")
    steps=[
        "Abre project.godot en Godot 4.6 estable y ejecuta la escena.",
        "Prueba el movimiento y el objetivo inicial con teclado y ratón.",
        "Ejecuta Probar HORROR LAB." if profile=="horror" else "Ejecuta Probar framework Godot.",
        "Define un vertical slice: objetivo, interacción, riesgo y final. Implementa el contenido faltante.",
        "Revisa derechos de recursos y prueba físicamente las plataformas objetivo.",
        "Comprueba plantillas, exporta a una carpeta nueva y verifica la compilación.",
        "Registra el repositorio si procede y prepara evidencia y aceptación antes de publicar."
    ]
    return {"schema":1,"status":"PLANNED","name":name,"project":str(dest),"profile":profile,
            "genre":genre,"duration":duration,"platforms":list(platforms),"next_steps":steps,
            "note":"Género, duración y plataformas son objetivos de diseño, no contenido implementado ni compatibilidad comprobada."}

def create_project(parent,name,profile,genre,duration,platforms):
    p=plan(parent,name,profile,genre,duration,platforms)
    dest=Path(p["project"])
    result=godot_framework.create_lab(dest,name) if profile=="horror" else godot_framework.create(dest,name,profile)
    # The directory was exclusively created by the existing framework. Never delete
    # a project after this point: preserve files if writing the guide or presets fails.
    try:
        config=godot_build.configure(dest)
        with (dest/"experience-plan.json").open("x",encoding="utf-8") as f:
            json.dump(p,f,ensure_ascii=False,indent=2)
        guide="\n".join(["# "+name,"","Proyecto de partida GAME-STUDIO-404 / Experience 3.1",
            "", "Plantilla: "+PROFILES[profile],"Género objetivo: "+GENRES[genre],
            "Alcance objetivo: "+DURATIONS[duration],
            "Plataformas objetivo: "+", ".join(PLATFORMS[x] for x in platforms),
            "",p["note"],"", "## Siguiente paso", ""]+
            [f"{i}. {step}" for i,step in enumerate(p["next_steps"],1)]+
            ["","Los presets generan Windows, Linux y web; Steam Deck requiere pruebas físicas. No se ha ejecutado Godot ni registrado un repositorio remoto.",""])
        with (dest/"START-HERE.md").open("x",encoding="utf-8",newline="\n") as f:
            f.write(guide)
    except (OSError,ValueError) as exc:
        raise RuntimeError(f"Proyecto creado en {dest}, pero preparación incompleta: {exc}. Se conservan los archivos; revisa la carpeta.") from exc
    return {"status":"CREATED","project":str(dest),"profile":profile,"framework":result["framework_version"],
            "presets":config["targets"],"guide":str(dest/"START-HERE.md"),"plan":p,
            "verification":"PENDING","next_action":"Godot Command Center → Abrir editor Godot; después probar y exportar.",
            "note":"Starter local preparado. No es un juego completo, no se ha ejecutado ni publicado."}

def load_courses():
    path=ROOT/"docs"/"academy.json"
    if path.stat().st_size>131072:
        raise ValueError("Academy demasiado grande.")
    data=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data,list) or len(data)!=8:
        raise ValueError("Academy incompleta.")
    ids=set()
    for c in data:
        if not isinstance(c,dict) or set(c)!={"id","category","title","summary","steps","command","manual","result"}:
            raise ValueError("Curso inválido.")
        if not all(isinstance(c[k],str) for k in ("id","category","title","summary","command","manual","result")) or c["category"] not in ("Inicio","Producción","Calidad"):
            raise ValueError("Datos de curso inválidos.")
        if not re.fullmatch(r"[a-z0-9-]+",c["id"]) or c["id"] in ids or not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.md",c["manual"]):
            raise ValueError("Identificador o manual inválido.")
        if not isinstance(c["steps"],list) or not c["steps"] or not all(isinstance(x,str) and x for x in c["steps"]):
            raise ValueError("Pasos de curso inválidos.")
        ids.add(c["id"])
    return data

def normalize(s):
    return "".join(ch for ch in unicodedata.normalize("NFD",s.casefold()) if not unicodedata.combining(ch))

def search_courses(courses,query="",category="Todos"):
    terms=normalize(query).split()
    return [c for c in courses if (category=="Todos" or c["category"]==category)
            and all(t in normalize(" ".join([c["title"],c["category"],c["summary"],*c["steps"],c["result"],c["command"]])) for t in terms)]

def course_text(course):
    return "\n\n".join([course["title"],course["summary"],
        *[f"{i}. {s}" for i,s in enumerate(course["steps"],1)],
        *(["Comando opcional (desde la carpeta del estudio):\n"+course["command"]] if course["command"] else []),
        "Resultado esperado: "+course["result"],"Manual: "+course["manual"]])

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    for action in ("plan","create"):
        p=sub.add_parser(action)
        p.add_argument("parent");p.add_argument("name")
        p.add_argument("--profile",choices=PROFILES,default="horror")
        p.add_argument("--genre",choices=GENRES,default="terror")
        p.add_argument("--duration",choices=DURATIONS,default="short")
        p.add_argument("--platform",choices=PLATFORMS,action="append")
    p=sub.add_parser("academy");p.add_argument("--query",default="")
    a=parser.parse_args(argv)
    try:
        if a.action=="academy":result=search_courses(load_courses(),a.query)
        else:
            fn=plan if a.action=="plan" else create_project
            result=fn(a.parent,a.name,a.profile,a.genre,a.duration,a.platform or ["windows"])
        print(json.dumps(result,ensure_ascii=True,indent=2));return 0
    except (OSError,ValueError,RuntimeError) as exc:
        print(json.dumps({"status":"ERROR","error":str(exc)},ensure_ascii=True));return 2

if __name__=="__main__":
    sys.exit(main())
