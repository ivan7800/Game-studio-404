"""OMEGA native quality: bounded static identity, existing Rust collector, manual handoff."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tomllib
from native_engine import _path, _linked
from native_build import authorized, evidence, write_report, digest, require

STAGES=('cargo-version','metadata','core-tests','bridge-tests','showcase-validation','showcase-assets',
        'demo-validation','desktop-check','clippy','native-build','native-export-smoke')
MAX_FILES=4096
MAX_TOTAL=768*1024*1024
MAX_ONE=128*1024*1024
HEX=re.compile(r'[a-f0-9]{64}\Z')
GATES=('Windows 11 y Linux Mint físicos: editor, GPU, mando y audio',
       'Partida completa de THE LAST SIGNAL y exportación en equipos limpios',
       'Licencias de código, recursos y dependencias; vulnerabilidades revisadas',
       'Firma o procedencia de distribución; revisión humana y autorización',
       'Codex real y contrato RELEASE-GUARD externo comprobados',
       'Benchmark repetible de FPS, tiempos de cuadro, RAM y estabilidad')

def _read_json(p,limit=8*1024*1024):
    p=_path(p,file=True)
    with p.open('rb') as f:raw=f.read(limit+1)
    require(len(raw)<=limit,'JSON demasiado grande')
    def pairs(xs):
        d={}
        for k,v in xs:
            require(k not in d,'Clave duplicada')
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda v:(_ for _ in ()).throw(ValueError('Constante inválida')))

def source_identity(root):
    """Match the Rust collector's published digest; refuse linked paths and bound reads."""
    root=_path(root,directory=True)
    files={root/'Cargo.toml'}
    for p in root.iterdir():
        if p.name in ('AGENTS.md','.gitignore') or p.suffix.lower() in ('.bat','.sh','.ps1','.toml'):
            require(not _linked(p),'Archivo raíz enlazado')
            if p.is_file():files.add(p)
    for name in ('.cargo','src','examples','assets','integration','scripts','.github/workflows'):
        base=root/name
        if not base.exists() and not _linked(base):continue
        base=_path(base,directory=True)
        for directory,dirs,names in os.walk(base,followlinks=False):
            for d in dirs:require(not _linked(Path(directory)/d),'Directorio enlazado')
            dirs[:]=[d for d in dirs if d!='__pycache__' or name=='.cargo']
            for n in names:
                p=Path(directory)/n
                require(not _linked(p),'Archivo enlazado')
                files.add(p);require(len(files)<=MAX_FILES,'Demasiados archivos')
    h=hashlib.sha256();total=0
    for p in sorted(files):
        # The original collector also permits empty source files.
        p=_path(p,file=True);size=p.stat().st_size
        require(0<=size<=MAX_ONE,'Archivo fuente demasiado grande')
        total+=size;require(total<=MAX_TOTAL,'Árbol fuente demasiado grande')
        with p.open('rb') as f:
            raw=f.read(MAX_ONE+1)
        require(len(raw)==size,'Archivo cambió durante lectura')
        h.update(p.relative_to(root).as_posix().encode('utf-8')+b'\0'+hashlib.sha256(raw).hexdigest().encode('ascii')+b'\n')
    lock=root/'Cargo.lock'
    lock_sha=digest(lock,16*1024*1024)['sha256'] if lock.exists() or _linked(lock) else None
    return {'source_sha256':h.hexdigest(),'lock_sha256':lock_sha,'files':len(files),'bytes':total}

def inspect(engine):
    root=engine.root;identity=source_identity(root);manifest=_path(root/'Cargo.toml',file=True)
    with manifest.open('rb') as f:raw=f.read(1024*1024+1)
    require(len(raw)<=1024*1024,'Cargo.toml demasiado grande')
    package=tomllib.loads(raw.decode('utf-8')).get('package',{})
    blockers=[]
    if not identity['lock_sha256']:blockers.append('Cargo.lock ausente')
    if not shutil.which('cargo'):blockers.append('Cargo no disponible')
    if not package.get('license') and not package.get('license-file'):blockers.append('Licencia del motor sin declarar')
    return {'status':'STATIC_REVIEW_REQUIRED','identity':identity,'engine_version':package.get('version'),
            'license_declaration':package.get('license') or package.get('license-file'),
            'blockers':blockers,'manual_gates':list(GATES),'release_ready':False,'native_verified':False}

def _validate_collector(engine,folder,expected):
    r=_read_json(folder/'quality-report.json')
    require(isinstance(r,dict) and r.get('protocol')=='rust-engine-404.quality' and type(r.get('protocol_version')) is int and r['protocol_version']==1,'Protocolo de calidad incompatible')
    require(r.get('source_sha256')==expected['source_sha256'] and r.get('lock_sha256')==expected['lock_sha256'],'Identidad fuente/lock distinta')
    stages=r.get('stages')
    require(isinstance(stages,list) and len(stages)<=len(STAGES) and all(isinstance(s,dict) for s in stages),'Etapas inválidas')
    require(tuple(s.get('name') for s in stages)==STAGES[:len(stages)],'Orden de etapas inesperado')
    for s in stages:
        require(s.get('status') in ('passed','failed','blocked','not_run'),'Estado inválido')
        if s['status']=='not_run':continue
        for stream in ('stdout','stderr'):
            name=s['name']+'.'+stream+'.log'
            require(s.get(stream)==name,'Nombre de log incompatible')
            p=_path(folder/name,file=True)
            with p.open('rb') as f:raw=f.read(64*1024*1024+1)
            require(len(raw)<=64*1024*1024,'Log excede límite')
            require(hashlib.sha256(raw).hexdigest()==s.get(stream+'_sha256'),'Log alterado: '+name)
        if s['status']=='passed':require(type(s.get('exit_code')) is int and s['exit_code']==0,'Etapa PASS sin exit 0')
    complete=(r.get('status')=='automated_checks_passed' and len(stages)==len(STAGES)
              and all(s['status']=='passed' for s in stages) and r.get('source_unchanged') is True
              and r.get('lock_unchanged') is True and expected['lock_sha256'] is not None)
    licenses=None
    if complete:
        lic=_read_json(folder/'dependency-licenses.json',16*1024*1024)
        require(isinstance(lic,dict) and isinstance(lic.get('packages'),list) and len(lic['packages'])<=10000 and all(isinstance(p,dict) for p in lic['packages']),'Inventario de licencias inválido')
        licenses={'packages':len(lic['packages']),'missing':sum(not p.get('license') and not p.get('license_file') for p in lic['packages']),
                  'sha256':digest(folder/'dependency-licenses.json',16*1024*1024)['sha256']}
    return {'complete':complete,'stages':[{k:s.get(k) for k in ('name','status','exit_code')} for s in stages],
            'collector_status':r.get('status'),'licenses':licenses,'collector_sha256':digest(folder/'quality-report.json',8*1024*1024)['sha256']}

def collect(engine,parent,*,trusted=False):
    authorized(trusted)
    out=evidence(parent,engine,'omega-native')
    report={'schema':1,'kind':'native-quality','status':'BLOCKED','manual_gates':list(GATES)}
    try:
        static=inspect(engine);report['static']=static
        identity=static['identity']
        if not identity['lock_sha256'] or not shutil.which('cargo'):
            report['reason']='Cargo y lockfile son requisitos'
            return write_report(out,report)
        script=_path(engine.root/'scripts'/'studio_quality.py',file=True)
        folder=out/'collector'
        with (out/'collector-process.log').open('xb') as log:
            r=subprocess.run([sys.executable,'-I',str(script),'--output',str(folder),'--timeout','600'],
                cwd=engine.root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                shell=False,check=False,timeout=6500)
        report['exit_code']=r.returncode
        report['collector']=_validate_collector(engine,folder,identity)
        require(source_identity(engine.root)==identity,'Identidad del motor cambió durante auditoría')
        report['status']='AUTOMATED_EVIDENCE_CHECKED' if r.returncode==0 and report['collector']['complete'] else 'FAILED'
    except (OSError,ValueError,TypeError,KeyError,RecursionError,RuntimeError,subprocess.SubprocessError) as e:
        report['reason']=str(e)
    return write_report(out,report)

def handoff(engine,parent,kind):
    require(kind in ('regression','security','performance','release'),'Tipo de tarea no permitido')
    snapshot=inspect(engine)
    out=evidence(parent,engine,'codex-native')
    instructions={
      'regression':'Reproduce el fallo, añade pruebas de regresión y verifica núcleo, bridge y exportación.',
      'security':'Revisa rutas, entradas JSON/GLB/PNG/WAV, dependencias fijadas y licencias; separa hallazgos de hipótesis.',
      'performance':'Diseña benchmark reproducible de FPS, p95 frame time, RAM y carga; mide en GPU física, no inventes resultados.',
      'release':'Revisa todos los criterios de aceptación; conserva evidencias, bloquea GOLD si falta cualquiera.'}
    prompt='''# OMEGA 404 — tarea Codex nativa
Trabaja en una copia de revisión de confianza de RUST ENGINE 404, nunca en el original.
Lee AGENTS.md y README. Conserva recursos y formatos. No publiques, no hagas force push,
no accedas a secretos ni ejecutes MCP que modifiquen otros proyectos. Solicita permiso para
red, dependencias externas y acciones de pago. No des por ejecutada una prueba omitida.
No cambies de versión ni licencia sin revisión humana.
'''
    prompt+='Identidad esperada (comprueba antes de editar): '+snapshot['identity']['source_sha256']+'\n'
    prompt+='Cargo.lock SHA-256: '+str(snapshot['identity']['lock_sha256'])+'\n'
    prompt+='Tarea: '+instructions[kind]+'\nEntrega diff, comandos, resultados reales, logs y bloqueos.\n'
    with (out/'PROMPT.md').open('x',encoding='utf-8') as f:f.write(prompt)
    return write_report(out,{'schema':1,'kind':'codex-native-handoff','status':'PROMPT_READY_NOT_EXECUTED','task':kind,'identity':snapshot['identity'],'manual_gates':list(GATES)})

def guard_packet(engine,parent,receipt=None):
    """Local interchange only, not a connected Release Guard or signature."""
    static=inspect(engine)
    result={'protocol':'game-studio-404/native-release-evidence','protocol_version':1,
            'status':'REVIEW_REQUIRED','static':static,'automated_evidence_checked':False,
            'manual_gates':list(GATES),'release_ready':False,'native_verified':False}
    if receipt is not None:
        p=_path(receipt,file=True);r=_read_json(p)
        require(isinstance(r,dict) and r.get('kind')=='native-quality' and r.get('schema')==1,'Recibo de calidad incompatible')
        require(r.get('static',{}).get('identity')==static['identity'],'Recibo de otra revisión')
        checked=_validate_collector(engine,p.parent/'collector',static['identity'])
        result['automated_evidence_checked']=(checked['complete'] and r.get('status')=='AUTOMATED_EVIDENCE_CHECKED' and r.get('exit_code')==0)
        result['collector']=checked
        result['receipt_sha256']=digest(p,8*1024*1024)['sha256']
    out=evidence(parent,engine,'release-evidence')
    return write_report(out,result)
