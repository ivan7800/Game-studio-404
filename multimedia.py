"""RC14 production briefs, one-shot MCP requests and local technical reviews."""
import argparse
import hashlib
import json
import re
import struct
import uuid
from pathlib import Path
import creative, studio, asset_studio, atmosphere, ohmygame_bridge as bridge

# Defaults are target specifications, not claims about provider capabilities.
PROFILES={
 'sprite': ('generate_image', 'Personaje original, silueta clara, pixel art nítido, fondo transparente.', {'width':64,'height':64,'columns':1,'rows':1,'alpha':True}),
 'spritesheet': ('generate_image','Fotogramas cronológicos, mismo pivote y escala, sin etiquetas, sin márgenes.', {'width':256,'height':192,'columns':4,'rows':3,'alpha':True}),
 'environment': ('generate_image','Escenario original, arquitectura deliberada, profundidad y lectura de zonas transitables.', {'width':1280,'height':720,'columns':1,'rows':1,'alpha':False}),
 'texture': ('generate_image','Textura original uniforme, repetible por ambos ejes, sin sombras de iluminación.', {'width':512,'height':512,'columns':1,'rows':1,'alpha':False}),
 'cover': ('generate_image','Carátula cinematográfica vertical, composición legible en miniatura, sin logotipos ajenos.', {'width':600,'height':900,'columns':1,'rows':1,'alpha':False}),
 'banner': ('generate_image','Portada cinematográfica horizontal, foco visual y espacio negativo para tipografía.', {'width':1280,'height':720,'columns':1,'rows':1,'alpha':False}),
 'music': ('generate_audio','Música instrumental original, mezcla limpia, bucle natural.', {'duration_s':30,'loop':True}),
 'sfx': ('generate_audio','Efecto sonoro original, ataque y cola definidos, sin saturación.', {'duration_s':2,'loop':False}),
 'model3d': ('generate_3d_asset','Modelo original apto para videojuegos, materiales, UV y escala coherentes.', {'targetPolycount':10000}),
 'video': ('generate_video','Clip original, continuidad visual, sin marcas ni textos añadidos.', {})}

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()).hexdigest()

def plan_dir(project,ident,home=studio.HOME):
    if not isinstance(ident,str) or not re.fullmatch('[a-f0-9]{32}',ident): raise ValueError('ID de plan inválido.')
    p=creative.area(home,project,'multimedia')/ident
    if p.is_symlink() or getattr(p,'is_junction',lambda:False)(): raise ValueError('Plan enlazado.')
    return p

def create(project,profile,description,home=studio.HOME):
    if profile not in PROFILES: raise ValueError('Perfil desconocido.')
    description=creative.required(description,'Dirección',1500)
    tool,direction,target=PROFILES[profile]; target=dict(target)
    prompt=f'{description}\n{direction}\nObjetivo de producción (validar y adaptar después de generar): {json.dumps(target,ensure_ascii=False)}.'
    args={'prompt':prompt}
    if profile in ('music','sfx'):
        args.update(kind='music' if profile=='music' else 'sound-effect',durationSeconds=target['duration_s'],loop=target['loop'])
        if profile=='music': args['instrumental']=True
    if profile=='model3d': args.update(operation='text',targetPolycount=target['targetPolycount'],texture=True)
    ident=uuid.uuid4().hex; folder=plan_dir(project,ident,home);folder.mkdir()
    plan={'schema':1,'id':ident,'project':project,'profile':profile,'target':target,'tool':tool,'args':args,'created':bridge.now()}
    studio.write_json(folder/'plan.json',{'plan':plan,'sha256':digest(plan)})
    studio.write_json(folder/'request.json',args)
    return folder

def load(project,ident,home=studio.HOME):
    path=plan_dir(project,ident,home)/'plan.json'
    if path.is_symlink() or path.stat().st_size>65536: raise ValueError('Plan inválido.')
    r=json.loads(path.read_text(encoding='utf-8'));p=r['plan']
    if r['sha256']!=digest(p) or p['project']!=project or p['id']!=ident or p['profile'] not in PROFILES or p['tool']!=PROFILES[p['profile']][0] or p['target']!=PROFILES[p['profile']][2]: raise ValueError('Plan alterado o incompatible.')
    return p

def submit(config,project,ident,project_id,workspace,overrides=None,*,trust=False,paid=False,home=studio.HOME):
    if not trust or not paid: raise ValueError('Autoriza launcher y costes.')
    p=load(project,ident,home); folder=plan_dir(project,ident,home)
    overrides={} if overrides is None else overrides
    # Model settings only; no node placement, references or prompt replacement.
    allowed={'generate_image':{'imageModel','size','resolution','aspectRatio','params'},'generate_audio':{'model','output'},'generate_3d_asset':{'model','pbr','options'},'generate_video':{'model','aspectRatio','resolution','duration'}}[p['tool']]
    if not isinstance(overrides,dict) or set(overrides)-allowed: raise ValueError('Ajustes de modelo no permitidos.')
    args={**p['args'],**overrides}; args_hash=digest(args)
    bridge.workspace_path(workspace,home)
    # Exclusive durable intent: ambiguous failures require manual reconciliation and a new plan.
    try:
        with (folder/'submission.json').open('x',encoding='utf-8') as f:
            json.dump({'status':'SUBMISSION_INTENT','args_sha256':args_hash,'created':bridge.now(),'project_id':project_id},f)
    except FileExistsError: raise ValueError('Este plan ya tiene un intento; consulta historial MCP. No se reenvía.') from None
    r=bridge.generate(config,project,project_id,workspace,p['tool'],args,trust=True,paid=True,home=home)
    studio.write_json(folder/'submission.json',{'status':r['status'],'args_sha256':args_hash,'receipt':r['id']})
    return r

def review(project,ident,asset_id,home=studio.HOME):
    p=load(project,ident,home); target=p['target']; profile=p['profile']; folder=plan_dir(project,ident,home)
    r=next((x for x in creative.inventory(project,home) if x['id']==asset_id),None)
    if not r or r.get('integrity')!='OK': raise ValueError('Recurso no disponible o alterado.')
    f=creative.area(home,project,'assets')/asset_id/r['asset']; checks=[]; metrics={}
    def check(name,ok): checks.append({'name':name,'status':'PASS' if ok else 'FAIL'})
    def manual(name): checks.append({'name':name,'status':'MANUAL'})
    if p['tool']=='generate_image':
        metrics=asset_studio.analyze(project,asset_id,target['columns'],target['rows'],home)
        check('Dimensiones objetivo', [metrics['width'],metrics['height']]==[target['width'],target['height']]);check('Celdas no vacías',not any(x['empty'] for x in metrics['frames']))
        if target['alpha']: check('Alpha transparente presente',metrics['transparent_pixels']>0)
        manual('Coherencia visual, silueta, composición y escala dentro del juego')
        if profile=='spritesheet': manual('Pivote, continuidad y ritmo de los fotogramas')
        if profile=='texture': manual('Costuras y repetición de textura')
    elif p['tool']=='generate_audio':
        metrics=atmosphere.analyze(project,asset_id,home)
        if metrics['status']=='PCM_ANALYZED':
            check('Duración ±10 %',abs(metrics['duration_s']-target['duration_s'])<=target['duration_s']*.1)
            check('Sin muestras a escala completa',metrics['full_scale_samples']==0);check('Señal no silenciosa',metrics['peak_dbfs'] is not None)
            if target['loop']: manual('Bucle sin clic audible; delta disponible, no certifica continuidad')
        else: manual('Decodificar audio comprimido y medir duración y niveles')
        manual('Escucha, mezcla, originalidad y derechos')
    elif p['tool']=='generate_3d_asset':
        if f.suffix!='.glb': raise ValueError('Se requiere GLB.')
        data=f.read_bytes()
        if len(data)>creative.MAX_BYTES or hashlib.sha256(data).hexdigest()!=r['sha256']: raise ValueError('GLB alterado.')
        if len(data)<20: raise ValueError('GLB truncado.')
        magic,version,length,chunk,kind=struct.unpack_from('<4sIIII',data)
        if magic!=b'glTF' or version!=2 or length!=len(data) or kind!=0x4e4f534a or chunk%4 or 20+chunk>length: raise ValueError('Cabecera o JSON GLB inválidos.')
        doc=json.loads(data[20:20+chunk].decode('utf-8')); check('glTF 2.0',doc.get('asset',{}).get('version')=='2.0');check('Contiene mallas',bool(doc.get('meshes')))
        check('Sin URI externas',not any('uri' in x and not x['uri'].startswith('data:') for k in ('buffers','images') for x in doc.get(k,[])))
        metrics={'meshes':len(doc.get('meshes',[])),'animations':len(doc.get('animations',[])),'targetPolycount':target['targetPolycount']}
        manual('Validación glTF completa, polígonos, UV, rig, materiales y rendimiento')
    else:
        if f.suffix not in ('.mp4','.webm'): raise ValueError('Se requiere MP4 o WebM.')
        manual('Decodificar vídeo; duración, resolución, fotogramas, audio y continuidad')
    manual('Confirmar procedencia, licencia y uso comercial')
    result={'schema':1,'plan':ident,'asset':asset_id,'asset_sha256':r['sha256'],'metrics':metrics,'checks':checks,'status':'TECHNICAL_FAIL' if any(c['status']=='FAIL' for c in checks) else 'MANUAL_REVIEW_REQUIRED','created':bridge.now(),'release_approved':False}
    dest=folder/'reviews'/f'{uuid.uuid4().hex}.json';studio.write_json(dest,result);return result

def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='action',required=True)
    a=sub.add_parser('create');a.add_argument('project');a.add_argument('profile',choices=PROFILES);a.add_argument('description')
    a=sub.add_parser('review');a.add_argument('project');a.add_argument('plan');a.add_argument('asset')
    a=sub.add_parser('submit');a.add_argument('config');a.add_argument('project');a.add_argument('plan');a.add_argument('--project-id',required=True);a.add_argument('--workspace',required=True);a.add_argument('--settings');a.add_argument('--trust-launcher',action='store_true');a.add_argument('--allow-paid',action='store_true')
    a=ap.parse_args()
    try:
        if a.action=='create': out=str(create(a.project,a.profile,a.description))
        elif a.action=='review': out=review(a.project,a.plan,a.asset)
        else: out=submit(a.config,a.project,a.plan,a.project_id,a.workspace,json.loads(Path(a.settings).read_text(encoding='utf-8')) if a.settings else None,trust=a.trust_launcher,paid=a.allow_paid)
        print(json.dumps(out,ensure_ascii=False,indent=2))
    except (ValueError,OSError,RuntimeError,KeyError) as e: ap.exit(1,f'ERROR: {e}\n')
if __name__=='__main__':main()
