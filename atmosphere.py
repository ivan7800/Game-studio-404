"""Audio design contracts and deterministic gain preview; no audio device or game execution."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import uuid
import wave
import agents, combat, creative, designer, studio, world_builder as world

FORMATS={'.wav','.ogg','.mp3','.flac'}
STATES=('exploration','tension','combat','boss','silence')
BUSES=('music','ambience','effects')
FIELDS=('id','title','direction','fade_ms','buses','layers','events','map')


def template():
    return {'id':'estacion','title':'Estación vacía','direction':'Terror ambiental: viento distante, tensión gradual y señales reconocibles.', 'fade_ms':1500,'buses':{'music':70,'ambience':65,'effects':80},'layers':[{'id':'drone','bus':'music','asset':None,'prompt':'Drone original oscuro, bucle sin percusión, 30 segundos.','states':['tension','combat','boss'],'gain':55,'position':None},{'id':'viento','bus':'ambience','asset':None,'prompt':'Viento hueco original, bucle de 30 segundos.','states':['exploration','tension','combat','boss'],'gain':45,'position':None}], 'events':[{'id':'alerta','trigger':'enemy_alert','asset':None,'prompt':'Señal breve metálica original, sin saturación.','gain':60,'entity':None}], 'map':None}


def asset(project,ident,home=studio.HOME):
    if not isinstance(ident,str) or not designer.REV.fullmatch(ident): raise ValueError('ID de audio inválido.')
    folder=creative.area(home,project,'assets')/ident; meta=folder/'metadata.json'
    if studio.linked(folder) or studio.linked(meta) or not meta.is_file() or meta.stat().st_size>65536: raise ValueError('Metadatos no disponibles.')
    r=json.loads(meta.read_text(encoding='utf-8'))
    if r.get('project')!=project or r.get('id')!=ident or r.get('asset') not in {'asset'+ext for ext in FORMATS}: raise ValueError('Recurso de audio inválido.')
    p=folder/r['asset']
    if studio.linked(p) or not p.is_file() or p.stat().st_size>creative.MAX_BYTES: raise ValueError('Audio no disponible o demasiado grande.')
    with p.open('rb') as f: data=f.read(creative.MAX_BYTES+1)
    if len(data)>creative.MAX_BYTES or len(data)!=r['bytes'] or hashlib.sha256(data).hexdigest()!=r['sha256'] or not creative.signature_ok(p.suffix,data[:32]): raise ValueError('Audio alterado o cabecera inválida.')
    return p,r,data


def analyze(project,ident,home=studio.HOME):
    p,r,data=asset(project,ident,home)
    base={'id':ident,'sha256':r['sha256'],'format':p.suffix[1:],'bytes':len(data)}
    if p.suffix!='.wav': return {**base,'status':'METADATA_ONLY','note':'Códec comprimido: no se decodifica ni mide señal.'}
    try:
        with wave.open(io.BytesIO(data),'rb') as f:
            ch,width,rate,frames=f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes()
            if ch not in (1,2) or width not in (1,2,3,4) or not 8000<=rate<=192000 or not 0<frames<=rate*600: raise ValueError('PCM mono/estéreo, 8–32 bits, 8–192 kHz, máximo 10 minutos.')
            peak=clips=squares=count=0; first=last=None; scale=1<<(width*8-1)
            for _ in range(0,frames,8192):
                b=f.readframes(min(8192,frames-_)); expected=min(8192,frames-_)*ch*width
                if len(b)!=expected: raise ValueError('WAV truncado.')
                if width==1: samples=(x-128 for x in b)
                elif width==3: samples=(int.from_bytes(b[i:i+3],'little',signed=True) for i in range(0,len(b),3))
                else: samples=(x[0] for x in struct.iter_unpack('<h' if width==2 else '<i',b))
                for v in samples:
                    if count<ch:
                        if first is None: first=[]
                        first.append(v)
                    if count%ch==0: last=[]
                    last.append(v); count+=1; peak=max(peak,abs(v)); clips+=int(v in (-scale,scale-1)); squares+=v*v
            def db(x): return round(20*math.log10(x),2) if x else None
            return {**base,'status':'PCM_ANALYZED','channels':ch,'sample_rate':rate,'bits':width*8,'frames':frames,'duration_s':round(frames/rate,6),'peak_dbfs':db(peak/scale),'rms_dbfs':db(math.sqrt(squares/count)/scale),'full_scale_samples':clips,'loop_boundary_delta':round(max(abs(a-b) for a,b in zip(first,last))/scale,6),'note':'Pico de muestra, RMS y salto de amplitud en frontera; no LUFS, true peak ni certificación de bucle sin clic.'}
    except (wave.Error,EOFError,struct.error) as e: raise ValueError('WAV PCM no válido.') from e


def validate(d,project=None,home=studio.HOME):
    designer.canonical(d); designer.keys(d,FIELDS,'Atmósfera'); designer.ident(d['id'],'Perfil'); designer.text(d['title'],'Título',120); designer.text(d['direction'],'Dirección'); designer.number(d['fade_ms'],0,30000,'Fundido')
    designer.keys(d['buses'],BUSES,'Buses')
    for k,v in d['buses'].items(): designer.number(v,0,100,k)
    warnings=[]; hashes={}; m=None; binding=d['map']
    if binding is None: warnings.append('Sin mapa vinculado; no se validan coordenadas ni entidades.')
    else:
        designer.keys(binding,('revision','sha256'),'Mapa')
        if project is None: raise ValueError('Se requiere proyecto.')
        r=world.load(project,binding['revision'],home)
        if r['sha256']!=binding['sha256']: raise ValueError('Huella de mapa no coincide.')
        m=r['map']; check=r['validation']
        if check.get('errors'): raise ValueError('Mapa con errores.')
        if m['gdd'] is None: warnings.append('Mapa sin vínculo GDD.')
    ids=set()
    for section,fields in [('layers',('id','bus','asset','prompt','states','gain','position')),('events',('id','trigger','asset','prompt','gain','entity'))]:
        rows=d[section]
        if not isinstance(rows,list) or len(rows)>32: raise ValueError('Máximo 32 elementos por sección.')
        for row in rows:
            designer.keys(row,fields,section); k=designer.ident(row['id'],'Audio')
            if k in ids: raise ValueError('ID de audio duplicado.')
            ids.add(k); designer.text(row['prompt'],'Prompt'); designer.number(row['gain'],0,100,'Ganancia')
            a=row['asset']
            if a is None: warnings.append(k+': recurso pendiente.')
            else:
                if project is None: raise ValueError('Se requiere proyecto.')
                if not isinstance(a,str) or not designer.REV.fullmatch(a): raise ValueError('ID de audio inválido.')
                if a not in hashes:
                    path,meta,_=asset(project,a,home); hashes[a]=meta['sha256']
                    if path.suffix!='.wav': warnings.append(k+': audio comprimido sin decodificar.')
            if section=='layers':
                if row['bus'] not in ('music','ambience'): raise ValueError('Bus de capa inválido.')
                states=designer.refs(row['states'],'Estados')
                if not states or any(s not in STATES[:-1] for s in states): raise ValueError('Estados inválidos (silence está reservado).')
                pos=row['position']
                if pos is not None:
                    if row['bus']!='ambience' or m is None: raise ValueError('Audio posicional requiere ambiente y mapa.')
                    designer.keys(pos,('x','y','radius'),'Posición'); x,y=world.coord(pos['x'],pos['y'],m['width'],m['height']); designer.number(pos['radius'],1,80,'Radio')
                    if m['tiles'][y][x] not in world.WALKABLE: raise ValueError('Fuente en tile no transitable.')
            else:
                designer.ident(row['trigger'],'Evento')
                if row['entity'] is not None:
                    designer.ident(row['entity'],'Entidad')
                    if m is None or not any(e['id']==row['entity'] for e in m['entities']): raise ValueError('Entidad sonora inexistente en mapa.')
    for state in STATES[:-1]:
        if sum(x['gain']*d['buses'][x['bus']]/10000 for x in d['layers'] if state in x['states'])>1: warnings.append(state+': suma nominal de ganancias > 1; riesgo de saturación, no medición de mezcla.')
    return {'status':'REVIEW_REQUIRED' if warnings else 'STRUCTURE_OK','warnings':warnings,'asset_sha256':hashes,'note':'No reproduce audio ni garantiza mezcla o calidad perceptual.'}


def bind(project,d,revision,home=studio.HOME):
    r=world.load(project,revision,home); d=json.loads(designer.canonical(d)); d['map']={'revision':revision,'sha256':r['sha256']}; validate(d,project,home); return d


def preview(d,steps,project=None,home=studio.HOME):
    check=validate(d,project,home); m=world.load(project,d['map']['revision'],home)['map'] if d['map'] else None
    if not isinstance(steps,list) or not 1<=len(steps)<=1000: raise ValueError('De 1 a 1000 pasos.')
    levels={x['id']:0. for x in d['layers']}; origins=levels.copy(); targets=levels.copy(); elapsed={k:0 for k in levels}; trace=[]; clock=0
    for step in steps:
        designer.keys(step,('state','ms','listener','events'),'Paso'); designer.number(step['ms'],1,60000,'Duración'); clock+=step['ms']
        if step['state'] not in STATES: raise ValueError('Estado sonoro inválido.')
        listener=step['listener']
        if m is not None:
            if not isinstance(listener,list) or len(listener)!=2: raise ValueError('Coordenadas del oyente requeridas.')
            x,y=world.coord(*listener,m['width'],m['height'])
            if m['tiles'][y][x] not in world.WALKABLE: raise ValueError('Oyente fuera de zona transitable.')
        elif listener is not None: raise ValueError('Oyente requiere mapa.')
        if not isinstance(step['events'],list) or len(step['events'])>32: raise ValueError('Lista de eventos inválida.')
        signals=set()
        for ev in step['events']:
            designer.keys(ev,('trigger','entity'),'Evento'); designer.ident(ev['trigger'],'Trigger')
            if ev['entity'] is not None:
                designer.ident(ev['entity'],'Entidad')
                if m is None or not any(e['id']==ev['entity'] for e in m['entities']): raise ValueError('Entidad de evento inexistente.')
            signals.add((ev['trigger'],ev['entity']))
        for layer in d['layers']:
            k=layer['id']; target=layer['gain']*d['buses'][layer['bus']]/10000 if step['state'] in layer['states'] else 0.
            if layer['position'] is not None:
                p=layer['position']; target*=max(0.,1-combat.distance(listener,[p['x'],p['y']])/p['radius'])
            if targets[k]!=target: origins[k]=levels[k]; targets[k]=target; elapsed[k]=0
            elapsed[k]+=step['ms']; t=min(1.,elapsed[k]/d['fade_ms']) if d['fade_ms'] else 1.
            levels[k]=origins[k]+(targets[k]-origins[k])*t
        hits=[{'id':e['id'],'gain':round(e['gain']*d['buses']['effects']/10000,6)} for e in d['events'] if any(s==e['trigger'] and (e['entity'] is None or e['entity']==entity) for s,entity in signals)]
        trace.append({'time_ms':clock,'state':step['state'],'layers':{k:round(v,6) for k,v in levels.items()},'events':hits,'nominal_gain_sum':round(sum(levels.values())+sum(e['gain'] for e in hits),6)})
    return {'status':'SIMULATED','profile_sha256':hashlib.sha256(designer.canonical(d)).hexdigest(),'asset_sha256':check['asset_sha256'],'trace':trace,'note':'Valores al final de cada paso; eventos instantáneos, sin audio, oclusión, paneo ni duración de efectos.'}


def area(project,home): return creative.area(home,project,'atmosphere')


def save(project,d,parent=None,home=studio.HOME):
    d=json.loads(designer.canonical(d)); check=validate(d,project,home)
    if parent is not None: load(project,parent,home)
    rev=uuid.uuid4().hex; p=area(project,home)/rev; p.mkdir(); r={'schema':1,'id':rev,'project':project,'parent':parent,'created':agents.now(),'sha256':hashlib.sha256(designer.canonical(d)).hexdigest(),'profile':d,'asset_sha256':check['asset_sha256']}; studio.write_json(p/'atmosphere.json',r); return {**r,'validation':check}


def load(project,rev,home=studio.HOME):
    if not isinstance(rev,str) or not designer.REV.fullmatch(rev): raise ValueError('Revisión inválida.')
    p=area(project,home)/rev; f=p/'atmosphere.json'
    if studio.linked(p) or studio.linked(f) or not f.is_file() or f.stat().st_size>designer.MAX_BYTES*4: raise ValueError('Revisión no disponible.')
    r=json.loads(f.read_text(encoding='utf-8'))
    if r.get('schema')!=1 or r.get('project')!=project or r.get('id')!=rev or hashlib.sha256(designer.canonical(r['profile'])).hexdigest()!=r.get('sha256'): raise ValueError('Revisión alterada.')
    check=validate(r['profile'],project,home)
    if check['asset_sha256']!=r['asset_sha256']: raise ValueError('Huella de recurso distinta de la revisión.')
    return {**r,'validation':check}


def listing(project,home=studio.HOME): return sorted([load(project,p.name,home) for p in area(project,home).iterdir() if designer.REV.fullmatch(p.name)],key=lambda r:(r['created'],r['id']),reverse=True)


def export(project,rev,home=studio.HOME):
    r=load(project,rev,home); p=area(project,home)/rev/'audio-export.json'
    if any(x['asset'] is None for x in r['profile']['layers']+r['profile']['events']): raise ValueError('Faltan recursos sonoros; usa el borrador y los briefs.')
    with p.open('x',encoding='utf-8') as f: json.dump({**r,'schema':'game-studio-404/atmosphere/v1'},f,ensure_ascii=False,indent=2)
    return p


def brief(project,rev,cue,home=studio.HOME):
    r=load(project,rev,home); d=r['profile']; row=next((x for x in d['layers']+d['events'] if x['id']==cue),None)
    if row is None: raise ValueError('Señal inexistente.')
    return creative.brief(project,'audio',f"Perfil {rev} SHA256={r['sha256']}. Dirección: {d['direction'][:1200]}\nSeñal: {row['prompt'][:2000]}\n"+('Bucle continuo.' if 'states' in row else 'Efecto de una sola ejecución.'),home)


def main(argv=None):
    p=argparse.ArgumentParser(description='Audio & Atmosphere Engine 404'); s=p.add_subparsers(dest='action',required=True); s.add_parser('template')
    for name in ('save','validate','bind','list','show','export','preview','analyze','brief'):
        a=s.add_parser(name); a.add_argument('project')
        if name in ('save','validate','bind'): a.add_argument('file')
        if name=='save': a.add_argument('--parent')
        if name=='bind': a.add_argument('map_revision')
        if name in ('show','export','preview','brief'): a.add_argument('revision')
        if name=='preview': a.add_argument('steps')
        if name=='analyze': a.add_argument('asset_id')
        if name=='brief': a.add_argument('cue')
    a=p.parse_args(argv)
    try:
        if a.action=='template': r=template()
        elif a.action=='save': r=save(a.project,combat.read_json(a.file),a.parent)
        elif a.action=='validate': r=validate(combat.read_json(a.file),a.project)
        elif a.action=='bind': r=bind(a.project,combat.read_json(a.file),a.map_revision)
        elif a.action=='list': r=listing(a.project)
        elif a.action=='show': r=load(a.project,a.revision)
        elif a.action=='export': r=str(export(a.project,a.revision))
        elif a.action=='analyze': r=analyze(a.project,a.asset_id)
        elif a.action=='brief': r=str(brief(a.project,a.revision,a.cue))
        else: r=preview(load(a.project,a.revision)['profile'],combat.read_json(a.steps),a.project)
        print(json.dumps(r,ensure_ascii=False,indent=2)); return 0
    except (ValueError,OSError,RuntimeError,KeyError,TypeError) as e: print('ERROR:',e); return 1

if __name__=='__main__': raise SystemExit(main())
