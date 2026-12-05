"""Export validated Studio revisions as a standalone offline browser prototype."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import uuid
import studio, creative, designer, world_builder as world, combat, atmosphere, asset_studio

ROOT=Path(__file__).resolve().parent/'runtime_web'
TRIGGERS={'enemy_alert','enemy_attack','enemy_dead','player_attack','player_hurt','checkpoint','item','door','level_enter','victory','defeat'}
SPRITES={'player','floor','wall','water','door','exit','checkpoint','item','enemy','boss'}


def export(project, spec, *, rights_reviewed=False, home=studio.HOME, director=None):
    """Never modifies a checkout. Revision and asset integrity are checked at export."""
    designer.canonical(spec)
    designer.keys(spec,('maps','combat','atmosphere','sprites','player'),'Configuración Runtime')
    for key in ('maps','combat'):
        if not isinstance(spec[key],list) or len(spec[key])>(20 if key=='maps' else 100): raise ValueError('Lista de revisiones inválida.')
    if not spec['maps']: raise ValueError('Selecciona al menos un mapa.')
    for key in ('atmosphere','sprites'):
        if not isinstance(spec[key],dict) or len(spec[key])>100: raise ValueError('Asignaciones inválidas.')
    player=spec['player']; designer.keys(player,('health','damage'),'Jugador')
    designer.number(player['health'],1,1000000,'Vida'); designer.number(player['damage'],1,1000000,'Daño')
    maps={}; profiles={}; revision_info={'maps':{},'combat':{},'atmosphere':{}}; warnings=[]; gdd=None
    for rev in spec['maps']:
        r=world.load(project,rev,home); m=r['map']; binding=m['gdd']; key=binding['level'] if binding else m['id']
        if key=='constructor' or key in maps or r['validation']['errors']: raise ValueError('Mapa duplicado o topología bloqueada.')
        if sum(e['kind'] in ('enemy','boss') for e in m['entities'])>40: raise ValueError('Máximo 40 enemigos/jefes por mapa de referencia.')
        if binding:
            if gdd is not None and gdd!=binding['revision']: raise ValueError('Los mapas deben compartir revisión GDD.')
            gdd=binding['revision']
        maps[key]=m; revision_info['maps'][key]={'id':rev,'sha256':r['sha256']}
    if gdd and any(m['gdd'] is None for m in maps.values()): raise ValueError('No mezcles mapas vinculados y no vinculados.')
    design=designer.load(project,gdd,home) if gdd else None
    if design and set(maps)!={l['id'] for l in design['design']['levels']}: raise ValueError('Faltan niveles del GDD completo.')
    start=design['design']['start_level'] if design else next(iter(maps))
    if design: revision_info['gdd']={'id':gdd,'sha256':design['sha256']}
    if start not in maps: raise ValueError('Falta el nivel inicial del GDD.')
    required=set()
    for m in maps.values():
        for e in m['entities']:
            if e['kind'] in ('enemy','boss'): required.add((e['kind'],e['ref']))
            if e['kind']=='exit' and e['ref'] and e['ref'] not in maps: raise ValueError('Salida apunta a mapa ausente: '+e['ref'])
    reached={start}; stack=[start]; final=set()
    while stack:
        k=stack.pop()
        for e in maps[k]['entities']:
            if e['kind']=='exit':
                if not e['ref']: final.add(k)
                elif e['ref'] not in reached: reached.add(e['ref']); stack.append(e['ref'])
    if reached!=set(maps): raise ValueError('Hay mapas inaccesibles desde el inicio.')
    can_finish=set(final)
    while True:
        old=len(can_finish)
        can_finish.update(k for k,m in maps.items() if any(e['kind']=='exit' and e['ref'] in can_finish for e in m['entities']))
        if len(can_finish)==old: break
    if can_finish!=set(maps): raise ValueError('Hay niveles sin ruta hacia un final.')
    for rev in spec['combat']:
        r=combat.load(project,rev,home); d=r['profile']; key=d['id']
        if key=='constructor' or key in profiles or (d['kind'],key) not in required: raise ValueError('Perfil duplicado o innecesario: '+key)
        if gdd and (not d['gdd'] or d['gdd']['revision']!=gdd): raise ValueError('Perfil de combate de otra revisión GDD.')
        profiles[key]=d; revision_info['combat'][key]={'id':rev,'sha256':r['sha256']}
    if {(d['kind'],k) for k,d in profiles.items()}!=required: raise ValueError('Faltan perfiles de combate compatibles.')
    for m in maps.values():
        for e in m['entities']:
            if e['kind']=='enemy' and any(combat.distance((e['x'],e['y']),p)>profiles[e['ref']]['leash'] for p in e['patrol']): raise ValueError('Patrulla fuera del radio de persecución: '+e['id'])
    if set(spec['atmosphere'])-maps.keys() or set(spec['sprites'])-(SPRITES|profiles.keys()): raise ValueError('Asignación de mapa/sprite desconocida.')
    if (spec['sprites'] or spec['atmosphere']) and not rights_reviewed: raise ValueError('Confirma los derechos de los recursos con --rights-reviewed.')
    parent=creative.area(home,project,'runtime'); ident=uuid.uuid4().hex; target=parent/ident
    assets={}; audio_profiles={}; sprites={}; total=0
    with tempfile.TemporaryDirectory(prefix='.runtime-',dir=parent) as tmp:
        out=Path(tmp)/'build'; out.mkdir(); (out/'media').mkdir()
        def register(id, path, meta, content):
            nonlocal total
            if id in assets: return assets[id]['path']
            total+=len(content)
            if total>200*1024*1024: raise ValueError('Máximo 200 MiB de recursos exportados.')
            file='media/'+id+path
            (out/file).write_bytes(content)
            assets[id]={'path':file,'source_sha256':meta['sha256'],'sha256':hashlib.sha256(content).hexdigest(),'rights':meta['rights'],'origin':meta['origin']}
            return file
        for key,id in spec['sprites'].items():
            import io
            im,meta=asset_studio.load(project,id,home)
            if im.width>512 or im.height>512: raise ValueError('Sprite máximo 512×512; usa Asset Studio para preparar el recurso.')
            b=io.BytesIO(); im.save(b,format='PNG'); sprites[key]=register(id,'.png',meta,b.getvalue())
        for key,rev in spec['atmosphere'].items():
            r=atmosphere.load(project,rev,home); d=r['profile']; binding=d['map']
            if not binding or binding['revision']!=revision_info['maps'][key]['id']: raise ValueError('Atmósfera vinculada a otro mapa o sin vínculo.')
            for row in d['layers']+d['events']:
                if row['asset'] is None: raise ValueError('Falta audio para '+row['id'])
                if 'trigger' in row and row['trigger'] not in TRIGGERS: raise ValueError('Evento no implementado por Runtime: '+row['trigger'])
                path,meta,content=atmosphere.asset(project,row['asset'],home)
                if path.suffix=='.flac': raise ValueError('Runtime admite WAV, OGG y MP3; FLAC no garantizado.')
                if path.suffix=='.wav': atmosphere.analyze(project,row['asset'],home)
                row['src']=register(row['asset'],path.suffix,meta,content)
            audio_profiles[key]=d; revision_info['atmosphere'][key]={'id':rev,'sha256':r['sha256']}
        if not sprites: warnings.append('Atlas pixel art original de referencia; importa sprites para sustituirlo.')
        if len(audio_profiles)<len(maps): warnings.append('Hay niveles sin perfil sonoro.')
        data={'schema':1,'title':design['design']['title'] if design else project,'start':start,'maps':maps,'profiles':profiles,'audio':audio_profiles,'sprites':sprites,'player':player}
        # External script, no user text is interpreted as HTML. JSON is parsed as data, not object-literal syntax.
        (out/'data.js').write_text('globalThis.GAME_DATA = JSON.parse('+json.dumps(json.dumps(data,ensure_ascii=True),ensure_ascii=True)+');\n',encoding='utf-8')
        for f in ('index.html','style.css','engine.js','realtime.js','app.js','render.js','atlas.png'): shutil.copyfile(ROOT/f,out/f)
        manifest={'schema':'game-studio-404/runtime/v1','id':ident,'project':project,'created':__import__('agents').now(),'revisions':revision_info,'assets':assets,'warnings':warnings,'files':{p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*') if p.is_file()},'status':'EXPORTED_NOT_PLAYTESTED'}
        if director is not None: manifest['director']=director
        studio.write_json(out/'manifest.json',manifest); out.rename(target)
    return target


def demo(project,home=studio.HOME):
    """New revisions, original procedural placeholders, no external providers."""
    m=world.template(18,12); m['id']='vestibulo'; m['title']='La estación vacía — Vestíbulo'; m['entities'][1].update(x=16,y=10,ref='anden')
    for y in range(1,10):
        row=m['tiles'][y]; m['tiles'][y]=row[:8]+('D' if y==5 else '#')+row[9:]
    m['entities'] += [{'id':'vigia_1','kind':'enemy','ref':'vigia','x':5,'y':5,'patrol':[[5,3],[5,7]]},{'id':'refugio','kind':'checkpoint','ref':'','x':2,'y':8,'patrol':[]},{'id':'botiquin','kind':'item','ref':'','x':12,'y':7,'patrol':[]}]
    n=world.template(16,12); n['id']='anden'; n['title']='El último andén'; n['entities'] += [{'id':'guardian_1','kind':'boss','ref':'guardian','x':10,'y':7,'patrol':[]},{'id':'refugio','kind':'checkpoint','ref':'','x':2,'y':2,'patrol':[]}]
    a=world.save(project,m,home=home); b=world.save(project,n,home=home); c=combat.save(project,combat.template(),home=home); d=combat.save(project,combat.template('boss'),home=home)
    # Original procedural sounds: deterministic, low amplitude, loopable periodic frequencies.
    import math, struct, wave
    with tempfile.TemporaryDirectory() as tmp:
        sounds={}
        for name,freq,duration in [('ambience',55,2),('tension',110,2),('alert',330,.18)]:
            path=Path(tmp)/(name+'.wav'); rate=16000
            with wave.open(str(path),'wb') as f:
                f.setparams((1,2,rate,0,'NONE','not compressed'))
                values=[]
                for i in range(round(rate*duration)):
                    t=i/rate; envelope=math.sin(math.pi*t/duration)**2 if name=='alert' else .75+.25*math.cos(2*math.pi*t/duration)
                    v=.13*envelope*(math.sin(2*math.pi*freq*t)+.25*math.sin(2*math.pi*2*freq*t))
                    values.append(round(v*32767))
                f.writeframes(struct.pack('<'+'h'*len(values),*values))
            sounds[name]=creative.stage(project,path,'GAME-STUDIO-404 procedural audio demo','Original procedural demo; MIT project license.',home).name
    audio={}
    for key,mr in [('vestibulo',a),('anden',b)]:
        profile=atmosphere.bind(project,atmosphere.template(),mr['id'],home)
        profile['layers'][0]['asset']=sounds['tension']; profile['layers'][1]['asset']=sounds['ambience']; profile['events'][0]['asset']=sounds['alert']
        audio[key]=atmosphere.save(project,profile,home=home)['id']
    return export(project,{'maps':[a['id'],b['id']],'combat':[c['id'],d['id']],'atmosphere':audio,'sprites':{},'player':{'health':120,'damage':20}},rights_reviewed=True,home=home)


def main(argv=None):
    p=argparse.ArgumentParser(description='Game Runtime 404'); s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('export'); a.add_argument('project'); a.add_argument('spec'); a.add_argument('--rights-reviewed',action='store_true'); a=s.add_parser('demo'); a.add_argument('project'); args=p.parse_args(argv)
    try:
        if args.action=='demo': result=demo(args.project)
        else:
            f=Path(args.spec)
            if f.stat().st_size>designer.MAX_BYTES: raise ValueError('Configuración demasiado grande.')
            result=export(args.project,json.loads(f.read_text(encoding='utf-8-sig')),rights_reviewed=args.rights_reviewed)
        print(result); return 0
    except (ValueError,OSError,RuntimeError,KeyError,TypeError) as e: print('ERROR:',e); return 1

if __name__=='__main__': raise SystemExit(main())
