"""Project-local, explicit handoff notes. Never an acceptance or release record."""
import hashlib
import json
from pathlib import Path
import studio

MAX_TEXT = 16000
MAX_FILE = 256 * 1024
PHASES = ('Idea','Diseño','Tecnología','Arte','Narrativa y mundo','Prototipo','Producción','Pruebas','Publicación')

def _path(project, phase, home):
    studio.valid_name(project)
    if project not in studio.catalog(home):
        raise ValueError('Proyecto no registrado.')
    if type(phase) is not int or not 0 <= phase < len(PHASES):
        raise ValueError('Fase inválida.')
    p = Path(home)/'guided-creator'/project/f'phase-{phase+1}.json'
    if any(studio.linked(q) for q in (p,*p.parents)):
        raise ValueError('Ruta de entregas enlazada.')
    return p

def _digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

def load(project, phase, home=studio.HOME):
    p = _path(project,phase,home)
    if not p.exists():
        return None
    with p.open('rb') as f:
        raw = f.read(MAX_FILE+1)
    if len(raw)>MAX_FILE:
        raise ValueError('Entrega demasiado grande.')
    r = json.loads(raw)
    if (not isinstance(r,dict) or set(r)!={'schema','project','phase','text','sha256','previous_sha256'}
            or r['schema']!=1 or r['project']!=project or type(r['phase']) is not int or r['phase']!=phase
            or not isinstance(r['text'],str) or not 0<len(r['text'])<=MAX_TEXT or '\0' in r['text']
            or _digest(r['text'])!=r['sha256']
            or (r['previous_sha256'] is not None and (not isinstance(r['previous_sha256'],str)
                or len(r['previous_sha256'])!=64 or any(c not in '0123456789abcdef' for c in r['previous_sha256'])))):
        raise ValueError('Entrega inválida; no se ha sobrescrito.')
    return r

def save(project, phase, text, home=studio.HOME):
    if not isinstance(text,str) or not text.strip() or len(text)>MAX_TEXT or '\0' in text:
        raise ValueError('Introduce una entrega de 1–16000 caracteres.')
    p = _path(project,phase,home)
    load(project,phase,home)
    previous = load(project,phase-1,home) if phase else None
    r = {'schema':1,'project':project,'phase':phase,'text':text,
         'sha256':_digest(text),'previous_sha256':previous['sha256'] if previous else None}
    studio.write_json(p,r)
    return r

def status(project, phase, home=studio.HOME):
    r = load(project,phase,home)
    if r is None:
        return 'SIN ENTREGA'
    if phase:
        prev = load(project,phase-1,home)
        if prev is None:
            return 'FALTA ENTREGA ANTERIOR'
        if r['previous_sha256']!=prev['sha256'] or status(project,phase-1,home)!='REGISTRADA':
            return 'REVISAR CONTEXTO ANTERIOR'
    return 'REGISTRADA'
