"""Deterministic, discrete enemy reference model; never executes game code."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import uuid
import agents, creative, designer, studio, world_builder as world

FIELDS=('id','kind','health','vision','hearing','leash','memory','phases','gdd')
PHASE=('threshold','damage','range','windup','cooldown','move_every','pattern')
PATTERNS=('melee','ranged','area')


def template(kind='enemy'):
    if kind not in ('enemy','boss'): raise ValueError('Tipo inválido.')
    p={'threshold':100,'damage':10,'range':1,'windup':2,'cooldown':3,'move_every':1,'pattern':'melee'}
    return {'id':'vigia' if kind=='enemy' else 'guardian','kind':kind,'health':40 if kind=='enemy' else 120,'vision':6,'hearing':4,'leash':10,'memory':4,'phases':[p] if kind=='enemy' else [p,{**p,'threshold':40,'damage':15,'range':2,'pattern':'area'}],'gdd':None}


def validate(d,project=None,home=studio.HOME):
    designer.canonical(d); designer.keys(d,FIELDS,'Comportamiento'); designer.ident(d['id'],'Tipo')
    if d['kind'] not in ('enemy','boss'): raise ValueError('Tipo inválido.')
    for key,lo,hi in [('health',1,1000000),('vision',1,30),('hearing',0,30),('leash',1,80),('memory',1,30)]: designer.number(d[key],lo,hi,key)
    phases=d['phases']
    if not isinstance(phases,list) or not 1<=len(phases)<=10 or (d['kind']=='enemy' and len(phases)!=1): raise ValueError('Número de fases inválido.')
    prev=101
    for p in phases:
        designer.keys(p,PHASE,'Fase')
        for k,lo,hi in [('threshold',1,100),('damage',1,1000000),('range',1,20),('windup',1,30),('cooldown',1,60),('move_every',1,10)]: designer.number(p[k],lo,hi,k)
        if p['threshold']>=prev or (prev==101 and p['threshold']!=100): raise ValueError('Umbrales decrecientes comenzando en 100.')
        if p['pattern'] not in PATTERNS or (p['pattern']=='melee' and p['range']!=1): raise ValueError('Patrón o alcance inválido (melee requiere 1).')
        prev=p['threshold']
    warnings=[]
    if d['vision']>d['leash']: warnings.append('Visión mayor que radio de persecución.')
    if d['hearing']>d['leash']: warnings.append('Oído mayor que radio de persecución.')
    if d['gdd'] is None: warnings.append('Sin vínculo GDD.')
    else:
        b=d['gdd']; designer.keys(b,('revision','sha256'),'Vínculo GDD')
        if project is None: raise ValueError('Se requiere proyecto.')
        r=designer.load(project,b['revision'],home)
        if r['sha256']!=b['sha256']: raise ValueError('Huella GDD no coincide.')
        row=next((x for x in r['design']['enemies' if d['kind']=='enemy' else 'bosses'] if x['id']==d['id']),None)
        if row is None: raise ValueError('Tipo no encontrado en GDD.')
        if d['kind']=='enemy' and (row['health']!=d['health'] or row['damage']!=phases[0]['damage']): raise ValueError('Vida/daño distintos del GDD.')
        if d['kind']=='boss' and [p['threshold'] for p in row['phases']]!=[p['threshold'] for p in phases]: raise ValueError('Umbrales distintos del GDD.')
    return {'status':'REVIEW_REQUIRED' if warnings else 'STRUCTURE_OK','warnings':warnings,'note':'Modelo discreto; no certifica IA, animaciones, físicas ni dificultad del juego.'}


def bind(project,d,revision,home=studio.HOME):
    r=designer.load(project,revision,home); d=json.loads(designer.canonical(d)); d['gdd']={'revision':revision,'sha256':r['sha256']}; validate(d,project,home); return d


def phase(d,hp):
    i=0
    for j,p in enumerate(d['phases']):
        if hp*100<=d['health']*p['threshold']: i=j
    return i,d['phases'][i]


def distance(a,b): return abs(a[0]-b[0])+abs(a[1]-b[1])


def visible(tiles,a,b):
    # Conservative supercover: diagonal crossings cannot see through corners.
    x,y=a; u,v=b; dx=abs(u-x); dy=abs(v-y); sx=1 if u>x else -1; sy=1 if v>y else -1; ix=iy=0
    def clear(p): return tiles[p[1]][p[0]]=='.'  # closed doors / water block sight in this model
    while ix<dx or iy<dy:
        score=(1+2*ix)*dy-(1+2*iy)*dx
        if score==0:
            if not clear((x+sx,y)) or not clear((x,y+sy)): return False
            x+=sx; y+=sy; ix+=1; iy+=1
        elif score<0: x+=sx; ix+=1
        else: y+=sy; iy+=1
        if not clear((x,y)): return False
    return True


def next_step(tiles,start,target,avoid=None,anchor=None,leash=None):
    if start==target: return start
    w,h=len(tiles[0]),len(tiles); q=deque([start]); previous={start:None}
    while q:
        x,y=q.popleft()
        for p in ((x+1,y),(x,y+1),(x-1,y),(x,y-1)):
            a,b=p
            if not (0<=a<w and 0<=b<h) or p in previous or p==avoid or tiles[b][a]!='.' or (anchor is not None and distance(anchor,p)>leash): continue
            previous[p]=(x,y)
            if p==target:
                while previous[p]!=start: p=previous[p]
                return p
            q.append(p)
    return start


def move_toward(tiles,pos,target,player,anchor,leash):
    # For a player-occupied target, find a reachable adjacent tile instead.
    if target!=player: return next_step(tiles,pos,target,player,anchor,leash)
    x,y=target; choices=[]
    for q in ((x+1,y),(x,y+1),(x-1,y),(x,y-1)):
        if 0<=q[0]<len(tiles[0]) and 0<=q[1]<len(tiles) and tiles[q[1]][q[0]]=='.' and distance(anchor,q)<=leash: choices.append(q)
    for q in sorted(choices,key=lambda p:distance(pos,p)):
        if q==pos: return pos
        step=next_step(tiles,pos,q,player,anchor,leash)
        if step!=pos: return step
    return pos


def simulate(project,d,map_revision,entity_id,actions,home=studio.HOME):
    check=validate(d,project,home); r=world.load(project,map_revision,home); m=r['map']; tiles=m['tiles']
    if r['validation']['errors']: raise ValueError('Mapa con errores.')
    if d['gdd'] and (not m['gdd'] or any(m['gdd'][k]!=d['gdd'][k] for k in ('revision','sha256'))): raise ValueError('Mapa y comportamiento deben usar el mismo GDD.')
    e=next((e for e in m['entities'] if e['id']==entity_id and e['kind']==d['kind'] and e['ref']==d['id']),None)
    if not e: raise ValueError('Entidad incompatible o inexistente.')
    if not isinstance(actions,list) or not 1<=len(actions)<=300: raise ValueError('De 1 a 300 turnos.')
    spawn=next(e for e in m['entities'] if e['kind']=='spawn'); player=(spawn['x'],spawn['y']); anchor=(e['x'],e['y']); pos=anchor
    patrol=[anchor]+[tuple(p) for p in e['patrol']]; index=1%len(patrol)
    if any(tiles[y][x]!='.' for x,y in [player,*patrol]): raise ValueError('Inicio o patrulla sobre puerta: el simulador las trata cerradas.')
    if any(distance(anchor,p)>d['leash'] for p in patrol): raise ValueError('Patrulla fuera del radio de persecución.')
    # Validate complete script before simulation. Player damage is an explicit test stimulus, not a game attack system.
    normalized=[]; previous=player
    for a in actions:
        designer.keys(a,('x','y','noise','damage'),'Turno'); q=world.coord(a['x'],a['y'],m['width'],m['height'])
        if tiles[q[1]][q[0]]!='.' or distance(previous,q)>1: raise ValueError('Movimiento del jugador inválido (una casilla ortogonal o espera).')
        if type(a['noise']) is not bool: raise ValueError('Ruido debe ser booleano.')
        designer.number(a['damage'],0,1000000,'Daño de prueba'); normalized.append((q,a['noise'],a['damage'])); previous=q
    hp=d['health']; total=0; last=None; memory=0; wind=0; cooldown=0; locked=None; trace=[]; state='PATROL'; old_phase=0
    for t,(q,noise,damage) in enumerate(normalized,1):
        if q==pos: raise ValueError(f'Turno {t}: jugador intenta ocupar casilla del enemigo.')
        player=q; hp=max(0,hp-damage); pi,p=phase(d,hp); hit=0; event=''
        if hp==0: state='DEAD'; event='defeated'
        else:
            if pi!=old_phase: wind=0; locked=None; cooldown=0; event='phase_change'
            old_phase=pi
            sees=distance(pos,player)<=d['vision'] and visible(tiles,pos,player)
            hears=noise and distance(pos,player)<=d['hearing'] # noise ignores walls intentionally
            allowed=distance(anchor,player)<=d['leash']
            if (sees or hears) and allowed: last=player; memory=d['memory']
            elif memory>0: memory-=1
            if wind:
                state='WINDUP'; wind-=1
                if wind==0:
                    state='ATTACK'; target=locked if p['pattern']=='area' else player
                    if distance(pos,target)<=p['range'] and visible(tiles,pos,target) and (p['pattern']!='area' or distance(player,target)<=1): hit=p['damage']
                    event='hit' if hit else 'miss'; cooldown=p['cooldown']; locked=None
            elif cooldown:
                cooldown-=1; state='RECOVER'
            elif sees and allowed and distance(pos,player)<=p['range']:
                state='WINDUP'; wind=p['windup']; locked=player; event='telegraph'
            else:
                if sees and allowed: state='CHASE'; target=player
                elif memory and last is not None: state='INVESTIGATE'; target=last
                elif pos!=anchor and state not in ('PATROL','IDLE'): state='RETURN'; target=anchor
                else:
                    state='PATROL' if len(patrol)>1 else 'IDLE'; target=patrol[index]
                    if pos==target: index=(index+1)%len(patrol); target=patrol[index]
                if t%p['move_every']==0: pos=move_toward(tiles,pos,target,player,anchor,d['leash'])
        total+=hit; trace.append({'turn':t,'state':state,'phase':pi+1,'enemy':list(pos),'player':list(player),'hp':hp,'damage_to_player':hit,'event':event})
        if hp==0: break
    return {'status':'SIMULATED','map_revision':map_revision,'map_sha256':r['sha256'],'profile_sha256':hashlib.sha256(designer.canonical(d)).hexdigest(),'entity':entity_id,'turns':len(trace),'damage_to_player':total,'remaining_health':hp,'trace':trace,'warnings':check['warnings'],'note':'Una entidad, turnos discretos, puertas cerradas, ruido por distancia, sin físicas, colisiones con otras entidades ni combate del jugador real.'}


def duel(d,player_health,player_damage,player_interval,home=studio.HOME,project=None):
    validate(d,project,home)
    for v,lo,hi,k in [(player_health,1,1000000,'Vida jugador'),(player_damage,1,1000000,'Daño jugador'),(player_interval,1,60,'Intervalo jugador')]: designer.number(v,lo,hi,k)
    hp=d['health']; ph=player_health; timer=0; stage='ready'; old=0; hits=0; transitions=[]
    for t in range(1,10001):
        if (t-1)%player_interval==0: hp=max(0,hp-player_damage)
        if not hp: outcome='PLAYER_WINS'; break
        i,p=phase(d,hp)
        if i!=old: transitions.append({'turn':t,'phase':i+1}); old=i; stage='ready'; timer=0
        if stage=='ready': stage='windup'; timer=p['windup']
        else:
            timer-=1
            if timer==0:
                if stage=='windup': ph=max(0,ph-p['damage']); hits+=1; stage='recovery'; timer=p['cooldown']
                else: stage='ready'
        if not ph: outcome='ENEMY_WINS'; break
    else: outcome='TURN_LIMIT'
    return {'status':outcome,'turns':t,'player_hp':ph,'enemy_hp':hp,'enemy_hits':hits,'phase_changes':transitions,'note':'Duelo estacionario idealizado; jugador golpea primero; todos los ataques enemigos aciertan; sin esquiva, armadura, curación ni distancias.'}


def area(project,home): return creative.area(home,project,'combat')


def save(project,d,parent=None,home=studio.HOME):
    d=json.loads(designer.canonical(d)); check=validate(d,project,home)
    if parent is not None: load(project,parent,home)
    rev=uuid.uuid4().hex; p=area(project,home)/rev; p.mkdir()
    r={'schema':1,'id':rev,'project':project,'parent':parent,'created':agents.now(),'sha256':hashlib.sha256(designer.canonical(d)).hexdigest(),'profile':d}; studio.write_json(p/'combat.json',r); return {**r,'validation':check}


def load(project,rev,home=studio.HOME):
    if not isinstance(rev,str) or not designer.REV.fullmatch(rev): raise ValueError('Revisión inválida.')
    p=area(project,home)/rev; f=p/'combat.json'
    if studio.linked(p) or studio.linked(f) or not f.is_file() or f.stat().st_size>designer.MAX_BYTES*4: raise ValueError('Revisión no disponible o insegura.')
    r=json.loads(f.read_text(encoding='utf-8'))
    if not isinstance(r,dict) or r.get('schema')!=1 or r.get('project')!=project or r.get('id')!=rev or hashlib.sha256(designer.canonical(r['profile'])).hexdigest()!=r.get('sha256'): raise ValueError('Identidad o huella alterada.')
    return {**r,'validation':validate(r['profile'],project,home)}


def listing(project,home=studio.HOME): return sorted([load(project,p.name,home) for p in area(project,home).iterdir() if designer.REV.fullmatch(p.name)],key=lambda r:(r['created'],r['id']),reverse=True)


def export(project,rev,home=studio.HOME):
    r=load(project,rev,home); p=area(project,home)/rev/'behavior-export.json'
    with p.open('x',encoding='utf-8') as f: json.dump({'schema':'game-studio-404/combat/v1','revision':rev,'sha256':r['sha256'],'profile':r['profile'],'validation':r['validation']},f,ensure_ascii=False,indent=2)
    return p


def read_json(path):
    p=Path(path)
    if p.stat().st_size>designer.MAX_BYTES: raise ValueError('Archivo demasiado grande.')
    return json.loads(p.read_text(encoding='utf-8-sig'))


def main(argv=None):
    p=argparse.ArgumentParser(description='Enemy & Combat Intelligence 404'); s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('template'); a.add_argument('--kind',choices=('enemy','boss'),default='enemy')
    for name in ('save','validate','bind','list','show','export','duel','simulate'):
        a=s.add_parser(name); a.add_argument('project')
        if name in ('save','validate','bind'): a.add_argument('file')
        if name=='save': a.add_argument('--parent')
        if name=='bind': a.add_argument('gdd_revision')
        if name in ('show','export','duel','simulate'): a.add_argument('revision')
        if name=='duel': a.add_argument('player_health',type=int); a.add_argument('player_damage',type=int); a.add_argument('player_interval',type=int)
        if name=='simulate': a.add_argument('map_revision'); a.add_argument('entity'); a.add_argument('actions')
    a=p.parse_args(argv)
    try:
        if a.action=='template': result=template(a.kind)
        elif a.action=='save': result=save(a.project,read_json(a.file),a.parent)
        elif a.action=='validate': result=validate(read_json(a.file),a.project)
        elif a.action=='bind': result=bind(a.project,read_json(a.file),a.gdd_revision)
        elif a.action=='list': result=listing(a.project)
        elif a.action=='show': result=load(a.project,a.revision)
        elif a.action=='export': result=str(export(a.project,a.revision))
        elif a.action=='duel': result=duel(load(a.project,a.revision)['profile'],a.player_health,a.player_damage,a.player_interval,project=a.project)
        else: result=simulate(a.project,load(a.project,a.revision)['profile'],a.map_revision,a.entity,read_json(a.actions))
        print(json.dumps(result,ensure_ascii=False,indent=2)); return 0
    except (ValueError,OSError,RuntimeError,KeyError,TypeError) as e: print('ERROR:',e); return 1

if __name__=='__main__': raise SystemExit(main())
