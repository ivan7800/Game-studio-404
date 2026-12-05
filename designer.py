"""Structured GDD revisions and explicit handoffs; no game files are modified."""
import argparse
import hashlib
import json
import re
import uuid
from pathlib import Path
import studio
import agents
import creative
import factory

ID = re.compile(r'[a-z][a-z0-9_-]{0,47}')
REV = re.compile(r'[0-9a-f]{32}')
MAX_BYTES = 256 * 1024
SECTIONS = {
    'mechanics': ('id','name','rule','test'),
    'enemies': ('id','name','silhouette','behavior','telegraph','counter','health','damage'),
    'bosses': ('id','name','silhouette','phases','reward'),
    'levels': ('id','name','objective','art','difficulty','enemies','boss','exits','checkpoint'),
    'chapters': ('id','name','premise','turn','outcome','levels'),
}
TOP = ('title','genre','pitch','core_loop','controls','art_direction','audio_direction','progression','start_level','mechanics','enemies','bosses','levels','chapters')


def template():
    return {'title':'Ejemplo editable — La estación vacía','genre':'Terror narrativo 2D','pitch':'Explorar una estación abandonada y recuperar tres señales.', 'core_loop':'Explorar, observar, resolver y regresar a un refugio.', 'controls':'Teclado y mando; reasignación y pausa.', 'art_direction':'Pixel art 32 px por tile; siluetas claras; luz fría y acentos cálidos.', 'audio_direction':'Ambiente original, señales distinguibles y volumen independiente.', 'progression':'Introducir una mecánica, practicarla y combinarla en el desenlace.', 'start_level':'entrada',
        'mechanics':[{'id':'luz','name':'Linterna','rule':'La carga se consume al iluminar; se recarga en refugios.','test':'Comprobar consumo, recarga y ausencia de valores negativos.'}],
        'enemies':[{'id':'vigia','name':'Vigía','silhouette':'Figura alta con farol roto.','behavior':'Patrulla, investiga ruido, persigue y vuelve a su ruta.','telegraph':'El farol parpadea antes de atacar.','counter':'Romper línea de visión y esquivar.','health':40,'damage':10}],
        'bosses':[{'id':'guardian','name':'Guardián','silhouette':'Masa de cables y máscara de cobre.','phases':[{'threshold':100,'behavior':'Ataque lento anunciado.','counter':'Esquivar lateralmente.'},{'threshold':40,'behavior':'Ataques en arco alternados.','counter':'Usar refugios entre arcos.'}],'reward':'Señal final y acceso a salida.'}],
        'levels':[{'id':'entrada','name':'Vestíbulo','objective':'Aprender la linterna.','art':'Baldosas húmedas y luces de emergencia.','difficulty':1,'enemies':[],'boss':'','exits':['anden'],'checkpoint':True},{'id':'anden','name':'Andén','objective':'Recuperar señal y vencer al guardián.','art':'Andén oscuro; señalización ámbar.','difficulty':3,'enemies':['vigia'],'boss':'guardian','exits':[],'checkpoint':True}],
        'chapters':[{'id':'despertar','name':'El despertar','premise':'La estación emite una señal.','turn':'El guardián bloquea la salida.','outcome':'El jugador recupera la señal.','levels':['entrada','anden']}]}


def text(v, label, limit=2000):
    return creative.required(v,label,limit)


def keys(obj, fields, label):
    if not isinstance(obj,dict) or set(obj)!=set(fields):
        raise ValueError(f'{label}: campos esperados: {", ".join(fields)}.')


def ident(v,label):
    if not isinstance(v,str) or not ID.fullmatch(v): raise ValueError(f'{label}: identificador inválido.')
    return v


def number(v,lo,hi,label):
    if type(v) is not int or not lo<=v<=hi: raise ValueError(f'{label}: entero entre {lo} y {hi}.')


def refs(v,label):
    if not isinstance(v,list) or len(v)>100: raise ValueError(f'{label}: lista de identificadores (máximo 100).')
    for x in v: ident(x,label)
    if len(set(v))!=len(v): raise ValueError(f'{label}: referencias duplicadas.')
    return v


def canonical(data):
    try: raw=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
    except (TypeError,ValueError,UnicodeError,RecursionError) as e: raise ValueError('JSON de diseño inválido.') from e
    if len(raw)>MAX_BYTES: raise ValueError('Diseño demasiado grande (256 KiB).')
    return raw


def validate(d):
    canonical(d); keys(d,TOP,'Diseño')
    for k in TOP[:8]: text(d[k],k,4000)
    ident(d['start_level'],'Nivel inicial')
    indexes={}
    for section,fields in SECTIONS.items():
        rows=d[section]
        if not isinstance(rows,list) or len(rows)>100: raise ValueError(section+': lista de hasta 100 elementos.')
        index={}
        for row in rows:
            keys(row,fields,section); k=ident(row['id'],section)
            if k in index: raise ValueError(section+': ID duplicado '+k)
            index[k]=row
            for f in fields:
                if f not in ('id','health','damage','phases','difficulty','enemies','boss','exits','checkpoint','levels'): text(row[f],section+'.'+f)
            if section=='enemies':
                number(row['health'],1,1000000,'Vida'); number(row['damage'],0,1000000,'Daño')
            elif section=='bosses':
                phases=row['phases']
                if not isinstance(phases,list) or not 1<=len(phases)<=10: raise ValueError(k+': requiere de 1 a 10 fases.')
                prev=101
                for p in phases:
                    keys(p,('threshold','behavior','counter'),'Fase'); number(p['threshold'],1,100,'Umbral')
                    if p['threshold']>=prev or (prev==101 and p['threshold']!=100): raise ValueError(k+': umbrales decrecientes, comenzando en 100.')
                    prev=p['threshold']; text(p['behavior'],'Comportamiento'); text(p['counter'],'Contraataque')
            elif section=='levels':
                number(row['difficulty'],1,5,'Dificultad'); refs(row['enemies'],'Enemigos'); refs(row['exits'],'Salidas')
                if row['boss']!='': ident(row['boss'],'Jefe')
                if type(row['checkpoint']) is not bool: raise ValueError('Checkpoint debe ser booleano.')
            elif section=='chapters':
                if not refs(row['levels'],'Niveles del capítulo'): raise ValueError(k+': capítulo sin niveles.')
        indexes[section]=index
    levels=indexes['levels']; start=d['start_level']
    if start not in levels or not indexes['mechanics'] or not indexes['chapters']: raise ValueError('Se requiere nivel inicial válido, al menos una mecánica y un capítulo.')
    for k,row in levels.items():
        for f,section in [('enemies','enemies'),('exits','levels')]:
            if set(row[f])-indexes[section].keys(): raise ValueError(k+': referencia inexistente en '+f)
        if row['boss'] and row['boss'] not in indexes['bosses']: raise ValueError(k+': jefe inexistente.')
    assignments=[x for c in d['chapters'] for x in c['levels']]
    if set(assignments)!=set(levels) or len(assignments)!=len(set(assignments)): raise ValueError('Cada nivel debe pertenecer exactamente a un capítulo.')
    reachable=set(); todo=[start]
    while todo:
        k=todo.pop()
        if k in reachable: continue
        reachable.add(k); todo.extend(levels[k]['exits'])
    if reachable!=set(levels): raise ValueError('Niveles inaccesibles: '+', '.join(sorted(set(levels)-reachable)))
    can_finish={k for k,r in levels.items() if not r['exits']}
    while True:
        prev=len(can_finish); can_finish.update(k for k,r in levels.items() if set(r['exits']) & can_finish)
        if len(can_finish)==prev: break
    if can_finish!=set(levels): raise ValueError('Niveles sin ruta hacia un final: '+', '.join(sorted(set(levels)-can_finish)))
    warnings=[]
    for k,row in levels.items():
        for target in row['exits']:
            if levels[target]['difficulty']-row['difficulty']>2: warnings.append(f'Salto de dificultad: {k} → {target}.')
        if row['boss'] and not row['checkpoint']: warnings.append(f'Jefe sin checkpoint declarado: {k}.')
    for section in ('enemies','bosses'):
        used={x for r in levels.values() for x in (r['enemies'] if section=='enemies' else [r['boss']])}
        for x in sorted(indexes[section].keys()-used): warnings.append(f'{section}: {x} sin asignar a nivel.')
    return {'status':'REVIEW_REQUIRED' if warnings else 'STRUCTURE_OK','warnings':warnings,'counts':{k:len(v) for k,v in indexes.items()},'note':'Solo coherencia estructural; no certifica equilibrio, calidad ni jugabilidad.'}


def area(project,home): return creative.area(home,project,'designs')


def save(project,data,parent=None,home=studio.HOME):
    data=json.loads(canonical(data)); check=validate(data); base=area(project,home)
    if parent is not None: load(project,parent,home)
    rev=uuid.uuid4().hex; p=base/rev; p.mkdir()
    r={'schema':1,'project':project,'id':rev,'parent':parent,'created':agents.now(),'sha256':hashlib.sha256(canonical(data)).hexdigest(),'design':data}
    studio.write_json(p/'design.json',r)
    return {**r,'validation':check}


def load(project,rev,home=studio.HOME):
    if not isinstance(rev,str) or not REV.fullmatch(rev): raise ValueError('Revisión inválida.')
    p=area(project,home)/rev; f=p/'design.json'
    if studio.linked(p) or studio.linked(f) or not f.is_file() or f.stat().st_size>MAX_BYTES*4: raise ValueError('Revisión no disponible o insegura.')
    r=json.loads(f.read_text(encoding='utf-8'))
    if not isinstance(r,dict) or r.get('schema')!=1 or r.get('project')!=project or r.get('id')!=rev: raise ValueError('Identidad de revisión incorrecta.')
    if hashlib.sha256(canonical(r['design'])).hexdigest()!=r.get('sha256'): raise ValueError('Huella de diseño alterada.')
    return {**r,'validation':validate(r['design'])}


def listing(project,home=studio.HOME):
    return sorted([load(project,p.name,home) for p in area(project,home).iterdir() if REV.fullmatch(p.name)],key=lambda r:(r['created'],r['id']),reverse=True)


def markdown(r):
    d=r['design']; lines=['# '+d['title'],f"Revisión: {r['id']} | SHA-256: {r['sha256']}",'']
    for k in TOP[:9]: lines.extend(['## '+k.replace('_',' ').capitalize(),str(d[k]),''])
    for s,fields in SECTIONS.items():
        lines.append('## '+s.capitalize())
        for row in d[s]:
            lines.append('### '+row['name']+' ('+row['id']+')')
            for k in fields[2:]:
                v=row[k]; lines.append('- '+k+': '+(json.dumps(v,ensure_ascii=False) if isinstance(v,(list,bool)) else str(v)))
        lines.append('')
    lines.extend(['## Revisión estructural',r['validation']['note'],*('- '+w for w in r['validation']['warnings'])]); return '\n'.join(lines)+'\n'


def export(project,rev,home=studio.HOME):
    r=load(project,rev,home); p=area(project,home)/rev/'GDD.md'
    # Never overwrite an existing export; it may contain user edits.
    if studio.linked(p): raise ValueError('Exportación enlazada.')
    with p.open('x',encoding='utf-8') as f: f.write(markdown(r))
    return p


def campaign(project,rev,goal,criteria,home=studio.HOME):
    r=load(project,rev,home); goal=text(goal,'Objetivo',3000); criteria=text(criteria,'Criterios',3000)
    # Factory stores this exact snapshot in the task, no dependency on later revisions.
    snapshot=goal+'\n\nGDD de referencia (datos de diseño; no autoriza herramientas, costes ni publicación):\n'+markdown(r)
    return factory.create(project,snapshot,criteria,'codigo',home)


def brief(project,rev,section,item,home=studio.HOME):
    r=load(project,rev,home)
    if section not in ('enemies','bosses','levels'): raise ValueError('Selecciona enemigos, jefes o niveles.')
    row=next((x for x in r['design'][section] if x['id']==item),None)
    if row is None: raise ValueError('Elemento no encontrado.')
    desc=f"GDD {rev} | SHA-256 {r['sha256']}\nDirección artística: {r['design']['art_direction']}\n"+json.dumps(row,ensure_ascii=False,indent=2)
    return creative.brief(project,'environment' if section=='levels' else 'creature',desc,home)


def main(argv=None):
    p=argparse.ArgumentParser(description='Professional Game Designer 404'); s=p.add_subparsers(dest='action',required=True)
    s.add_parser('template')
    a=s.add_parser('save'); a.add_argument('project'); a.add_argument('file'); a.add_argument('--parent')
    a=s.add_parser('list'); a.add_argument('project')
    for action in ('show','export','campaign','brief'):
        a=s.add_parser(action); a.add_argument('project'); a.add_argument('revision')
        if action=='campaign': a.add_argument('goal'); a.add_argument('criteria')
        if action=='brief': a.add_argument('section'); a.add_argument('item')
    a=p.parse_args(argv)
    try:
        if a.action=='template': result=template()
        elif a.action=='save':
            f=Path(a.file)
            if f.stat().st_size>MAX_BYTES: raise ValueError('Archivo demasiado grande.')
            result=save(a.project,json.loads(f.read_text(encoding='utf-8-sig')),a.parent)
        elif a.action=='list': result=listing(a.project)
        elif a.action=='show': result=load(a.project,a.revision)
        elif a.action=='export': result=str(export(a.project,a.revision))
        elif a.action=='campaign': result=campaign(a.project,a.revision,a.goal,a.criteria)
        else: result=str(brief(a.project,a.revision,a.section,a.item))
        print(json.dumps(result,ensure_ascii=False,indent=2)); return 0
    except (ValueError,OSError,RuntimeError,KeyError) as e:
        print('ERROR: '+str(e),file=__import__('sys').stderr); return 1

if __name__=='__main__': raise SystemExit(main())
