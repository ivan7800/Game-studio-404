"""GAME-STUDIO-404: local project control, no dependencies beyond Python and Git."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import webbrowser

VERSION = '3.3.0-rc.1'
ENGINE_COMMIT = '12f7e671c7db48ec2e55f2d1d1e81435d21e82ed'
UPSTREAM = 'https://github.com/WhiteTowerAI/ohmygame.git'
HOME = Path(os.environ.get('GAME_STUDIO_HOME', str(Path.home() / 'GAME-STUDIO-404'))).expanduser().resolve()
MEDIA = {'.png','.jpg','.jpeg','.webp','.gif','.svg','.wav','.ogg','.mp3','.flac','.glb','.gltf','.obj','.fbx','.mp4','.webm'}
SKIP = {'.git','node_modules','.venv','venv','dist','build','.runtime','.data','__pycache__'}
REPOS = ['AFTERLIGHT-404','DEAD-CABIN-404','Blackthorn-404','SANITY-404','INNSMOUTH-404','DUNGEON-404','DRIVE-THE-SUNSET','NAMELESS-404','Pocket-404-DX','MUTATION-404','WORLD-404','Motion-404','Marea-hueca']

def valid_name(name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',name) or re.fullmatch(r'(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])',name):
        raise ValueError('Nombre de proyecto inválido.')
    return name

def repo_url(url):
    if not re.fullmatch(r'https://github\.com/[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+(?:\.git)?',url) or url.rsplit('/',1)[1] in ('.','..','.git'):
        raise ValueError('Usa una URL HTTPS de un repositorio GitHub, sin credenciales.')
    return url

def write_json(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=path.parent,delete=False) as f:
            tmp=Path(f.name)
            json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
        os.replace(tmp,path)
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)

def catalog(home=HOME):
    p=home/'catalog.json'
    if p.exists():
        data=json.loads(p.read_text(encoding='utf-8'))
        if not isinstance(data,dict) or not all(isinstance(k,str) and isinstance(v,str) for k,v in data.items()):
            raise ValueError('Catálogo inválido; no se ha sobrescrito.')
        for k,v in data.items():
            valid_name(k)
            if v: repo_url(v)
        if len({k.casefold() for k in data})!=len(data): raise ValueError("Catálogo con nombres ambiguos.")
        return data
    return {n:f'https://github.com/ivan7800/{n}' for n in REPOS}

def register_local(name,home=HOME):
    """Register a local-only creative workspace; no fake remote or Git writes."""
    valid_name(name)
    home=Path(home)
    p=home/'catalog.json'
    if any(linked(q) for q in (p,*p.parents)):
        raise ValueError("Catálogo enlazado.")
    c=catalog(home)
    if any(k.casefold()==name.casefold() for k in c) or project_path(name,home).exists() or any((home/q/name).exists() or linked(home/q/name) for q in ('creative','guided-creator')):
        raise ValueError("Nombre o carpeta ya existente.")
    write_json(p,{**c,name:""})
    return name

def attach_remote(name,url,home=HOME):
    valid_name(name); url=repo_url(url)
    p=home/'catalog.json'
    if any(linked(q) for q in (p,*p.parents)):
        raise ValueError("Catálogo enlazado.")
    c=catalog(home)
    if name not in c or c[name]!="": raise ValueError("No es un proyecto exclusivamente local.")
    if any(v.rstrip('/').removesuffix('.git').casefold()==url.removesuffix('.git').casefold() for v in c.values() if v):
        raise ValueError("Repositorio ya registrado.")
    write_json(p,{**c,name:url})

def linked(path):
    """Reject symlinks, junctions and other Windows reparse points (Python 3.11+)."""
    p=Path(path)
    if p.is_symlink() or getattr(p,'is_junction',lambda:False)(): return True
    try: return bool(getattr(p.lstat(),'st_file_attributes',0)&0x400)
    except FileNotFoundError: return False


def project_path(name,home=HOME):
    valid_name(name)
    base=home/'projects'
    p=base/name
    if any(linked(q) for q in (base,p)) or p.resolve().parent!=base.resolve():
        raise ValueError('Ruta de proyecto no segura.')
    return p

def command(args,cwd=None,timeout=120):
    exe=shutil.which(args[0]);
    if not exe: raise RuntimeError(f'No se encuentra {args[0]} en PATH.')
    # Windows npm/bun shims are invoked only for fixed, trusted arguments.
    return subprocess.run([exe,*args[1:]],cwd=cwd,text=True,encoding='utf-8',errors='replace',capture_output=True,timeout=timeout,check=False)

def git(args,cwd=None,timeout=120):
    r=command(['git','-c','core.hooksPath='+os.devnull,'-c','core.fsmonitor=false',*args],cwd,timeout)
    if r.returncode: raise RuntimeError(f'Git terminó con código {r.returncode}. {r.stderr[-1200:]}')
    return r.stdout.strip()

def git_file_names(root, *, untracked=False):
    """NUL-delimited raw Git paths: no newline translation or lossy decoding."""
    exe=shutil.which('git')
    if not exe: raise RuntimeError('No se encuentra Git.')
    args=[exe,'-c','core.hooksPath='+os.devnull,'-c','core.fsmonitor=false','ls-files','-z','--cached']
    if untracked: args+=['--others','--exclude-standard']
    r=subprocess.run(args,cwd=root,capture_output=True,timeout=120)
    if r.returncode: raise RuntimeError('No se pudieron enumerar archivos Git.')
    try: paths=r.stdout.decode('utf-8',errors='strict').split('\0')
    except UnicodeDecodeError as e: raise ValueError('Nombre Git no UTF-8: revisión manual necesaria.') from e
    return sorted(set(p for p in paths if p))


def clone(name,home=HOME):
    url=repo_url(catalog(home)[name]); p=project_path(name,home)
    if p.exists(): raise ValueError('El proyecto ya existe: no se sobrescribe ni actualiza.')
    p.parent.mkdir(parents=True,exist_ok=True)
    git(['clone','--',url,str(p)],timeout=900)
    return p

def files(root):
    for directory,dirs,names in os.walk(root,followlinks=False):
        dirs[:]=sorted(d for d in dirs if d not in SKIP and not (Path(directory)/d).is_symlink())
        for n in sorted(names):
            p=Path(directory)/n
            if not p.is_symlink() and p.is_file(): yield p

def manifest(root):
    assets=[]
    for p in files(root):
        if p.suffix.lower() not in MEDIA: continue
        h=hashlib.sha256()
        with p.open('rb') as f:
            for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
        assets.append({'file':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':h.hexdigest()})
    return assets

def audit(name,home=HOME):
    p=project_path(name,home)
    if not p.is_dir() or not (p/'.git').exists(): raise ValueError('Clona primero el proyecto desde el catálogo.')
    sha=git(['rev-parse','HEAD'],p); branch=git(['rev-parse','--abbrev-ref','HEAD'],p)
    status=git(['status','--porcelain','--untracked-files=normal'],p)
    tracked=git(['ls-files'],p).splitlines()
    candidates=[f for f in tracked if (Path(f).name.lower() in {'.env','.env.local','id_rsa','id_ed25519','credentials.json'} or Path(f).suffix.lower() in {'.pem','.pfx','.key'})]
    package={}; warnings=[]
    if (p/'package.json').is_file():
        try: package=json.loads((p/'package.json').read_text(encoding='utf-8'))
        except (ValueError,OSError): warnings.append('package.json no se pudo interpretar')
    if not isinstance(package,dict): package={}; warnings.append('package.json no es un objeto')
    scripts=package.get('scripts',{}); scripts=scripts if isinstance(scripts,dict) else {}
    assets=manifest(p); hashes={}
    for a in assets: hashes.setdefault(a['sha256'],[]).append(a['file'])
    report={'project':name,'timestamp':dt.datetime.now(dt.timezone.utc).isoformat(),'commit':sha,'branch':branch,'dirty':bool(status),'tracked_files':len(tracked),'scripts':sorted(scripts),'workflow_files':sum(f.startswith('.github/workflows/') and f.endswith(('.yml','.yaml')) for f in tracked),'possible_sensitive_filenames':candidates,'assets':assets,'duplicate_assets':[x for x in hashes.values() if len(x)>1],'warnings':warnings,'quality':'NOT_RUN','note':'Inventario estático, no prueba de ejecución, seguridad ni calidad visual.'}
    out=home/'reports'/f'{name}.json'; write_json(out,report)
    return report,out

def doctor():
    result={}
    for tool,args in [('git',['--version']),('node',['--version']),('bun',['--version']),('codex',['--version'])]:
        try:
            r=command([tool,*args],timeout=15); result[tool]=r.stdout.strip().splitlines()[0] if r.returncode==0 and r.stdout.strip() else 'ERROR'
        except (RuntimeError,OSError,subprocess.TimeoutExpired): result[tool]='NO DISPONIBLE'
    result['python']=sys.version.split()[0]
    return result

def version_at_least(text,minimum):
    m=re.match(r'^v?(\d+)\.(\d+)\.(\d+)(?:\s|$)',text)
    return bool(m and tuple(map(int,m.groups()))>=minimum)

def upstream_path(home=HOME):
    p=home/'engine'/'ohmygame'
    if p.is_symlink() or p.parent.is_symlink(): raise ValueError('Ruta del motor no segura.')
    return p

def setup_engine(home=HOME):
    tools=doctor()
    if not version_at_least(tools['node'],(22,19,0)) or not version_at_least(tools['bun'],(1,4,5)):
        raise RuntimeError('Se requiere Node 22.19+ y Bun 1.4.5+. Consulta README.')
    p=upstream_path(home); p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        git(['clone','--no-checkout','--',UPSTREAM,str(p)],timeout=900)
        git(['checkout','--detach',ENGINE_COMMIT],p,timeout=120)
    if git(['remote','get-url','origin'],p)!=UPSTREAM: raise ValueError('El origen del motor no coincide.')
    if git(['status','--porcelain'],p): raise ValueError('Motor con cambios locales; revisión manual necesaria.')
    sha=git(['rev-parse','HEAD'],p)
    if sha!=ENGINE_COMMIT: raise ValueError('Revisión del motor distinta de RC12. Conserva tu instalación y usa el launcher oficial o instala la revisión fijada manualmente.')
    r=command(['bun','install','--frozen-lockfile'],p,timeout=1800)
    if r.returncode: raise RuntimeError('Falló la instalación de Bun. '+r.stderr[-2000:])
    write_json(home/'engine'/'installed.json',{'commit':sha,'upstream':UPSTREAM,'tools':tools})
    return sha

def engine_command(home=HOME):
    p=upstream_path(home); marker=home/'engine'/'installed.json'
    if not marker.is_file(): raise ValueError('Instala primero el motor.')
    if git(['rev-parse','HEAD'],p)!=json.loads(marker.read_text())['commit'] or git(['status','--porcelain'],p): raise ValueError('Motor modificado; vuelve a verificarlo.')
    bun=shutil.which('bun')
    if not bun: raise RuntimeError('Bun no está disponible.')
    return [bun,'run','dev:desktop'],p

def launch_engine(home=HOME):
    args,p=engine_command(home)
    return subprocess.call(args,cwd=p)

def start_engine(home=HOME):
    args,p=engine_command(home)
    log=home/'engine'/'desktop.log'
    with log.open('ab') as out:
        proc=subprocess.Popen(args,cwd=p,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT)
    return f'Proceso iniciado (PID {proc.pid}); comprueba la ventana del motor. Registro: {log}'

def main(argv=None):
    parser=argparse.ArgumentParser(description='GAME-STUDIO-404 '+VERSION)
    sub=parser.add_subparsers(dest='action',required=True)
    for name in ['doctor','list','setup-engine','launch-engine','gui']: sub.add_parser(name)
    for name in ['clone','audit','open']:
        sub.add_parser(name).add_argument('project')
    a=sub.add_parser('add'); a.add_argument('project'); a.add_argument('url')
    a=sub.add_parser('brief'); a.add_argument('project'); a.add_argument('kind'); a.add_argument('description')
    a=sub.add_parser('stage'); a.add_argument('project'); a.add_argument('source'); a.add_argument('--origin',required=True); a.add_argument('--rights',required=True)
    sub.add_parser('assets').add_argument('project')
    a=sub.add_parser('mcp-probe'); a.add_argument('config'); a.add_argument('--trust-launcher',action='store_true')
    a=sub.add_parser("playtest"); a.add_argument("project"); a.add_argument("--folder",default="."); a.add_argument("--entry",default="index.html"); a.add_argument("--trust-game",action="store_true"); a.add_argument("--chromium"); a.add_argument("--performance-ms",type=int,default=0)
    a=sub.add_parser("quality"); a.add_argument("project"); a.add_argument("--trust-scripts",action="store_true"); a.add_argument("--network-audit",action="store_true")
    a=sub.add_parser("quality-compare"); a.add_argument("project"); a.add_argument("before"); a.add_argument("after")
    for action in ('publish-inspect','publish-status'):
        sub.add_parser(action).add_argument('project')
    a=sub.add_parser('publish-prepare'); a.add_argument('project'); a.add_argument('quality_id'); a.add_argument('playtest_id'); a.add_argument('--manual-reviewed',action='store_true'); a.add_argument('--bundle',required=True); a.add_argument('--manifest-sha',required=True); a.add_argument('--version',required=True)
    a=sub.add_parser('publish-main'); a.add_argument('project'); a.add_argument('plan_id'); a.add_argument('--confirm-sha',required=True)
    a=sub.add_parser('agent-run'); a.add_argument('project'); a.add_argument('task_id'); a.add_argument('--trust-codex',action='store_true')
    a=sub.add_parser('animate'); a.add_argument('project'); a.add_argument('asset_id'); a.add_argument('columns',type=int); a.add_argument('rows',type=int); a.add_argument('--fps',type=int,default=12); a.add_argument('--count',type=int)
    a=sub.add_parser('omega-ga',help='Verificación externa Game-Anything'); a.add_argument('ga_args',nargs=argparse.REMAINDER)
    a=sub.add_parser('omega-art',help='Auditoría raster OMEGA'); a.add_argument('art_args',nargs=argparse.REMAINDER)
    a=sub.add_parser('omega-opengame',help='Catálogo y conexión OpenGame'); a.add_argument('og_args',nargs=argparse.REMAINDER)
    a=sub.add_parser('omega-lean',help='Contexto local y evidencias focalizadas'); a.add_argument('lean_args',nargs=argparse.REMAINDER)
    a=sub.add_parser('godot',help='Godot 4: detectar, crear y probar proyectos'); a.add_argument('godot_args',nargs=argparse.REMAINDER)
    a=sub.add_parser('production',help='Production Readiness 404'); a.add_argument('production_args',nargs=argparse.REMAINDER)
    a=sub.add_parser('experience',help='Asistente local y 404 Academy'); a.add_argument('experience_args',nargs=argparse.REMAINDER)
    a=sub.add_parser('framework',help='Framework 404: crear y comprobar componentes Godot'); a.add_argument('framework_args',nargs=argparse.REMAINDER)
    a=sub.add_parser('build404',help='Exportación Godot y manifiestos de compilación'); a.add_argument('build_args',nargs=argparse.REMAINDER)
    a=sub.add_parser('ecosystem',help='Inventario y conexiones 404'); a.add_argument('ecosystem_args',nargs=argparse.REMAINDER)
    args=parser.parse_args(argv)
    try:
        if args.action=='ecosystem':
            import ecosystem404
            return ecosystem404.main(args.ecosystem_args)
        elif args.action=='build404':
            import godot_build
            return godot_build.main(args.build_args)
        elif args.action=='production':
            import production_readiness
            return production_readiness.main(args.production_args)
        elif args.action=='experience':
            import experience
            return experience.main(args.experience_args)
        elif args.action=='framework':
            import godot_framework
            return godot_framework.main(args.framework_args)
        elif args.action=='godot':
            import godot_adapter
            return godot_adapter.main(args.godot_args)
        elif args.action=='omega-lean':
            import lean_context
            return lean_context.main(args.lean_args)
        elif args.action=='omega-opengame':
            import opengame_bridge
            return opengame_bridge.main(args.og_args)
        elif args.action=='omega-art':
            import art_director
            return art_director.main(args.art_args)
        elif args.action=='omega-ga':
            import game_anything_bridge
            return game_anything_bridge.main(args.ga_args)
        elif args.action=='doctor': print(json.dumps(doctor(),indent=2))
        elif args.action=='list': print(json.dumps(catalog(),indent=2))
        elif args.action=='add':
            c=catalog(); n=valid_name(args.project); u=repo_url(args.url)
            if any(k.casefold()==n.casefold() for k in c): raise ValueError('Nombre ya registrado.')
            c[n]=u; write_json(HOME/'catalog.json',c)
        elif args.action=='clone': print(clone(args.project))
        elif args.action=='audit': print(audit(args.project)[1])
        elif args.action=='open': webbrowser.open(repo_url(catalog()[args.project]))
        elif args.action=='setup-engine': print('Motor instalado, commit:',setup_engine())
        elif args.action=='launch-engine': return launch_engine()
        elif args.action=='brief':
            from creative import brief
            print(brief(args.project,args.kind,args.description))
        elif args.action=='stage':
            from creative import stage
            print(stage(args.project,args.source,args.origin,args.rights))
        elif args.action=='assets':
            from creative import inventory
            print(json.dumps(inventory(args.project),ensure_ascii=False,indent=2))
        elif args.action=='mcp-probe':
            if not args.trust_launcher: raise ValueError('Confirma que confías en el ejecutable con --trust-launcher.')
            from mcp_probe import probe
            print(json.dumps(probe(args.config),ensure_ascii=False,indent=2))
        elif args.action=='playtest':
            from playtest import run
            report,out=run(args.project,args.folder,args.entry,trusted=args.trust_game,executable=args.chromium,performance_ms=args.performance_ms)
            print(out); print(report['status']); return 0 if report['status']=='PASS_SMOKE' else 1
        elif args.action=='quality':
            from quality_gate import run
            report,out=run(args.project,trusted=args.trust_scripts,network=args.network_audit)
            print(out); print(report['status']); return {'STATIC_PASS':0,'BLOCKED':1,'REVIEW_REQUIRED':2}[report['status']]
        elif args.action=='quality-compare':
            from quality_gate import compare
            print(json.dumps(compare(args.project,args.before,args.after),ensure_ascii=False,indent=2))
        elif args.action.startswith('publish-'):
            import publisher
            if args.action=='publish-inspect': result=publisher.inspect(args.project)
            elif args.action=='publish-status': result=publisher.remote_status(args.project)
            elif args.action=='publish-prepare':
                result,path=publisher.prepare(args.project,args.quality_id,args.playtest_id,manual_review=args.manual_reviewed,bundle=args.bundle,manifest_sha=args.manifest_sha,version=args.version); print(path)
            else:
                result,path=publisher.publish(args.project,args.plan_id,args.confirm_sha); print(path)
            print(json.dumps(result,ensure_ascii=False,indent=2))
            if args.action=='publish-main' and result['status']!='PUSH_CONFIRMED': return 1
        elif args.action=='agent-run':
            import agent_runner
            result=agent_runner.run(args.project,args.task_id,trusted=args.trust_codex); print(json.dumps(result,ensure_ascii=False,indent=2)); return 0 if result['status']=='REVIEW_REQUIRED' else 1
        elif args.action=='animate':
            import animation
            print(animation.export(args.project,args.asset_id,args.columns,args.rows,fps=args.fps,count=args.count))
        elif args.action=='gui': from gui import run; run()
        return 0
    except (ValueError,RuntimeError,KeyError,OSError,subprocess.TimeoutExpired) as e:
        print(f'ERROR: {e}',file=sys.stderr); return 1

if __name__=='__main__':
    sys.modules['studio']=sys.modules[__name__]
    sys.exit(main())
