"""Local production board. References only: never generates, edits games or publishes."""
import copy
import hashlib
import json
import re
import uuid
from pathlib import Path
import studio
import creative
import multimedia

KINDS = ('personaje','escenario','animación','textura','música','efecto','3D','vídeo','portada','nota')
STATES = ('idea','planificado','en revisión','listo para integrar')
MAX_NODES, MAX_LINKS, MAX_FILE = 200, 400, 2_000_000
WIDTH, HEIGHT = 3000, 2000
ID = re.compile(r'[a-f0-9]{32}')

def valid_id(v):
    if not isinstance(v,str) or not ID.fullmatch(v): raise ValueError('Identificador inválido.')
    return v

def folder(project,home=studio.HOME):
    p=creative.area(home,project,'canvas')
    if getattr(p,'is_junction',lambda:False)(): raise ValueError('Tablero enlazado.')
    return p

def safe_path(p):
    if p.is_symlink() or getattr(p,'is_junction',lambda:False)(): raise ValueError('Ruta de tablero enlazada.')
    return p

def empty(project):
    return {'schema':1,'project':project,'revision':0,'nodes':[],'links':[]}

def validate(board,project):
    if not isinstance(board,dict) or set(board)!={'schema','project','revision','nodes','links'} or type(board['schema']) is not int or board['schema']!=1 or board['project']!=project or type(board['revision']) is not int or board['revision']<0: raise ValueError('Tablero incompatible.')
    nodes,links=board['nodes'],board['links']
    if not isinstance(nodes,list) or not isinstance(links,list) or len(nodes)>MAX_NODES or len(links)>MAX_LINKS: raise ValueError('Límite del tablero excedido.')
    ids=set()
    for n in nodes:
        if not isinstance(n,dict) or set(n)!={'id','kind','title','notes','status','x','y','ref'}: raise ValueError('Tarjeta inválida.')
        ident=valid_id(n['id'])
        if ident in ids: raise ValueError('Tarjeta duplicada.')
        ids.add(ident)
        if n['kind'] not in KINDS or n['status'] not in STATES: raise ValueError('Categoría o estado inválido.')
        creative.required(n['title'],'Título',100)
        if not isinstance(n['notes'],str) or len(n['notes'])>4000 or '\x00' in n['notes']: raise ValueError('Notas inválidas.')
        if type(n['x']) is not int or type(n['y']) is not int or not 0<=n['x']<=WIDTH-220 or not 0<=n['y']<=HEIGHT-120: raise ValueError('Posición inválida.')
        r=n['ref']
        if r is not None:
            if not isinstance(r,dict) or set(r)!={'type','id','sha256'} or r['type'] not in ('asset','plan'): raise ValueError('Referencia inválida.')
            valid_id(r['id'])
            if not isinstance(r['sha256'],str) or not re.fullmatch('[a-f0-9]{64}',r['sha256']): raise ValueError('Huella inválida.')
    pairs=set()
    for l in links:
        if not isinstance(l,dict) or set(l)!={'source','target','label'}: raise ValueError('Conexión inválida.')
        a,b=valid_id(l['source']),valid_id(l['target'])
        if a not in ids or b not in ids or a==b or (a,b) in pairs: raise ValueError('Conexión duplicada, circular directa o huérfana.')
        pairs.add((a,b));creative.required(l['label'],'Relación',80)
    return board

def load(project,home=studio.HOME):
    p=safe_path(folder(project,home)/'board.json')
    if not p.exists(): return empty(project)
    if not p.is_file() or p.stat().st_size>MAX_FILE: raise ValueError('Tablero demasiado grande o inválido.')
    return validate(json.loads(p.read_text(encoding='utf-8')),project)

def save(project,board,home=studio.HOME):
    validate(board,project)
    p=folder(project,home); lock=p/'write.lock'
    try: lock.mkdir()
    except FileExistsError: raise ValueError('Tablero ocupado; recarga. Si hubo un cierre abrupto, verifica que no haya otro editor antes de retirar write.lock.') from None
    try:
        current=load(project,home)
        if board['revision']!=current['revision']: raise ValueError('El tablero cambió en otra ventana. Recarga antes de guardar.')
        out=copy.deepcopy(board);out['revision']+=1
        if len(json.dumps(out,ensure_ascii=False,indent=2).encode())>MAX_FILE: raise ValueError('Tablero demasiado grande.')
        studio.write_json(safe_path(p/'board.json'),out)
        return out
    finally: lock.rmdir()

def add(board,kind,title,notes='',x=20,y=20,ref=None):
    n={'id':uuid.uuid4().hex,'kind':kind,'title':title,'notes':notes,'status':'idea','x':x,'y':y,'ref':ref}
    out=copy.deepcopy(board);out['nodes'].append(n);return validate(out,board['project'])

def edit(board,ident,**changes):
    if set(changes)-{'kind','title','notes','status','x','y','ref'}: raise ValueError('Campo no editable.')
    out=copy.deepcopy(board)
    n=next((n for n in out['nodes'] if n['id']==ident),None)
    if n is None: raise ValueError('Tarjeta inexistente.')
    n.update(changes);return validate(out,board['project'])

def remove(board,ident):
    if not any(n['id']==ident for n in board['nodes']): raise ValueError('Tarjeta inexistente.')
    out=copy.deepcopy(board);out['nodes']=[n for n in out['nodes'] if n['id']!=ident];out['links']=[l for l in out['links'] if ident not in (l['source'],l['target'])];return validate(out,board['project'])

def connect(board,source,target,label):
    out=copy.deepcopy(board);out['links'].append({'source':source,'target':target,'label':label});return validate(out,board['project'])

def disconnect(board,source,target):
    out=copy.deepcopy(board);out['links']=[l for l in out['links'] if (l['source'],l['target'])!=(source,target)];return validate(out,board['project'])

def reference(project,kind,ident,home=studio.HOME):
    valid_id(ident)
    if kind=='asset':
        r=next((r for r in creative.inventory(project,home) if r['id']==ident),None)
        if not r or r.get('integrity')!='OK': raise ValueError('Recurso inexistente o alterado.')
        return {'type':kind,'id':ident,'sha256':r['sha256']}
    if kind=='plan':
        p=multimedia.load(project,ident,home)
        return {'type':kind,'id':ident,'sha256':multimedia.digest(p)}
    raise ValueError('Tipo de referencia desconocido.')

def audit(project,board,home=studio.HOME):
    validate(board,project);records={r['id']:r for r in creative.inventory(project,home)} if any(n['ref'] and n['ref']['type']=='asset' for n in board['nodes']) else {};results=[]
    for n in board['nodes']:
        r=n['ref'];status='NO_REFERENCE'
        if r:
            try:
                if r['type']=='asset':
                    rec=records.get(r['id']);status='MISSING' if not rec else 'OK' if rec.get('integrity')=='OK' and rec.get('sha256')==r['sha256'] else 'MISMATCH'
                else: status='OK' if reference(project,'plan',r['id'],home)==r else 'MISMATCH'
            except FileNotFoundError: status='MISSING'
            except (OSError,ValueError,TypeError,KeyError): status='MISMATCH'
        results.append({'id':n['id'],'title':n['title'],'reference_status':status})
    return {'project':project,'revision':board['revision'],'cards':results,'release_approved':False}

def export(project,home=studio.HOME):
    board=load(project,home);report=audit(project,board,home);p=folder(project,home)/('snapshot-'+uuid.uuid4().hex+'.json')
    studio.write_json(p,{'board':board,'audit':report,'sha256':hashlib.sha256(json.dumps(board,sort_keys=True,ensure_ascii=True).encode()).hexdigest()});return p
