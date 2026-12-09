"""Horror authoring for Rust Engine schema 1; static checks, no runtime simulation."""
import copy
import hashlib
import json
import math
from native_engine import _new_json
from native_narrative import _scene, load_project, profile
from native_project_exchange import convert
from native_world import rooms
import world_builder as world

PRESETS=('cosmic','psychological','survival')
LIMITS={'battery_seconds':(5,600),'recharge_seconds':(1,120),'safe_radius':(.5,20),
        'dark_drain':(0,30),'light_drain':(0,30),'recovery':(0,40),
        'threat_radius':(0,30),'threat_drain':(0,30),'collapse_damage':(0,20),
        'beam_range':(2,30),'beam_intensity':(100,100000)}
ENV_KEYS={'background','ambient_color','ambient','sun_color','sun','sun_angles',
          'shadows','fog','fog_color','fog_start','fog_end'}
MAX_BYTES=16*1024*1024

def require(ok,msg):
    if not ok:raise ValueError(msg)

def num(x,lo,hi,label):
    require(type(x) in (float,int) and math.isfinite(x) and lo<=x<=hi,label+': fuera de límites')

def vector(v,n,lo,hi,label):
    require(isinstance(v,list) and len(v)==n,label+': vector inválido')
    for x in v:num(x,lo,hi,label)

def validate_settings(h):
    require(isinstance(h,dict) and set(h)==set(LIMITS)|{'instability'},'Campos de terror incorrectos')
    for k,(lo,hi) in LIMITS.items():num(h[k],lo,hi,k)
    require(type(h['instability']) is bool,'Instability debe ser booleano')
    require(h['light_drain']<=h['dark_drain'],'El drenaje con luz no puede superar al de oscuridad')

def validate_environment(e):
    require(isinstance(e,dict) and set(e)==ENV_KEYS,'Campos de ambiente incorrectos')
    for k in ('background','ambient_color','sun_color','fog_color'):vector(e[k],3,0,1,k)
    vector(e['sun_angles'],2,-180,180,'Ángulos solares')
    for k,lo,hi in [('ambient',0,2000),('sun',0,100000),('fog_start',0,499),('fog_end',.1,500)]:num(e[k],lo,hi,k)
    require(e['fog_end']>e['fog_start'],'Distancias de niebla invertidas')
    require(type(e['shadows']) is bool and type(e['fog']) is bool,'Opciones de ambiente booleanas requeridas')

def preset(name):
    require(name in PRESETS,'Preset desconocido')
    h={'battery_seconds':35.,'recharge_seconds':8.,'safe_radius':2.5,
       'dark_drain':4.,'light_drain':.6,'recovery':12.,'threat_radius':5.,
       'threat_drain':7.,'collapse_damage':3.,'beam_range':12.,
       'beam_intensity':18000.,'instability':False}
    e={'background':[.025,.018,.035],'ambient_color':[.35,.45,.65],'ambient':18.,
       'sun_color':[.55,.62,.88],'sun':60.,'sun_angles':[-51.5662,-28.6479],
       'shadows':True,'fog':True,'fog_color':[.025,.018,.035],'fog_start':1.,'fog_end':16.}
    if name=='psychological':
        h.update(battery_seconds=55.,dark_drain=2.5,light_drain=.4,threat_drain=5.,recovery=14.)
        e.update(background=[.035,.035,.045],ambient=30.,sun=90.,fog_end=20.)
    elif name=='survival':
        h.update(battery_seconds=25.,recharge_seconds=12.,dark_drain=5.,light_drain=1.,
                 recovery=9.,threat_radius=7.,threat_drain=8.,beam_range=10.)
        e.update(background=[.025,.035,.025],ambient=12.,sun=40.,fog_end=12.)
    e['fog_color']=e['background'][:]
    validate_settings(h);validate_environment(e)
    return {'horror':h,'environment':e}

def budget(h):
    """Continuous-rate estimate, not the fixed-step simulation. No health/LOS/AI."""
    validate_settings(h)
    def duration(rate):return round(100/rate,2) if rate else None
    battery=h['battery_seconds']
    after=max(0.,100-battery*h['light_drain'])
    lit_limit=duration(h['light_drain'])
    if lit_limit is not None and lit_limit<=battery:total=lit_limit
    elif h['dark_drain']>0:total=round(battery+after/h['dark_drain'],2)
    else:total=None
    return {'battery_full_seconds':battery,'sanity_dark_seconds':duration(h['dark_drain']),
            'sanity_dark_threat_seconds':duration(h['dark_drain']+h['threat_drain']),
            'sanity_light_then_dark_seconds':total,'recharge_empty_seconds':h['recharge_seconds'],
            'recover_empty_seconds':duration(h['recovery']),
            'note':'Estimaciones continuas desde 100, sin refugio salvo recarga/recuperación; no son tiempos de partida.'}

def _positive_lights(s):
    return [o['id'] for o in s['objects'] if o.get('kind')=='Light' and
            (o.get('light') or {'intensity':7000}).get('intensity',0)>0]

def configure(project,index,settings,environment,light_updates=None):
    """Only modify an existing Horror scene; preserve all other fields and references."""
    validate_settings(settings);validate_environment(environment)
    d=copy.deepcopy(project);s,objects=_scene(d,index)
    require(s['demo']=='Horror','Selecciona una escena Horror; no se cambia el modo de juego')
    updates={} if light_updates is None else light_updates
    require(isinstance(updates,dict) and len(updates)<=512,'Ajustes de luces inválidos')
    for ident,v in updates.items():
        require(isinstance(ident,str) and ident.isascii() and ident.isdigit() and len(ident)<=3,'ID de luz inválido')
        i=int(ident)
        require(str(i)==ident and objects.get(i,{}).get('kind')=='Light','ID no corresponde a Light')
        require(isinstance(v,dict) and set(v)=={'intensity','range'},'Luz: requiere intensity y range')
        num(v['intensity'],0,200000,'Intensidad');num(v['range'],.1,100,'Alcance')
        objects[i]['light']=copy.deepcopy(v)
    s['horror']=copy.deepcopy(settings);s['environment']=copy.deepcopy(environment)
    lights=_positive_lights(s)
    warnings=['Todas las luces positivas visibles pueden actuar como refugios; depende de distancia y obstáculos.']
    if not lights:warnings.append('No hay luces positivas: no se prevé recuperación de cordura ni batería.')
    return d,{'status':'HORROR_VARIANT_UNVERIFIED','scene':index,'potential_beacons':lights,
              'budget':budget(settings),'warnings':warnings,'native_verified':False}

def generate(name,count, *, threats=False):
    require(type(threats) is bool,'Amenazas debe ser booleano')
    cfg=preset(name)
    theme={'cosmic':'archive','psychological':'bunker','survival':'dungeon'}[name]
    d=rooms(count,theme=theme)
    d['title']={'cosmic':'El archivo imposible','psychological':'La estación vacía','survival':'El último refugio'}[name]
    # Source map connectivity is checked again after adding collectibles and threats.
    for i in range(count):
        d['entities'].append({'id':f'signal_{i+1}','kind':'item','x':6*i+3,'y':5,'ref':'','patrol':[]})
    if threats:
        d['entities'].append({'id':'presence','kind':'enemy','x':6*(count-1)+3,'y':3,'ref':'creature','patrol':[]})
    check=world.validate(d);require(not check['errors'],'Mapa generado inválido')
    p,r=convert(d,allow_adaptation=True)
    s=p['scenes'][0];s['demo']='Horror'
    s['horror']=cfg['horror'];s['environment']=cfg['environment']
    w,h=d['width'],d['height']
    def center(x,y):return [(x-(w-1)/2)*2,1.5,(y-(h-1)/2)*2]
    # First beacon in spawn cell, others in walkable central room cells.
    for i in range(count):
        x,y=(1,1) if i==0 else (6*i+1,4)
        require(d['tiles'][y][x]=='.','Refugio en casilla bloqueada')
        require(len(s['objects'])<512,'Límite de entidades')
        s['objects'].append({'id':len(s['objects'])+1,'name':f'Refugio {i+1}','kind':'Light',
             'position':center(x,y),'size':[.2,.2,.2],'color':[.3,.65,.9],
             'light':{'intensity':7000.,'range':6.}})
    for o in s['objects']:
        if o['kind']=='Enemy':
            ai=profile('creature','Horror');ai['patrol']=[];ai['patrol_speed']=0.
            o['ai']=ai
        elif o['name']=='Wall':o['color']=[.18,.19,.23]
    relics=[o['id'] for o in s['objects'] if o['kind']=='Relic']
    messages=['La primera señal responde desde el silencio.','Las paredes parecen recordar tu nombre.',
              'La luz no alcanza lo que hay detrás.','La última señal ya no pertenece a este lugar.']
    s['logic']={'rules':[{'event':{'Collect':i},'requires':None,'once':True,'action':{'Message':messages[j]}}
                          for j,i in enumerate(relics)],'exit_flag':None}
    return p,{'status':'HORROR_SCENARIO_UNVERIFIED','preset':name,'rooms':count,'objects':len(s['objects']),
              'relics':len(relics),'potential_beacons':_positive_lights(s),'threats':int(threats),
              'reachable_tiles':check['reachable_tiles'],'walkable_tiles':check['walkable_tiles'],
              'budget':budget(cfg['horror']),'native_verified':False,
              'warnings':['Las reliquias son obligatorias. Alcance y visibilidad de refugios, IA y partida requieren prueba nativa.']}

def _write(project,destination,report):
    raw=json.dumps(project,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')
    require(len(raw)<=MAX_BYTES,'Proyecto demasiado grande')
    dest=_new_json(destination)
    with dest.open('xb') as f:f.write(raw)
    return {**report,'path':str(dest),'sha256':hashlib.sha256(raw).hexdigest()}

def export_scenario(destination,name,count, *, threats=False):
    p,r=generate(name,count,threats=threats)
    return _write(p,destination,r)

def export_variant(source,destination,index,settings,environment,light_updates, *, expected_sha256):
    p,sha=load_project(source)
    require(sha==expected_sha256,'El original ha cambiado; vuelve a abrirlo')
    out,r=configure(p,index,settings,environment,light_updates)
    return _write(out,destination,{**r,'source_sha256':sha})
