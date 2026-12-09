"""Author bounded Rust AI/narrative variants. No runtime execution or project overwrite."""
import copy
import hashlib
import json
import math
import unicodedata
import designer
import studio
from native_engine import _existing_json, _new_json
from native_media import _read, _strict_json

SCHEMA='game-studio-404/native-narrative/v1'
AI_LIMITS={'detection':(.5,30),'patrol_speed':(0,5),'chase_speed':(.1,8),
           'memory_seconds':(.5,20),'damage':(0,50),'attack_interval':(.2,5)}
MAX_PROJECT=16*1024*1024
MAX_PATCH=128*1024

def require(condition,message):
    if not condition:raise ValueError(message)

def keys(obj,expected,label):
    require(isinstance(obj,dict) and set(obj)==set(expected),label+': campos inválidos')

def integer(v,a,b,label):
    require(type(v) is int and a<=v<=b,label+': entero fuera de límites')

def number(v,a,b,label):
    require(type(v) in (int,float) and a<=v<=b and math.isfinite(v),label+': número fuera de límites')

def text(v,limit,label):
    require(isinstance(v,str) and bool(v.strip()) and len(v.encode('utf-8'))<=limit
            and not any(unicodedata.category(c)=='Cc' for c in v),label+': texto inválido (límite en bytes UTF-8)')

def flag(v,optional=False):
    if v is None and optional:return
    integer(v,0,15,'Flag')

def bounded_list(v,maximum,label,minimum=0):
    require(isinstance(v,list) and minimum<=len(v)<=maximum,label+': longitud inválida')

def profile(name,demo):
    require(name in ('sentinel','hunter','creature','civilian'),'Perfil desconocido')
    p={'detection':7.0,'patrol_speed':.8,'chase_speed':1.9,'memory_seconds':4.0,
       'damage':12.0,'attack_interval':.8,'patrol':[[-2.,0.],[2.,0.]],
       'social':{'neutral':False,'faction':0,'hearing':0.,'radio':0.}}
    if name=='sentinel':p['social'].update(faction=1,hearing=6.,radio=10.)
    elif name=='hunter':
        p.update(detection=9.,chase_speed=3.,memory_seconds=8.)
        p['social'].update(faction=1,hearing=12.,radio=10.)
    elif name=='creature':
        p.update(damage=18.,chase_speed=2.5);p['social']['hearing']=14.
    else:
        p.update(damage=0.,patrol_speed=.6);p['social']['neutral']=True
    validate_ai(p,demo)
    return p

def validate_ai(ai,demo):
    require(isinstance(ai,dict) and set(ai)-{'social'}==set(AI_LIMITS)|{'patrol'},'IA: campos incompatibles')
    for k,(lo,hi) in AI_LIMITS.items():number(ai[k],lo,hi,k)
    social=ai.get('social',{})
    require(isinstance(social,dict) and set(social)<= {'neutral','faction','hearing','radio'},'Social inválido')
    require(type(social.get('neutral',False)) is bool,'Neutral inválido')
    integer(social.get('faction',0),0,8,'Facción')
    for k in ('hearing','radio'):number(social.get(k,0),0,30,k)
    bounded_list(ai['patrol'],4,'Patrulla')
    for p in ai['patrol']:
        bounded_list(p,2,'Punto de patrulla',2)
        for x in p:number(x,-20,20,'Offset')
        require(demo!='Platformer' or p[1]==0,'Patrulla 2D: Z debe ser cero')

def blank():
    return {'schema':SCHEMA,'agents':[],'talks':[],'objectives':[],'rules':[],'exit_flag':None}

def mission_patch(npc,slot,title,intro):
    integer(npc,1,512,'NPC');flag(slot);text(title,100,'Objetivo');text(intro,320,'Diálogo')
    p=blank()
    p['agents']=[{'id':npc,'profile':'civilian','overrides':{'patrol':[],'patrol_speed':0.0}}]
    p['talks']=[{'npc':npc,'nodes':[{'text':intro,'choices':[
        {'label':'Acepto la misión','next':None,'requires':None,'grant':slot},
        {'label':'Ahora no','next':None,'requires':None,'grant':None}]}]}]
    p['objectives']=[{'title':title,'flag':slot}]
    return p

def gdd_mission(project,revision,level,npc,slot,home=studio.HOME):
    r=designer.load(project,revision,home)
    require(not r['validation'].get('errors'),'GDD bloqueado')
    item=next((x for x in r['design']['levels'] if x['id']==level),None)
    require(item is not None,'Nivel GDD inexistente')
    # Preserve the authored objective. No invented narrative or automatic campaign migration.
    p=mission_patch(npc,slot,item['objective'],item['objective'])
    return p,{'project':project,'revision':revision,'level':level,'sha256':r['sha256'],
              'note':'Objetivo importado literalmente; aceptar diálogo activa el objetivo, no demuestra su cumplimiento.'}

def _scene(project,index):
    keys(project,('schema','active','scenes'),'Proyecto')
    integer(project['schema'],1,1,'Schema')
    bounded_list(project['scenes'],16,'Escenas',1)
    integer(project['active'],0,len(project['scenes'])-1,'Escena activa')
    integer(index,0,len(project['scenes'])-1,'Escena seleccionada')
    s=project['scenes'][index]
    require(isinstance(s,dict) and s.get('demo') in ('Platformer','Explorer','Horror') and type(s.get('schema')) is int and s['schema']==1,'Escena inválida')
    bounded_list(s.get('objects'),512,'Entidades')
    objects={}
    for o in s['objects']:
        require(isinstance(o,dict),'Entidad inválida')
        i=o.get('id');integer(i,1,512,'ID')
        require(i not in objects,'ID duplicado');objects[i]=o
    return s,objects

def _validate_dialogues(talks,objectives,objects):
    bounded_list(talks,8,'Conversaciones');bounded_list(objectives,8,'Objetivos')
    seen=set();warnings=[]
    for t in talks:
        keys(t,('npc','nodes'),'Conversación');i=t['npc'];integer(i,1,512,'NPC')
        o=objects.get(i,{})
        require(i not in seen and o.get('kind')=='Enemy' and (o.get('ai') or {}).get('social',{}).get('neutral') is True,'Conversación requiere NPC neutral único')
        seen.add(i);nodes=t['nodes'];bounded_list(nodes,8,'Nodos',1)
        for n in nodes:
            keys(n,('text','choices'),'Nodo');text(n['text'],320,'Diálogo')
            bounded_list(n['choices'],3,'Respuestas',1)
            for c in n['choices']:
                keys(c,('label','next','requires','grant'),'Respuesta');text(c['label'],100,'Respuesta')
                if c['next'] is not None:integer(c['next'],0,len(nodes)-1,'Enlace')
                flag(c['requires'],True);flag(c['grant'],True)
        reached={0};queue=[0]
        while queue:
            for c in nodes[queue.pop()]['choices']:
                j=c['next']
                if j is not None and j not in reached:reached.add(j);queue.append(j)
        if len(reached)!=len(nodes):warnings.append(f'NPC {i}: nodos no accesibles incluso ignorando condiciones')
        if not any(c['next'] is None for j in reached for c in nodes[j]['choices']):
            warnings.append(f'NPC {i}: sin opción de cierre; el jugador solo puede cancelar')
    for o in objectives:
        keys(o,('title','flag'),'Objetivo');text(o['title'],100,'Objetivo');flag(o['flag'])
    return warnings

def _validate_rules(rules,exit_flag,objects):
    bounded_list(rules,64,'Reglas');flag(exit_flag,True)
    for r in rules:
        keys(r,('event','requires','once','action'),'Regla')
        flag(r['requires'],True);require(type(r['once']) is bool,'Once inválido')
        e=r['event'];require(isinstance(e,dict) and len(e)==1,'Evento inválido')
        typ,i=next(iter(e.items()));integer(i,1,512,'Origen evento')
        o=objects.get(i,{})
        require((typ=='Collect' and o.get('kind')=='Relic') or
                (typ in ('Enter','Exit') and o.get('kind')=='Decoration' and (o.get('body') or {}).get('trigger') is True),'Origen de evento incompatible')
        a=r['action'];require(isinstance(a,dict) and len(a)==1,'Acción inválida')
        typ,v=next(iter(a.items()))
        if typ=='Open':
            integer(v,1,512,'Barrera');target=objects.get(v,{});b=target.get('body') or {}
            require(target.get('kind')=='Solid' and b.get('solid_enabled',True) is True and b.get('dynamic') is None,'Open requiere sólido estático')
        elif typ=='Health':integer(v,-100,100,'Salud')
        elif typ=='Flag':
            keys(v,('slot','value'),'Flag');flag(v['slot']);require(type(v['value']) is bool,'Flag booleano requerido')
        elif typ=='Message':text(v,160,'Mensaje')
        else:raise ValueError('Acción no permitida')

def apply(project,index,patch):
    keys(patch,('schema','agents','talks','objectives','rules','exit_flag'),'Parche')
    require(patch['schema']==SCHEMA,'Schema de parche incompatible')
    for key,n in [('agents',32),('talks',8),('objectives',8),('rules',64)]:bounded_list(patch[key],n,key)
    flag(patch['exit_flag'],True)
    d=copy.deepcopy(project);s,objects=_scene(d,index);demo=s['demo'];updated=set()
    for a in patch['agents']:
        keys(a,('id','profile','overrides'),'Agente');i=a['id'];integer(i,1,512,'Agente')
        require(i not in updated and objects.get(i,{}).get('kind')=='Enemy','Agente duplicado o no Enemy')
        updated.add(i);p=profile(a['profile'],demo);ov=a['overrides']
        require(isinstance(ov,dict) and set(ov)<=set(p),'Overrides de IA inválidos')
        for k,v in ov.items():
            if k=='social':
                require(isinstance(v,dict) and set(v)<=set(p['social']),'Overrides sociales inválidos');p[k].update(v)
            else:p[k]=copy.deepcopy(v)
        validate_ai(p,demo);objects[i]['ai']=p
    count=0
    for o in objects.values():
        ai=o.get('ai')
        if ai is not None:
            require(o.get('kind')=='Enemy','IA requiere Enemy');validate_ai(ai,demo);count+=1
    require(count<=32,'Máximo 32 agentes avanzados')
    n=s.get('narrative',{});l=s.get('logic',{})
    require(isinstance(n,dict) and set(n)<= {'talks','objectives'},'Narrativa incompatible')
    require(isinstance(l,dict) and set(l)<= {'rules','exit_flag'},'Lógica incompatible')
    talks=copy.deepcopy(n.get('talks',[]));objectives=copy.deepcopy(n.get('objectives',[]));rules=copy.deepcopy(l.get('rules',[]))
    bounded_list(talks,8,'Conversaciones');bounded_list(objectives,8,'Objetivos');bounded_list(rules,64,'Reglas')
    talks.extend(copy.deepcopy(patch['talks']));objectives.extend(copy.deepcopy(patch['objectives']));rules.extend(copy.deepcopy(patch['rules']))
    current=l.get('exit_flag');requested=patch['exit_flag']
    require(requested is None or current is None or requested==current,'No se sustituye un requisito de salida existente')
    exit_flag=current if requested is None else requested
    warnings=_validate_dialogues(talks,objectives,objects)
    _validate_rules(rules,exit_flag,objects)
    if talks or objectives or 'narrative' in s:s['narrative']={'talks':talks,'objectives':objectives}
    if rules or exit_flag is not None or 'logic' in s:s['logic']={'rules':rules,'exit_flag':exit_flag}
    warnings.append('Flags compartidas con la lógica existente: revisar reutilización, condiciones y progresión.')
    return d,{'status':'NARRATIVE_VARIANT_UNVERIFIED','scene':index,'advanced_agents':count,
              'talks':len(talks),'objectives':len(objectives),'rules':len(rules),'warnings':warnings,'native_verified':False}

def load_project(source):
    raw=_read(_existing_json(source),MAX_PROJECT)
    return _strict_json(raw),hashlib.sha256(raw).hexdigest()

def parse_patch(raw):
    require(isinstance(raw,str) and len(raw.encode('utf-8'))<=MAX_PATCH,'Parche demasiado grande')
    return _strict_json(raw)

def export(source,destination,index,patch, *, expected_sha256):
    p,digest=load_project(source)
    require(digest==expected_sha256,'El proyecto original ha cambiado; vuelve a abrirlo')
    out,report=apply(p,index,patch)
    raw=json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')
    require(len(raw)<=MAX_PROJECT,'Proyecto derivado demasiado grande')
    dest=_new_json(destination)
    with dest.open('xb') as f:f.write(raw)
    return {**report,'path':str(dest),'source_sha256':digest,'sha256':hashlib.sha256(raw).hexdigest()}
