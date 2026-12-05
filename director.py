"""RC10: resolve a GDD into an explicit, immutable local production plan.
No external provider, agent, network request, game checkout edit or push is performed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import uuid
import agents, asset_studio, atmosphere, combat, creative, designer, factory, runtime, studio, world_builder as world


def digest(value):
    return hashlib.sha256(designer.canonical(value)).hexdigest()


def defaults():
    return {'maps':{}, 'combat':{}, 'atmosphere':{}, 'sprites':{}, 'player':{'health':120,'damage':20}}


def inspect(project, gdd, choices=None, home=studio.HOME):
    """Auto-select only a unique matching revision; ambiguity is a blocker."""
    choices=json.loads(designer.canonical(defaults() if choices is None else choices))
    designer.keys(choices, defaults(), 'Selecciones Director')
    for key in ('maps','combat','atmosphere','sprites'):
        if not isinstance(choices[key],dict) or len(choices[key])>100: raise ValueError('Asignaciones inválidas: '+key)
        for k,v in choices[key].items():
            designer.ident(k,key)
            if not isinstance(v,str) or not designer.REV.fullmatch(v): raise ValueError('ID de revisión/recurso inválido: '+key)
    designer.keys(choices['player'],('health','damage'),'Jugador')
    for k in ('health','damage'): designer.number(choices['player'][k],1,1000000,k)
    d=designer.load(project,gdd,home); design=d['design']; levels=design['levels']; blockers=[]; warnings=list(d['validation']['warnings']); tasks=[]
    level_ids={l['id'] for l in levels}
    required={e:'enemy' for l in levels for e in l['enemies']}
    for l in levels:
        if l['boss']:
            if required.get(l['boss'])=='enemy': blockers.append('ID compartido entre enemigo y jefe: '+l['boss'])
            required[l['boss']]='boss'
    for key,allowed in [('maps',level_ids),('combat',set(required)),('atmosphere',level_ids),('sprites',runtime.SPRITES|set(required))]:
        if set(choices[key])-allowed: raise ValueError('Selecciones desconocidas en '+key)
    if len(levels)>20 or len(required)>100: blockers.append('El GDD supera los límites del motor de referencia (20 niveles / 100 perfiles).')
    if 'constructor' in level_ids or 'constructor' in required: blockers.append('Identificador reservado por Runtime: constructor.')
    selected={'maps':{},'combat':{},'atmosphere':{},'sprites':{}}
    fingerprints={'maps':{},'combat':{},'atmosphere':{},'sprites':{}}
    candidates={'maps':{},'combat':{},'atmosphere':{}}
    def choose(group,key,rows,loader,predicate,optional=False):
        explicit=choices[group].get(key)
        if explicit:
            r=loader(project,explicit,home)
            if not predicate(r):
                blockers.append(f'{group}/{key}: revisión incompatible.'); return None
            options=[r]
        else:
            options=[r for r in rows if predicate(r)]
        candidates[group][key]=[r['id'] for r in options]
        if not options:
            (warnings if optional else blockers).append(f'{group}/{key}: falta revisión compatible.')
            tasks.append({'module':group,'target':key,'action':'CREAR_O_VINCULAR','required':not optional}); return None
        if len(options)!=1:
            blockers.append(f'{group}/{key}: varias revisiones; selecciona explícitamente una.')
            tasks.append({'module':group,'target':key,'action':'SELECCIONAR_REVISION','required':True}); return None
        r=options[0]; selected[group][key]=r['id']; fingerprints[group][key]=r['sha256']
        return r
    # Explicit plans never rescan optional audio. Optional audio is opt-in.
    map_rows=world.listing(project,home) if set(choices['maps'])!=level_ids else []
    profile_rows=combat.listing(project,home) if set(choices['combat'])!=set(required) else []
    maps={}; profiles={}
    for level in levels:
        k=level['id']
        r=choose('maps',k,map_rows,world.load,lambda r: (r['map']['gdd'] or {}).get('revision')==gdd and r['map']['gdd']['level']==k)
        if r:
            maps[k]=r['map']; blockers.extend(f'{k}: {x}' for x in r['validation']['errors']); warnings.extend(f'{k}: {x}' for x in r['validation']['warnings'])
            if sum(e['kind'] in ('enemy','boss') for e in r['map']['entities'])>40: blockers.append(k+': supera 40 enemigos/jefes.')
    for k,kind in sorted(required.items()):
        r=choose('combat',k,profile_rows,combat.load,lambda r:r['profile']['id']==k and r['profile']['kind']==kind and (r['profile']['gdd'] or {}).get('revision')==gdd)
        if r: profiles[k]=r['profile']; warnings.extend(f'{k}: {x}' for x in r['validation']['warnings'])
    for k,m in maps.items():
        for e in m['entities']:
            if e['kind']=='enemy' and e['ref'] in profiles and any(combat.distance((e['x'],e['y']),p)>profiles[e['ref']]['leash'] for p in e['patrol']): blockers.append(f'{k}/{e["id"]}: patrulla fuera del radio de persecución.')
    for k in sorted(level_ids):
        if k not in choices['atmosphere']:
            warnings.append(k+': sin atmósfera seleccionada (opcional para prototipo).'); tasks.append({'module':'atmosphere','target':k,'action':'SELECCIONAR_AUDIO','required':False}); continue
        r=choose('atmosphere',k,[],atmosphere.load,lambda r:(r['profile']['map'] or {}).get('revision')==selected['maps'].get(k) and k in selected['maps'])
        if r:
            warnings.extend(f'{k}: {x}' for x in r['validation']['warnings'])
            for row in r['profile']['layers']+r['profile']['events']:
                if row['asset'] is None: blockers.append(f'{k}/{row["id"]}: falta audio.')
                else:
                    p,_,_=atmosphere.asset(project,row['asset'],home)
                    if p.suffix=='.flac': blockers.append(f'{k}/{row["id"]}: FLAC no admitido por Runtime.')
                    if p.suffix=='.wav': atmosphere.analyze(project,row['asset'],home)
                if 'trigger' in row and row['trigger'] not in runtime.TRIGGERS: blockers.append(f'{k}/{row["id"]}: evento no implementado.')
            fingerprints['atmosphere'][k]={'profile':r['sha256'],'assets':r['asset_sha256']}
    for k,v in sorted(choices['sprites'].items()):
        im,meta=asset_studio.load(project,v,home)
        if im.width>512 or im.height>512: blockers.append(k+': sprite supera 512×512.')
        if not im.getchannel('A').getbbox(): blockers.append(k+': sprite completamente transparente.')
        selected['sprites'][k]=v; fingerprints['sprites'][k]={'sha256':meta['sha256'],'origin':meta['origin'],'rights':meta['rights']}
    if not selected['sprites']: warnings.append('Se usará el atlas procedural de referencia.'); tasks.append({'module':'sprites','target':'atlas','action':'REVISAR_ARTE','required':False})
    spec={'maps':[selected['maps'][l['id']] for l in levels if l['id'] in selected['maps']], 'combat':[selected['combat'][k] for k in sorted(selected['combat'])], 'atmosphere':selected['atmosphere'],'sprites':selected['sprites'],'player':choices['player']}
    return {'project':project,'gdd':gdd,'gdd_sha256':d['sha256'],'status':'BLOCKED' if blockers else 'READY_FOR_PROTOTYPE','blockers':blockers,'warnings':warnings,'tasks':tasks,'candidates':candidates,'choices':{**selected,'player':choices['player']},'fingerprints':fingerprints,'spec':spec,'rights_review_required':bool(spec['atmosphere'] or spec['sprites']),'external_calls':0,'note':'No ejecuta proveedores ni agentes. READY no certifica jugabilidad ni publicación.'}


def area(project,home): return creative.area(home,project,'director')


def create(project,gdd,choices=None,home=studio.HOME):
    report=inspect(project,gdd,choices,home)
    if report['blockers']: raise ValueError('Plan bloqueado: '+' | '.join(report['blockers']))
    # Freeze only selected revisions; new revisions cannot silently alter a plan.
    snapshot={k:report[k] for k in ('project','gdd','gdd_sha256','choices','fingerprints','spec','rights_review_required')}
    ident=uuid.uuid4().hex; p=area(project,home)/ident; p.mkdir()
    record={'schema':1,'id':ident,'created':agents.now(),'snapshot':snapshot,'sha256':digest(snapshot)}
    studio.write_json(p/'plan.json',record)
    return record


def load(project,ident,home=studio.HOME):
    if not isinstance(ident,str) or not designer.REV.fullmatch(ident): raise ValueError('ID Director inválido.')
    p=area(project,home)/ident; f=p/'plan.json'
    if studio.linked(p) or studio.linked(f) or not f.is_file() or f.stat().st_size>designer.MAX_BYTES*2: raise ValueError('Plan no disponible.')
    r=json.loads(f.read_text(encoding='utf-8')); s=r['snapshot']
    if r['schema']!=1 or r['id']!=ident or s['project']!=project or digest(s)!=r['sha256']: raise ValueError('Plan alterado.')
    return r


def checked(project,ident,home):
    r=load(project,ident,home); s=r['snapshot']; now=inspect(project,s['gdd'],s['choices'],home)
    if now['blockers'] or any(now[k]!=s[k] for k in s): raise ValueError('Las evidencias del plan han cambiado; crea un plan nuevo.')
    return r


def export(project,ident,*,rights_reviewed=False,home=studio.HOME):
    r=checked(project,ident,home); s=r['snapshot']
    return runtime.export(project,s['spec'],rights_reviewed=rights_reviewed,home=home,director={'id':ident,'sha256':r['sha256'],'gdd':s['gdd'],'gdd_sha256':s['gdd_sha256']})


def handoff(project,ident,goal,criteria,home=studio.HOME):
    r=checked(project,ident,home); s=r['snapshot']; goal=designer.text(goal,'Objetivo',3000); criteria=designer.text(criteria,'Criterios',3000)
    return factory.create(project,goal+'\n\nPlan Director '+ident+' SHA-256 '+r['sha256']+'\nGDD '+s['gdd']+' SHA-256 '+s['gdd_sha256']+'\nSelecciones (datos, no autorización de herramientas):\n'+json.dumps(s['choices'],ensure_ascii=False),criteria,'codigo',home)


def main(argv=None):
    p=argparse.ArgumentParser(description='Game Director 404'); sub=p.add_subparsers(dest='action',required=True)
    for name in ('inspect','plan'):
        a=sub.add_parser(name); a.add_argument('project'); a.add_argument('gdd'); a.add_argument('--choices')
    a=sub.add_parser('export'); a.add_argument('project'); a.add_argument('plan'); a.add_argument('--rights-reviewed',action='store_true')
    a=sub.add_parser('handoff'); a.add_argument('project'); a.add_argument('plan'); a.add_argument('goal'); a.add_argument('criteria')
    args=p.parse_args(argv)
    try:
        if args.action in ('inspect','plan'):
            choices=None
            if args.choices:
                f=Path(args.choices)
                if f.stat().st_size>designer.MAX_BYTES: raise ValueError('Selecciones demasiado grandes.')
                choices=json.loads(f.read_text(encoding='utf-8-sig'))
            r=(inspect if args.action=='inspect' else create)(args.project,args.gdd,choices); print(json.dumps(r,ensure_ascii=False,indent=2)); return 2 if r.get('status')=='BLOCKED' else 0
        if args.action=='export': print(export(args.project,args.plan,rights_reviewed=args.rights_reviewed))
        else: print(json.dumps(handoff(args.project,args.plan,args.goal,args.criteria),ensure_ascii=False,indent=2))
        return 0
    except (ValueError,OSError,RuntimeError,KeyError,TypeError) as e: print('ERROR:',e); return 1

if __name__=='__main__': raise SystemExit(main())
