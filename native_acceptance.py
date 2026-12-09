"""RC10 real integration acceptance: existing Release bridge/editor, no gameplay or publishing."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import native_build as build
import native_components as components
import native_horror as horror
import native_media as media
import native_narrative as narrative
import native_project_exchange as exchange
import native_quality as quality
import native_world as world
from native_engine import Engine

def require(ok,msg):
    if not ok:raise ValueError(msg)

def _project(folder,name,p):
    dest=folder/(name+'.json')
    raw=json.dumps(p,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')
    require(len(raw)<=16*1024*1024,'Proyecto fuera de límite')
    with dest.open('xb') as f:f.write(raw)
    return dest

def _validate(engine,path,count):
    d=engine.validate(path,trusted=True)['data']
    require(d.get('scene_count')==count and d.get('project_schema')==1 and
            d.get('scope')=='schema_and_referenced_assets_only' and d.get('playthrough_verified') is False,
            'Respuesta bridge de validación incompatible')
    return d

def _case(report,name,fn):
    try:
        detail=fn()
        report['cases'].append({'name':name,'status':'PASS','detail':detail})
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,RecursionError,subprocess.SubprocessError) as e:
        report['cases'].append({'name':name,'status':'FAIL','reason':str(e)})
        raise

def run(engine,parent,*,trusted=False):
    build.authorized(trusted)
    out=build.evidence(parent,engine,'acceptance-native')
    report={'schema':1,'kind':'native-integration-acceptance','status':'BLOCKED','cases':[],
            'manual_gates':list(quality.GATES),'scope':'real local bridge, package and static assets; no gameplay or GUI'}
    try:
        ident=quality.source_identity(engine.root);report['identity']=ident
        require(ident['lock_sha256'] is not None,'Cargo.lock revisado requerido')
        require(engine.profile=='release','Usa el motor Release')
        report['bridge']=build.binary_info(engine.bridge)
        report['editor']=build.binary_info(engine.editor)
        def connect():
            return engine.connect(trusted=True)
        _case(report,'real-bridge-handshake',connect)
        def showcase():
            p=out/'showcase.json'
            engine.create(p,showcase=True,trusted=True)
            return _validate(engine,p,5)
        _case(report,'real-showcase',showcase)
        def demo():
            p=out/'demo.json'
            engine.create(p,trusted=True)
            return _validate(engine,p,3)
        _case(report,'real-demo',demo)
        for theme in ('archive','bunker','dungeon'):
            for count in (2,3,4):
                name=f'world-{theme}-{count}'
                def check_world(theme=theme,count=count,name=name):
                    p,_=exchange.convert(world.rooms(count,theme=theme),wall_height=4.0)
                    dest=_project(out,name,p)
                    return _validate(engine,dest,1)
                _case(report,name,check_world)
        for name in horror.PRESETS:
            for count in (2,3,4):
                for threats in (False,True):
                    label=f'horror-{name}-{count}-{int(threats)}'
                    def check_horror(name=name,count=count,threats=threats,label=label):
                        p,_=horror.generate(name,count,threats=threats)
                        return _validate(engine,_project(out,label,p),1)
                    _case(report,label,check_horror)
        def material():
            p,_=exchange.convert(world.rooms(2))
            p=media.material_variant(p,0,1,.25,.65)
            return _validate(engine,_project(out,'material',p),1)
        _case(report,'material-variant',material)
        def dialogue():
            p,_=horror.generate('cosmic',2,threats=True)
            enemy=next(o['id'] for o in p['scenes'][0]['objects'] if o['kind']=='Enemy')
            patch=narrative.mission_patch(enemy,0,'Revisa el archivo','La señal continúa.')
            p,_=narrative.apply(p,0,patch)
            return _validate(engine,_project(out,'dialogue',p),1)
        _case(report,'narrative-variant',dialogue)
        def malformed():
            p,_=exchange.convert(world.rooms(2));p['schema']=99
            path=_project(out,'invalid-schema',p)
            try:engine.validate(path,trusted=True)
            except ValueError as exc:
                require(str(exc).startswith('Bridge rechazado (exit '),'No se pudo confirmar rechazo del bridge')
                return {'rejected':True,'scope':'invalid project schema'}
            raise ValueError('El bridge aceptó un schema inválido')
        _case(report,'reject-invalid-schema',malformed)
        for mode,sound,count in (('scene',False,1),('campaign',True,5)):
            def pack(mode=mode,sound=sound,count=count):
                cfg=build.settings('Acceptance 404','0.1.0',1280,720,False,sound)
                dest=out/('package-'+mode)
                r=build.pack(engine,out/'showcase.json',dest,out,cfg,mode,trusted=True)
                require(r['status']=='PACKAGE_CHECKS_PASSED','Exportación bloqueada: '+str(r.get('reason','sin detalle')))
                v=build.verify(engine,dest,Path(r['evidence'])/'report.json',trusted=True)
                d=v['inventory']['bridge_validation']
                require(d.get('scene_count')==count and d.get('settings')==cfg,'Contenido de paquete inesperado')
                require(v['status']=='PACKAGE_HASHES_MATCH','Hashes no verificados')
                require(sound or not any(k.startswith('assets/audio/') for k in v['inventory']['files']),'Audio presente con sonido desactivado')
                return {'report':r['evidence'],'scene_count':count,'file_count':len(v['inventory']['files']),
                        'verified_hashes':True,'playthrough_verified':False}
            _case(report,'real-export-'+mode,pack)
        require(quality.source_identity(engine.root)==ident,'Fuentes o lockfile cambiaron durante aceptación')
        require(build.binary_info(engine.bridge)==report['bridge'] and build.binary_info(engine.editor)==report['editor'],'Binarios cambiaron durante aceptación')
        report['status']='REAL_BRIDGE_AND_PACKAGE_CHECKS_PASSED'
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,RecursionError,subprocess.SubprocessError) as exc:
        report['reason']=str(exc)
        if report['cases']:report['status']='FAILED'
    report['passed']=sum(c['status']=='PASS' for c in report['cases'])
    report['expected_cases']=35
    return build.write_report(out,report)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine',required=True)
    p.add_argument('--output',required=True,help='Existing external directory')
    p.add_argument('--trust-engine',action='store_true',help='Authorize local trusted bridge execution')
    a=p.parse_args(argv)
    try:
        r=run(Engine(a.engine),a.output,trusted=a.trust_engine)
    except (ValueError,OSError) as exc:
        print('ERROR: '+str(exc));return 1
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return 0 if r['status']=='REAL_BRIDGE_AND_PACKAGE_CHECKS_PASSED' and r['passed']==r['expected_cases'] else 1

if __name__=='__main__':raise SystemExit(main())
