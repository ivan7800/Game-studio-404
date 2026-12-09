"""Non-destructive World Builder v1 -> Rust Explorer project v1.
Only standalone maps; no implicit downgrade of campaign semantics.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import designer
import world_builder as world
from native_engine import _existing_json, _new_json, _json_file

MAX_SIDE=48
MAX_OBJECTS=512
CELL=2.0
SCHEMA='game-studio-404/map/v1'

def read_map(path):
    data=_json_file(_existing_json(path))
    if not isinstance(data,dict):
        raise ValueError('Se requiere un objeto JSON')
    if 'schema' not in data:
        return data
    designer.keys(data,('schema','revision','sha256','map','validation'),'Exportación')
    if data['schema']!=SCHEMA or not isinstance(data['revision'],str) or not designer.REV.fullmatch(data['revision']):
        raise ValueError('Exportación World Builder incompatible')
    if hashlib.sha256(designer.canonical(data['map'])).hexdigest()!=data['sha256']:
        raise ValueError('Huella del mapa no coincide')
    # Never trust the supplied validation report.
    return data['map']

def convert(data, *, allow_adaptation=False, wall_height=3.0):
    if type(wall_height) not in (int,float) or not math.isfinite(wall_height) or not 2.5<=wall_height<=6.0:
        raise ValueError('Altura de muros entre 2.5 y 6 unidades')
    if not isinstance(data,dict):
        raise ValueError('Mapa inválido')
    if data.get('gdd') is not None:
        raise ValueError('Mapa vinculado a GDD: crea una revisión desvinculada explícitamente; no se migran campañas')
    check=world.validate(data)
    if check['errors']:
        raise ValueError('Topología bloqueada: '+'; '.join(check['errors']))
    w,h=data['width'],data['height']
    if max(w,h)>MAX_SIDE:
        raise ValueError('Máximo 48 x 48 para el conversor nativo inicial')
    if len(data['title'].encode('utf-8'))>128:
        raise ValueError('Título excede 128 bytes UTF-8 del motor')
    tiles=data['tiles']
    if any(c!='#' for c in tiles[0]+tiles[-1]) or any(r[0]!='#' or r[-1]!='#' for r in tiles):
        raise ValueError('El perímetro del mapa debe estar cerrado con muros')
    ents=data['entities']
    if any(e['kind'] in ('boss','checkpoint') or (e['kind']=='exit' and e['ref']) for e in ents):
        raise ValueError('Jefes, checkpoints y destinos entre niveles no se pueden convertir aún')
    warnings=list(check['warnings'])
    adaptations=[]
    if any('D' in row for row in tiles):
        adaptations.append('Puertas D se convierten en pasos abiertos, sin mecanismo ni llave')
    if any('~' in row for row in tiles):
        adaptations.append('Agua se convierte en bloque sólido azul no transitable')
    if any(e['kind']=='enemy' for e in ents):
        adaptations.append('Enemigos usan estadísticas genéricas de Rust, no perfiles GDD')
    if any(e['kind']=='item' for e in ents):
        adaptations.append('Objetos pasan a reliquias obligatorias para ganar; no se conserva inventario')
    if adaptations and allow_adaptation is not True:
        raise ValueError('Adaptaciones requieren consentimiento: '+'; '.join(adaptations))
    warnings.extend(adaptations)
    objects=[]
    def center(x,y):
        return [(x-(w-1)/2)*CELL,(y-(h-1)/2)*CELL]
    def add(kind,name,pos,size,color):
        if len(objects)>=MAX_OBJECTS:
            raise ValueError('La escena supera 512 entidades; reduce complejidad')
        obj={'id':len(objects)+1,'name':name,'kind':kind,'position':pos,'size':size,'color':color}
        objects.append(obj)
        return obj
    add('Solid','Ground',[0,-0.25,0],[w*CELL,0.5,h*CELL],[0.22,0.25,0.28])
    # Exact horizontal runs, never merge over walkable tiles.
    for y,row in enumerate(tiles):
        x=0
        while x<w:
            tile=row[x]
            if tile not in '#~':
                x+=1
                continue
            end=x+1
            while end<w and row[end]==tile:
                end+=1
            px,pz=center((x+end-1)/2,y)
            add('Solid','Wall' if tile=='#' else 'Water barrier',[px,wall_height/2,pz],[(end-x)*CELL,wall_height,CELL],
                [0.27,0.33,0.39] if tile=='#' else [0.12,0.32,0.52])
            x=end
    advanced=0
    for e in ents:
        x,z=center(e['x'],e['y'])
        role=e['kind']
        if role=='spawn':
            add('Player',e['id'],[x,0.9,z],[0.65,1.7,0.65],[0.16,0.85,0.76])
        elif role=='exit':
            add('Exit',e['id'],[x,0.85,z],[1.1,1.7,0.8],[0.16,0.85,0.76])
        elif role=='item':
            add('Relic',e['id'],[x,0.7,z],[0.6,0.6,0.6],[1.0,0.63,0.18])
        elif role=='enemy':
            obj=add('Enemy',e['id'],[x,0.85,z],[0.75,1.7,0.75],[0.75,0.13,0.23])
            patrol=[[(a-e['x'])*CELL,(b-e['y'])*CELL] for a,b in e['patrol']]
            if len(patrol)>4 or any(abs(v)>20 for p in patrol for v in p):
                raise ValueError(e['id']+': patrulla no compatible (4 puntos, offsets <=20)')
            if advanced>=32:
                raise ValueError('Máximo 32 enemigos con IA avanzada en la conversión')
            advanced+=1
            obj['ai']={'detection':7.0,'patrol_speed':0.8,'chase_speed':1.9,'memory_seconds':4.0,
                       'damage':12.0,'attack_interval':0.8,'patrol':patrol}
    project={'schema':1,'active':0,'scenes':[{'schema':1,'demo':'Explorer','title':data['title'],'objects':objects}]}
    report={'status':'CONVERTED_UNVERIFIED','source_sha256':hashlib.sha256(designer.canonical(data)).hexdigest(),
            'objects':len(objects),'mode':'Explorer','wall_height':wall_height,'warnings':warnings,
            'native_verified':False,'note':'No verifica compilación, física, navegación ni partida'}
    return project,report

def export(source,destination, *, allow_adaptation=False):
    return export_draft(read_map(source),destination,allow_adaptation=allow_adaptation)

def export_draft(data,destination, *, allow_adaptation=False, wall_height=3.0):
    dest=_new_json(destination)
    project,report=convert(data,allow_adaptation=allow_adaptation,wall_height=wall_height)
    raw=json.dumps(project,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')
    # Exclusive creation also guards a competing destination appearing after validation.
    with dest.open('xb') as f:
        f.write(raw)
    return {**report,'path':str(dest),'output_sha256':hashlib.sha256(raw).hexdigest()}

def main(argv=None):
    p=argparse.ArgumentParser(description='Conversor World Builder a Rust Explorer')
    p.add_argument('source');p.add_argument('destination')
    p.add_argument('--allow-adaptation',action='store_true')
    a=p.parse_args(argv)
    try:
        print(json.dumps(export(a.source,a.destination,allow_adaptation=a.allow_adaptation),ensure_ascii=False,indent=2))
    except (ValueError,OSError,TypeError,KeyError,RecursionError) as e:
        print('ERROR: '+str(e),file=__import__('sys').stderr)
        return 1
    return 0

if __name__=='__main__':
    raise SystemExit(main())
