"""Visual map contract, topology checks and non-destructive revisions."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import uuid
import agents, creative, designer, studio

TILES = {'.':'Suelo', '#':'Muro', '~':'Agua', 'D':'Puerta'}
WALKABLE = {'.','D'}
KINDS = ('spawn','exit','enemy','boss','checkpoint','item')
FIELDS = ('id','title','width','height','tiles','entities','gdd')


def template(width=24,height=16):
    designer.number(width,5,80,'Ancho'); designer.number(height,5,80,'Alto')
    return {'id':'mapa','title':'Mapa nuevo','width':width,'height':height,
            'tiles':['#'*width]+['#'+'.'*(width-2)+'#' for _ in range(height-2)]+['#'*width],
            'entities':[{'id':'inicio','kind':'spawn','x':1,'y':1,'ref':'','patrol':[]},
                        {'id':'salida','kind':'exit','x':width-2,'y':height-2,'ref':'','patrol':[]}], 'gdd':None}


def coord(x,y,w,h):
    designer.number(x,0,w-1,'X'); designer.number(y,0,h-1,'Y'); return x,y


def flood(tiles,start,doors=True):
    allowed=WALKABLE if doors else {'.'}
    w,h=len(tiles[0]),len(tiles); x,y=start
    if tiles[y][x] not in allowed: return set()
    seen={start}; q=deque([start])
    while q:
        x,y=q.popleft()
        for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            a,b=p
            if 0<=a<w and 0<=b<h and p not in seen and tiles[b][a] in allowed:
                seen.add(p); q.append(p)
    return seen


def validate(data,project=None,home=studio.HOME):
    designer.canonical(data); designer.keys(data,FIELDS,'Mapa')
    designer.ident(data['id'],'Mapa'); designer.text(data['title'],'Título',120)
    w,h=data['width'],data['height']; designer.number(w,5,80,'Ancho'); designer.number(h,5,80,'Alto')
    tiles=data['tiles']
    if not isinstance(tiles,list) or len(tiles)!=h or any(not isinstance(r,str) or len(r)!=w or set(r)-TILES.keys() for r in tiles): raise ValueError('Cuadrícula inválida.')
    entities=data['entities']; binding=data['gdd']
    if not isinstance(entities,list) or len(entities)>300: raise ValueError('Máximo 300 entidades.')
    level=None; errors=[]; warnings=[]; ids=set(); positions=set(); groups={k:[] for k in KINDS}
    if binding is not None:
        designer.keys(binding,('revision','level','sha256'),'Vínculo GDD')
        if project is None: raise ValueError('Se requiere proyecto para validar GDD.')
        r=designer.load(project,binding['revision'],home)
        if r['sha256']!=binding['sha256']: raise ValueError('Huella GDD no coincide.')
        level=next((x for x in r['design']['levels'] if x['id']==binding['level']),None)
        if level is None: raise ValueError('Nivel GDD inexistente.')
    for e in entities:
        designer.keys(e,('id','kind','x','y','ref','patrol'),'Entidad'); i=designer.ident(e['id'],'Entidad'); k=e['kind']
        if not isinstance(k,str) or k not in KINDS: raise ValueError('Tipo de entidad inválido.')
        p=coord(e['x'],e['y'],w,h)
        if i in ids or p in positions: raise ValueError('ID o posición duplicados.')
        ids.add(i); positions.add(p); groups[k].append(e)
        if tiles[p[1]][p[0]] not in WALKABLE: errors.append(i+': colocado en tile no transitable.')
        ref=e['ref']
        if not isinstance(ref,str) or (ref and not designer.ID.fullmatch(ref)): raise ValueError('Referencia inválida.')
        if k in ('enemy','boss') and not ref: errors.append(i+': falta referencia de tipo.')
        if k not in ('enemy','boss','exit','item') and ref: raise ValueError('Referencia no admitida para '+k)
        patrol=e['patrol']
        if not isinstance(patrol,list) or len(patrol)>32 or (k!='enemy' and patrol): raise ValueError('Patrulla inválida (solo enemigos, hasta 32 puntos).')
        for point in patrol:
            if not isinstance(point,list) or len(point)!=2: raise ValueError('Punto de patrulla inválido.')
            a,b=coord(*point,w,h)
            if tiles[b][a] not in WALKABLE: errors.append(i+': punto de patrulla bloqueado.')
    if len(groups['spawn'])!=1: errors.append('Se requiere exactamente un inicio.')
    if not groups['exit']: errors.append('Se requiere al menos una salida.')
    reachable=set()
    if len(groups['spawn'])==1:
        start=groups['spawn'][0]; p=(start['x'],start['y']); reachable=flood(tiles,p); closed=flood(tiles,p,False)
        for e in entities:
            if (e['x'],e['y']) not in reachable: errors.append(e['id']+': inaccesible desde inicio.')
        if groups['exit'] and not any((e['x'],e['y']) in closed for e in groups['exit']): warnings.append('Todas las salidas dependen de abrir puertas; no se simulan llaves ni condiciones.')
    # Component cache prevents repeated full-grid searches for each enemy.
    components={}
    for e in groups['enemy']:
        if not e['patrol']: continue
        p=(e['x'],e['y'])
        if p not in components:
            component=flood(tiles,p)
            for cell in component: components[cell]=component
        component=components.get(p,set())
        if any(tuple(point) not in component for point in e['patrol']): errors.append(e['id']+': ruta de patrulla desconectada.')
    if level is not None:
        for k,expected in [('enemy',set(level['enemies'])),('boss',{level['boss']} if level['boss'] else set()),('exit',set(level['exits']) or {''})]:
            actual={e['ref'] for e in groups[k]}
            if actual!=expected: errors.append(k+': referencias distintas del nivel GDD (esperadas: '+', '.join(sorted(expected))+').')
        if len(groups['boss'])!=int(bool(level['boss'])): errors.append('Cantidad de jefes incompatible con GDD.')
        if level['checkpoint'] and not groups['checkpoint']: errors.append('Falta checkpoint previsto en GDD.')
        if not level['checkpoint'] and groups['checkpoint']: warnings.append('Checkpoint no previsto en GDD.')
    else: warnings.append('Mapa sin vínculo a GDD: referencias de entidades y salidas no contrastadas.')
    return {'status':'BLOCKED' if errors else 'REVIEW_REQUIRED' if warnings else 'TOPOLOGY_OK','errors':errors,'warnings':warnings,'reachable_tiles':len(reachable),'walkable_tiles':sum(c in WALKABLE for row in tiles for c in row),'counts':{k:len(v) for k,v in groups.items()},'note':'Topología ortogonal; no simula combate, llaves, tamaño de hitbox, física ni IA.'}


def bind(project,data,revision,level,home=studio.HOME):
    r=designer.load(project,revision,home)
    if level not in {x['id'] for x in r['design']['levels']}: raise ValueError('Nivel inexistente.')
    d=json.loads(designer.canonical(data)); d['gdd']={'revision':revision,'level':level,'sha256':r['sha256']}; validate(d,project,home); return d


def area(project,home): return creative.area(home,project,'maps')


def save(project,data,parent=None,home=studio.HOME):
    data=json.loads(designer.canonical(data)); check=validate(data,project,home)
    if parent is not None: load(project,parent,home)
    rev=uuid.uuid4().hex; p=area(project,home)/rev; p.mkdir()
    r={'schema':1,'id':rev,'project':project,'parent':parent,'created':agents.now(),'sha256':hashlib.sha256(designer.canonical(data)).hexdigest(),'map':data}
    studio.write_json(p/'map.json',r); return {**r,'validation':check}


def load(project,rev,home=studio.HOME):
    if not isinstance(rev,str) or not designer.REV.fullmatch(rev): raise ValueError('Revisión inválida.')
    p=area(project,home)/rev; f=p/'map.json'
    if studio.linked(p) or studio.linked(f) or not f.is_file() or f.stat().st_size>designer.MAX_BYTES*4: raise ValueError('Revisión no disponible o insegura.')
    r=json.loads(f.read_text(encoding='utf-8'))
    if not isinstance(r,dict) or r.get('schema')!=1 or r.get('project')!=project or r.get('id')!=rev or hashlib.sha256(designer.canonical(r['map'])).hexdigest()!=r.get('sha256'): raise ValueError('Identidad o huella de mapa alterada.')
    return {**r,'validation':validate(r['map'],project,home)}


def listing(project,home=studio.HOME):
    return sorted([load(project,p.name,home) for p in area(project,home).iterdir() if designer.REV.fullmatch(p.name)],key=lambda r:(r['created'],r['id']),reverse=True)


def export(project,rev,home=studio.HOME):
    r=load(project,rev,home)
    if r['validation']['errors']: raise ValueError('Corrige los errores topológicos antes de exportar.')
    p=area(project,home)/rev/'level-export.json'
    if studio.linked(p): raise ValueError('Exportación enlazada.')
    with p.open('x',encoding='utf-8') as f: json.dump({'schema':'game-studio-404/map/v1','revision':rev,'sha256':r['sha256'],'map':r['map'],'validation':r['validation']},f,ensure_ascii=False,indent=2)
    return p


def main(argv=None):
    p=argparse.ArgumentParser(description='Visual World Builder 404'); s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('template'); a.add_argument('--width',type=int,default=24); a.add_argument('--height',type=int,default=16)
    for action in ('save','validate','list','show','export'):
        a=s.add_parser(action); a.add_argument('project')
        if action in ('save','validate'): a.add_argument('file')
        if action=='save': a.add_argument('--parent')
        if action in ('show','export'): a.add_argument('revision')
    a=p.parse_args(argv)
    try:
        if a.action=='template': result=template(a.width,a.height)
        elif a.action in ('save','validate'):
            f=Path(a.file)
            if f.stat().st_size>designer.MAX_BYTES: raise ValueError('Archivo demasiado grande.')
            data=json.loads(f.read_text(encoding='utf-8-sig')); result=save(a.project,data,a.parent) if a.action=='save' else validate(data,a.project)
        elif a.action=='list': result=listing(a.project)
        elif a.action=='show': result=load(a.project,a.revision)
        else: result=str(export(a.project,a.revision))
        print(json.dumps(result,ensure_ascii=False,indent=2)); return 1 if isinstance(result,dict) and result.get('status')=='BLOCKED' else 0
    except (ValueError,OSError,RuntimeError,KeyError) as e:
        print('ERROR: '+str(e),file=__import__('sys').stderr); return 1

if __name__=='__main__': raise SystemExit(main())
