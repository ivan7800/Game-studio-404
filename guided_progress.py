"""Local navigation cursor only; never a completion or release record."""
import json
from pathlib import Path
import studio

def _path(project, home):
    studio.valid_name(project)
    if project not in studio.catalog(home):
        raise ValueError("Proyecto no registrado.")
    folder=Path(home)/"guided-creator"
    path=folder/(project+".json")
    for p in (folder,path):
        if p.is_symlink() or getattr(p,"is_junction",lambda:False)():
            raise ValueError("Ruta de progreso enlazada.")
    return path

def load(project, home=studio.HOME):
    path=_path(project,home)
    if not path.exists():
        return 0
    with path.open("rb") as f:
        raw=f.read(4097)
    if len(raw)>4096:
        raise ValueError("Progreso demasiado grande.")
    data=json.loads(raw)
    if not isinstance(data,dict) or data.get("project")!=project or data.get("schema")!=1 or type(data.get("cursor")) is not int or not 0<=data["cursor"]<=8:
        raise ValueError("Progreso inválido; no se ha sobrescrito.")
    return data["cursor"]

def save(project,cursor,home=studio.HOME):
    if type(cursor) is not int or not 0<=cursor<=8:
        raise ValueError("Fase inválida.")
    path=_path(project,home)
    load(project,home)
    studio.write_json(path,{"schema":1,"project":project,"cursor":cursor})
